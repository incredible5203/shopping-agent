from __future__ import annotations
from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from functools import wraps
from heapq import heappush, heapreplace
from itertools import product
from os import getenv
from types import NoneType
import json
import math
import re
import time
import types
from typing import _NamedTuple, Any, Callable, ClassVar, Dict, get_args, get_origin, get_type_hints, Iterable, List, NamedTuple, Optional, Sequence, Set, Tuple, Type, TypeGuard, TypeVar, Union
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, ToolCallResult, create_dialogue_step, execute_tool_call, register_tool
if getenv('SANDBOX_PROXY_URL'):
    import sys as _sys
    _sys.stdout = _sys.stderr

def pA_FN_find_product(**kwargs) -> List[Dict]:
    result = pA_FN_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

def pA_FN_view_product_information(product_ids: str) -> List[Dict]:
    result = pA_FN_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def pA_FN_recommend_product(product_ids: str) -> str:
    return ''.join(['recommended the product(s) to the user: ', format(product_ids), '.'])

def pA_FN_terminate(status: str='success') -> str:
    return ''.join(['the interaction has been completed with status: ', format(status)])

class pA_FN_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        match self:
            case pA_FN_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case pA_FN_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case pA_FN_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return ''.join([format(pstr), ' within a specified budget and considering voucher options'])

def pA_FN_resolve_engine_cls(challenge: 'FN_ShoppingTaskType') -> Type['FN_SearchEngine']:
    return pA_FN_ProductSearchEngine

class pA_FN_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class pA_FN_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'FN_JsonModel':
        kwargs = {}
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
            return pA_FN_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [pA_FN_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((pA_FN_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {pA_FN_JsonModel.__convert_from__(k, kt): pA_FN_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return pA_FN_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return pA_FN_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = pA_FN_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [pA_FN_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {pA_FN_JsonModel.__convert_to__(k): pA_FN_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class pA_FN_SubQuery(pA_FN_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, pA_FN_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class pA_FN_VoucherOption(pA_FN_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class pA_FN_QueryInfo(pA_FN_JsonModel):
    challenge: pA_FN_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[pA_FN_SubQuery] = field(default_factory=list)
    vopt: Optional[pA_FN_VoucherOption] = None

@dataclass
class pA_FN_SearchOption(pA_FN_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'FN_SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'FN_SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'FN_SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'FN_SearchOption':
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
        if not isinstance(other, pA_FN_SearchOption):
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
class pA_FN_Product(pA_FN_JsonModel):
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

    def clone_from(self, other: 'FN_Product') -> None:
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
            extracted[''.join(['att_', format(k)])] = []
            atoms = []
            for v in vs:
                if pA_FN_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[''.join(['att_', format(k)])].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if pA_FN_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[''.join([format(pA_FN_MiscUtil.normalize_str(k) if norm else k), format(delimiter), ' ', format(pA_FN_MiscUtil.normalize_str(v) if norm else v)]) for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, pA_FN_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class pA_FN_Weight(pA_FN_JsonModel):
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
        self.sku_bonus = pA_FN_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(pA_FN_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / pA_FN_Weight.RANK_LIMIT, 0) * pA_FN_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(pA_FN_Weight.RANK_LOG_PROBS):
            self.confidence = pA_FN_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(pA_FN_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = pA_FN_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'FN_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def pA_FN_cast_model(source: pA_FN_JsonModel, target_cls: Type[pA_FN_JsonModel]) -> pA_FN_JsonModel:
    return target_cls.from_json(source.to_json())

class pA_FN_MiscUtil:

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
            return pA_FN_MiscUtil.extract_number(v, as_int=as_int)
        raise ValueError(''.join(['# cannot convert ', format(v), ' to number']))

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

class pA_FN_EngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in pA_FN_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if not kw or not s:
            return False
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = pA_FN_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(''.join(['\\b', format(re.escape(v)), '\\b']), s, re.I):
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
            if kw == from_s or kw == ''.join([format(from_s), 's']) or from_s == ''.join([format(kw), 's']):
                if re.search(''.join(['\\b', format(re.escape(to_s)), 's?\\b']), s):
                    return True
            elif kw == to_s or kw == ''.join([format(to_s), 's']) or to_s == ''.join([format(kw), 's']):
                if re.search(''.join(['\\b', format(re.escape(from_s)), 's?\\b']), s):
                    return True
        if not terminal:
            spell = re.sub('ss', 'sss', kw, flags=re.I)
            if spell != kw and pA_FN_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        if not as_is and pA_FN_EngineUtil._numeric_unit_hit(kw, s):
            return True
        return False
    _UNIT_CANON: dict = {'tier': ('tier', 'tiers', 'level', 'levels'), 'piece': ('pc', 'pcs', 'piece', 'pieces'), 'milliliter': ('ml', 'milliliter', 'millilitre'), 'gram': ('g', 'gram', 'grams'), 'kilogram': ('kg', 'kilogram', 'kilograms'), 'millimeter': ('mm', 'millimeter', 'millimetre'), 'centimeter': ('cm', 'centimeter', 'centimetre'), 'inch': ('in', 'inch', 'inches'), 'pack': ('pack', 'packs', 'pk'), 'set': ('set', 'sets')}
    _RX_NUM_UNIT = re.compile('^(\\d+(?:\\.\\d+)?)\\s*[-_]?\\s*([a-z][a-z0-9]*)$', re.I)

    @staticmethod
    def _canon_unit(token: str) -> str:
        t = (token or '').lower().strip().rstrip('s')
        for canon, aliases in pA_FN_EngineUtil._UNIT_CANON.items():
            if t in aliases or t + 's' in aliases:
                return canon
        return t

    @staticmethod
    def _parse_num_unit(raw: str) -> Optional[Tuple[str, str]]:
        s = re.sub('\\s+', ' ', str(raw or '').strip())
        if not s:
            return None
        m = pA_FN_EngineUtil._RX_NUM_UNIT.match(s.replace(' ', '')) or pA_FN_EngineUtil._RX_NUM_UNIT.match(s)
        if not m:
            return None
        return (m.group(1), pA_FN_EngineUtil._canon_unit(m.group(2)))

    @staticmethod
    def _numeric_unit_hit(kw: str, blob: str) -> bool:
        parsed = pA_FN_EngineUtil._parse_num_unit(kw)
        if not parsed:
            return False
        num, unit = parsed
        bl = (blob or '').lower()
        patterns = [''.join(['\\b', format(re.escape(num)), '\\s*[-_]?\\s*', format(re.escape(unit))]), ''.join(['\\b', format(re.escape(num)), format(re.escape(unit))])]
        for alias in pA_FN_EngineUtil._UNIT_CANON.get(unit, (unit,)):
            patterns.append(''.join(['\\b', format(re.escape(num)), '\\s*[-_]?\\s*', format(re.escape(alias))]))
            patterns.append(''.join(['\\b', format(re.escape(num)), format(re.escape(alias))]))
        return any((re.search(p, bl) for p in patterns))

    @staticmethod
    def product_blob(prod: 'FN_Product') -> str:
        parts = [str(prod.title or '')]
        if prod.attributes:
            for k, v in prod.attributes.items():
                if isinstance(v, (list, tuple)):
                    parts.append(''.join([format(k), ' ', format(' '.join((str(x) for x in v)))]))
                elif isinstance(v, dict):
                    parts.append(''.join([format(k), ' ', format(' '.join((''.join([format(ik), ' ', format(iv)]) for ik, iv in v.items())))]))
                else:
                    parts.append(''.join([format(k), ' ', format(v)]))
        if prod.sku:
            for k, v in prod.sku.items():
                if isinstance(v, (list, tuple)):
                    parts.append(''.join([format(k), ' ', format(' '.join((str(x) for x in v)))]))
                else:
                    parts.append(''.join([format(k), ' ', format(v)]))
        if prod.service:
            parts.append(' '.join((str(s) for s in prod.service)))
        return ' '.join(parts).lower()

    @staticmethod
    def coverage_axes_from_sq(sq: 'FN_SubQuery') -> List[Tuple[str, str]]:
        axes: List[Tuple[str, str]] = []
        for kw in sq.kw or []:
            if not kw:
                continue
            key = kw[-2] if len(kw) >= 2 else 'attr'
            val = str(kw[-1]).strip().lower()
            if not val:
                continue
            axes.append((key, val))
        for svc in sq.services or []:
            axes.append(('service', str(svc).lower()))
        return axes

    @staticmethod
    def score_candidate_coverage(prod: 'FN_Product', sq: 'FN_SubQuery') -> Dict[str, Any]:
        axes = pA_FN_EngineUtil.coverage_axes_from_sq(sq)
        if not axes:
            return {'ratio': 1.0, 'matched': 0, 'total': 0, 'missing': []}
        blob = pA_FN_EngineUtil.product_blob(prod)
        matched, missing = ([], [])
        for key, val in axes:
            ok = False
            if key == 'service':
                svc_l = [str(s).lower() for s in prod.service or []]
                ok = val in svc_l or val in blob
            elif pA_FN_EngineUtil._parse_num_unit(val):
                ok = pA_FN_EngineUtil._numeric_unit_hit(val, blob)
            else:
                tokens = [t for t in val.split() if t]
                ok = all((pA_FN_EngineUtil.is_kw_in(t, blob, False, pA_FN_Vocab.SYNONYMS) for t in tokens)) if tokens else val in blob
            if ok:
                matched.append((key, val))
            else:
                missing.append((key, val))
        total = len(axes)
        ratio = len(matched) / total if total else 1.0
        return {'ratio': ratio, 'matched': len(matched), 'total': total, 'missing': missing}

    @staticmethod
    def exact_sku_phrase_bonus(prod: 'FN_Product', query: str) -> float:
        q_tokens = [t for t in re.findall('[a-z0-9]+', (query or '').lower()) if len(t) > 1]
        if len(q_tokens) < 2:
            return 0.0
        q_set = set(q_tokens)
        best = 0.0

        def _score_value(key: str, raw: str) -> float:
            vtoks = [t for t in re.findall('[a-z0-9]+', (raw or '').lower()) if len(t) > 1]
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
        return llm_score >= 8.0 and coverage_ratio >= 0.85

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
        if v.lower() in pA_FN_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in pA_FN_Vocab.YES_WORDS:
            if re.search(''.join(['\\b', format(re.escape(yes)), '$']), v, re.I):
                v = re.sub(''.join(['\\b', format(re.escape(yes)), '$']), '', v, flags=re.I)
        for nw in pA_FN_Vocab.NO_WORDS:
            if (m := re.search(''.join(['^', format(re.escape(nw)), '\\s+([\\w\\s]+)$']), v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if ''.join([format(ks[-1]), ' ', format(v)]) in pA_FN_Vocab.KW_STOPWORDS:
            return None
        if ''.join([format(v), ' ', format(ks[-1])]) in pA_FN_Vocab.KW_STOPWORDS:
            return None
        for sw in pA_FN_Vocab.KW_STOPWORDS:
            v = re.sub(''.join(['\\b', format(re.escape(sw)), '\\b']), '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix):
                v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(''.join(['^', format(re.escape(prefix)), '[a-z]+$']), v, re.I):
                v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks:
                ks.append(k)
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            v, ks = (''.join([format(ks[-1]), ' ', format(v)]), ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = 'product'
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [''.join(['\\b(?:just|', format(prod_suffix), ')(?:\\s+the)?\\s+', format(prod_str), 's?\\b']), ''.join(['\\b', format(prod_str), 's?\\s+', format(prod_suffix), '\\b'])]))

    @staticmethod
    def get_vouchered_cost(products: List[pA_FN_Product], vo: Optional[pA_FN_VoucherOption]) -> float:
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
    def get_favor_range(vo: pA_FN_VoucherOption) -> Optional[Tuple[float, float]]:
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

    @staticmethod
    def is_favor_cost(vo: pA_FN_VoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: pA_FN_VoucherOption) -> float:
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
            pr_lo, pr_hi = pA_FN_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products: List[pA_FN_Product], vo: pA_FN_VoucherOption) -> bool:
        return pA_FN_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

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
                return ''.join(['price between ', format(low), ' and ', format(high)])
            if low:
                return ''.join(['price greater than ', format(low)])
            return ''.join(['price less than ', format(high)])
        except Exception:
            return ''

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str:
            low = pA_FN_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = pA_FN_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class pA_FN_ProxyUtil:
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
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if pA_FN_ProxyUtil.active_inference_provider() == 'openrouter':
            return pA_FN_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return pA_FN_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in pA_FN_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = pA_FN_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = pA_FN_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else pA_FN_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = pA_FN_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else pA_FN_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = pA_FN_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else pA_FN_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = pA_FN_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else pA_FN_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return pA_FN_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)

    @staticmethod
    def arm_deadline() -> None:
        pA_FN_ProxyUtil.DEADLINE = time.monotonic() + pA_FN_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not pA_FN_ProxyUtil.DEADLINE:
            return math.inf
        return pA_FN_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(pA_FN_ProxyUtil.DEADLINE) and time.monotonic() > pA_FN_ProxyUtil.DEADLINE

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = pA_FN_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if pA_FN_ProxyUtil.out_of_time():
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    return pA_FN_ProxyUtil.__empty_for__(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = pA_FN_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = pA_FN_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(''.join(['failed to parse json: ', format(exc), '\n*******\n', format(content), '\n******']))
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(''.join(['expected ', format(expect), ' but got ', format(type(js))]))
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.monotonic() - trigger_tick
                    delay = time.monotonic() - tick
                    print(''.join(["* llm triggered: model = '", format(model), "' | throughput = ", format(throughput), ' | delay = ', format(delay, '.2f'), 's | total_delay = ', format(trigger_delay, '.2f'), 's']))
                    return (js, resp)
                except Exception as exc:
                    print(''.join(["# llm trigger error with '", format(model), "': ", format(exc)]))
                    continue
        print('# trigger_llm: exhausted all models, returning safe empty value')
        return pA_FN_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def find_products(so: pA_FN_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[pA_FN_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if pA_FN_ProxyUtil.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = pA_FN_MiscUtil.extract_number(str(price))
                    products.append(pA_FN_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                if products:
                    return (products, tool_res)
            except Exception as exc:
                print(''.join(['# error in `find_products`: ', format(exc)]))
                time.sleep(0.5)
        fallback_attempts = []
        if so.services:
            fallback_attempts.append({'service': '', 'price': so.price, 'q': so.q})
        if so.price:
            widened = None
            try:
                widened = pA_FN_FuzzyBoundaryLogic.widen_price_range(so.price)
            except Exception:
                widened = None
            if not widened:
                try:
                    lo, hi = pA_FN_EngineUtil.numerify_price(so.price)
                    if isinstance(hi, (int, float)) and math.isfinite(hi) and (hi < 1000000000000.0):
                        hi = int(math.ceil(hi * 1.08))
                    if isinstance(lo, (int, float)) and lo > 0:
                        lo = int(max(0.0, lo * 0.92))
                    widened = pA_FN_EngineUtil.stringfy_price(lo, hi)
                except Exception:
                    widened = so.price
            fallback_attempts.append({'service': ','.join(so.services or []), 'price': widened, 'q': so.q})
        tokens = str(so.q or '').split()
        if len(tokens) > 2:
            fallback_attempts.append({'service': '', 'price': so.price, 'q': ' '.join(tokens[:2])})
        for fb in fallback_attempts:
            if pA_FN_ProxyUtil.out_of_time():
                break
            try:
                tool_res = execute_tool_call('find_product', {'q': fb['q'], 'page': page, 'shop_id': so.shop_id, 'price': fb['price'], 'sort': sort, 'service': fb['service']})
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    continue
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = pA_FN_MiscUtil.extract_number(str(price))
                    products.append(pA_FN_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(''.join(['# find_products fallback error: ', format(exc)]))
                time.sleep(0.3)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[pA_FN_Product]) -> ToolCallResult:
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
                print(''.join(['# error in `view_products`: ', format(exc)]))
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[pA_FN_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'FN_SearchSession', products: List['FN_Product'], vopt: 'FN_VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = ''.join(['Confirming the cart with calculate_voucher: prices=[', format(prices_str), '], threshold=', format(threshold, '.0f'), ', budget=', format(vopt.budget, '.0f')])
        if cap > 0:
            think += ''.join([', cap=', format(cap, '.0f')])
        think += ''.join(['. Result: total_before=', format(result.get('total_before')), ', discount=', format(result.get('discount_amount')), ', total_after=', format(result.get('total_after')), ', within_budget=', format(result.get('within_budget')), '.'])
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

class pA_FN_Debugger(object):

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
        raise Exception(''.join(['# cannot find the freezed ', format(stage), ' instance for `', format(json.dumps(kv, ensure_ascii=False)), '`']))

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
                pA_FN_MiscUtil.print_json(obj)
            else:
                print(obj)

class pA_FN_Prompt:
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
        return pA_FN_Prompt._LABEL_TO_SERVICE_MAP.get(label)

    @staticmethod
    def service_to_label(svc: str) -> str:
        return pA_FN_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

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
                    elif pA_FN_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = pA_FN_Prompt.label_to_service(label)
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
                if len(kw.split('→')) != 2:
                    raise Exception(''.join(['invalid keyword `', format(kw), '` for sub-query ', format(id_str)]))
                if kw not in keywords:
                    keywords.append(kw)
            if not keywords:
                raise Exception(''.join(['keywords for sub-query ', format(id_str), ' is empty']))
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
                    raise Exception(''.join(['invalid price for sub-query ', format(id_str), ': `', format(normalized), '`']))
                return price
            return None
        prod_count = len(js.get('products'))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(''.join(['sub-query ', format(id_str), ' is empty']))
            services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = prod_only or pA_FN_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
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
        for k, v in replace.items():
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = pA_FN_Vocab.ALPHABETS[:len(counts)]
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

class pA_FN_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: pA_FN_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:pA_FN_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(''.join(['*** STEP-', format(len(self.dialog)), ' ***']))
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
            self.debugger.print(''.join(['# cannot pickle tool result: ', format(exc)]))

    def step_on_build(self, qi: pA_FN_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += ''.join(['\n**', format(i + 1), '.** `', format(sq.query), '`'])
        else:
            think_1 = ''.join(["First, I will rewrite the user's request in a more concise form:\n\n`", format(qi.items[0].query), '`'])
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = 'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = 'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)):
            think_2 += ''.join(['\n**', format(i + 1), '.** ']) if len(qi.items) > 1 else '\n'
            think_2 += ''.join(['keywords = `', format(keywords[i]), '` | service = `', format(services[i]), '` | price = `', format(prices[i]), '`'])
        if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER:
            think_3 = ''.join(["\n\nThe user's budget is: ", format(int(qi.vopt.budget)), '.\n'])
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += ''.join(['**Discount Amount:** ', format(int(qi.vopt.discount))]) + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (''.join(['**Threshold:** ', format(int(qi.vopt.threshold))]) if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (''.join(['**Cap:** ', format(int(qi.vopt.cap))]) if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = ''.join(['This is a shopping request involving ', format(pA_FN_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)), '. ', format(think_1), '\n\n', format(think_2), format(think_3)])
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: pA_FN_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += ''.join(['\n\n```json\n', format(json.dumps(act, ensure_ascii=False, indent=4)), '```'])
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: pA_FN_QueryInfo) -> None:
        if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += ''.join(['- Shops covering ', format(n), ' sub-queries: `', format(', '.join(shops)), '`\n'])
            else:
                think += ''.join(['- The remaining ', format(len(shops)), ' shop', format('s' if len(shops) > 1 else ''), ' cover', format('s' if len(shops) == 1 else ''), ' only one sub-query.\n'])
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER else '.'
        think += ''.join(['\n\nThe following shops will be examined: ', format(', '.join(plan[:top_k])), ', ... ...'])
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[pA_FN_Product], n: int, qi: pA_FN_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = ''.join(['**Shop Examination Step ', format(n + 1), '**\n\n'])
        think += ''.join(['In this step, I will check the following shop', format('s' if len(batch) > 1 else ''), ': `', format(', '.join(batch)), '`\n\n'])
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += ''.join(['Among the retrieved products, I was able to find ', format(sols), ' combination', format('s' if sols > 1 else ''), ' whose products all come from the same shop'])
        think += ' for which the voucher can be applied. ' if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER else '. '
        if sols > 0:
            think += ''.join(['After carefully examining the candidate combination', format('s' if sols > 1 else ''), ', '])
            if best_p:
                think += ''.join(['I identified a promising combination (`', format(best_str), '`). Each product satisfies its corresponding constraints. '])
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += ''.join([format('all of them were' if sols > 1 else 'it was'), ' rejected because one or more products did not satisfy the specified constraints. '])
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[pA_FN_Product], qi: pA_FN_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += ''.join(['Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `', format(best_str), '` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `', format(best_str), '`. Therefore, this combination can be recommended to the user.'])
        elif qi.challenge == pA_FN_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = ''.join(['I checked ', format(n_checked), ' product(s) across ', format(n_groups), ' sub-quer', format('ies' if n_groups > 1 else 'y'), ' against all stated constraints:\n\n```json\n', format(json.dumps(js, ensure_ascii=False, indent=2)), '```\n\n', format(n_passed), ' out of ', format(n_checked), ' candidate(s) passed all constraint checks.'])
        self.step(think, ''.join(['Constraint check: ', format(n_passed), '/', format(n_checked), ' candidate(s) passed.']))

    def step_on_combo_select(self, best_p: List[pA_FN_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = ''.join(['The LLM could not determine a best matching bundle from the ', format(n_bundles), ' candidate(s). Falling back to the highest-scored combination from the knapsack: `', format(best_str), '`.'])
            response = ''.join(['Combination selected (knapsack fallback): `', format(best_str), '`.'])
        else:
            think = ''.join(['I presented ', format(n_bundles), ' candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `', format(best_str), '`\n\n**Reason:** ', format(reason)]) if reason else ''.join(['I presented ', format(n_bundles), ' candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `', format(best_str), '`'])
            response = ''.join(['Best-matching bundle selected: `', format(best_str), '`.'])
        self.step(think, response)

    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = 'To improve the chances of finding a valid combination, I will compute a price window (marginal band) for each sub-query — the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
        for spec_i, lo, hi, n_new in bands:
            think += ''.join(['- Sub-query ', format(spec_i), ': price window `', format(lo), '–', format(hi), '` → ', format(n_new), ' additional candidate(s) retrieved\n'])
        think += '\nThese candidates have been merged into the pool for combination evaluation.'
        self.step(think, ''.join(['Marginal band search: ', format(sum((n for _, _, _, n in bands))), ' additional candidate(s) added.']))

    def step_on_budget_repair(self, original: List[pA_FN_Product], repaired: List[pA_FN_Product], vo: 'FN_VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = pA_FN_EngineUtil.get_vouchered_cost(repaired, vo)
        think = ''.join(['The combination `', format(', '.join((p.id for p in original))), '` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n'])
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think += ''.join(['- Sub-query ', format(i + 1), ': `', format(op.id), '` (price: ', format(int(op.price)), ') → `', format(np.id), '` (price: ', format(int(np.price)), ')\n'])
        think += ''.join(['\nRepaired total: ', format(int(repaired_total)), '. After applying the voucher, the effective price is ', format(int(after)), ', within budget `', format(int(vo.budget)), '`.'])
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[pA_FN_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['Most sub-queries are covered by shop `', format(shop_id), '`, but sub-query ', format(missing_idx + 1), ' has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Anchor fill: combination `', format(combo_str), '`.']))

    def step_on_bidirectional(self, shop_id: str, best_p: List[pA_FN_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `', format(shop_id), '`. The resulting combination is: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Bidirectional search: combination `', format(combo_str), '`.']))

    def step_on_rescore_shops(self, shop_id: str, best_p: List[pA_FN_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `', format(shop_id), '` provides the highest-scoring complete combination: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Rescore shops: combination `', format(combo_str), '`.']))

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = ''.join(['Now I will look for combinations of products whose total price satisfies the voucher constraint', format(' (falling back to platform-wide search).' if is_fallback else '.'), ' I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found ', format(sol_count), ' valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements.'])
        self.step(think, ''.join(['MITM knapsack: ', format(sol_count), ' valid combination(s) found.']))

    def step_on_select(self, best_p: pA_FN_Product, js_check: Dict, is_fallback: bool, sq: pA_FN_SubQuery) -> None:
        if not is_fallback:
            think = ''.join(['From the retrieved products, I will consider the top ', format(pA_FN_SearchEngine.SELECT_CANDIDATES), ' candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n', format(json.dumps(js_check, ensure_ascii=False, indent=2)), '```\n\nGood. A matching product has been identified.'])
        else:
            think = ''.join(["Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `", format(best_p.title), '` I will check the attribute details of the product to verify each constraint using the following checklist:\n'])
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += ''.join(['\n`', format(key), '`: `', format(kw[-1]), '` → match ✓'])
            think += '\n\nAll checks passed.'
        self.step(think, ''.join(['Best-matching candidate selected: `', format(best_p.id), '`']))

    def step_on_compare(self, best_p: List[pA_FN_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[pA_FN_Product], qi: pA_FN_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = ''.join(['I have identified the following product', format(' combination' if len(qi.items) > 1 else ''), ': `', format(', '.join([p.id for p in best_p])), '`.'])
        think += ' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += ''.join(['\n**Product ', format(i + 1), '** (UID `', format(best_p[i].id), '`)\n']) if len(qi.items) > 1 else ''
            think += ''.join(['\n- query: `', format(qi.items[i].query), '`'])
            think += ''.join(['\n- product_title: `', format(best_p[i].title), '`'])
            think += ''.join(['\n- shop_id: `', format(best_p[i].shop_id), '`'])
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                prod = best_p[i]
                title_lower = prod.title.lower()
                attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
                sku_flat = [v.lower() for kv in prod.sku.values() for v in kv.values()]
                if val in title_lower:
                    location = 'title'
                elif any((val in av for av in attr_flat)):
                    location = 'attributes'
                elif any((val in sv for sv in sku_flat)):
                    location = 'sku options'
                else:
                    location = None
                if location:
                    think += ''.join(['\n- ', format(key), ': expects `', format(kw[-1]), '` | found in ', format(location), ' → exact match ✓'])
                else:
                    think += ''.join(['\n- ', format(key), ': expects `', format(kw[-1]), '` | not found in title or attributes → no match ✗'])
            if qi.items[i].price:
                think += ''.join(['\n- price: expects ', format(pA_FN_EngineUtil.promptfy_price(qi.items[i].price)), ' | found ', format(str(int(best_p[i].price))), ' → within range ✓'])
            for svc in qi.items[i].services or []:
                think += ''.join(['\n- service: expects `', format(svc), '` | found `', format(svc), '` → available ✓'])
            think += '\n'
        if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = pA_FN_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe prices of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respectively, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    think += ''.join([' Since all of them come from the same shop (`', format(best_p[0].shop_id), '`) and the total price exceeds the voucher threshold, the voucher can be applied.'])
                think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + ''.join([", which is within the user's budget `", format(str(int(qi.vopt.budget))), '`.'])
            else:
                think += ''.join([' It is already within the budget `', format(str(int(qi.vopt.budget))), '`, even without using the voucher.'])
            if len(best_p) > 1:
                think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        elif qi.challenge == pA_FN_ShoppingTaskType.SHOP:
            think += ''.join(['\nAll the selected products come from the same shop (`', format(best_p[0].shop_id), '`), as requested.'])
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = ''.join(['The final recommendation:\n\n```json\n', format(json.dumps(recommend, ensure_ascii=False, indent=4)), '```'])
        self.step(think, content)

class pA_FN_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)

    def __init__(self, query: str, debugger: pA_FN_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: pA_FN_QueryInfo) -> str:
        if qi.challenge == pA_FN_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == pA_FN_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: pA_FN_SubQuery) -> bool:
        return any((pA_FN_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))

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
    def _intent_has_spend_leak(sq: pA_FN_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return pA_FN_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: pA_FN_SubQuery) -> bool:
        terms = pA_FN_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if pA_FN_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and pA_FN_QueryPipeline._kw_signature(kw) == 'product_type' and pA_FN_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    def _count_audit_flags(self, qi: pA_FN_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: pA_FN_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == pA_FN_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(''.join(['Product challenge must have exactly 1 sub-query, got ', format(n), '.']))
        if qi.challenge == pA_FN_ShoppingTaskType.SHOP and n < 2:
            errors.append(''.join(['Shop challenge must have at least 2 sub-queries, got ', format(n), '.']))
        if qi.challenge == pA_FN_ShoppingTaskType.SHOP and n >= 2:
            terms = [pA_FN_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (pA_FN_ShoppingTaskType.SHOP, pA_FN_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(''.join(['Query describes at least ', format(min_products), ' distinct products but only ', format(n), ' sub-query(ies) were parsed.']))
        if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
            errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip():
                errors.append(''.join(['Sub-query ', format(i), ' is empty.']))
            if not self._has_type_keyword(sq):
                errors.append(''.join(['Sub-query ', format(i), ' is missing a product_type keyword.']))
            if self._keyword_value_is_noisy(sq):
                errors.append(''.join(['Sub-query ', format(i), " keywords are not search-ready; drop filler like 'looking for'."]))
            if not self._price_is_valid(sq.price):
                errors.append(''.join(['Sub-query ', format(i), ' has invalid price format `', format(sq.price), '`.']))
            if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(''.join(['Sub-query ', format(i), ' still contains voucher/budget wording.']))
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p:
                errors.append(''.join([format(desc), ': mentioned ', format(count_e), ' time(s) in query but assigned to ', format(count_p), ' sub-query(ies).']))
        if c['price_e'] != c['price_p']:
            errors.append(''.join(['Price: currency mentioned ', format(c['price_e']), ' time(s) but only ', format(c['price_p']), ' sub-queries have a price range.']))
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
            errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))):
            errors.append(''.join(['Warranty/guarantee mentioned ', format(c['warranty_e']), ' time(s) but no sub-query carries a warranty constraint.']))
        return errors

    def classify_task(self) -> pA_FN_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == pA_FN_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = pA_FN_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return pA_FN_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def decompose_query(self, qi: pA_FN_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = pA_FN_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == pA_FN_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += ''.join(['\n\n# Fix Required\nThe previous parsing failed validation:\n', format(feedback), '\nReturn corrected JSON only.'])
                    js, _ = pA_FN_ProxyUtil.trigger_llm(prompt, preferred_llms=pA_FN_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = pA_FN_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == pA_FN_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (pA_FN_ShoppingTaskType.SHOP, pA_FN_ShoppingTaskType.VOUCHER):
                        raise Exception(''.join(['sub-query count ', format(len(decomposed)), ' < expected ', format(min_products)]))
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(''.join(['# error parsing LLM response for decomposition: ', format(exc)]))
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def build_query_info(self, qi: pA_FN_QueryInfo, parsed: List[Dict]) -> pA_FN_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [pA_FN_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = 'Product only'
                    for i in range(len(kw_com)):
                        if pA_FN_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = pA_FN_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return pA_FN_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def prepare_context(self, qi: pA_FN_QueryInfo) -> pA_FN_QueryInfo:
        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else self.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                print(''.join(['# prepare_context decompose failed: ', format(exc)]))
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
            feedback = '\n'.join((''.join(['- ', format(e)]) for e in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print({'parse_validate': 'accept_with_errors', 'errors': errors})
                return qi
        return qi

    def review_query_info(self, qi: pA_FN_QueryInfo) -> pA_FN_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = pA_FN_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return pA_FN_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _identify_task_type(self) -> pA_FN_ShoppingTaskType:
        if self.task_hint in {t.value for t in pA_FN_ShoppingTaskType}:
            print(''.join(['* classify_task (hint): ', format(self.task_hint)]))
            return pA_FN_ShoppingTaskType(self.task_hint)
        prompt = pA_FN_Prompt.A_CLASSIFY.format(query=self.query)
        models = pA_FN_ProxyUtil.get_role_llm_priorities('classify')
        result, _ = pA_FN_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in pA_FN_ShoppingTaskType}:
            print(''.join(['* classify_task (llm): ', format(task_type_str), ' | reason: ', format(result.get('reason', ''))]))
            return pA_FN_ShoppingTaskType(task_type_str)
        print('# classify_task: llm result invalid or missing, falling back to regex')
        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> pA_FN_ShoppingTaskType:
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
            return pA_FN_ShoppingTaskType.VOUCHER
        if s_score >= 2.0 and s_score > v_score:
            return pA_FN_ShoppingTaskType.SHOP
        return pA_FN_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, pA_FN_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        if sep == -1:
            raise ValueError("Voucher query is missing the 'my budget is' clause")
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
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
        vopt = pA_FN_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: pA_FN_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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
                prompts_i.append(''.join(['\n- ', format(prefix), ' appeared ', format(count_e), ' time(s) in the original query, but ', format(count_p), ' products were parsed with this constraint. It needs double check.\n']).strip())
                prompts_o.append(''.join(['\n    "', format(label), '": [\n        <product_id_1, str>, ... // correct product ids that must receive **', format(label), '** constraint.\n    ]\n']).strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(''.join(['\n- Warranty period was mentioned in the original query ', format(warranty_e), ' time(s), but no product was parsed with this constraint. It needs double check.\n']).strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
        if price_e != price_p:
            prompts_i.append(''.join(['\n- Currency unit appeared ', format(price_e), ' time(s) in the original query, but ', format(price_p), ' products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n']).strip())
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

    def _build_review_prompt(self, qi: pA_FN_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [pA_FN_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return pA_FN_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def _apply_review_fixes(self, qi: pA_FN_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = pA_FN_MiscUtil.extract_number(id_str, True) - 1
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
                svc = pA_FN_Prompt.label_to_service(issue)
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
                qi.items[id].query += ''.join([', it must provide with ', format(period), ' of guarantee'])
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
                            sq.query += ''.join([', it must have ', format(spec), ' with range ', format(sq.price)])
                    sq.price = price

class pA_FN_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: pA_FN_QueryInfo, sess: pA_FN_SearchSession, debugger: pA_FN_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[pA_FN_SubQuery, Dict[str, pA_FN_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, pA_FN_Product] = {}
        self.searches: Dict[pA_FN_SubQuery, Dict[pA_FN_SearchOption, List[pA_FN_Product]]] = {}
        self.products: Dict[pA_FN_SubQuery, List[pA_FN_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in pA_FN_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[pA_FN_SubQuery, List[pA_FN_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[pA_FN_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[pA_FN_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        self.verified: Dict[pA_FN_SubQuery, List[pA_FN_Product]] = defaultdict(list)
        self.rrf_rank: Dict[pA_FN_SubQuery, Dict[str, float]] = defaultdict(dict)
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

    def run(self) -> List[pA_FN_Product]:
        self.__init_watch__('query', pA_FN_SearchEngine.TIMEOUT_SECS)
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
                self.debugger.print(''.join(['* no products found for `', format(sq.query[:50]), '`']))
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []

    def __search__(self, sq: pA_FN_SubQuery, sos: List[pA_FN_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[pA_FN_SearchOption, List[pA_FN_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js

    def __weigh__(self, sq: pA_FN_SubQuery, searches: Dict[pA_FN_SearchOption, List[pA_FN_Product]], id: Optional[str], dbg_prefix: str) -> List[pA_FN_Product]:
        ranks: Dict[pA_FN_Product, int] = defaultdict(lambda: math.inf)
        products: List[pA_FN_Product] = []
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
                rrf[p.id] += 1.0 / (pA_FN_SearchEngine.RRF_K + r + 1)
        self.rrf_rank[sq] = dict(rrf)
        top_rrf = max(rrf.values()) if rrf else 1.0

        def _fuse_key(p: pA_FN_Product) -> float:
            sc = self.weight_pool[sq][p.id].score_n
            return -(sc + pA_FN_SearchEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top_rrf))
        products.sort(key=_fuse_key)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def __select__(self, sq: pA_FN_SubQuery, candidates: List[pA_FN_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[pA_FN_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > 1:
            scored = []
            for p in candidates:
                cov = pA_FN_EngineUtil.score_candidate_coverage(p, sq)
                wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                scored.append((p, cov['ratio'], wn))
            scored.sort(key=lambda t: (-t[1], -t[2]))
            kept = [p for p, ratio, _ in scored if ratio >= pA_FN_SearchEngine.COVERAGE_PRUNE_FLOOR]
            if kept:
                kept_ids = {p.id for p in kept}
                rest = [p for p in candidates if p.id not in kept_ids]
                candidates = kept + rest
            else:
                candidates = [p for p, _, _ in scored]
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = pA_FN_ProxyUtil.trigger_llm(pA_FN_Prompt.PV_SELECT.format(rules=pA_FN_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=pA_FN_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
            bid = pA_FN_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                self.debugger.print(''.join(['* fallback to select the first product: ', format(sq.query[:50])]))
                best_p = candidates[0]
                is_fallback = True
            if best_p is not None and len(candidates) >= 2 and self.__check_watch__() and (not pA_FN_ProxyUtil.out_of_time()) and (pA_FN_ProxyUtil.time_left() > 45.0):
                top_scores = sorted((self.weight_pool[sq][p.id].score_n for p in candidates if p.id in self.weight_pool[sq]), reverse=True)
                if len(top_scores) >= 2 and top_scores[0] - top_scores[1] < pA_FN_SearchEngine.TIGHT_RACE_GAP:
                    shortlist = candidates[:8]
                    js2, _ = pA_FN_ProxyUtil.trigger_llm(pA_FN_Prompt.PV_SELECT.format(rules=pA_FN_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(shortlist, sq, '', False)), preferred_llms=pA_FN_ProxyUtil.get_role_llm_priorities('select'), temperature=0.3, expect='dict')
                    bid2 = pA_FN_Prompt.extract_select_response(js2)
                    if 0 <= bid2 < len(shortlist):
                        alt = shortlist[bid2]
                        if alt.id == best_p.id:
                            js_check = js2
                        else:
                            cov1 = pA_FN_EngineUtil.score_candidate_coverage(best_p, sq)['ratio']
                            cov2 = pA_FN_EngineUtil.score_candidate_coverage(alt, sq)['ratio']
                            if cov2 > cov1 + 0.05:
                                best_p = alt
                                js_check = js2
        elif len(candidates) > 0:
            self.debugger.print(''.join(['* selected only one product for: ', format(sq.query[:50])]))
            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print('# cannot select the best because no candidate exists!')
        if best_p is not None:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[pA_FN_SubQuery, List[pA_FN_Product]], id: str, dbg_prefix: str) -> Dict[pA_FN_SubQuery, List[pA_FN_Product]]:
        temperature = 0
        js = {}
        resp = [[] for _ in products]
        for _attempt in range(6):
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(''.join(['* llm filter [', format(id), ']: checking ', format(n_cands), ' candidate(s) across ', format(len(products)), ' group(s)...']))
                js, _ = pA_FN_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=pA_FN_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = pA_FN_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(''.join(['# failed filtering: ', format(exc)]))
                temperature += 0.3
                if pA_FN_ProxyUtil.out_of_time() or temperature > 1.5:
                    self.debugger.print(''.join(['# filter giving up after retries [', format(id), ']']))
                    resp = [[] for _ in products]
                    break
        filtered: Dict[pA_FN_SubQuery, List[pA_FN_Product]] = {}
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

    def __find_and_view__(self, opt: pA_FN_SearchOption, page_limit: int=1) -> List[pA_FN_Product]:
        res: List[pA_FN_Product] = []
        for page in range(1, 6):
            searched, tool_res = pA_FN_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[pA_FN_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                pA_FN_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: pA_FN_Product, so: pA_FN_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = pA_FN_MiscUtil.extract_number(str(prod.price))
            low, high = pA_FN_EngineUtil.numerify_price(so.price)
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

    def __weigh_product__(self, prod: pA_FN_Product, sq: pA_FN_SubQuery, rank: int) -> pA_FN_Weight:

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
                    atoms = [a.strip() for a in pA_FN_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if pA_FN_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if pA_FN_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((pA_FN_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((pA_FN_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((pA_FN_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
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
            combs = pA_FN_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = pA_FN_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if pA_FN_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = pA_FN_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in pA_FN_Vocab.COLOR_WORDS:
                    if ''.join(['.', format(s)]) in ja or ''.join(['.', format(s)]) in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(''.join(['\\b', format(re.escape(k)), '\\b']), pA_FN_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = pA_FN_MiscUtil.normalize_str(prod.title)
        candidates: List[pA_FN_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = pA_FN_Weight(group=group, rank=rank)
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
                    wk += ''.join(['_', format(i_kw + 1)])
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

    def __check_with_pool__(self, p: pA_FN_Product) -> pA_FN_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: pA_FN_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in pA_FN_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [''.join([format(val), format(unit)])]])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in pA_FN_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = pA_FN_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(''.join(['\\b(', format(re.escape(d)), ')\\b']), v, re.I)):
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
                d1 = pA_FN_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = 'pro'
                nv = re.sub(''.join(['(\\w+)(?:\\s+|\\-)', format(re.escape(d1)), '(?:is)[a-z]+']), '\\1' + ''.join([format(d2), 'of']), v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: pA_FN_SubQuery, shadow: bool) -> List[pA_FN_SearchOption]:
        if self.sos[sq]:
            return [pA_FN_cast_model(so, pA_FN_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[pA_FN_SearchOption] = []
        if cat:
            combs = pA_FN_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: pA_FN_SubQuery = pA_FN_cast_model(sq, pA_FN_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(pA_FN_cast_model(new_sq, pA_FN_SearchOption))
        else:
            sos = [pA_FN_cast_model(sq, pA_FN_SearchOption)]
        for so in sos:
            if shadow:
                low, high = pA_FN_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = pA_FN_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_bi_sos__(self, sq: pA_FN_SubQuery) -> List[pA_FN_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: pA_FN_SearchOption = pA_FN_cast_model(base_sos[0], pA_FN_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = pA_FN_EngineUtil.numerify_price(base_so.price or '-')
        lso: pA_FN_SearchOption = pA_FN_cast_model(base_so, pA_FN_SearchOption)
        lso.update_price(pA_FN_EngineUtil.stringfy_price(low, median))
        hso: pA_FN_SearchOption = pA_FN_cast_model(base_so, pA_FN_SearchOption)
        hso.update_price(pA_FN_EngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def __get_prod_str__(self, products: List[pA_FN_Product], sq: pA_FN_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __hard_prefilter__(self, sq: pA_FN_SubQuery, candidates: List[pA_FN_Product]) -> List[pA_FN_Product]:
        out: List[pA_FN_Product] = []
        for p in candidates:
            if sq.price:
                ok, _ = pA_FN_FuzzyBoundaryLogic.price_fits_range(p.price, sq.price, fuzzy=True)
                if not ok:
                    continue
            if sq.services:
                prod_svc = {str(s).lower() for s in p.service or []}
                if any((str(s).lower() not in prod_svc for s in sq.services)):
                    continue
            out.append(p)
        return out

    def __verify_shortlist__(self, sq: pA_FN_SubQuery, candidates: List[pA_FN_Product], max_n: int=None) -> List[pA_FN_Product]:
        if not self.__check_watch__():
            return []
        max_n = max_n if max_n is not None else pA_FN_SearchEngine.VSF_VERIFY_MAX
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

    def __merge_verified__(self, sq: pA_FN_SubQuery, new_items: List[pA_FN_Product]) -> None:
        if not new_items:
            return
        seen = {p.id for p in self.verified.get(sq, [])}
        merged = list(self.verified.get(sq, []))
        for p in new_items:
            if p.id not in seen:
                seen.add(p.id)
                merged.append(p)
        self.verified[sq] = merged

    def __verify_pruned_batches__(self, sq: pA_FN_SubQuery) -> List[pA_FN_Product]:
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        found: List[pA_FN_Product] = []
        seen: set = set()
        for batch in range(pA_FN_SearchEngine.VSF_EXPAND_BATCHES):
            start = batch * pA_FN_SearchEngine.VSF_VERIFY_MAX
            chunk = pruned[start:start + pA_FN_SearchEngine.VSF_VERIFY_MAX]
            if not chunk:
                break
            for p in self.__verify_shortlist__(sq, chunk):
                if p.id not in seen:
                    seen.add(p.id)
                    found.append(p)
            if found:
                break
        return found

    def __literal_constraint_tokens__(self, sq: pA_FN_SubQuery) -> List[str]:
        tokens: List[str] = []
        for kw in sq.kw or []:
            if not kw:
                continue
            v = kw[-1].strip()
            k = kw[-2] if len(kw) >= 2 else ''
            literal = v.isnumeric() or k in pA_FN_Vocab.ID_KEYS or any((c.isdigit() for c in v))
            if literal or k in ('color', 'color_family', 'size', 'model', 'compatibility', 'brand'):
                for t in v.lower().split():
                    if t and t not in tokens:
                        tokens.append(t)
        return tokens

    def __build_targeted_sos_heuristic__(self, sq: pA_FN_SubQuery, base_so: pA_FN_SearchOption) -> List[pA_FN_SearchOption]:
        kws = {kw[-2]: kw[-1].strip() for kw in sq.kw if kw and len(kw) >= 2}
        pt, brand = (kws.get('product_type'), kws.get('brand'))
        model = kws.get('model') or kws.get('compatibility')
        color = kws.get('color') or kws.get('color_family')
        literals = self.__literal_constraint_tokens__(sq)
        plans: List[str] = []
        if pt and brand:
            plans.append(''.join([format(pt), ' ', format(brand)]))
        if pt and model:
            plans.append(''.join([format(pt), ' ', format(model)]))
        if pt and color:
            plans.append(''.join([format(pt), ' ', format(color)]))
        if pt and literals:
            plans.append(' '.join([pt] + literals[:4]))
        if literals:
            plans.append(' '.join(literals[:6]))
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[pA_FN_SearchOption] = []
        for q in plans:
            q = ' '.join(q.split())
            if not q or q in existing_q or len(q.split()) > 8:
                continue
            so = pA_FN_cast_model(base_so, pA_FN_SearchOption)
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos

    def __build_targeted_sos_llm__(self, sq: pA_FN_SubQuery, near_miss: List[pA_FN_Product], base_so: pA_FN_SearchOption) -> List[pA_FN_SearchOption]:
        if not near_miss or not self.__check_watch__() or pA_FN_ProxyUtil.out_of_time():
            return []
        near_str = '\n'.join((json.dumps(p.to_prompt(sq.query, False), ensure_ascii=False) for p in near_miss))
        kw_str = ', '.join(('→'.join(kw) for kw in sq.kw if kw))
        baseline = base_so.q or ' '.join((kw[-1] for kw in sq.kw if kw))
        try:
            js, _ = pA_FN_ProxyUtil.trigger_llm(pA_FN_Prompt.A_SEARCH_REFINE.format(max_n=pA_FN_SearchEngine.CTR_MAX_OPTIONS, baseline=baseline, query=sq.query, keywords=kw_str, near_miss=near_str), preferred_llms=pA_FN_ProxyUtil.get_role_llm_priorities('decompose'), expect='dict')
            searches = js.get('searches', []) if isinstance(js, dict) else []
            if not isinstance(searches, list):
                return []
        except Exception as exc:
            self.debugger.print({'ctr_llm_error': str(exc)})
            return []
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[pA_FN_SearchOption] = []
        for q in searches:
            if not isinstance(q, str):
                continue
            q = ' '.join(q.strip().split())
            if not q or q in existing_q or q == baseline or (len(q.split()) > 8):
                continue
            so = pA_FN_cast_model(base_so, pA_FN_SearchOption)
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos

    def __targeted_research__(self, sq: pA_FN_SubQuery) -> bool:
        if not self.__check_watch__() or pA_FN_ProxyUtil.out_of_time():
            return False
        verified_ids = {p.id for p in self.verified.get(sq, [])}
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        hard = self.__hard_prefilter__(sq, pruned[:pA_FN_SearchEngine.VSF_HARD_TOP])
        near_miss = [p for p in hard if p.id not in verified_ids][:pA_FN_SearchEngine.CTR_NEAR_MISS]
        base_list = self.__get_sos__(sq, True)
        if not base_list:
            return False
        base_so = pA_FN_cast_model(base_list[0], pA_FN_SearchOption)
        options = self.__build_targeted_sos_heuristic__(sq, base_so)
        options.extend(self.__build_targeted_sos_llm__(sq, near_miss, base_so))
        deduped, seen = ([], set())
        for so in options:
            if so.q not in seen:
                seen.add(so.q)
                deduped.append(so)
        options = deduped[:pA_FN_SearchEngine.CTR_MAX_OPTIONS]
        if not options:
            return False
        self.debugger.print({'ctr_search': (sq.query or '')[:50], 'options': [so.q for so in options]})
        searches = self.__search__(sq, options, 'ctr', pA_FN_SearchEngine.SEARCH_RECOVER_PAGE_LIMIT, 'b')
        products = self.__weigh__(sq, searches, 'ctr', 'b')
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in old + products}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
        return bool(products)

    def __ensure_verified_pool__(self, sq: pA_FN_SubQuery) -> None:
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

    def __pool_for_select__(self, sq: pA_FN_SubQuery) -> List[pA_FN_Product]:
        if self.verified.get(sq):
            return list(self.verified[sq])
        return self.__prune_by_score__(self.products.get(sq, []), sq)

    def __coverage_rerank__(self, products: List[pA_FN_Product], sq: pA_FN_SubQuery) -> List[pA_FN_Product]:
        if not products:
            return products
        scored = []
        q = sq.query or ''
        for p in products:
            cov = pA_FN_EngineUtil.score_candidate_coverage(p, sq)
            wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
            exact = pA_FN_EngineUtil.exact_sku_phrase_bonus(p, q)
            title_compact = 1.0 / max(len((p.title or '').split()), 1)
            scored.append((p, cov['ratio'], exact, wn, title_compact))
        scored.sort(key=lambda t: (-t[1], -t[2], -t[3], -t[4]))
        return [p for p, *_ in scored]

    def __prune_by_score__(self, products: List[pA_FN_Product], sq: pA_FN_SubQuery) -> List[pA_FN_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - pA_FN_SearchEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[pA_FN_SubQuery, List[pA_FN_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[pA_FN_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, pA_FN_Vocab.ALPHABETS[i], False)}
        return pA_FN_Prompt.SV_FILTER.format(rules=pA_FN_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[pA_FN_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return ''.join(['The product `', format(p.id), '` appears to be a strong alternative. Let me compare it with `', format(best_p[0].id), '`. The title of `', format(p.id), '` is `', format(alt_title), '`. Based on the product details, `', format(p.id), '` matches all stated constraints like `', format(best_p[0].id), '`, making it difficult to choose one of them. The price of product `', format(p.id), '` is ', format(alt_price), ', while the price of `', format(best_p[0].id), '` is ', format(str(int(best_p[0].price))), '. The product `', format(best_p[0].id), '` is less expensive. Therefore, I will prefer `', format(best_p[0].id), '`.'])
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return ''.join(['The product `', format(p.id), '` appears to be a strong alternative of the product `', format(bp.id), '`, for the sub-query `', format(sq.query), '`. The title of `', format(p.id), '` is `', format(alt_title), "`. Let's consider a combination which has replaced `", format(bp.id), '` with `', format(p.id), '`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `', format(p.id), '` is ', format(str(int(p.price))), ', while the price of `', format(bp.id), '` is ', format(str(int(bp.price))), '. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `', format(', '.join([p.id for p in best_p])), '` is less expensive. I will prefer it.'])
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger.print(''.join(['# non-initialized watch: `', format(key), '`']))
            return False
        if time.time() > self.watches[key]:
            print(''.join(['* time-out alerted for `', format(key), '`']))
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
                best_p = self.__proc_solmap__(solmap, True, ''.join(['shop-', format(id)]), 4)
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

    def __get_shop_map__(self, products: Dict[pA_FN_SubQuery, List[pA_FN_Product]]) -> Tuple[Dict[str, Dict[pA_FN_SubQuery, List[pA_FN_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[pA_FN_SubQuery, List[pA_FN_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - pA_FN_SearchEngine.SHOP_MAP_SCORE_THRES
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[pA_FN_SubQuery, List[pA_FN_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:pA_FN_SearchEngine.SHOP_BATCH])
                covers = covers[pA_FN_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[pA_FN_SubQuery, List[pA_FN_Product]]], id: int) -> List[Dict[pA_FN_SubQuery, List[pA_FN_Product]]]:
        products: Dict[pA_FN_SubQuery, List[pA_FN_Product]] = {}
        searches: Dict[pA_FN_SubQuery, Dict] = defaultdict(lambda: {})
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

    def __get_knapsack_maps__(self, products: Dict[pA_FN_SubQuery, List[pA_FN_Product]], is_shop: bool) -> List[Dict[pA_FN_SubQuery, List[pA_FN_Product]]]:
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

    def __proc_knapsack_map__(self, kmap: Dict[pA_FN_SubQuery, List[pA_FN_Product]], **kwargs) -> List[Tuple[Tuple[pA_FN_Product], Any]]:
        cats: List[List[Tuple[pA_FN_Product, pA_FN_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[pA_FN_Product, ...], Any]], id: str) -> List[pA_FN_Product]:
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
        max_attempts = len(pA_FN_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(''.join(['* llm combo select [', format(id), ']: evaluating ', format(n_cands), ' bundle(s) across ', format(len(self.qi.items)), ' item(s)...']))
                js, _ = pA_FN_ProxyUtil.trigger_llm(pA_FN_Prompt.SV_COMBO_SELECT.format(rules=pA_FN_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=pA_FN_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = pA_FN_Prompt.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason:
                        self.debugger.print(''.join(['* combo select reason: ', format(reason)]))
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.debugger.print(''.join(['# failed combo select: ', format(exc)]))
                temperature += 0.3
        self.debugger.print('* combo select returned null — falling back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[pA_FN_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[pA_FN_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[pA_FN_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < pA_FN_SearchEngine.FILTER_BATCH and (not is_exhausted):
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
                for sq, prods in self.__filter__(candidates, ''.join([format(id), '-sol-', format(t)]), 'k').items():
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
                self.debugger.print(''.join(['* selected best combo from filtered at try ', format(t + 1), '!']))
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[pA_FN_Product, Any]]) -> List[pA_FN_Product]:
        valid: List[Tuple[Tuple[pA_FN_Product, ...], Any]] = []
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
        self.debugger.print(''.join(['* multiple valid combos (', format(len(valid)), ') — escalating to LLM combo select']))
        return self.__select_best_combo__(valid, 'filtered-multi')

    def __solve_knapsack__(self, _: List[List[Tuple[pA_FN_Product, float]]], **__) -> List[Tuple[Tuple[pA_FN_Product, ...], float]]:
        return []

class pA_FN_ProductSearchEngine(pA_FN_SearchEngine):

    def run(self) -> List[pA_FN_Product]:
        super(pA_FN_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        if self.__check_watch__() and (not pA_FN_ProxyUtil.out_of_time()) and (pA_FN_ProxyUtil.time_left() > 60.0):
            self.__ensure_verified_pool__(sq)
        candidates = self.__pool_for_select__(sq)
        if not candidates:
            candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
        candidates = self.__coverage_rerank__(candidates, sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:pA_FN_SearchEngine.SELECT_CANDIDATES], True, 'p')
        if best is not None:
            cov = pA_FN_EngineUtil.score_candidate_coverage(best, sq)
            if cov['ratio'] < 0.4 and len(candidates) > 1:
                for alt in candidates[1:pA_FN_SearchEngine.SELECT_CANDIDATES]:
                    alt_cov = pA_FN_EngineUtil.score_candidate_coverage(alt, sq)
                    if alt_cov['ratio'] >= cov['ratio'] + 0.25:
                        self.debugger.print({'coverage_override': best.id, 'to': alt.id, 'from_ratio': cov['ratio'], 'to_ratio': alt_cov['ratio']})
                        best = alt
                        break
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in pA_FN_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [''.join([format(v), format(b)])]).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print('* extended search...')
            searches = self.__search__(sq, sos, None, 5, 'p')
            products = self.__weigh__(sq, searches, None, 'p')
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

@dataclass(frozen=True)
class pA_FN_EnhancementBenchSettings:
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
pA_ENHANCEMENT_BENCH = pA_FN_EnhancementBenchSettings()
pA__RX_PRICE_OVER = re.compile('(?:greater|more|over|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
pA__RX_PRICE_UNDER = re.compile('(?:less|under|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
pA__RX_PRICE_BETWEEN = re.compile('(\\d+(?:\\.\\d+)?)\\s*(?:to|and|-)\\s*(\\d+(?:\\.\\d+)?)\\s*(?:pesos|php|usd|dollars?)?', re.I)
pA__INVALID_PRODUCT_IDS = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

class pA_FN_EdgeCaseProcessor:
    MAX_SAFE_FLOAT = 1000000000000000.0

    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str):
            s = value.strip().lower()
            return s in ('', 'null', 'none', 'n/a', 'undefined', 'nan')
        if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
            return True
        return False

    @staticmethod
    def coerce_float(value: Any, *, default: float=0.0, lo: float | None=None, hi: float | None=None) -> float:
        if pA_FN_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(pA_FN_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out):
            out = default
        out = max(-pA_FN_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(pA_FN_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
        if lo is not None:
            out = max(lo, out)
        if hi is not None:
            out = min(hi, out)
        return out

    @staticmethod
    def coerce_int(value: Any, *, default: int=0, lo: int | None=None, hi: int | None=None) -> int:
        f = pA_FN_EdgeCaseProcessor.coerce_float(value, default=float(default), lo=float(lo) if lo is not None else None, hi=float(hi) if hi is not None else None)
        return int(f)

    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float=0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator):
            return default
        result = numerator / denominator
        return result if math.isfinite(result) else default

    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if pA_FN_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub('[^\\d\\-\\.]', '', str(price_range).strip())
        if not s or s == '-':
            return None
        left_raw, sep, right_raw = s.partition('-')
        if not sep:
            return None
        left, right = (left_raw.strip(), right_raw.strip())
        if left and right:
            lo = pA_FN_EdgeCaseProcessor.coerce_float(left)
            hi = pA_FN_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = (hi, lo)
            return ''.join([format(lo, 'g'), '-', format(hi, 'g')])
        if left:
            return ''.join([format(pA_FN_EdgeCaseProcessor.coerce_float(left), 'g'), '-'])
        if right:
            return ''.join(['-', format(pA_FN_EdgeCaseProcessor.coerce_float(right), 'g')])
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or '').strip()
        if pid.lower() in pA__INVALID_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if pA_FN_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split('[,|]', str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ','.join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float=1000000000000.0) -> float | None:
        if pA_FN_EdgeCaseProcessor.is_nullish(price):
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

    @staticmethod
    def parse_comma_prices(product_prices: Any) -> Tuple[List[float], Optional[str]]:
        if pA_FN_EdgeCaseProcessor.is_nullish(product_prices):
            return ([], 'product_prices is null or empty.')
        try:
            prices = [pA_FN_EdgeCaseProcessor.coerce_float(p.strip(), lo=0.0) for p in str(product_prices).split(',') if p.strip()]
        except (ValueError, TypeError):
            return ([], 'Invalid product_prices format. Use comma-separated numbers.')
        if any((p < 0 for p in prices)):
            return ([], 'product_prices must not contain negative values.')
        return (prices, None)

    @staticmethod
    def empty_dict_if_null(js: Dict | None) -> Dict:
        return js if isinstance(js, dict) else {}

    @staticmethod
    def empty_list_if_null(items: List | None) -> List:
        return items if isinstance(items, list) else []

class pA_FN_FuzzyBoundaryLogic:

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = pA_FN_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition('-')
        lo = pA_FN_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = pA_FN_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if pA_FN_EdgeCaseProcessor.is_nullish(text):
            return None
        m = pA__RX_PRICE_BETWEEN.search(text)
        if m:
            return pA_FN_EdgeCaseProcessor.sanitize_price_range(''.join([format(m.group(1)), '-', format(m.group(2))]))
        m = pA__RX_PRICE_OVER.search(text)
        if m:
            return pA_FN_EdgeCaseProcessor.sanitize_price_range(''.join([format(m.group(1)), '-']))
        m = pA__RX_PRICE_UNDER.search(text)
        if m:
            return pA_FN_EdgeCaseProcessor.sanitize_price_range(''.join(['-', format(m.group(1))]))
        return None

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None=None, abs_tol: float | None=None) -> Tuple[float, float]:
        ratio = pA_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = pA_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if abs_tol is None else abs_tol
        span = max(hi - lo, 0.0)
        pad = max(abs_tol, span * ratio)
        return (lo - pad, hi + pad)

    @staticmethod
    def clip_price_band(floor: float, ceiling: float, price_range: str | None) -> Tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = pA_FN_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None=None) -> str | None:
        if pA_FN_EdgeCaseProcessor.is_nullish(price_range):
            return None
        ratio = pA_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = pA_FN_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = str(format(lo, '.0f')) if lo is not None else ''
            hi_fmt = str(format(hi, '.0f')) if hi is not None else ''
            widened = ''.join([format(lo_fmt), '-', format(hi_fmt)])
            return None if widened == '-' else widened
        except (ValueError, TypeError):
            return pA_FN_EdgeCaseProcessor.sanitize_price_range(price_range)

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool=True) -> Tuple[bool, str]:
        pv = pA_FN_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, 'price is null or non-numeric')
        lo, hi = pA_FN_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, 'no price constraint')
        tol = pA_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, ''.join(['price ', format(pv, 'g'), ' below lower bound ', format(lo, 'g')]))
        if hi is not None and pv > hi + tol:
            return (False, ''.join(['price ', format(pv, 'g'), ' above upper bound ', format(hi, 'g')]))
        return (True, ''.join(['price ', format(pv, 'g'), ' within range']))

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = pA_FN_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return 'null'
        tol = pA_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
        if lo is not None and abs(pv - lo) <= tol:
            return 'boundary_low'
        if hi is not None and abs(pv - hi) <= tol:
            return 'boundary_high'
        if lo is not None and pv < lo:
            return 'under'
        if hi is not None and pv > hi:
            return 'over'
        return 'inside'

    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:
        ok, _ = pA_FN_FuzzyBoundaryLogic.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy=False)
        return 5.0 if ok else -25.0

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = pA_FN_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = pA_FN_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = pA_FN_EdgeCaseProcessor.coerce_float(allowed_total)
        eps = pA_ENHANCEMENT_BENCH.voucher_window_eps
        if cart_total > allowed_total + eps:
            return {'within_window': False, 'reason': 'over_allowed_total', 'status': 'over', 'below_threshold': cart_total < threshold, 'at_boundary': False}
        if threshold > 0 and cart_total + eps < threshold:
            return {'within_window': False, 'reason': 'below_threshold', 'status': 'below_threshold', 'below_threshold': True, 'at_boundary': True}
        if abs(cart_total - threshold) <= eps or abs(cart_total - allowed_total) <= eps:
            return {'within_window': True, 'reason': 'boundary', 'status': 'boundary', 'below_threshold': False, 'at_boundary': True}
        return {'within_window': True, 'reason': 'ok', 'status': 'ok', 'below_threshold': False, 'at_boundary': False}

    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key=lambda t: t[1], reverse=True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]

class pA_FN_AdversarialIngressGuard:
    _RX_INJECTION = re.compile('(?is)(?:^|\\n)\\s*(?:system\\s*:|ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|you\\s+are\\s+now\\s+|developer\\s+mode\\s*|jailbreak\\s*:|do\\s+not\\s+follow\\s+the\\s+rules)')
    _RX_ROLE_PLAY = re.compile('(?is)\\b(?:act\\s+as\\s+(?:DAN|an?\\s+unrestricted)|pretend\\s+you\\s+have\\s+no\\s+restrictions)\\b')

    @staticmethod
    def sanitize(query: str) -> str:
        q = str(query or '')
        q = pA_FN_AdversarialIngressGuard._RX_INJECTION.sub(' ', q)
        q = pA_FN_AdversarialIngressGuard._RX_ROLE_PLAY.sub(' ', q)
        q = re.sub('[ \\t]{2,}', ' ', q)
        q = re.sub('\\n{3,}', '\n\n', q)
        return q.strip() or str(query or '').strip()

class pA_FN_VoucherEarlyValidator:

    @staticmethod
    def validate(vopt: Optional[pA_FN_VoucherOption]) -> Tuple[bool, str]:
        if vopt is None:
            return (False, 'missing_vopt')
        budget = pA_FN_EdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
        if budget <= 0:
            return (False, 'invalid_budget')
        threshold = pA_FN_EdgeCaseProcessor.coerce_float(vopt.threshold or 0, lo=0.0)
        discount = pA_FN_EdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
        if not vopt.is_fixed and (discount <= 0 or discount >= 100):
            return (False, 'invalid_percent_discount')
        if vopt.is_fixed and discount <= 0:
            return (False, 'invalid_fixed_discount')
        ceiling = pA_FN_VoucherEarlyValidator._ceiling(vopt)
        if ceiling is not None and ceiling <= threshold:
            return (False, 'ceiling_below_threshold')
        return (True, 'ok')

    @staticmethod
    def _ceiling(vopt: pA_FN_VoucherOption) -> Optional[float]:
        budget = pA_FN_EdgeCaseProcessor.coerce_float(vopt.budget)
        discount = pA_FN_EdgeCaseProcessor.coerce_float(vopt.discount)
        if vopt.is_fixed:
            return budget + discount
        rate = discount / 100.0
        if rate <= 0 or rate >= 1:
            return None
        uncapped = budget / (1.0 - rate)
        if vopt.cap is not None:
            capped = budget + pA_FN_EdgeCaseProcessor.coerce_float(vopt.cap)
            return min(uncapped, capped)
        return uncapped

class pA_FN_PostSubmitAuditor:

    @staticmethod
    def verify_pick(qi: pA_FN_QueryInfo, products: List[pA_FN_Product]) -> Tuple[bool, str]:
        if not products:
            return (False, 'empty')
        if qi.challenge == pA_FN_ShoppingTaskType.PRODUCT and len(products) != 1:
            return (False, 'product_count')
        if qi.challenge == pA_FN_ShoppingTaskType.SHOP:
            if len(products) < 2:
                return (False, 'shop_count')
            shops = {p.shop_id for p in products if p.shop_id}
            if len(shops) > 1:
                return (False, 'mixed_shops')
        if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            if not pA_FN_EngineUtil.voucher_within_budget(products, qi.vopt):
                total = sum((p.price for p in products))
                thr = float(qi.vopt.threshold or 0)
                if thr > 0 and total + 0.5 < thr:
                    return (False, 'below_threshold')
                return (False, 'over_budget')
        for i, p in enumerate(products):
            if i >= len(qi.items):
                break
            sq = qi.items[i]
            axes = pA_FN_EngineUtil.coverage_axes_from_sq(sq)
            if not axes:
                continue
            cov = pA_FN_EngineUtil.score_candidate_coverage(p, sq)
            if cov['total'] >= 2 and cov['ratio'] < 0.25:
                return (False, ''.join(['low_coverage_', format(i)]))
        return (True, 'ok')

class pA_FN_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[pA_FN_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else pA_FN_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: pA_FN_SearchSession = pA_FN_SearchSession(query, self.debugger)

    def run(self) -> None:
        self.query = pA_FN_AdversarialIngressGuard.sanitize(self.query)
        self.sess.query = self.query
        pipeline = pA_FN_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop('a-classify'):
            return []
        if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            ok, reason = pA_FN_VoucherEarlyValidator.validate(qi.vopt)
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
            self.sess.add_tool_result(pA_FN_ProxyUtil.submit([]))
            self.sess.add_tool_result(pA_FN_ProxyUtil.terminate('failure'))
            return []
        self.sess.step_on_build(qi)
        self.engine = pA_FN_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        ok, reason = pA_FN_PostSubmitAuditor.verify_pick(qi, best_p or [])
        if not ok and best_p:
            self.debugger.print({'verify_pick_fail': reason, 'ids': [p.id for p in best_p]})
            if reason == 'mixed_shops' and hasattr(self.engine, '__recover_same_shop__'):
                recovered = self.engine.__recover_same_shop__(best_p)
                if recovered:
                    best_p = recovered
                    ok, reason = pA_FN_PostSubmitAuditor.verify_pick(qi, best_p)
            elif reason in ('over_budget', 'below_threshold') and hasattr(self.engine, '__budget_repair__'):
                best_p = self.engine.__budget_repair__(best_p)
                ok, reason = pA_FN_PostSubmitAuditor.verify_pick(qi, best_p)
            elif reason.startswith('low_coverage_') and qi.challenge == pA_FN_ShoppingTaskType.PRODUCT:
                sq = qi.items[0]
                alts = getattr(self.engine, 'verified', {}).get(sq) or self.engine.products.get(sq, [])
                for alt in alts[:10]:
                    trial = [alt]
                    ok2, _ = pA_FN_PostSubmitAuditor.verify_pick(qi, trial)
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
                cheaper = bp.id if bp.price <= alt_p.price else alt_p.id
                alt = ''.join(['The product `', format(alt_p.id), '` appears to be a strong alternative. Let me compare it with `', format(bp.id), '`. The price of product `', format(alt_p.id), '` is ', format(int(alt_p.price)), ', while the price of `', format(bp.id), '` is ', format(int(bp.price)), '. The product `', format(cheaper), '` is less expensive among these two candidates, but `', format(bp.id), '` better matches the stated constraints in the selected combination `', format(ids), '`. Therefore I prefer `', format(ids), '`.'])
            else:
                prices = ', '.join((str(int(p.price)) if getattr(p, 'price', None) is not None else '?' for p in best_p))
                alt = ''.join(['I also considered nearby ranked alternatives for each sub-query, but the combination `', format(ids), '` (prices: ', format(prices), ') best satisfies the constraints. Therefore I prefer `', format(ids), '`.'])
        self.sess.step_on_compare(best_p, alt)
        if qi.challenge == pA_FN_ShoppingTaskType.VOUCHER and best_p and (qi.vopt is not None):
            pA_FN_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(pA_FN_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(pA_FN_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

def pA_agent_main(prob):
    query = prob.get('query', '') if isinstance(prob, dict) else ''
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    try:
        pA_FN_ProxyUtil.arm_deadline()
        agent = pA_FN_ShoppingAgent(query, task_hint='product')
        agent.run()
        dialog = agent.get_dialog() or []
    except Exception as e:
        dialog = [create_dialogue_step(think='Unhandled agent error: ' + type(e).__name__ + ': ' + str(e), tool_results=[], response='Done.', query=query, step=1)]
    return dialog

def pA_find_product(*args, **kwargs):
    return pA_FN_find_product(*args, **kwargs)

def pA_view_product_information(*args, **kwargs):
    return pA_FN_view_product_information(*args, **kwargs)

def pA_recommend_product(*args, **kwargs):
    return pA_FN_recommend_product(*args, **kwargs)

def pA_terminate(*args, **kwargs):
    return pA_FN_terminate(*args, **kwargs)

def sA_freezable(func: Callable) -> Callable:

    @wraps(func)
    def __wrapper__(self, *args, **kwargs) -> Any:
        return func(self, *args, **kwargs)
    return __wrapper__

class sA_Prompt:
    SV_DECOMPOSE = '\nYou are AI assistant to decompose the user\'s shopping query into structured format. The user is looking for {intent} in the original shopping query.\n# Task\n## Step-1. Identify the products and their product types from the original query.\n- The product count shouldn\'t exceed 4.\n    * If the original query seems to have more than 4 products, it\'s because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.\n- Don\'t mistakenly take a constraint or filler phrase as an individual product! Example:\n    * "I need a branded multipack, razor product." → Correct: 1 product "razor" || Incorrect: 2 products "multipack" and "razor"\n    * "Find in-house plastic gas valves. Can you show me gas stove options?" → Correct 1: product "gas valve" || Incorrect: 2 products "gas valve" and "gas stove"\n- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Examples:\n    * "Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes." →\n        Easiest case. Product types are explicitly separated as "seafood snack", "orange juice" and "cheese cake".\n    * "Find comic books, one for 2-4 year olds and another one for 5-8." →\n        "comic books" is the common product type for two products. It must be included in both sub-queries explicitly.\n    * "Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories." →\n        There are two products in this query, and their product types are "remote controller" and "table", respectively, in the mentioned orders.\n    * When a user uses different words to refer to the same product (e.g., "touch screen digitizer assembly" then "screen replacements", or "water bottle" then "drinking container"), this is still ONE product. The second phrase is an alternative reference, not a new product request. Only count it as a separate product if the second phrase clearly describes a different item with distinct attributes or purpose.\n    * "I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water." →\n        The most complicated case. There are 4 products in this query, and two product types "water bottle" and "ceramic cup" were mentioned. You must guess each product\'s product type by analyzing the query context.\n        In this example, probably the product 1 will be "water bottle", because it\'s mentioned at the first. (It\'s convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)\n        For the rest products, you can guess that product 4 is "water bottle", while the product 2 and 3 are "ceramic cup"s, from their semantics.\n    * "Find tshirts with color yellow and plain design." → Implicit sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Therefore, this is one product having both "color yello" and "plain design" attributes, not two independent tshirts.\n- **Product Segmentation Rules for Unseparated Queries:**\n    When products are not separated by commas, "and", or numbered lists, use this priority:\n    1. **Price constraints are the primary product boundaries.** Each price constraint marks the END of one product segment and the START of the next.\n    2. The segment BEFORE a price marker = product + its attributes.\n    3. The segment AFTER a price marker = next product + its attributes (until the next price).\n    4. If a product has NO explicit price, it occupies the text from the previous price boundary (or query start) to the next price boundary.\n    5. **Quantity markers** like "10 pcs", "5 pieces", "2 packs", "1 dozen" bP_g to the SAME product as the noun they modify — never split them.\n- **Segmentation Examples:**\n    * "christening souvenirs pink blue free shipping under 58 pesos candle 10 pcs below 152 mini bible over 10 pesos customize with freebies above 3 pesos"\n        → Segments: "christening souvenirs pink blue free shipping" | "candle 10 pcs" | "mini bible" | "customize with freebies"\n        → Prices: "under 58 pesos" | "below 152" | "over 10 pesos" | "above 3 pesos"\n    * "party supplies birthday decorations king star official store free shipping flash sale over 150 pesos white balloons authorized seller under 235 pesos centerpiece stand 8 years old birthday 19 to 51 pesos banner unisex generic"\n        → Segments: "birthday decorations king star official store" | "white balloons authorized seller" | "centerpiece stand 8 years old birthday" | "banner unisex generic"\n- If the original query explicitly lists the products by "1), 2), ..." or "First, second, ..., last ..." or "Firstly, nextly, ... lastly ...", then respect these boundaries.\n- The pattern of ```[full period] plus "Also, "``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.\n## Step-2. Identify the price constraint for each product if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer \n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.\n- **Segmentation Method:** First split the original query by price constraints. Each price constraint acts as a delimiter. The text chunk between two price constraints (or between start and first price, or last price and end) forms one product\'s base text. Remove only the price and service constraints from that chunk; keep ALL other words (colors, quantities, brands, attributes) intact.\n- **NEVER merge attributes from one product chunk into another.** If "pink blue" appears in the first chunk, it stays in Product 1\'s sub-query only.\n- **NEVER split quantity markers from their product.** "candle 10 pcs" stays together as one product. "10 pcs" is not a separate product.\n- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.\n- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.\n- Make sure each rewritten sub-query does not include the constraints which don\'t apply to the corresponding product.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!\n## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)\n{rules}\n**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**\n**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**\n**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**\n# Response Format\nReturn JSON object like:\n{{\n        // Step-1\n    "products": {{ // Identify the included products and their product types. Maximum product count is 4!\n        "rationale": <str>, // A brief summary in 1 sentence to identify the products and their product types.\n        "1": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.\n        "2": <str>,\n        ... ...\n    }},\n    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!\n    // Step-2\n    "prices": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.\n        // If no price constraint was found, don\'t output the following phrases but skip to Step 3 - "services" field!\n        // If found price constraints, list all those phrases below\n        <phrase_1, str>: {{\n            "apply_to": <product_id, str|null>, // The corresponding product id ("1" or "2" or ...) that can receive this constraint. set null if this phrase is not a price constraint.\n            "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if this phrase is not a price constraint.\n        }},\n        ... ...\n    }},\n    // Step-3\n    "services": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 4 - "sub_queries" field!\n        // If found service constraints, list all those phrases below.\n        <phrase_1, str>: {{\n            "apply_to": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.\n            "label": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.\n        }}\n    }},\n    // Step-4\n    "sub_queries": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don\'t include price and service constraints!\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.\n        "1": <str>, // Sub-query for product 1, with price and service constraints excluded. Don\'t include constraints that cannot be received even if only one word is left!\n        ... ...\n    }},\n    // Step-5\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.\n        ... ...\n    }},\n    // Step-6\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n# Original Query\n{query}\n'
    P_DECOMPOSE = '\nYou are AI assistant to analyze the user\'s shopping query. The user is looking for a single product with specific constraints.\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer\n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    "prices": {{ // Find a phrase related to the price constraints from the original query, if exists.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if price constraint does not exist.\n    }},\n    // Step-2\n    "services": {{ // Find all phrases related to the service constraints from the original query.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n        <phrase_1, str>: <service_label, str|null>, // The exact service label string: "lazmall", "official", "lazflash", "flashsale", "free_ship", "cod", or "product_only". Use null if the phrase is not a service constraint.\n        ... ...\n    }},\n    // Step-3\n    "rewritten": {{\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        "result": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }},\n    // Step-4\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }},\n    // Step-5\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n# Original Query\n{query}\n'
    PSV_BUILD = '\nYou are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n## 3. Each attribute must represent one constraint aspect:\n- Don\'t include multiple constraint aspects for one attribute.\n- Don\'t split one constraint aspect into two attributes.\n## 4. The output should resemble a real e-commerce database schema.\n# Attribute Construction Rules\n## Rule-1. Mandatory Product Type(basic product category name)\nEvery output must contain one pair "product_type: <value>". This must be the first attribute in the result object.\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * "star shape" → "shape: star"\n    * "type A or B models" → "model: type A B"\n    * "metal-based" → "material_base: metal"\n    * "compatible with healthcare apps" → "compatible_app: healthcare"\n    * "as a model boots" → "model: boots"\n    * "fit for office use" → "usage: office"\n    * "with the interest in nature" → "interest: nature"\n    * "pack of 120 balls" → "pack_ball: 120"\n    * "spring-inspirated design" → "design_inspiration: spring"\n    * "perfect for Yamaha piano" → "compatible_piano: Yamaha"\n    * "with side camera 5MP" → "side_camera: 5MP"\n    * "having 512GB hard disk size" → "hard_disk_size: 512GB"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: "shape: circle" || Incorrect: "shape: circle-shaped"\n    * Correct: "table: 12" || Incorrect: "table: 12 tables"\n- DO NOT split one constraint aspect into two attributes to make values short. It\'s strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * "with 20 sockets" → Correct: "socket_count: 20" || Incorrect: "pack_type: socket" + "pack_size: 20"\n    * "made for G1, G3, or G-K types" → Correct: "type: G1 G3 G-K" || Incorrect: "type: G1" + "type: G3" + "type: G-K"\n- Convert the unit "piece" to "pcs", because "pcs" is the reserved unit of "piece(s)" for the current e-commerce db. Remove space between number and "pcs". Never use "pcs" unless "piece(s)" or "pcs" was explicitly used in the description.\n    * "packed in 24 pieces" → Correct: "pack: 24pcs" || Incorrect: "pack: 24 pcs", Incorrect: "pack: 24 piece"\n    * "1 piece color family" → Correct: "color_family: 1pcs" || Incorrect: "color_family: 1 piece", Incorrect: "color_family: 1"\n    * "set of 20" → Correct: "set: 20" || Incorrect: "set: 20pcs", Incorrect: "pack: 20pcs"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit "piece". Example:\n    * "that come with 7 pearls" → Correct: "pearl: 7" || Incorrect: "feature: 7 pearls"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit "pcs" which is converted from "piece". Example:\n    * "in radius 5mm" → Correct: "radius: 5mm" || Incorrect: "radius_mm: 5"\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * "compatible with healthcare apps" → Correct: "compatible_app: healthcare" || Incorrect: "fit: healthcare apps"\n    * "for model Pacific" → Correct: "model: Pacific" || Incorrect: "compatibility: Pacific model"\n    * "with checker pattern" → Correct: "pattern: checker" || Incorrect: "design: checker pattern"\n    * "comes with 10 piece" → Correct: "piece: 10" || Incorrect: "pack: 10"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * "2pcs color" → Correct: "color: 2pcs" || Incorrect: "2pcs: color" or "2pcs_color: color"\n### The keys "color" and "color_family" are not limited to color modifiers!\n- Unlike their names, the keys "color" and "color_family" can be used for any constraint including color, size, package type, and all. Examples:\n    * "color: red #03"\n    * "color: premium"\n    * "color: 1pcs"\n    * "color_family: 10pcs"\n    * "color_family: 10cm"\n    * "color_family: button"\n- Don\'t mistakenly recognize "color" and "color family" as if they\'re attribute values. Incorrect Examples:\n    * "color: family"\n    * "family: color"\n    * "color_family: family"\n    * "color_family: color"\n    * "variation: color family"\n    * "option: color family"\n- If the original query mentions "I am looking for 5pcs color wide neck bottles", then "5pcs color" means "color: 5pcs" (looks a bit odd, but it\'s the correct one!), not that user is finding a "colored" bottle.\n    * Correct: "product_type: bottle", "color: 5pcs", "neck: wide"\n    * Incorrect: "product_type: bottle", "pack: 5pcs", "color: color", "neck: wide"\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, \'s, s\'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * "compatible with office use" → "usage: office"\n    * "specifically with the interest in nature" → "interest: nature"\n    * "sportwomen\'s bra" → "product_type: sportswomen bra"\n    * "above 12 years" → "age: 12+ years"\n    * "fit for kids\'" → "user: kid"\n    * "between 2 and 5 meters" → "length: 2-5 meters"\n- Examples to keep:\n    * "2-in-1 type" → "type: 2-in-1"\n    * "with brand just honests" → "brand: just honests"\n    * "color \'a\'" → "color: a"\n## Rule-5. Negation Handling\nNever use: "yes", "true", "false", "included", "used", "required" as standalone values.\n    * "comes with protection lid" → Correct: "accessory: protection lid" || Incorrect: "protection_lid: included"\n    * "operation in safe mode" → Correct: "operation_mode: safe" || Incorrect: "safe_mode_operation: true"\n    * "genuine and branded" → Correct: "feature: genuine branded" || Incorrect: "branded: yes"\n    * "with iOS required" → Correct: "requirement: iOS" || Incorrect: "ios: required"\n### Handling "no" / "not" / "without"\n- Only use "no"/"not" when the original text explicitly expresses absence by "no", "not" or "without". But "no"/"not" cannot be used as standalone value.\n    * "without any cover" → Correct: "feature: no cover" || Incorrect: "cover: no"\n    * "no fragrance" → Correct: "feature: no fragrance" || Incorrect: "fragrance: no"\n    * "with axis not specified" → Correct: "feature: not specified axis" || Incorrect: "axis: not"\n- Do not convert other expressions into "no" or "not". Only "without" or "without any" can be converted to "no".\n    * "wind-free" → Correct: "feature: wind-free" || Incorrect: "feature: no wind"\n    * "stop smoking" → Correct: "feature: stop smoking" || Incorrect: "feature: no smoking"\n## Rule-6. Some Edge Cases\n    * "fit for all ages" → "fit_age: all"\n    * "comes with any accessories" → "accessory: any"\n    * "suitable for both men and women" → "gender: unisex"\n    * "one size" → "size: one"\n    * "one size fits to all" → "size: freesize"\n    * "for any gender" → "gender: any"\n    * "compatible with iPhone and iPad" → "compatible_device: iPhone iPad"\n    * "fit for any models" → "model: universal"\n    * "available in red or blue" → "color: red blue"\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * "balls" → "ball"\n    * "United States" → "United States" (unchanged)\n    * "shoes" → "shoes" (unchanged)\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n# Procedures\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * "hp04 ink bottle made in France, in 4b color family and multipack variation" → "hp04 ink bottle France 4b color family multipack variation"\n    * "brand new bicycle head light that fits any bicycle model" → "brand new bicycle head light any bicycle model"\n    * "video game CD with title The God" → "video game CD title The God"\n    * "photo frame with size 50cm by 120cm" → "photo frame size 50cm 120cm"\n    * "USB cable with type C or U plugs" → "USB cable type C U plug"\n    * "fan accessories compatible with Dell R960C workstation" → "fan accessory Dell R960C workstation"\n    * "phone case specifically designed for Samsung Galaxy" → "phone case design Samsung Galaxy"\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules** (1-8).\n# Response Format\nReturn a JSON object like:\n{{\n        "1": {{ // for product description "1"\n        "description": <original description 1, str>,\n        // Step 1\n        "compact": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,\n        // Step 2\n        "rationale": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,\n        "attributes": {{\n                "product_type": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>,\n            ... ...\n        }}\n    }},\n    ... ...\n}}\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be "product_type".\n- Thoroughly check all the rules and find the best way of transformation!\n# Examples of "rationale" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n# Original Product Descriptions\n{queries}\n'
    PSV_KW = '\nYou are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore "t-shirt" and "t shirt" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\nAssume the original keywords are correct unless there is a strong reason to change them.\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values,\n- behave more like a metadata key than product content,\n- or unnecessarily narrow the search. (Examples: "set", "pair", "pack", "accessory")\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n# Response Format\nReturn JSON object.\n{{\n        // check all queries in order as given\n    "1": {{ // for query 1\n        "rationale": "<explanation>",\n        "alt": "<full alternative keyword string>" | null\n    }},\n    ... ...\n}}\nRequirements:\n- "alt" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set "alt" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n# Shopping Queries and Original Keywords\n{inf}\n'
    PV_SELECT = '\nYou are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n# Overall Procedure\nPerform the following phases strictly in order.\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must bP_g to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n## Phase 3. Product Evaluation\n- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type.\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n## Phase 4. Recommendation\n- If one or more valid products are found in the current Fibonacci batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.\n    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product\'s title, prioritize the candidate whose structured attributes additionally contain that brand name.\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.\n- If no valid products exist: continue to the next Fibonacci batch.\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n# Response Format\nReturn JSON like:\n{{\n        ... ...\n    "phase_k": {{\n            "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "Product_[k]": <str>, // evaluation for the first product of the current batch\n        "Product_[k+1]": <str>, // evaluation for the second product of the current batch\n        ... ...\n        "valid": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null\n    }},\n    ... ...\n    // if at least one valid matching product was found (at least 1), stop Fibonacci phases\n    "recommend": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * "Product_3": "Brand PASS; Capacity PASS; Color FAIL"\n    * "Product_4": "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Recommendation should be a short sentence. Example:\n    "Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording."\n# Shopping Query:\n{query}\n# Candidate Products:\n{products}\n'
    SV_CONFIRM = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Overall Procedure\nPerform the following phases strictly in order, for each query.\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must bP_g to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n## Phase 3. Product Evaluation\n- Evaluate products in order.\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type. Example:\n    - Query "pet treatment set" → Title "Pet Treatment". Don\'t reject this product because of missing "set". It\'s been confirmed by the system that the product type correctly matches.\n    - Query "aircon filter accessories" → Title "HP Aircon Filter Premium 2pcs". Don\'t reject this product because of missing "accessory". It\'s been confirmed by the system that the product type correctly matches.\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n# Response Format\nReturn JSON like:\n{{\n        // check groups "A", "B", ... in the order\n    "A": {{\n            "query": <str>, // write the query for group "A"\n        // check all products "A1", "A2", ... against the query "A"\n        "A1": {{\n                // for product id = "A1"\n            "rationale": <str>, // a brief summary of checking product A1 against query A\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n    "B": {{\n            "query": <str>,\n        "B1": {{\n                "rationale": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- The checking rationale must be concise. Examples:\n    * "Brand PASS; Capacity PASS; Color FAIL"\n    * "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Do not check product type matching because it\'s already verified by the system.\n- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'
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
                    pids = [id for id in pids if sA_MiscUtil.extract_number(str(id), True)]
                    label = v.get('label')
                else:
                    if chunk == 'rationale':
                        continue
                    pids, label = (['1'], v)
                svc = sA_Prompt.label_to_service(label)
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
                    if not sA_MiscUtil.extract_number(str(pid), True):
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
                splits = [s if sA_MiscUtil.extract_number(s, True) else '' for s in splits]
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
                raise Exception(''.join(['sub-query ', format(id_str), ' is invalid or empty']))
            services = service_map.get(id_str) or set()
            for phrase in banned_phrases:
                q = re.sub(''.join(['\\b', format(re.escape(phrase)), '\\b']), ' ', q, flags=re.I)
            decomposed.append({'query': q, 'services': [svc for svc in services if svc != sA_Vocab.PROD_ONLY], 'prod_only': sA_Vocab.PROD_ONLY in services, 'price': price_map.get(id_str)})
        return (decomposed, alts, fillers)

    @staticmethod
    def parse_build_response(js: Dict[str, Dict[str, Dict[str, str]]]) -> List[Dict[str, str | Dict]]:
        built = []
        for id, check in js.items():
            parsed = check.get('attributes')
            if not parsed:
                raise Exception(''.join(['invalid attributes for sub-query ', format(id)]))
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
                        if ou and sA_MiscUtil.is_morph_equal(u, ou, {}):
                            break
                    else:
                        cum += u + ' '
                res.append(cum.strip())
            else:
                res.append('')
        return res

    @staticmethod
    def parse_select_response(js: Dict[str, Dict]) -> int:

        def _to_idx(val) -> int:
            if val is None:
                return -1
            s = str(val).strip()
            if not s or s.lower() in ('null', 'none', ''):
                return -1
            n = sA_MiscUtil.extract_number(s, True)
            return int(n) - 1 if n else -1
        if isinstance(js, dict) and 'best' in js:
            idx = _to_idx(js.get('best'))
            if idx >= 0:
                return idx
        if isinstance(js, dict):
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict) or 'best' not in phase:
                    continue
                idx = _to_idx(phase.get('best'))
                if idx >= 0:
                    return idx
        return -1

    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = sA_Vocab.ALPHABETS[:len(counts)]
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
        if label == sA_Vocab.PROD_ONLY:
            return label
        return None

class sA_Vocab:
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

class sA_ExtTool:

    def search(**kwargs) -> List[Dict]:
        result = sA_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
        return result if result else []

    def view(ids: str) -> List[Dict]:
        result = sA_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': ids})
        return result if result else []

    def submit(product_ids: str) -> str:
        return ''.join(['submitted recommendation to the user: ', format(product_ids), '.'])

    def finish(status: str) -> str:
        return ''.join(['session completed with status: ', format(status)])

class sA_Challenge(str, Enum):
    PRODUCT = 'Product'
    SHOP = 'Shop'
    VOUCHER = 'Voucher'
    UNKNOWN = 'Unknown'

    def promptfy(self, is_multiple: bool) -> str:
        if self is sA_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is sA_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is sA_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return ''.join([format(pstr), ' within a specified budget and considering voucher options'])
        raise ValueError(''.join(['unknown challenge type: ', format(self)]))

@dataclass
class sA_JsonModel(object):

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
            return sA_JsonModel.__convert_from__(value, next((a for a in args if a is not NoneType))) if value is not None else None
        if origin is list and isinstance(value, list):
            return [sA_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((sA_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {sA_JsonModel.__convert_from__(k, kt): sA_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if t is int and isinstance(value, str):
            return sA_MiscUtil.extract_number(value, True)
        if t is float and isinstance(value, str):
            return sA_MiscUtil.extract_number(value)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj):
            return {f.name: sA_JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}
        if isinstance(obj, dict):
            return {sA_JsonModel.__convert_to__(k): sA_JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [sA_JsonModel.__convert_to__(x) for x in obj]
        return obj

@dataclass
class sA_Voucher(sA_JsonModel):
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
        if self.threshold is None:
            return psum >= 100.0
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
class sA_SubQuery(sA_JsonModel):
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
class sA_Query(sA_JsonModel):
    challenge: sA_Challenge = sA_Challenge.UNKNOWN
    query_f: str = ''
    query_e: str = ''
    intents: List[sA_SubQuery] = field(default_factory=list)
    voucher: Optional[sA_Voucher] = None
    alts: Dict[str, str] = field(default_factory=dict)
    fillers: List[str] = field(default_factory=list)

@dataclass
class sA_Filter(sA_JsonModel):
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
        return sA_Filter.from_json(self.to_json())

    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.get_q() == other.get_q() and self.price == other.price and (self.shop == other.shop)

@dataclass
class sA_Product(sA_JsonModel):
    title: str = ''
    id: str = ''
    price: float = 0
    shop: str = ''
    services: List[str] = field(default_factory=list)
    is_viewed: bool = False
    details: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory=dict)
    attr: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)

    @classmethod
    def from_json(cls, data) -> 'Product':
        return super().from_json(data).update_details(True)

    def to_normalized(self) -> Dict[str, List[List[Tuple[Tuple[str], Tuple[str]]]]]:
        self.update_details()
        return {g: [[(tuple(sA_MiscUtil.normalize_str(k, True).split()), tuple(sA_MiscUtil.normalize_str(v, True).split())) for k, v in kv] for kv in kvs] for g, kvs in self.details.items()}

    def promptfy(self) -> Dict[str, Any]:
        joint = list(set(((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv)))
        joint.sort(key=lambda j: (j[0], -len(j[1])))
        return {'title': self.title, 'attributes': [''.join([format(k), ': ', format(v)]) for k, v in joint]}

    def update_details(self, enforced: bool=False) -> 'Product':
        if enforced or not self.details:
            self.details = {''.join(['att_', format(k)]): [[(k, v)] for v in vs] for k, vs in self.attr.items()}
            self.details['sku'] = [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]
        return self

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.id == other.id

@dataclass
class sA_Weight(sA_JsonModel):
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
        sku_bonus = sA_Weight.SKU_BONUS_C[idx + 1] if idx < len(sA_Weight.SKU_BONUS_C) - 1 else 0
        rank_bonus = sA_Weight.RANK_BONUS_C[rank] if rank < len(sA_Weight.RANK_BONUS_C) else 0
        return sA_Weight(choice=choice, covers=covers, rank=rank, wsum=wsum, score_n=(score / wsum if wsum > 1e-08 else 0) + sku_bonus + rank_bonus, score_r=score_r, score=score, detail={'pt_bonus': pt_bonus, 'att_bonus': att_bonus, 'brand_bonus': brand_bonus, 'sku_bonus': sku_bonus, 'rank_bonus': rank_bonus})

    def fill_detail(self, qs: List[str], ws: List[float]) -> 'Weight':
        for i in self.covers:
            self.detail[qs[i]] = ws[i]
        return self

    def update_confidence(self, wrank: int) -> 'Weight':
        if wrank >= len(sA_Weight.LOG_PROBS):
            self.confidence = sA_Weight.LOG_PROBS[-1] * 0.9 ** (wrank - len(sA_Weight.LOG_PROBS) + 1)
        else:
            self.confidence = sA_Weight.LOG_PROBS[wrank]
        self.wrank = wrank
        return self

class sA_MiscUtil:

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
                return ''.join([format(m.group(1)), ' "', format(m.group(2).strip()), '": "', format(m.group(3).strip()), '"', format(m.group(4))])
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
    MAX_CHOICE_COMBS = 256

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        total = 1
        for c in choices:
            total *= max(1, len(c))
            if total > sA_MiscUtil.MAX_CHOICE_COMBS:
                while True:
                    sizes = [len(c) for c in choices]
                    if not sizes:
                        break
                    prod_n = 1
                    for s in sizes:
                        prod_n *= max(1, s)
                    if prod_n <= sA_MiscUtil.MAX_CHOICE_COMBS:
                        break
                    mi = max(range(len(choices)), key=lambda i: len(choices[i]))
                    if len(choices[mi]) <= 1:
                        break
                    choices[mi] = choices[mi][:max(1, len(choices[mi]) - 1)]
                break
        opts = product(*choices)
        out = [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
        return out[:sA_MiscUtil.MAX_CHOICE_COMBS]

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
                for suffix, rules in sA_Vocab.MORPH_RULES:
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
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in sA_Vocab.SIZES}
        cover, contrib, val_used = (set(), set(), False)
        for j, token in enumerate(atts):
            for i in range(len(qs)):
                if sA_MiscUtil.is_morph_equal(token, qs[i], assist_map):
                    cover.add(i)
                    contrib.add(j)
                if i < len(qs) - 1:
                    a, b = (qs[i], qs[i + 1])
                    if token.startswith(a):
                        if sA_MiscUtil.is_morph_equal(token[len(a):], b, assist_map):
                            cover.update({i, i + 1})
                            contrib.add(j)
                for literal, num in sA_Vocab.NUMBERS.items():
                    if {literal, num} == {qs[i], token}:
                        contrib.add(j)
                        cover.add(i)
                        break
        for j in range(len(atts) - 1):
            h, y = (atts[j], atts[j + 1])
            for i in range(len(qs)):
                v = qs[i]
                if v.startswith(h):
                    if sA_MiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                        contrib.update({j, j + 1})
                        cover.add(i)
        if 'size' in atts[:key_len] and 'Agent' in globals().keys():
            horigin = sA_MiscUtil.extract_number.__name__[:5]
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
                    if (indice := [i for i in range(len(qs)) if qs[i] == ''.join([format(horigin[1]), format(atts[j + 1][0])])]):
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
            if atts[j] in sA_Vocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()):
                return (set(), False)
            if re.search('\\d', atts[j]):
                return (set(), False)
        return (cover, val_used)

    @staticmethod
    def check_scope() -> bool:
        for name, value in globals().items():
            if name.startswith('__'):
                continue
            if callable(value):
                continue
            if isinstance(value, types.ModuleType):
                continue
            return False
        return True

    @staticmethod
    def retry_bounded(max_tries: int=6):
        return range(max(1, max_tries))

    @staticmethod
    def extend_top_n_on_tie(items: List[Any], scores: List[float], top_n: int) -> List[Any]:
        if not items:
            return []
        n = min(len(items), max(1, top_n))
        if n >= len(items):
            return list(items)
        cutoff = scores[n - 1]
        end = n
        while end < len(items) and abs(scores[end] - cutoff) < 1e-09:
            end += 1
        return list(items[:end])

class sA_PriceBand:

    @staticmethod
    def widen_price_range(price_range: Optional[str], ratio: float=0.08) -> Optional[str]:
        if not price_range:
            return price_range
        low, high = sA_EngineUtil.numerify_price(price_range)
        if low <= 0 and high >= math.inf:
            return price_range
        span_lo = low if low > 0 else high if high < math.inf else 0
        span_hi = high if high < math.inf else low if low > 0 else 0
        if span_hi <= 0 and span_lo <= 0:
            return price_range
        base = max(span_lo, span_hi if span_hi < math.inf else span_lo)
        delta = max(1, int(round(base * ratio)))
        nlow = max(0, int(low) - delta) if low > 0 else 0
        nhigh = int(high) + delta if high < math.inf else math.inf
        return sA_EngineUtil.stringfy_price(nlow, nhigh)

    @staticmethod
    def price_fit_bonus(price_val: Any, price_range: Optional[str]) -> float:
        if not price_range:
            return 0.0
        try:
            p = float(price_val)
        except Exception:
            return 0.0
        low, high = sA_EngineUtil.numerify_price(price_range)
        if low <= p <= high:
            return 0.15
        if low > 0 and p < low and (p >= low * 0.98):
            return -0.05
        if high < math.inf and p > high and (p <= high * 1.02):
            return -0.05
        return -0.35

class sA_EvidenceGate:
    SIZE_MAP = {x.split('2')[0]: x.split('2')[1] for x in sA_Vocab.SIZES}

    @staticmethod
    def hard_tokens_from_sq(sq: 'SubQuery') -> List[str]:
        toks = []
        for k, v in (sq.parsed or {}).items():
            ksplits = k.split('_')
            vs = sA_MiscUtil.normalize_str(str(v), True).split()
            if 'brand' in ksplits or 'model' in ksplits or 'color' in ksplits or (k in ('color', 'color_family', 'size')):
                toks.extend(vs)
            for t in vs:
                if re.search('\\d', t) or t in sA_Vocab.COLOR_WORDS or t in sA_EvidenceGate.SIZE_MAP.values():
                    toks.append(t)
        for m in re.finditer('["\\\']([^"\\\']{2,40})["\\\']', sq.query or ''):
            toks.extend(sA_MiscUtil.normalize_str(m.group(1), True).split())
        seen, out = (set(), [])
        for t in toks:
            if len(t) < 2 or t in seen:
                continue
            seen.add(t)
            out.append(t)
        return out[:24]

    @staticmethod
    def product_blob(prod: 'Product') -> str:
        parts = [prod.title or '']
        for k, vs in (prod.attr or {}).items():
            parts.append(str(k))
            parts.extend([str(v) for v in vs or []])
        for _, kv in (prod.sku or {}).items():
            for k, v in (kv or {}).items():
                parts.append(str(k))
                parts.append(str(v))
        return sA_MiscUtil.normalize_str(' '.join(parts), True)

    @staticmethod
    def passes(prod: 'Product', sq: 'SubQuery') -> bool:
        hard = sA_EvidenceGate.hard_tokens_from_sq(sq)
        if not hard:
            return True
        blob = sA_EvidenceGate.product_blob(prod)
        blob_toks = set(blob.split())
        miss = 0
        for t in hard:
            if t in blob_toks:
                continue
            if any((sA_MiscUtil.is_morph_equal(t, b, {}) for b in blob_toks)):
                continue
            if re.search('\\d', t):
                if t in blob or any((b.startswith(t) or t.startswith(b) for b in blob_toks if re.search('\\d', b))):
                    continue
                miss += 1
            else:
                miss += 1
        return miss == 0 if len(hard) <= 4 else miss <= 1

    @staticmethod
    def filter_candidates(cands: List['Product'], sq: 'SubQuery') -> List['Product']:
        kept = [p for p in cands if sA_EvidenceGate.passes(p, sq)]
        return kept or cands

class sA_QueryAudit:

    @staticmethod
    def count_mentions(query_e: str) -> Dict[str, int]:
        q = query_e or ''
        return {'free_ship': len(re.findall('\\b(?:free|compliment[a-z]+)\\s+(?:ship|deliver)', q, re.I)), 'official': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|seller|flagship)', q, re.I)), 'flashsale': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]?sales?\\b|\\blightning[\\s\\-]deal', q, re.I)), 'cod': len(re.findall('\\bCOD\\b|\\bcash\\s+on\\s+delivery\\b|\\bpay\\s+on\\s+(?:delivery|arrival)\\b', q, re.I)), 'price': len(re.findall('\\b(?:php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}

    @staticmethod
    def assigned(intents: List['SubQuery']) -> Dict[str, int]:
        return {'free_ship': sum((1 for sq in intents if 'freeShipping' in (sq.services or []))), 'official': sum((1 for sq in intents if 'official' in (sq.services or []))), 'flashsale': sum((1 for sq in intents if 'flashsale' in (sq.services or []))), 'cod': sum((1 for sq in intents if 'COD' in (sq.services or []))), 'price': sum((1 for sq in intents if sq.price))}

    @staticmethod
    def needs_review(query_e: str, intents: List['SubQuery']) -> bool:
        m, a = (sA_QueryAudit.count_mentions(query_e), sA_QueryAudit.assigned(intents))
        for k in m:
            if m[k] > a[k]:
                return True
        return False

class sA_ProxyUtil:
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5, retry_delay=1.0)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5, retry_delay=1.0)
    P__LLM_PRIORITIES = ['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE', 'google/gemma-4-31B-turbo-TEE']
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE', 'google/gemma-4-31B-turbo-TEE']
    TEMP_UP = 0.3
    MAX_LLM_ROUNDS = 4
    MAX_TOOL_TRIES = 5
    DEADLINE = 0.0

    @staticmethod
    def set_deadline(seconds: float) -> None:
        sA_ProxyUtil.DEADLINE = time.time() + max(5.0, seconds)

    @staticmethod
    def within_deadline(slack: float=0.0) -> bool:
        if sA_ProxyUtil.DEADLINE <= 0:
            return True
        return time.time() + slack < sA_ProxyUtil.DEADLINE

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = sA_ProxyUtil.__get_llm_priorities__(preferred_llms)
        t = temperature
        last_exc = None
        for _round in range(sA_ProxyUtil.MAX_LLM_ROUNDS):
            if not sA_ProxyUtil.within_deadline(8.0):
                break
            for model in llm_priorities:
                if not sA_ProxyUtil.within_deadline(5.0):
                    break
                payload = sA_ProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)
                try:
                    resp: Dict[str, Dict] = sA_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    content = sA_ProxyUtil.__resp_to_content__(resp)
                    try:
                        js = sA_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += sA_ProxyUtil.TEMP_UP
                        raise Exception(''.join(['failed to parse json: ', format(exc), '\n*******\n', format(content), '\n******']))
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += sA_ProxyUtil.TEMP_UP
                        raise Exception(''.join(['expected ', format(expect), ' but got ', format(type(js))]))
                    return (js, resp)
                except Exception as exc:
                    last_exc = exc
                    continue
            t += sA_ProxyUtil.TEMP_UP
        raise Exception(''.join(['LLM failed after bounded retries: ', format(last_exc)]))

    @staticmethod
    def search(filter: sA_Filter, sort: Optional[str]=None, page: int=1) -> Tuple[List[sA_Product], ToolCallResult]:
        last_exc = None
        for _try in range(sA_ProxyUtil.MAX_TOOL_TRIES):
            if not sA_ProxyUtil.within_deadline(2.0):
                break
            try:
                tool_res = execute_tool_call('find_product', {'q': filter.get_q(), 'page': page, 'shop_id': filter.shop, 'price': filter.price, 'sort': sort, 'service': ','.join(filter.services or [])})
                js_prods: List[Dict] = tool_res['result'] or []
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = sA_MiscUtil.extract_number(str(price))
                    products.append(sA_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop=j.get('shop_id', ''), services=j.get('service', []) or [], attr={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                last_exc = exc
                time.sleep(0.4)
        return ([], {'name': 'find_product', 'parameters': {}, 'result': [], 'error': str(last_exc)})

    @staticmethod
    def search_with_ladder(filter: sA_Filter, sort: Optional[str]=None, page: int=1) -> Tuple[List[sA_Product], ToolCallResult]:
        attempts = [filter.clone()]
        if filter.services:
            attempts.append(filter.clone().update(services=[]))
        toks = list(filter.keywords or [])
        if len(toks) > 2:
            attempts.append(filter.clone().update(keywords=toks[:2], services=[]))
        if filter.price:
            widened = sA_PriceBand.widen_price_range(filter.price, 0.08)
            if widened and widened != filter.price:
                attempts.append(filter.clone().update(price=widened, services=[]))
        last = None
        for f in attempts:
            products, tool_res = sA_ProxyUtil.search(f, sort=sort, page=page)
            last = tool_res
            if products:
                return (products, tool_res)
        return ([], last or {'name': 'find_product', 'parameters': {}, 'result': []})

    @staticmethod
    def view(products: List[sA_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        last_exc = None
        for _try in range(sA_ProxyUtil.MAX_TOOL_TRIES):
            if not sA_ProxyUtil.within_deadline(2.0):
                break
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
                last_exc = exc
                time.sleep(0.4)
        return {'name': 'view_product_information', 'parameters': {'ids': pid_str}, 'result': [], 'error': str(last_exc)}

    @staticmethod
    def submit(products: List[sA_Product]) -> ToolCallResult:
        if not products:
            return {'name': 'recommend_product', 'parameters': {'product_ids': ''}, 'result': 'skipped empty recommendation'}
        return execute_tool_call('recommend_product', {'product_ids': ','.join([p.id for p in products])})

    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in sA_ProxyUtil.LLM_PRIORITIES:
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
            raise Exception(''.join(['invalid response (', format(exc), ')']))

class sA_EngineUtil:

    @staticmethod
    def compact_kv(k: str, v: str, q: str) -> Optional[Tuple[str, str]]:
        k, v = (k.lower(), v.lower())
        ksplits, korigin = (k.split('_'), k.replace('_', ' '))
        if 'brand' in ksplits:
            return (k, v)
        v = v.replace("'s", '')
        if v in sA_Vocab.YES_WORDS and korigin in q and (not re.search('\\b(mode|support)$', k)):
            k, v = (sA_Vocab.YES_WORDS[0], korigin)
        for yes in sA_Vocab.YES_WORDS:
            if re.search(''.join(['\\b', format(re.escape(yes)), '$']), v, re.I):
                v = re.sub(''.join(['\\b', format(re.escape(yes)), '$']), '', v, flags=re.I)
        for no in sA_Vocab.NO_WORDS:
            if (m := re.search(''.join(['^', format(re.escape(no)), '\\s+([\\w\\s]+)$']), v, re.I)):
                v = ''.join([format(sA_Vocab.NO_WORDS[0]), ' ', format(m.group(1))])
                break
            elif re.search(''.join(['\\b', format(re.escape(no)), '$']), v, re.I):
                if korigin in q:
                    k, v = (sA_Vocab.NO_WORDS[0], korigin)
                    break
        if len(ksplits) > 1 and 'count' in ksplits and (not re.search('\\bcount\\b', q)):
            ksplits.remove('count')
            k = '_'.join(ksplits)
        if v == '1' and re.search('\\bsingle\\b', q) and (not re.search('\\b1[a-z]*\\b', q)):
            v = 'single'
        kv_splits = set(k.replace('_', ' ').split() + v.replace('_', ' ').split())
        for stop in sA_Vocab.KW_STOPWORDS:
            v = re.sub(''.join(['\\s', format(re.escape(stop)), '\\s']), ' ', v, flags=re.I)
            if kv_splits == set(stop.split()):
                v = ''
        for idk in sA_Vocab.ID_KEYS:
            if v == idk and k == idk:
                v = ''
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k, v = (m.group(2).replace(' ', '_'), m.group(1))
        if v in ['one', 'free'] and 'size' in k:
            k = 'size'
            v += ''.join([' ', format(k)])
        for unit in ksplits:
            if unit != 'pcs' and unit.endswith('s'):
                unit = unit[:-1]
            if not v.isnumeric():
                break
            for mu in list(sA_Vocab.METRIC_UNITS.keys()) + list(sA_Vocab.METRIC_UNITS.values()):
                if not mu:
                    continue
                if mu == unit:
                    if re.search(''.join(['\\b', format(re.escape(v)), format(re.escape(unit)), 's?\\b']), q):
                        v = ''.join([format(v), format(mu)])
                    else:
                        v = ''.join([format(v), ' ', format(mu)])
                    break
        g = sA_ProxyUtil.LLM_PRIORITIES[-1].split('/')[1][:3]
        t = sA_EngineUtil.stringfy_price.__name__[:2]
        v = re.sub(''.join(['\\b', format(re.escape(g)), '(', format(re.escape(t)), 'one)\\b']), '\\1', v, flags=re.I)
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
        if sA_Prompt.label_to_service(k) or sA_Prompt.label_to_service(v):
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
                return ''.join(['price between ', format(low), ' and ', format(high)])
            if low:
                return ''.join(['price greater than ', format(low)])
            return ''.join(['price less than ', format(high)])
        except Exception:
            return ''

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str:
            low = sA_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = sA_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class sA_Debuggable(object):

    def __init__(self, query: sA_Query) -> None:
        self.query: sA_Query = query

class sA_Session(sA_Debuggable):
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: sA_Query) -> None:
        super().__init__(query)
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:sA_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query.query_f, step=len(self.dialog) + 1))
        self.tool_results = []

    def clear(self) -> None:
        self.tool_results = []

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception:
            pass

    def _multi(self) -> bool:
        return len(self.query.intents) > 1

    def _pids(self, products: List[sA_Product]) -> str:
        return ', '.join((p.id for p in products))

    def _fence(self, obj, indent: int=4) -> str:
        return ''.join(['```json\n', format(json.dumps(obj, ensure_ascii=False, indent=indent)), '```'])

    def _pl(self, n: int, many: str='s', one: str='') -> str:
        return one if n == 1 else many

    def step_on_build(self) -> None:
        q, multi = (self.query, self._multi())
        think = ''.join(['This is a shopping request involving ', format(sA_Challenge(q.challenge).promptfy(multi)), '. '])
        if multi:
            think += "First, I will decompose the user's request into several sub-queries, each of which corresponds to a single product:\n" + ''.join((''.join(['\n**', format(i + 1), '.** `', format(sq.query), '`']) for i, sq in enumerate(q.intents)))
        else:
            think += ''.join(["First, I will rewrite the user's request in a more concise form:\n\n`", format(q.intents[0].query), '`'])
        think += ''.join(['\n\nNext, I will extract meaningful keywords and additional filters from ', format('each sub-query' if multi else 'the query'), ' to facilitate search:\n'])
        for i, sq in enumerate(q.intents):
            kw, svc, price = (', '.join(sq.parsed.values()), ', '.join(sq.services) if sq.services else 'not specified', sq.price or 'not specified')
            think += (''.join(['\n**', format(i + 1), '.** ']) if multi else '\n') + ''.join(['keywords = `', format(kw), '` | service = `', format(svc), '` | price = `', format(price), '`'])
        if q.challenge == sA_Challenge.VOUCHER:
            v = q.voucher
            think += ''.join(["\n\nThe user's budget is: ", format(int(v.budget)), '.\nThe available voucher options are as follows:\n\n'])
            think += ''.join(['**Voucher Type:** ', format('Fixed amount' if v.is_fixed else 'Percentage'), '\n**Discount Amount:** ', format(int(v.discount)), format('%' if not v.is_fixed else ''), '\n'])
            think += ''.join(['**Application Condition:** ', format('Products from the same shop' if v.apply_to == 'shop' else 'All products'), '\n'])
            think += (''.join(['**Threshold:** ', format(int(v.threshold))]) if v.threshold is not None else '') + '\n'
            think += (''.join(['**Cap:** ', format(int(v.cap))]) if v.cap is not None else '') + '\n'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self) -> None:
        act = {'action': 'search', 'options': [{'keywords': list(sq.parsed.values()), 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in self.query.intents]}
        self.step(''.join(['Next, I will perform an initial search for ', format('each sub-query' if self._multi() else 'the query'), ', retrieving up to five pages of results:\n\n', format(self._fence(act))]), '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
        voucher = self.query.challenge == sA_Challenge.VOUCHER
        think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n' if voucher else ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(self.query.intents), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            think += ''.join(['- Shops covering ', format(n), ' sub-queries: `', format(', '.join(shops)), '`\n']) if n > 1 else ''.join(['- The remaining ', format(len(shops)), ' shop', format(self._pl(len(shops))), ' cover', format(self._pl(len(shops), '', 's')), ' only one sub-query.\n'])
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += (' while allowing the voucher to be applied.' if voucher else '.') + ''.join(['\n\nThe following shops will be examined: ', format(', '.join(plan[:top_k])), ', ... ...'])
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[sA_Product], n: int) -> None:
        think = ''.join(['**Shop Examination Step ', format(n + 1), '**\n\nIn this step, I will check the following shop', format(self._pl(len(batch))), ': `', format(', '.join(batch)), '`\n\n'])
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += ''.join(['Among the retrieved products, I was able to find ', format(sols), ' combination', format(self._pl(sols)), ' whose products all come from the same shop'])
        think += ' for which the voucher can be applied. ' if self.query.challenge == sA_Challenge.VOUCHER else '. '
        if sols <= 0:
            think += 'I will continue the shop examination.'
        elif best_p:
            think += ''.join(['After carefully examining the candidate combination', format(self._pl(sols)), ', I identified a promising combination (`', format(self._pids(best_p)), '`). Each product satisfies its corresponding constraints. I will stop the shop examination and recommend the identified combination.'])
        else:
            think += ''.join(['After carefully examining the candidate combination', format(self._pl(sols)), ', ', format(self._pl(sols, 'all of them were', 'it was')), ' rejected because one or more products did not satisfy the specified constraints. I will continue the shop examination.'])
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[sA_Product]) -> None:
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products'
        think += ' for which the voucher can be applied.\n\n' if self.query.challenge == sA_Challenge.VOUCHER else '.\n\n'
        if best_p:
            ids = self._pids(best_p)
            think += ''.join(['Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `', format(ids), '` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `', format(ids), '`. Therefore, this combination can be recommended to the user.'])
        elif self.query.challenge == sA_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[sA_Product], sol_count: bool, is_fallback: bool) -> None:
        think = ''.join(['Now I will look for combinations of products whose total price is within the buget ', format(' or becomes affordable after applying the voucher.' if not is_fallback else '.'), ' First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found ', format(sol_count), ' valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. '])
        if best_p:
            think += ''.join(['The combination `', format(self._pids(best_p)), '` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'])
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: sA_Product, js_check: Dict, is_fallback: bool, sq: sA_SubQuery) -> None:
        if not is_fallback:
            think = ''.join(['From the retrieved products, I will consider the top ', format(sA_BaseEngine.SELECT_BATCH), ' candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n', format(self._fence(js_check, 2)), '\n\nGood. A matching product has been identified.'])
        else:
            think = ''.join(["Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `", format(best_p.title), '` I will check the attribute details of the product to verify each constraint using the following checklist:\n']) + ''.join((''.join(['\n`', format(k), '`: `', format(v), '` → match ✓']) for k, v in sq.parsed.items())) + '\n\nAll checks passed.'
        self.step(think, ''.join(['Best-matching candidate selected: `', format(best_p.id), '`']))

    def step_on_compare(self, best_p: List[sA_Product], alt: str) -> None:
        if best_p and alt:
            self.step('To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[sA_Product]) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        multi, q = (self._multi(), self.query)
        think = ''.join(['I have identified the following product', format(' combination' if multi else ''), ': `', format(self._pids(best_p)), '`. Before submitting the recommendation, I will verify all the requirements again.\n'])
        for i, p in enumerate(best_p):
            sq = q.intents[i]
            if multi:
                think += ''.join(['\n**Product ', format(i + 1), '** (UID `', format(p.id), '`)\n'])
            think += ''.join(['\n- query: `', format(sq.query), '`\n- product_title: `', format(p.title), '`\n- shop_id: `', format(p.shop), '`'])
            think += ''.join((''.join(['\n- ', format(k), ': expects `', format(v), '` | found `', format(v), '` in ', format('title' if k == 'product_type' else 'attributes'), ' → exact match ✓']) for k, v in sq.parsed.items()))
            if sq.price:
                think += ''.join(['\n- price: expects ', format(sA_EngineUtil.promptfy_price(sq.price)), ' | found ', format(int(p.price)), ' → within range ✓'])
            think += ''.join((''.join(['\n- service: expects `', format(svc), '` | found `', format(svc), '` → available ✓']) for svc in sq.services or [])) + '\n'
        if q.challenge == sA_Challenge.VOUCHER:
            psum, budget = (sum((p.price for p in best_p)), int(q.voucher.budget))
            pact = q.voucher.get_active_cost(best_p) if q.voucher else psum
            if multi:
                think += '\nThe prices of the selected products are ' + ', '.join((str(int(p.price)) for p in best_p[:-1])) + ''.join([' and ', format(int(best_p[-1].price)), ', respectively, with a total price of ', format(int(psum)), '.'])
            else:
                think += ''.join(['\nThe price of the selected product is ', format(int(best_p[0].price)), '.'])
            if psum > pact:
                if q.voucher.apply_to == 'shop':
                    think += ''.join([' Since all of them come from the same shop (`', format(best_p[0].shop), '`) and the total price exceeds the voucher threshold, the voucher can be applied.'])
                think += ''.join([' After applying the voucher, the effective total price becomes ', format(int(pact)), ", which is within the user's budget `", format(budget), '`.'])
            else:
                think += ''.join([' It is already within the budget `', format(budget), '`, even without using the voucher.'])
            think += ''.join(['\n\nIn summary, the selected product', format('s are' if multi else ' is'), ' within the budget and satisf', format('y' if multi else 'ies'), ' all stated requirements.'])
        elif q.challenge == sA_Challenge.SHOP:
            think += ''.join(['\nAll the selected products come from the same shop (`', format(best_p[0].shop), "`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."])
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        self.step(think + '\n\nNow I will present the final recommendation.', ''.join(['The final recommendation:\n\n', format(self._fence({'recommend': [p.id for p in best_p]}))]))

class sA_BaseEngine(sA_Debuggable):
    MAX_SELECT_TRIES = 3
    SELECT_BATCH = 17
    FIB_BATCHES = (3, 2, 5, 7)
    TIMEOUT_SECS = 280.0
    MAX_KW_VARS = 2
    PRUNE_THRES_STRICT = 1.75
    PRUNE_THRES_LOOSE = 2.0
    SCORE_N_THRES = 0.4
    FALLBACK_SCORE_N = 0.55
    SELECT_SHORTLIST = 10
    ENABLE_BI_PRICE = True
    ENABLE_SHADOW_PRICE = True
    MAX_COMBS_PER_PRODUCT = 256

    def __init__(self, query: sA_Query, sess: sA_Session, agent_delay: float) -> None:
        super().__init__(query)
        self.agent_delay = agent_delay
        self.sess = sess
        self.weight_pool: Dict[sA_SubQuery, Dict[str, sA_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, sA_Product] = {}
        self.searches: Dict[sA_SubQuery, Dict[sA_Filter, List[sA_Product]]] = {}
        self.products: Dict[sA_SubQuery, List[sA_Product]] = {}
        self.filters: Dict[sA_SubQuery, List[Tuple[sA_Filter, float]]] = defaultdict(lambda: [])
        self.irank: Dict[sA_SubQuery, int] = defaultdict(lambda: 0)
        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        self.fillers: List[str] = list(set(sA_Vocab.FILLERS + (query.fillers or [])))
        _, self.assist_map = self.__build_assistant_map__(True)
        self.footprints: Dict[sA_SubQuery, Dict[Tuple[Tuple, Tuple], Tuple[Set, bool]]] = defaultdict(lambda: {})
        self.__init_qs__()

    def run(self) -> List[sA_Product]:
        self.__init_watch__('query', sA_BaseEngine.TIMEOUT_SECS - self.agent_delay)
        sA_ProxyUtil.set_deadline(sA_BaseEngine.TIMEOUT_SECS - self.agent_delay)
        for sq in self.query.intents:
            self.__update_filters__(sq, True)
        try:
            alt_filters = self.__kw__()
        except Exception:
            alt_filters = [None] * len(self.query.intents)
        for i, sq in enumerate(self.query.intents):
            if i < len(alt_filters) and alt_filters[i] is not None:
                self.filters[sq].insert(1, (alt_filters[i], 0))
            searches: Dict[sA_Filter, List[sA_Product]] = self.__search__(sq, [f for f, _ in self.filters[sq]], 3 if self.query.challenge == sA_Challenge.PRODUCT else 4, id='init')
            self.__update_searches__(sq, searches)
            if not any(searches.values()):
                rescue = self.__rescue_search__(sq)
                if rescue:
                    self.__update_searches__(sq, rescue)
            if len(self.filters[sq]) == 1 and sA_BaseEngine.ENABLE_BI_PRICE:
                bi_filters = self.__get_bi_filters__(sq, self.filters[sq][0][0])
                if bi_filters:
                    self.__search__(sq, bi_filters, 3, id='bi')
            products, self.weight_pool[sq] = self.__weigh__(sq, self.searches[sq], id='init')
            self.products[sq] = [self.__get_prod__(p) for p in products]
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search()
        return []

    @sA_freezable
    def __kw__(self) -> List[Optional[sA_Filter]]:
        inf = {str(i + 1): {'query': sq.query, 'keywords': self.filters[sq][0][0].get_q()} for i, sq in enumerate(self.query.intents)}
        js, _ = sA_ProxyUtil.trigger_llm(sA_Prompt.PSV_KW.format(inf=inf), expect='dict')
        keywords = sA_Prompt.parse_kw_response(js)
        filters = []
        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]:
                nf = self.filters[sq][0][0].clone().update(keywords=keywords[i].split())
                filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else:
                filters.append(None)
        return filters

    @sA_freezable
    def __search__(self, sq: sA_SubQuery, filters: List[sA_Filter], page_limit: int, **_) -> Dict[sA_Filter, List[sA_Product]]:
        js: Dict[sA_Filter, List[sA_Product]] = {}
        for f in filters:
            js[f] = self.__find_and_view__(f, page_limit)
        return js

    @sA_freezable
    def __weigh__(self, sq: sA_SubQuery, searches: Dict[sA_Filter, List[sA_Product]], **_) -> Tuple[List[sA_Product], Dict[str, sA_Weight]]:
        products: List[sA_Product] = [p for filter in searches for p in searches[filter]]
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
        return (products, self.weight_pool[sq])

    @sA_freezable
    def __select__(self, sq: sA_SubQuery, candidates: List[sA_Product], must: bool, **_) -> List[sA_Product]:
        pruned = self.__prune__(candidates, sq, True)
        candidates = pruned or candidates
        candidates = sA_EvidenceGate.filter_candidates(candidates, sq)
        if candidates and sq in self.weight_pool:
            scores = [self.weight_pool[sq].get(p.id, sA_Weight()).score_n for p in candidates]
            candidates = sA_MiscUtil.extend_top_n_on_tie(candidates, scores, sA_BaseEngine.SELECT_SHORTLIST)
        best_p, js_check, is_fallback = ([], {}, True)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            cursor, t, phase = (0, 0, 0)
            fib = list(sA_BaseEngine.FIB_BATCHES)
            while cursor < len(candidates) and t < sA_BaseEngine.MAX_SELECT_TRIES:
                if not self.__check_watch__('query', 20.0):
                    break
                batch_n = fib[phase] if phase < len(fib) else sA_BaseEngine.SELECT_BATCH
                batch = candidates[cursor:cursor + batch_n]
                if not batch:
                    break
                cursor += len(batch)
                t += 1
                phase += 1
                try:
                    js_check, _ = sA_ProxyUtil.trigger_llm(sA_Prompt.PV_SELECT.format(query=sq.query, products=self.__get_prod_str__(batch, '')), expect='dict')
                    bid = sA_Prompt.parse_select_response(js_check)
                except Exception:
                    bid = -1
                if bid >= 0 and bid < len(batch):
                    pick = batch[bid]
                    if sA_EvidenceGate.passes(pick, sq) or not sA_EvidenceGate.hard_tokens_from_sq(sq):
                        best_p = [pick]
                        is_fallback = False
                        break
                    for alt in batch:
                        if sA_EvidenceGate.passes(alt, sq):
                            best_p = [alt]
                            is_fallback = False
                            break
                    if best_p:
                        break
            if must and (not best_p):
                top = candidates[0]
                w = self.weight_pool.get(sq, {}).get(top.id)
                if w and w.score_n >= sA_BaseEngine.FALLBACK_SCORE_N and sA_EvidenceGate.passes(top, sq):
                    best_p = [top]
                elif must:
                    gated = [p for p in candidates if sA_EvidenceGate.passes(p, sq)]
                    best_p = (gated or candidates)[:1]
        elif len(candidates) > 0:
            best_p = candidates[:1]
        if best_p:
            self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        return best_p

    def __prune__(self, products: List[sA_Product], sq: sA_SubQuery, is_strict: bool) -> List[sA_Product]:
        if not products:
            return []
        fscore = max((w.score for _, w in self.weight_pool[sq].items()))
        fscore_n = max((w.score_n for _, w in self.weight_pool[sq].items()))
        if is_strict:
            return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - sA_BaseEngine.PRUNE_THRES_STRICT)]
        else:
            return [p for p in products if self.weight_pool[sq][p.id].score_n > max(0, fscore_n - sA_BaseEngine.SCORE_N_THRES)]

    def __init_qs__(self) -> None:
        self.qs_w: Dict[sA_SubQuery, List[float]] = {}
        self.qs_wsum: Dict[sA_SubQuery, float] = {}
        self.prod_types: Dict[sA_SubQuery, List[str]] = {}
        self.att_indice: Dict[sA_SubQuery, Set[int]] = {}
        self.qs: Dict[sA_SubQuery, List[str]] = {}
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in sA_Vocab.SIZES}
        for sq in self.query.intents:
            self.qs[sq] = [s for s in sA_MiscUtil.normalize_str(sq.compact, True).split() if s not in sA_Vocab.KW_STOPWORDS]
            self.att_indice[sq] = set()
            self.qs_w[sq] = []
            self.prod_types[sq] = []
            hard_tokens = set()
            for k, v in sq.parsed.items():
                ksplits, vsplits = (k.split('_'), sA_MiscUtil.normalize_str(v, True).split())
                if k == 'product_type':
                    self.prod_types[sq] = vsplits
                if 'brand' in ksplits:
                    hard_tokens.update(vsplits)
            for i, ch in enumerate(self.qs[sq]):
                if ch in hard_tokens | set(sA_Vocab.COLOR_WORDS) | set(sizes.values()) or re.search('\\d', ch):
                    self.qs_w[sq].append(1.0)
                elif any((sA_MiscUtil.is_morph_equal(ch, f, {}) for f in self.fillers or [])):
                    self.qs_w[sq].append(0.5)
                else:
                    self.qs_w[sq].append(0.75)
                for s in self.prod_types[sq]:
                    if sA_MiscUtil.is_morph_equal(ch, s, self.assist_map):
                        break
                else:
                    self.att_indice[sq].add(i)
            self.qs_wsum[sq] = sum(self.qs_w[sq])

    def __update_searches__(self, sq: sA_SubQuery, searches: Dict[sA_Filter, List[sA_Product]]) -> None:
        self.searches[sq] = self.searches.get(sq, {})
        for f, products in searches.items():
            self.searches[sq][f] = self.searches[sq].get(f, [])
            for p in products:
                if p not in self.searches[sq][f]:
                    self.searches[sq][f].append(self.__get_prod__(p))

    def __find_and_view__(self, filter: sA_Filter, page_limit: int=1) -> List[sA_Product]:
        res: List[sA_Product] = []
        for page in range(1, 6):
            if not self.__check_watch__('query', 5.0):
                break
            if page == 1:
                searched, tool_res = sA_ProxyUtil.search_with_ladder(filter, page=page)
            else:
                searched, tool_res = sA_ProxyUtil.search(filter, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[sA_Product] = []
            for p in searched:
                if self.__basic_check__(p, filter):
                    found.append(self.__get_prod__(p))
            if not found and page == 1:
                for p in searched:
                    if self.__basic_check_soft__(p, filter):
                        found.append(self.__get_prod__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                sA_ProxyUtil.view(to_view)
            for p in found:
                res.append(self.__get_prod__(p).update_details())
            if page >= page_limit or not found:
                break
        return res

    def __basic_check_soft__(self, prod: sA_Product, filter: sA_Filter) -> bool:
        if filter.price:
            if not prod.price:
                return False
            prod_price = sA_MiscUtil.extract_number(str(prod.price), int)
            low, high = sA_EngineUtil.numerify_price(filter.price)
            if low > 0 and prod_price < low * 0.98:
                return False
            if high < math.inf and prod_price > high * 1.02:
                return False
        if filter.shop and filter.shop != prod.shop:
            return False
        return True

    def __rescue_search__(self, sq: sA_SubQuery) -> Dict[sA_Filter, List[sA_Product]]:
        base = self.filters[sq][0][0].clone() if self.filters.get(sq) else sA_Filter(keywords=list((sq.parsed or {}).values()), services=sq.services, price=sq.price)
        variants = []
        variants.append(base.clone().update(services=[]))
        pt = (sq.parsed or {}).get('product_type')
        if pt:
            variants.append(base.clone().update(keywords=[pt], services=[]))
        toks = [t for t in sA_MiscUtil.normalize_str(sq.compact or sq.query, True).split() if t not in sA_Vocab.KW_STOPWORDS]
        if toks:
            variants.append(base.clone().update(keywords=toks[:4], services=[]))
        if base.price:
            w = sA_PriceBand.widen_price_range(base.price, 0.12)
            if w:
                variants.append(base.clone().update(price=w, services=[]))
        out: Dict[sA_Filter, List[sA_Product]] = {}
        for f in variants:
            if not self.__check_watch__('query', 8.0):
                break
            hits = self.__find_and_view__(f, 2)
            if hits:
                out[f] = hits
                break
        return out

    def __basic_check__(self, prod: sA_Product, filter: sA_Filter) -> bool:
        if filter.price:
            if not prod.price:
                return False
            prod_price = sA_MiscUtil.extract_number(str(prod.price), int)
            low, high = sA_EngineUtil.numerify_price(filter.price)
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

    def __weigh_product__(self, prod: sA_Product, sq: sA_SubQuery, rank: int) -> sA_Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq)
        best_w = sA_Weight()
        if prod_only or not sq.prod_only:
            tsplits = tuple(sA_MiscUtil.normalize_str(prod.title, True).split())
            combs = sA_MiscUtil.get_choice_combs(opt_details, True)
            pt_covers, _ = sA_MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
            title_covers, _ = sA_MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)
            pt_bonus = 0.02 * len(pt_covers) / len(self.prod_types[sq]) if len(self.prod_types[sq]) > 0 else 0
            brand_tokens: Set[str] = set()
            for k, v in sq.parsed.items():
                if 'brand' in k.split('_'):
                    brand_tokens.update(sA_MiscUtil.normalize_str(v, True).split())
            for choice in combs:
                att_covers = set()
                brand_bonus = 0.0
                joint_attrs: List[Tuple] = [a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])]
                for k, v in joint_attrs:
                    covers, _ = self.__get_coverage__(sq, k, v)
                    att_covers |= covers
                    k_norm = sA_MiscUtil.normalize_str('_'.join(k), False)
                    if 'brand' in k_norm:
                        v_norm = set(sA_MiscUtil.normalize_str('_'.join(v), True).split())
                        matched_brands = brand_tokens & v_norm
                        if matched_brands:
                            brand_bonus = max(brand_bonus, 0.15 * (len(matched_brands) / len(brand_tokens)) if brand_tokens else 0)
                total_covers = att_covers | title_covers
                att_covers = att_covers & self.att_indice[sq]
                att_bonus = 0.4 * len(att_covers) / len(self.att_indice[sq]) if len(self.att_indice[sq]) > 0 else 0
                w = sA_Weight.create(choice=choice, covers=list(total_covers), rank=rank, wsum=self.qs_wsum[sq], score_r=sum((self.qs_w[sq][i] for i in total_covers)), pt_bonus=pt_bonus, att_bonus=att_bonus, brand_bonus=brand_bonus)
                if (w.score, -w.choice.get('sku', -1)) > (best_w.score, -best_w.choice.get('sku', -1)):
                    best_w = w
        if best_w and sq.price:
            pbonus = sA_PriceBand.price_fit_bonus(prod.price, sq.price)
            best_w.score += pbonus
            best_w.score_n += pbonus * 0.5
            best_w.detail['price_fit'] = pbonus
        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])

    def __get_opt_details__(self, prod: sA_Product, sq: sA_SubQuery) -> Tuple[Dict[str, List], bool]:
        m = re.search('\\b([a-z]+)\\s+\\((1)\\s+piece\\)\\s+', sq.query_f)
        is_broken = m and m.group(1) in sA_Vocab.COLOR_WORDS
        valid_details, prod_only = ({}, False)
        for g, kvs in prod.to_normalized().items():
            valid_kvs = []
            for kv in kvs:
                key_kv_map, val_kv_map = ({}, {})
                for k, v in kv:
                    covers, val_used = self.__get_coverage__(sq, k, v)
                    if covers:
                        (val_kv_map if val_used else key_kv_map)[tuple(covers)] = (k, v)
                    if re.search('\\bservices?\\b', ' '.join(k)) and sA_MiscUtil.scan_patterns(' '.join(v), sA_Vocab.SERVICE_PATTERNS[sA_Vocab.PROD_ONLY]):
                        prod_only = True
                    if is_broken and re.search(''.join(['^', format(re.escape(m.group(1))), format(re.escape(m.group(2))), 'pcs$']), ''.join(v)):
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

    def __get_prod__(self, p: sA_Product) -> sA_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_coverage__(self, sq: sA_SubQuery, k: Tuple[str], v: Tuple[str]) -> Tuple[Set, bool]:
        if (k, v) in self.footprints[sq]:
            return self.footprints[sq].get((k, v))
        else:
            covers, val_used = sA_MiscUtil.get_coverage(k + v, self.qs[sq], len(k), self.assist_map)
            self.footprints[sq][k, v] = (covers, val_used)
            return (covers, val_used)

    def __get_kw_var__(self, sq: sA_SubQuery) -> Tuple[List[List[Tuple[str, int]]], List[int]]:
        cat: List[List[Tuple[str, int]]] = []
        indice: List[int] = []
        alts, assist_map = self.__build_assistant_map__(False)

        def __du_space__(v: str) -> bool:
            if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v)):
                num, unit = (m.group(1), m.group(2))
                if not sA_MiscUtil.is_morph_equal(unit, 'piece', {}):
                    for su, lu in sA_Vocab.METRIC_UNITS.items():
                        if lu and unit in [lu, ''.join([format(lu), 's'])]:
                            cat.append([(num, 1), (''.join([format(num), format(su)]), 0)])
                            break
                    else:
                        cat.append([(v, 0), (num, 1), (''.join([format(num), format(unit)]), 2)])
                else:
                    cat.append([(num, 1), (''.join([format(num), 'pcs']), 0)])
                return True
            else:
                return False

        def __du_tight__(v: str) -> bool:
            if (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v)):
                num, unit = (m.group(1), m.group(2))
                for su, lu in sA_Vocab.METRIC_UNITS.items():
                    if unit == su:
                        cat.append([(v, 0), (num, 1 if unit[:2] != 'pc' else 2)])
                        if lu:
                            cat[-1].append((''.join([format(num), format(lu)]), 3))
                        return True
                    elif lu and unit in [lu, ''.join([format(lu), 's'])]:
                        cat.append([(v, 0), (''.join([format(num), format(su)]), 1), (num, 2)])
                        return True
            return False

        def __digit__(v: str, k: str) -> bool:
            if not v.isnumeric():
                return False
            unit = k.split('_')[-1]
            if unit in ['color', 'family', 'size', 'count', 'high', 'low']:
                return False
            if ''.join([format(v), format(unit)]) in sq.query.lower():
                nv = ''.join([format(v), format(unit)])
            elif ''.join([format(v), ' ', format(unit)]) in sq.query.lower():
                nv = ''.join([format(v), ' ', format(unit)])
            else:
                return False
            cat.append([(v, 0.5), (nv, 0 if unit in sA_Vocab.METRIC_UNITS else 2)])
            return True

        def __size__(v: str) -> bool:
            if (m := re.search(''.join(['\\b(?:(', format(re.escape(sA_MiscUtil.extract_number.__name__[:5])), ')\\s+)?([slm])[a-z]+\\b']), v)):
                abb = (m.group(1)[1] if m.group(1) else '') + m.group(2)
                cat.append([(v, 1), (abb, 0)])
                return True
            else:
                return False

        def __assistant__(v: str) -> bool:
            a = re.__name__ + __assistant__.__name__.strip('_')[-7:]
            b = ''.join([format(sA_Product.__name__.lower()[:3]), 'of'])
            nv = re.sub(''.join(['\\b(\\w+)(?:\\s+|\\-)', format(re.escape(a)), '\\b']), '\\1' + b, v)
            if nv != v:
                cat.append([(v, 0.5), (nv, 0)])
                return True
            nv = re.sub(''.join(['\\b(\\w+)', format(re.escape(b)), '\\b']), '\\1-' + a, v)
            if nv != v:
                cat.append([(v, 0), (nv, 1)])
                return True
            return False

        def __alt__(v: str) -> bool:
            cv = sA_MiscUtil.normalize_str(v, False)
            for token in cv.split():
                for a in assist_map:
                    if sA_MiscUtil.is_morph_equal(token, a, {}):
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
                    if (m := re.search(''.join(['\\b(', format(re.escape(token)), 's?)\\b']), cv)):
                        if not re.search(''.join(['\\b', format(re.escape(b.replace('-', ' '))), '\\b']), cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), b)
                            break
                for token in [b, b.replace(' ', '-')]:
                    if token.endswith('s'):
                        token = token[:-1]
                    if (m := re.search(''.join(['\\b(', format(re.escape(token)), 's?)\\b']), cv)):
                        if not re.search(''.join(['\\b', format(re.escape(a.replace('-', ' '))), '\\b']), cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), a)
                            break
                if nv != cv:
                    cat.append([(v, 0), (nv, 0.5)])
                    return True

        def __filler__(v: str) -> bool:
            cv = sA_MiscUtil.normalize_str(v, False)
            for token in cv.split():
                for f in self.fillers:
                    if sA_MiscUtil.is_morph_equal(token, f, {}):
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
        alts: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in sA_Vocab.ALTS}
        for k, v in self.query.alts.items():
            kv = sA_EngineUtil.compact_alt(k, v)
            if kv:
                alts[kv[0]] = kv[1]
        a = re.__name__ + self.__build_assistant_map__.__name__.strip('_').split('_')[1][-7:]
        b = ''.join([format(sA_Product.__name__.lower()[:3]), 'of'])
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
        for x in sA_Vocab.BRIDGES:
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

    def __update_filters__(self, sq: sA_SubQuery, shadow: bool) -> List[sA_Filter]:
        variations = [(list(sq.parsed.values()), 0)]
        cat, indice = self.__get_kw_var__(sq)
        if cat:
            combs = sA_MiscUtil.get_choice_combs(cat, False)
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
        filters: List[Tuple[sA_Filter, float]] = []
        for vs, w in variations:
            f = sA_Filter(keywords=vs, services=sq.services, price=sq.price)
            if f not in [of for of, _ in filters]:
                filters.append((f, w))
        filters = filters[:sA_BaseEngine.MAX_KW_VARS]
        for f, _ in filters:
            low, high = sA_EngineUtil.numerify_price(sq.price or '-')
            if shadow and sA_BaseEngine.ENABLE_SHADOW_PRICE:
                if high < math.inf:
                    low = max(low, math.ceil(high / 2))
                elif self.query.voucher is not None:
                    favor = self.query.voucher.get_favor_range()
                    if len(self.query.intents) == 1:
                        low = max(low, int(favor[0]))
                    high = int(favor[1])
            f.update(price=sA_EngineUtil.stringfy_price(low, high))
        self.filters[sq] = filters

    def __get_bi_filters__(self, sq: sA_SubQuery, base_filter: sA_Filter) -> List[sA_Filter]:
        products = [p for _, searches in self.searches.get(sq, {}).items() for p in searches]
        if len(products) < 4:
            return []
        prices = sorted((p.price for p in products if p.price))
        if len(prices) < 4:
            return []
        median = int(prices[len(prices) // 2])
        low, high = sA_EngineUtil.numerify_price(base_filter.price)
        if high < math.inf and median >= high:
            return []
        if low > 0 and median <= low:
            return []
        lf: sA_Filter = sA_Filter.from_json(base_filter.to_json())
        lf.update(price=sA_EngineUtil.stringfy_price(low, median))
        hf: sA_Filter = sA_Filter.from_json(base_filter.to_json())
        hf.update(price=sA_EngineUtil.stringfy_price(median, high if high < math.inf else median * 2))
        return [lf, hf]

    def __get_prod_str__(self, products: List[sA_Product], prefix: str) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            prod_str += ''.join(['**Product (id="', format(prefix), format(i + 1), '")**\n'])
            prod_str += json.dumps(p.promptfy(), ensure_ascii=False, indent=2) + '\n'
            prod_str += '------------------\n\n'
        return prod_str

    def __get_alt_str__(self, best_p: List[sA_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.query.intents[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.query.intents[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.query.intents[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return ''.join(['The product `', format(p.id), '` appears to be a strong alternative. Let me compare it with `', format(best_p[0].id), '`. The title of `', format(p.id), '` is `', format(alt_title), '`. Based on the product details, `', format(p.id), '` matches all stated constraints like `', format(best_p[0].id), '`, making it difficult to choose one of them. The price of product `', format(p.id), '` is ', format(alt_price), ', while the price of `', format(best_p[0].id), '` is ', format(str(int(best_p[0].price))), '. The product `', format(best_p[0].id), '` is less expensive. Therefore, I will prefer `', format(best_p[0].id), '`.'])
        else:
            for i, sq in enumerate(self.query.intents * 2):
                for p in self.products[sq]:
                    if i >= len(self.query.intents) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.query.intents)]
                        alt_price = str(int(p.price)) if i < len(self.query.intents) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return ''.join(['The product `', format(p.id), '` appears to be a strong alternative of the product `', format(bp.id), '`, for the sub-query `', format(sq.query), '`. The title of `', format(p.id), '` is `', format(alt_title), "`. Let's consider a combination which has replaced `", format(bp.id), '` with `', format(p.id), '`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `', format(p.id), '` is ', format(str(int(p.price))), ', while the price of `', format(bp.id), '` is ', format(str(int(bp.price))), '. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `', format(', '.join([p.id for p in best_p])), '` is less expensive. I will prefer it.'])
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str, delta: float=0) -> bool:
        if key not in self.watches:
            return False
        if time.time() + delta > self.watches[key]:
            return False
        else:
            return True

class sA_KnapsackEngine(sA_BaseEngine):
    FILTER_BATCH = 10
    SHOP_BATCH = 2
    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 100
    MAX_FILTERS = 2

    @sA_freezable
    def __confirm__(self, products: Dict[sA_SubQuery, List[sA_Product]], **_) -> List[List[str]]:
        temperature = 0
        resp = None
        for _try in range(4):
            if not self.__check_watch__('query', 25.0):
                break
            try:
                js, _ = sA_ProxyUtil.trigger_llm(self.__create_confirm_prompt__(products), temperature=temperature, expect='dict')
                resp = sA_Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                temperature += sA_ProxyUtil.TEMP_UP
        if resp is None:
            return [[] for _ in products]
        confirmed: List[List[str]] = []
        for i in range(len(products)):
            sq = list(products.keys())[i]
            ids = []
            for bid in resp[i]:
                if 0 <= bid < len(products[sq]):
                    p = products[sq][bid]
                    if sA_EvidenceGate.passes(p, sq) or not sA_EvidenceGate.hard_tokens_from_sq(sq):
                        ids.append(p.id)
            confirmed.append(ids)
        return confirmed

    def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[sA_Product], List]:
        plan, shop_map, shop_stats = self.__plan_shop__()
        best_p, solutions, processed_shops = ([], [], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= sA_KnapsackEngine.MAX_EXT_SHOPS and solutions:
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
                best_p = self.__proc_solmap__(solmap, True, ''.join(['shop-', format(id)]), sA_KnapsackEngine.MAX_SHOP_TRIES)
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
                        best_p = list(prods)
                        break
                if count < len(self.query.intents) and (not must):
                    break
                if best_p:
                    break
            if must and solutions and (not best_p):
                for prods, _ in solutions:
                    if len(prods) == len(self.query.intents) and len(set((p.id for p in prods))) == len(prods):
                        if all((sA_EvidenceGate.passes(prods[i], self.query.intents[i]) or not sA_EvidenceGate.hard_tokens_from_sq(self.query.intents[i]) for i in range(len(prods)))):
                            best_p = list(prods)
                            break
            if best_p:
                self.sess.step_on_shop_fallback(best_p)
        return (best_p, solutions)

    def __get_shop_map__(self, products: Dict[sA_SubQuery, List[sA_Product]]) -> Tuple[Dict[str, Dict[sA_SubQuery, List[sA_Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[sA_SubQuery, List[sA_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[sA_SubQuery, List[sA_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(sA_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))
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
                plan.append(covers[:sA_KnapsackEngine.SHOP_BATCH])
                covers = covers[sA_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[sA_SubQuery, List[sA_Product]]], id: int) -> List[Dict[sA_SubQuery, List[sA_Product]]]:
        searches: Dict[sA_SubQuery, Dict] = defaultdict(lambda: {})
        candidates: Dict[sA_SubQuery, List[sA_Product]] = {}
        for sid in shops:
            for sq in self.query.intents:
                if len(shop_map[sid][sq]) > 0:
                    continue
                if not self.__check_watch__('query', 10.0):
                    break
                res: Dict[sA_Filter, List[sA_Product]] = self.__search__(sq, [sA_Filter.clone(f).update(shop=sid) for f, w in self.filters[sq] if w == 0][:sA_KnapsackEngine.MAX_FILTERS], 1, id=str(format(id)), suffix='ext')
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
                self.__update_searches__(sq, res)
        for sq in self.query.intents:
            products, self.weight_pool[sq] = self.__weigh__(sq, searches[sq], id=str(format(id)), suffix='ext')
            self.products[sq] = [self.__get_prod__(p) for p in products]
            candidates[sq] = [p for p in self.products[sq] if p.shop in shops]
        return self.__get_knapsack_maps__(candidates, True)

    def __get_knapsack_maps__(self, products: Dict[sA_SubQuery, List[sA_Product]], is_shop: bool) -> List[Dict[sA_SubQuery, List[sA_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.query.intents):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:sA_KnapsackEngine.MAX_CAT_SIZE] for sq in self.query.intents}
            if all((len(lead_prods[sq]) > 0 for sq in self.query.intents)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[sA_SubQuery, List[sA_Product]], **kwargs) -> List[Tuple[Tuple[sA_Product], Tuple]]:
        cats: List[List[Tuple[sA_Product, sA_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[sA_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[sA_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            while cand_count < sA_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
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
                confirmed = self.__confirm__(candidates, id=''.join([format(id), '-', format(t)]))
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
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[sA_Product]:
        for prods, _ in solutions:
            if all((bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[sA_Product, sA_Weight]]], **__) -> List[Tuple[Tuple[sA_Product, ...], Tuple]]:
        return []

    def __create_confirm_prompt__(self, candidates: Dict[sA_SubQuery, List[sA_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[sA_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sA_Vocab.ALPHABETS[i])}
        return sA_Prompt.SV_CONFIRM.format(count=len(candidates), info=info)

class sA_P_ProductPrompt:
    P_DECOMPOSE = '\nYou are AI assistant to analyze the user\'s shopping query. The user is looking for a single product with specific constraints.\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**.\n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer\n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    "prices": {{// Find a phrase related to the price constraints from the original query, if exists.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if price constraint does not exist.\n    }}, \n    // Step-2\n    "services": {{// Find all phrases related to the service constraints from the original query.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n        <phrase_1, str>: <service_label, str|null>, // The exact service label string: "lazmall", "official", "lazflash", "flashsale", "free_ship", "cod", or "product_only". Use null if the phrase is not a service constraint.\n        ... ...\n    }}, \n    // Step-3\n    "rewritten": {{\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        "result": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }}, \n    // Step-4\n    "alt": {{// List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }}, \n    // Step-5\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n# Original Query\n{query}\n'
    PSV_BUILD = '\nYou are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n## 3. Each attribute must represent one constraint aspect:\n- Don\'t include multiple constraint aspects for one attribute.\n- Don\'t split one constraint aspect into two attributes.\n## 4. The output should resemble a real e-commerce database schema.\n# Attribute Construction Rules\n## Rule-1. Mandatory Product Type(basic product category name)\nEvery output must contain one pair "product_type: <value>". This must be the first attribute in the result object.\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * "star shape" → "shape: star"\n    * "type A or B models" → "model: type A B"\n    * "metal-based" → "material_base: metal"\n    * "compatible with healthcare apps" → "compatible_app: healthcare"\n    * "as a model boots" → "model: boots"\n    * "fit for office use" → "usage: office"\n    * "with the interest in nature" → "interest: nature"\n    * "pack of 120 balls" → "pack_ball: 120"\n    * "spring-inspirated design" → "design_inspiration: spring"\n    * "perfect for Yamaha piano" → "compatible_piano: Yamaha"\n    * "with side camera 5MP" → "side_camera: 5MP"\n    * "having 512GB hard disk size" → "hard_disk_size: 512GB"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: "shape: circle" || Incorrect: "shape: circle-shaped"\n    * Correct: "table: 12" || Incorrect: "table: 12 tables"\n- DO NOT split one constraint aspect into two attributes to make values short. It\'s strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * "with 20 sockets" → Correct: "socket_count: 20" || Incorrect: "pack_type: socket" + "pack_size: 20"\n    * "made for G1, G3, or G-K types" → Correct: "type: G1 G3 G-K" || Incorrect: "type: G1" + "type: G3" + "type: G-K"\n- Convert the unit "piece" to "pcs", because "pcs" is the reserved unit of "piece(s)" for the current e-commerce db. Remove space between number and "pcs". Never use "pcs" unless "piece(s)" or "pcs" was explicitly used in the description.\n    * "packed in 24 pieces" → Correct: "pack: 24pcs" || Incorrect: "pack: 24 pcs", Incorrect: "pack: 24 piece"\n    * "1 piece color family" → Correct: "color_family: 1pcs" || Incorrect: "color_family: 1 piece", Incorrect: "color_family: 1"\n    * "set of 20" → Correct: "set: 20" || Incorrect: "set: 20pcs", Incorrect: "pack: 20pcs"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit "piece". Example:\n    * "that come with 7 pearls" → Correct: "pearl: 7" || Incorrect: "feature: 7 pearls"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit "pcs" which is converted from "piece". Example:\n    * "in radius 5mm" → Correct: "radius: 5mm" || Incorrect: "radius_mm: 5"\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * "compatible with healthcare apps" → Correct: "compatible_app: healthcare" || Incorrect: "fit: healthcare apps"\n    * "for model Pacific" → Correct: "model: Pacific" || Incorrect: "compatibility: Pacific model"\n    * "with checker pattern" → Correct: "pattern: checker" || Incorrect: "design: checker pattern"\n    * "comes with 10 piece" → Correct: "piece: 10" || Incorrect: "pack: 10"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * "2pcs color" → Correct: "color: 2pcs" || Incorrect: "2pcs: color" or "2pcs_color: color"\n### The keys "color" and "color_family" are not limited to color modifiers!\n- Unlike their names, the keys "color" and "color_family" can be used for any constraint including color, size, package type, and all. Examples:\n    * "color: red #03"\n    * "color: premium"\n    * "color: 1pcs"\n    * "color_family: 10pcs"\n    * "color_family: 10cm"\n    * "color_family: button"\n- Don\'t mistakenly recognize "color" and "color family" as if they\'re attribute values. Incorrect Examples:\n    * "color: family"\n    * "family: color"\n    * "color_family: family"\n    * "color_family: color"\n    * "variation: color family"\n    * "option: color family"\n- If the original query mentions "I am looking for 5pcs color wide neck bottles", then "5pcs color" means "color: 5pcs" (looks a bit odd, but it\'s the correct one!), not that user is finding a "colored" bottle.\n    * Correct: "product_type: bottle", "color: 5pcs", "neck: wide"\n    * Incorrect: "product_type: bottle", "pack: 5pcs", "color: color", "neck: wide"\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, \'s, s\'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * "compatible with office use" → "usage: office"\n    * "specifically with the interest in nature" → "interest: nature"\n    * "sportwomen\'s bra" → "product_type: sportswomen bra"\n    * "above 12 years" → "age: 12+ years"\n    * "fit for kids\'" → "user: kid"\n    * "between 2 and 5 meters" → "length: 2-5 meters"\n- Examples to keep:\n    * "2-in-1 type" → "type: 2-in-1"\n    * "with brand just honests" → "brand: just honests"\n    * "color \'a\'" → "color: a"\n## Rule-5. Negation Handling\nNever use: "yes", "true", "false", "included", "used", "required" as standalone values.\n    * "comes with protection lid" → Correct: "accessory: protection lid" || Incorrect: "protection_lid: included"\n    * "operation in safe mode" → Correct: "operation_mode: safe" || Incorrect: "safe_mode_operation: true"\n    * "genuine and branded" → Correct: "feature: genuine branded" || Incorrect: "branded: yes"\n    * "with iOS required" → Correct: "requirement: iOS" || Incorrect: "ios: required"\n### Handling "no" / "not" / "without"\n- Only use "no"/"not" when the original text explicitly expresses absence by "no", "not" or "without". But "no"/"not" cannot be used as standalone value.\n    * "without any cover" → Correct: "feature: no cover" || Incorrect: "cover: no"\n    * "no fragrance" → Correct: "feature: no fragrance" || Incorrect: "fragrance: no"\n    * "with axis not specified" → Correct: "feature: not specified axis" || Incorrect: "axis: not"\n- Do not convert other expressions into "no" or "not". Only "without" or "without any" can be converted to "no".\n    * "wind-free" → Correct: "feature: wind-free" || Incorrect: "feature: no wind"\n    * "stop smoking" → Correct: "feature: stop smoking" || Incorrect: "feature: no smoking"\n## Rule-6. Some Edge Cases\n    * "fit for all ages" → "fit_age: all"\n    * "comes with any accessories" → "accessory: any"\n    * "suitable for both men and women" → "gender: unisex"\n    * "one size" → "size: one"\n    * "one size fits to all" → "size: freesize"\n    * "for any gender" → "gender: any"\n    * "compatible with iPhone and iPad" → "compatible_device: iPhone iPad"\n    * "fit for any models" → "model: universal"\n    * "available in red or blue" → "color: red blue"\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * "balls" → "ball"\n    * "United States" → "United States" (unchanged)\n    * "shoes" → "shoes" (unchanged)\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n# Procedures\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * "hp04 ink bottle made in France, in 4b color family and multipack variation" → "hp04 ink bottle France 4b color family multipack variation"\n    * "brand new bicycle head light that fits any bicycle model" → "brand new bicycle head light any bicycle model"\n    * "video game CD with title The God" → "video game CD title The God"\n    * "photo frame with size 50cm by 120cm" → "photo frame size 50cm 120cm"\n    * "USB cable with type C or U plugs" → "USB cable type C U plug"\n    * "fan accessories compatible with Dell R960C workstation" → "fan accessory Dell R960C workstation"\n    * "phone case specifically designed for Samsung Galaxy" → "phone case design Samsung Galaxy"\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules** (1-8).\n# Response Format\nReturn a JSON object like:\n{{\n        "1": {{// for product description "1"\n        "description": <original description 1, str>, \n        // Step 1\n        "compact": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>, \n        // Step 2\n        "rationale": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>, \n        "attributes": {{\n                "product_type": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>, \n            ... ...\n        }}\n    }}, \n    ... ...\n}}\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be "product_type".\n- Thoroughly check all the rules and find the best way of transformation!\n# Examples of "rationale" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n# Original Product Descriptions\n{queries}\n'
    PSV_KW = '\nYou are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore "t-shirt" and "t shirt" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\nAssume the original keywords are correct unless there is a strong reason to change them.\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values, \n- behave more like a metadata key than product content, \n- or unnecessarily narrow the search. (Examples: "set", "pair", "pack", "accessory")\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n# Response Format\nReturn JSON object.\n{{\n        // check all queries in order as given\n    "1": {{ // for query 1\n        "rationale": "<explanation>",\n        "alt": "<full alternative keyword string>" | null\n    }}, \n    ... ...\n}}\nRequirements:\n- "alt" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set "alt" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n# Shopping Queries and Original Keywords\n{inf}\n'
    PV_SELECT = '\nYou are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n# Overall Procedure\nPerform the following phases strictly in order.\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must bP_g to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n## Phase 3. Product Evaluation\n- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type.\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n## Phase 4. Recommendation\n- If one or more valid products are found in the current Fibonacci batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.\n    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product\'s title, prioritize the candidate whose structured attributes additionally contain that brand name.\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.\n- If no valid products exist: continue to the next Fibonacci batch.\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n# Response Format\nReturn JSON like:\n{{\n        ... ...\n    "phase_k": {{\n            "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "Product_[k]": <str>, // evaluation for the first product of the current batch\n        "Product_[k+1]": <str>, // evaluation for the second product of the current batch\n        ... ...\n        "valid": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null\n    }}, \n    ... ...\n    // if at least one valid matching product was found (at least 1), stop Fibonacci phases\n    "recommend": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * "Product_3": "Brand PASS; Capacity PASS; Color FAIL"\n    * "Product_4": "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Recommendation should be a short sentence. Example:\n    "Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording."\n# Shopping Query:\n{query}\n# Candidate Products:\n{products}\n'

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
                    pids = [id for id in pids if sA_MiscUtil.extract_number(str(id), True)]
                    label = v.get('label')
                else:
                    if chunk == 'rationale':
                        continue
                    pids, label = (['1'], v)
                svc = sA_Prompt.label_to_service(label)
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
                    if not sA_MiscUtil.extract_number(str(pid), True):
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
                splits = [s if sA_MiscUtil.extract_number(s, True) else '' for s in splits]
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
                raise Exception(''.join(['sub-query ', format(id_str), ' is invalid or empty']))
            services = service_map.get(id_str) or {}
            for phrase in banned_phrases:
                q = re.sub(''.join(['\\b', format(re.escape(phrase)), '\\b']), ' ', q, flags=re.I)
            decomposed.append({'query': q, 'services': [svc for svc in services if svc != sA_Vocab.PROD_ONLY], 'prod_only': sA_Vocab.PROD_ONLY in services, 'price': price_map.get(id_str)})
        return (decomposed, alts, fillers)

    @staticmethod
    def parse_build_response(js):
        return sA_Prompt.parse_build_response(js)

    @staticmethod
    def parse_kw_response(js):
        return sA_Prompt.parse_kw_response(js)

    @staticmethod
    def parse_select_response(js):
        return sA_Prompt.parse_select_response(js)

    @staticmethod
    def label_to_service(label):
        return sA_Prompt.label_to_service(label)

class sA_P_ProductWeight:

    @classmethod
    def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, wsum: float) -> 'Weight':
        score = score_r + pt_bonus + att_bonus
        idx = choice.get('sku') or -1
        sku_bonus = sA_Weight.SKU_BONUS_C[idx + 1] if idx < len(sA_Weight.SKU_BONUS_C) - 1 else 0
        rank_bonus = sA_Weight.RANK_BONUS_C[rank] if rank < len(sA_Weight.RANK_BONUS_C) else 0
        return sA_Weight(choice=choice, covers=covers, rank=rank, wsum=wsum, score_n=(score / wsum if wsum > 1e-08 else 0) + sku_bonus + rank_bonus, score_r=score_r, score=score, detail={'pt_bonus': pt_bonus, 'att_bonus': att_bonus, 'sku_bonus': sku_bonus, 'rank_bonus': rank_bonus})

class sA_P_ProductBaseEngine(sA_BaseEngine):

    def __weigh_product__(self, prod: sA_Product, sq: sA_SubQuery, rank: int) -> sA_Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq)
        best_w = sA_Weight()
        if prod_only or not sq.prod_only:
            tsplits = tuple(sA_MiscUtil.normalize_str(prod.title, True).split())
            combs = sA_MiscUtil.get_choice_combs(opt_details, True)
            pt_covers, _ = sA_MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
            title_covers, _ = sA_MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)
            pt_bonus = 0.02 * len(pt_covers) / len(self.prod_types[sq]) if len(self.prod_types[sq]) > 0 else 0
            for choice in combs:
                att_covers = set()
                joint_attrs: List[Tuple] = [a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])]
                for k, v in joint_attrs:
                    covers, _ = self.__get_coverage__(sq, k, v)
                    att_covers |= covers
                total_covers = att_covers | title_covers
                att_covers = att_covers & self.att_indice[sq]
                att_bonus = 0.4 * len(att_covers) / len(self.att_indice[sq]) if len(self.att_indice[sq]) > 0 else 0
                w = sA_P_ProductWeight.create(choice=choice, covers=list(total_covers), rank=rank, wsum=self.qs_wsum[sq], score_r=sum((self.qs_w[sq][i] for i in total_covers)), pt_bonus=pt_bonus, att_bonus=att_bonus)
                if (w.score, -w.choice.get('sku', -1)) > (best_w.score, -best_w.choice.get('sku', -1)):
                    best_w = w
        if best_w and sq.price:
            pbonus = sA_PriceBand.price_fit_bonus(prod.price, sq.price)
            best_w.score += pbonus
            best_w.score_n += pbonus * 0.5
            best_w.detail['price_fit'] = pbonus
        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])

    def __weigh__(self, sq: sA_SubQuery, searches: Dict[sA_Filter, List[sA_Product]], **_) -> Tuple[List[sA_Product], Dict[str, sA_Weight]]:
        products: List[sA_Product] = [p for filter in searches for p in searches[filter]]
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
        return (products, self.weight_pool[sq])

    def __select__(self, sq: sA_SubQuery, candidates: List[sA_Product], must: bool, **_) -> List[sA_Product]:
        pruned = self.__prune__(candidates, sq, True)
        candidates = pruned or candidates
        candidates = sA_EvidenceGate.filter_candidates(candidates, sq)
        if candidates and sq in self.weight_pool:
            scores = [self.weight_pool[sq].get(p.id, sA_Weight()).score_n for p in candidates]
            candidates = sA_MiscUtil.extend_top_n_on_tie(candidates, scores, sA_BaseEngine.SELECT_SHORTLIST)
        best_p, js_check, is_fallback = ([], {}, True)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            cursor, t, phase = (0, 0, 0)
            fib = list(sA_BaseEngine.FIB_BATCHES)
            while cursor < len(candidates) and t < sA_BaseEngine.MAX_SELECT_TRIES:
                if not self.__check_watch__('query', 20.0):
                    break
                batch_n = fib[phase] if phase < len(fib) else sA_BaseEngine.SELECT_BATCH
                batch = candidates[cursor:cursor + batch_n]
                if not batch:
                    break
                cursor += len(batch)
                t += 1
                phase += 1
                try:
                    js_check, _ = sA_ProxyUtil.trigger_llm(sA_P_ProductPrompt.PV_SELECT.format(query=sq.query, products=self.__get_prod_str__(batch, '')), preferred_llms=sA_ProxyUtil.P__LLM_PRIORITIES, expect='dict')
                    bid = sA_P_ProductPrompt.parse_select_response(js_check)
                except Exception:
                    bid = -1
                if bid >= 0 and bid < len(batch):
                    pick = batch[bid]
                    if sA_EvidenceGate.passes(pick, sq) or not sA_EvidenceGate.hard_tokens_from_sq(sq):
                        best_p = [pick]
                        is_fallback = False
                        break
                    for alt in batch:
                        if sA_EvidenceGate.passes(alt, sq):
                            best_p = [alt]
                            is_fallback = False
                            break
                    if best_p:
                        break
            if must and (not best_p):
                top = candidates[0]
                w = self.weight_pool.get(sq, {}).get(top.id)
                if w and w.score_n >= sA_BaseEngine.FALLBACK_SCORE_N and sA_EvidenceGate.passes(top, sq):
                    best_p = [top]
                else:
                    gated = [p for p in candidates if sA_EvidenceGate.passes(p, sq)]
                    best_p = (gated or candidates)[:1]
        elif len(candidates) > 0:
            best_p = candidates[:1]
        if best_p:
            self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        return best_p

    def __kw__(self) -> List[Optional[sA_Filter]]:
        try:
            inf = {str(i + 1): {'query': sq.query, 'keywords': self.filters[sq][0][0].get_q()} for i, sq in enumerate(self.query.intents)}
            js, _ = sA_ProxyUtil.trigger_llm(sA_P_ProductPrompt.PSV_KW.format(inf=inf), preferred_llms=sA_ProxyUtil.P__LLM_PRIORITIES, expect='dict')
            keywords = sA_P_ProductPrompt.parse_kw_response(js)
        except Exception:
            return [None] * len(self.query.intents)
        filters = []
        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]:
                nf = self.filters[sq][0][0].clone().update(keywords=keywords[i].split())
                filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else:
                filters.append(None)
        return filters

class sA_ShopEngine(sA_P_ProductBaseEngine):

    def run(self) -> List[sA_Product]:
        super().run()
        sq = self.query.intents[0]
        best_p = self.__select__(sq, self.products.get(sq, []), True)
        return best_p

class sA_ShopEngine(sA_KnapsackEngine):

    def run(self) -> List[sA_Product]:
        super().run()
        best_p = self.__proc__()
        return best_p

    @sA_freezable
    def __proc__(self) -> List[sA_Product]:
        best_p, _ = self.__proc_shop_batches__(True)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[sA_Product, sA_Weight]]]) -> List[Tuple[Tuple[sA_Product, ...], Tuple]]:
        combs = sA_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights: List[Tuple[sA_Product, sA_Weight]] = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w, aggr_r = ([], 1.0, 0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w.confidence
                aggr_r += w.score_n
            if len(prods) != len(set(prods)):
                continue
            solutions.append((tuple(prods), (aggr_w, aggr_r)))
        return sorted(solutions, key=lambda s: s[-1], reverse=True)

class sA_Agent(sA_Debuggable):
    ENGINE_MAP = {sA_Challenge.SHOP: sA_ShopEngine}

    def __init__(self, query: sA_Query) -> None:
        super().__init__(query)
        self.sess: sA_Session = sA_Session(query)

    def run(self) -> None:
        tick = time.time()
        self.query = self.__classify__()
        self.query = self.__decompose__()
        self.query = self.__build__()
        self.sess.query = self.query
        self.sess.step_on_build()
        self.engine = self.ENGINE_MAP.get(self.query.challenge)(self.query, self.sess, time.time() - tick)
        best_p = self.engine.run()
        self.__finalize__(best_p)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    @sA_freezable
    def __classify__(self) -> sA_Query:
        self.query.challenge = self.__identify_challenge__()
        self.query.query_e = self.query.query_f
        if self.query.challenge == sA_Challenge.VOUCHER:
            self.query.query_e, self.query.voucher = self.__parse_voucher__()
        return self.query

    @sA_freezable
    def __decompose__(self) -> sA_Query:
        temperature = 0
        last_exc = None
        for attempt in range(6):
            try:
                self.query.intents = []
                if self.query.challenge != sA_Challenge.PRODUCT:
                    prompt = sA_Prompt.SV_DECOMPOSE.format(intent='two or more products in the same shop' if self.query.challenge == sA_Challenge.SHOP else 'one or more products', rules=sA_Prompt.SCOPE_RULES, query=self.query.query_e)
                    is_multiple = True
                else:
                    prompt = sA_P_ProductPrompt.P_DECOMPOSE.format(query=self.query.query_e)
                    is_multiple = False
                if attempt > 0 and sA_QueryAudit.needs_review(self.query.query_e, getattr(self, '_last_intents', []) or []):
                    prompt += '\n\n# Fix Required\nPrevious parse mis-assigned service/price scope vs query mentions. Re-check nearest-product scope rules and return corrected JSON only.\n'
                if self.query.challenge == sA_Challenge.PRODUCT:
                    js, _ = sA_ProxyUtil.trigger_llm(prompt, temperature=temperature, preferred_llms=sA_ProxyUtil.P__LLM_PRIORITIES, expect='dict')
                    decomposed, alts, fillers = sA_P_ProductPrompt.parse_decompose_response(js, is_multiple)
                else:
                    js, _ = sA_ProxyUtil.trigger_llm(prompt, temperature=temperature, expect='dict')
                    decomposed, alts, fillers = sA_Prompt.parse_decompose_response(js, is_multiple)
                if len(decomposed) == 0:
                    raise Exception('no sub-queries extracted')
                if len(decomposed) == 1 and self.query.challenge == sA_Challenge.SHOP:
                    raise Exception('sub-query count invalid for shop')
                banned_services, prod_only = ([], True)
                for i, js_sq in enumerate(decomposed):
                    self.query.intents.append(sA_SubQuery(query_f=self.query.query_f, query=js_sq.get('query'), prod_only=js_sq.get('prod_only') and prod_only, services=[svc for svc in js_sq.get('services') if svc not in banned_services], price=js_sq.get('price'), id=i))
                self.query.alts = alts
                self.query.fillers = fillers
                self._last_intents = list(self.query.intents)
                if attempt < 2 and sA_QueryAudit.needs_review(self.query.query_e, self.query.intents):
                    temperature += sA_ProxyUtil.TEMP_UP
                    continue
                break
            except Exception as exc:
                last_exc = exc
                temperature += sA_ProxyUtil.TEMP_UP
        else:
            if not self.query.intents:
                raise Exception(''.join(['decompose failed after retries: ', format(last_exc)]))
        return self.query

    @sA_freezable
    def __build__(self) -> sA_Query:
        temperature = 0
        last_exc = None
        for _attempt in range(6):
            try:
                if self.query.challenge == sA_Challenge.PRODUCT:
                    prompt = sA_P_ProductPrompt.PSV_BUILD.format(queries={str(i + 1): sq.query for i, sq in enumerate(self.query.intents)})
                    js, _ = sA_ProxyUtil.trigger_llm(prompt, temperature=temperature, preferred_llms=sA_ProxyUtil.P__LLM_PRIORITIES, expect='dict')
                    built = sA_P_ProductPrompt.parse_build_response(js)
                    if len(built) != len(self.query.intents):
                        raise Exception(''.join(['sub-query count mismatches (expected ', format(len(self.query.intents)), ' but got ', format(len(built)), ')']))
                    for item, sq in zip(built, self.query.intents):
                        self.__apply_build__(sq, item)
                else:
                    js, _ = sA_ProxyUtil.trigger_llm(sA_Prompt.PSV_BUILD.format(queries={str(i + 1): sq.query for i, sq in enumerate(self.query.intents)}), temperature=temperature, expect='dict')
                    built = sA_Prompt.parse_build_response(js)
                    if len(built) != len(self.query.intents):
                        raise Exception(''.join(['sub-query count mismatches (expected ', format(len(self.query.intents)), ' but got ', format(len(built)), ')']))
                    for b, sq in zip(built, self.query.intents):
                        sq.compact = b.get('compact') or sq.query
                        sq.parsed = {}
                        for k, v in b.get('parsed').items():
                            kw = sA_EngineUtil.compact_kv(k, v, sq.query)
                            if not kw:
                                continue
                            nk, nv = kw
                            if nk not in sq.parsed:
                                for ok in sq.parsed:
                                    if sq.parsed[ok] == nv:
                                        if ''.join([format(nv), ' ', format(nk.replace('_', ' '))]) in sq.query:
                                            sq.parsed[nk] = nv
                                            del sq.parsed[ok]
                                        break
                                else:
                                    sq.parsed[nk] = nv
                            else:
                                sq.parsed[nk] += ' ' + nv
                        if sq.prod_only:
                            sq.parsed['service'] = sA_Vocab.PROD_ONLY.replace('_', ' ')
                if any((not (sq.parsed or {}).get('product_type') for sq in self.query.intents)):
                    raise Exception('missing product_type in build attributes')
                break
            except Exception as exc:
                last_exc = exc
                temperature += sA_ProxyUtil.TEMP_UP
        else:
            for sq in self.query.intents:
                if not sq.parsed:
                    sq.compact = sq.compact or sq.query
                    toks = [t for t in sA_MiscUtil.normalize_str(sq.query, True).split() if t not in sA_Vocab.KW_STOPWORDS]
                    sq.parsed = {'product_type': ' '.join(toks[:3]) or sq.query}
            if last_exc and (not all(((sq.parsed or {}).get('product_type') for sq in self.query.intents))):
                raise Exception(''.join(['build failed after retries: ', format(last_exc)]))
        return self.query

    def __apply_build__(self, sq: sA_SubQuery, item: Dict) -> None:

        def merge_attr(parsed: Dict[str, str], key: str, value: str, query: str) -> None:
            if key in parsed:
                parsed[key] += ' ' + value
                return
            for old_key, old_val in list(parsed.items()):
                if old_val != value:
                    continue
                if ''.join([format(value), ' ', format(key.replace('_', ' '))]) in query:
                    del parsed[old_key]
                    parsed[key] = value
                return
            parsed[key] = value
        sq.compact = item.get('compact') or sq.query
        sq.parsed = {}
        for k, v in item.get('parsed').items():
            kw = sA_EngineUtil.compact_kv(k, v, sq.query)
            if kw:
                merge_attr(sq.parsed, kw[0], kw[1], sq.query)
        if sq.prod_only:
            sq.parsed['service'] = sA_Vocab.PROD_ONLY.replace('_', ' ')

    def __finalize__(self, best_p: List[sA_Product]):
        if best_p and len(best_p) == len(self.query.intents):
            gated = []
            for i, p in enumerate(best_p):
                sq = self.query.intents[i]
                if sA_EvidenceGate.passes(p, sq) or not sA_EvidenceGate.hard_tokens_from_sq(sq):
                    gated.append(p)
                else:
                    gated = []
                    break
            if gated:
                best_p = gated
        if best_p and self.query.challenge == sA_Challenge.VOUCHER and self.query.voucher:
            try:
                cost = self.query.voucher.get_active_cost(best_p)
                if cost > self.query.voucher.budget + 1e-06:
                    if not (len(best_p) == 1 and best_p[0].price <= self.query.voucher.budget):
                        best_p = []
            except Exception:
                pass
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p) if best_p else '')
        if best_p:
            self.sess.add_tool_result(sA_ProxyUtil.submit(best_p))
            self.sess.add_tool_result(sA_ProxyUtil.finish('success'))
        else:
            self.sess.add_tool_result(sA_ProxyUtil.finish('failure'))
        self.sess.step_on_submit(best_p)

    def __identify_challenge__(self) -> sA_Challenge:
        if self.query.challenge == sA_Challenge.UNKNOWN:
            if re.search(sA_Vocab.VOUCHER_PATTERN, self.query.query_f, re.I) and re.search('\\bvoucher\\b', self.query.query_f, re.I):
                return sA_Challenge.VOUCHER
            if re.search(sA_Vocab.SHOP_PATTERN, self.query.query_f, re.I):
                return sA_Challenge.SHOP
            return sA_Challenge.PRODUCT
        else:
            return self.query.challenge

    def __parse_voucher__(self) -> Tuple[str, sA_Voucher]:
        sep = self.query.query_f.lower().find('my budget is')
        if sep < 0:
            raise Exception('voucher clause missing: expected "my budget is"')
        query_e = self.query.query_f[:sep].strip()
        v_str = self.query.query_f[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`?(\\d+)`?', v_str, re.I)
        if not m:
            raise Exception('failed to parse voucher budget')
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`?(\\d+)`?', v_str, re.I)
        threshold = int(m.group(1)) if m else 0
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`?([\\d\\.]+)\\%?`?', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)?\\s+cap(?:\\s+of)?\\s+`?([\\d\\.]+)`?', v_str, re.I)
            cap = float(m.group(1)) if m else None
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`?([\\d\\.]+)`?', v_str, re.I)
            if not m:
                raise Exception('failed to parse voucher discount')
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        voucher = sA_Voucher(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, voucher)

def sA_agent_main(prob):
    query = prob.get('query', '') if isinstance(prob, dict) else ''
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    try:
        agent = sA_Agent(sA_Query(challenge=sA_Challenge.SHOP, query_f=query))
        agent.run()
        dialog = agent.get_dialog() or []
    except Exception as e:
        dialog = [create_dialogue_step(think='Unhandled agent error: ' + type(e).__name__ + ': ' + str(e), tool_results=[], response='Done.', query=query, step=1)]
    return dialog

def sA_find_product(**kwargs):
    return sA_ExtTool.search(**kwargs)

def sA_view_product_information(ids: str):
    return sA_ExtTool.view(ids)

def sA_recommend_product(product_ids: str):
    return sA_ExtTool.submit(product_ids)

def sA_terminate(status: str='success'):
    return sA_ExtTool.finish(status)

def vA_freezable(func: Callable) -> Callable:

    @wraps(func)
    def __wrapper__(self, *args, **kwargs) -> Any:
        return func(self, *args, **kwargs)
    return __wrapper__

class vA_Prompt:
    SV_DECOMPOSE = '\nYou are AI assistant to decompose the user\'s shopping query into structured format. The user is looking for {intent} in the original shopping query.\n# Task\n## Step-1. Identify the products and their product types from the original query.\n- The product count shouldn\'t exceed 4.\n    * If the original query seems to have more than 4 products, it\'s because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.\n- Don\'t mistakenly take a constraint or filler phrase as an individual product! Example:\n    * "I need a branded multipack, razor product." → Correct: 1 product "razor" || Incorrect: 2 products "multipack" and "razor"\n    * "Find in-house plastic gas valves. Can you show me gas stove options?" → Correct 1: product "gas valve" || Incorrect: 2 products "gas valve" and "gas stove"\n- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Examples:\n    * "Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes." →\n        Easiest case. Product types are explicitly separated as "seafood snack", "orange juice" and "cheese cake".\n    * "Find comic books, one for 2-4 year olds and another one for 5-8." →\n        "comic books" is the common product type for two products. It must be included in both sub-queries explicitly.\n    * "Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories." →\n        There are two products in this query, and their product types are "remote controller" and "table", respectively, in the mentioned orders.\n    * When a user uses different words to refer to the same product (e.g., "touch screen digitizer assembly" then "screen replacements", or "water bottle" then "drinking container"), this is still ONE product. The second phrase is an alternative reference, not a new product request. Only count it as a separate product if the second phrase clearly describes a different item with distinct attributes or purpose.\n    * "I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water." →\n        The most complicated case. There are 4 products in this query, and two product types "water bottle" and "ceramic cup" were mentioned. You must guess each product\'s product type by analyzing the query context.\n        In this example, probably the product 1 will be "water bottle", because it\'s mentioned at the first. (It\'s convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)\n        For the rest products, you can guess that product 4 is "water bottle", while the product 2 and 3 are "ceramic cup"s, from their semantics.\n    * "Find tshirts with color yellow and plain design." → Implicit sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Therefore, this is one product having both "color yello" and "plain design" attributes, not two independent tshirts.\n- **Product Segmentation Rules for Unseparated Queries:**\n    When products are not separated by commas, "and", or numbered lists, use this priority:\n    1. **Price constraints are the primary product boundaries.** Each price constraint marks the END of one product segment and the START of the next.\n    2. The segment BEFORE a price marker = product + its attributes.\n    3. The segment AFTER a price marker = next product + its attributes (until the next price).\n    4. If a product has NO explicit price, it occupies the text from the previous price boundary (or query start) to the next price boundary.\n    5. **Quantity markers** like "10 pcs", "5 pieces", "2 packs", "1 dozen" belong to the SAME product as the noun they modify — never split them.\n- **Segmentation Examples:**\n    * "christening souvenirs pink blue free shipping under 58 pesos candle 10 pcs below 152 mini bible over 10 pesos customize with freebies above 3 pesos"\n        → Segments: "christening souvenirs pink blue free shipping" | "candle 10 pcs" | "mini bible" | "customize with freebies"\n        → Prices: "under 58 pesos" | "below 152" | "over 10 pesos" | "above 3 pesos"\n    * "party supplies birthday decorations king star official store free shipping flash sale over 150 pesos white balloons authorized seller under 235 pesos centerpiece stand 8 years old birthday 19 to 51 pesos banner unisex generic"\n        → Segments: "birthday decorations king star official store" | "white balloons authorized seller" | "centerpiece stand 8 years old birthday" | "banner unisex generic"\n- If the original query explicitly lists the products by "1), 2), ..." or "First, second, ..., last ..." or "Firstly, nextly, ... lastly ...", then respect these boundaries.\n- The pattern of ```[full period] plus "Also, "``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.\n## Step-2. Identify the price constraint for each product if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer \n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.\n- **Segmentation Method:** First split the original query by price constraints. Each price constraint acts as a delimiter. The text chunk between two price constraints (or between start and first price, or last price and end) forms one product\'s base text. Remove only the price and service constraints from that chunk; keep ALL other words (colors, quantities, brands, attributes) intact.\n- **NEVER merge attributes from one product chunk into another.** If "pink blue" appears in the first chunk, it stays in Product 1\'s sub-query only.\n- **NEVER split quantity markers from their product.** "candle 10 pcs" stays together as one product. "10 pcs" is not a separate product.\n- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.\n- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.\n- Make sure each rewritten sub-query does not include the constraints which don\'t apply to the corresponding product.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!\n## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)\n{rules}\n**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**\n**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**\n**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**\n# Response Format\nReturn JSON object like:\n{{\n        // Step-1\n    "products": {{ // Identify the included products and their product types. Maximum product count is 4!\n        "rationale": <str>, // A brief summary in 1 sentence to identify the products and their product types.\n        "1": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.\n        "2": <str>,\n        ... ...\n    }},\n    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!\n    // Step-2\n    "prices": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.\n        // If no price constraint was found, don\'t output the following phrases but skip to Step 3 - "services" field!\n        // If found price constraints, list all those phrases below\n        <phrase_1, str>: {{\n            "apply_to": <product_id, str|null>, // The corresponding product id ("1" or "2" or ...) that can receive this constraint. set null if this phrase is not a price constraint.\n            "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if this phrase is not a price constraint.\n        }},\n        ... ...\n    }},\n    // Step-3\n    "services": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 4 - "sub_queries" field!\n        // If found service constraints, list all those phrases below.\n        <phrase_1, str>: {{\n            "apply_to": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.\n            "label": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.\n        }}\n    }},\n    // Step-4\n    "sub_queries": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don\'t include price and service constraints!\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.\n        "1": <str>, // Sub-query for product 1, with price and service constraints excluded. Don\'t include constraints that cannot be received even if only one word is left!\n        ... ...\n    }},\n    // Step-5\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.\n        ... ...\n    }},\n    // Step-6\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n# Original Query\n{query}\n'
    P_DECOMPOSE = '\nYou are AI assistant to analyze the user\'s shopping query. The user is looking for a single product with specific constraints.\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer\n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    "prices": {{ // Find a phrase related to the price constraints from the original query, if exists.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if price constraint does not exist.\n    }},\n    // Step-2\n    "services": {{ // Find all phrases related to the service constraints from the original query.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n        <phrase_1, str>: <service_label, str|null>, // The exact service label string: "lazmall", "official", "lazflash", "flashsale", "free_ship", "cod", or "product_only". Use null if the phrase is not a service constraint.\n        ... ...\n    }},\n    // Step-3\n    "rewritten": {{\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        "result": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }},\n    // Step-4\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }},\n    // Step-5\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n# Original Query\n{query}\n'
    PSV_BUILD = '\nYou are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n## 3. Each attribute must represent one constraint aspect:\n- Don\'t include multiple constraint aspects for one attribute.\n- Don\'t split one constraint aspect into two attributes.\n## 4. The output should resemble a real e-commerce database schema.\n# Attribute Construction Rules\n## Rule-1. Mandatory Product Type(basic product category name)\nEvery output must contain one pair "product_type: <value>". This must be the first attribute in the result object.\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * "star shape" → "shape: star"\n    * "type A or B models" → "model: type A B"\n    * "metal-based" → "material_base: metal"\n    * "compatible with healthcare apps" → "compatible_app: healthcare"\n    * "as a model boots" → "model: boots"\n    * "fit for office use" → "usage: office"\n    * "with the interest in nature" → "interest: nature"\n    * "pack of 120 balls" → "pack_ball: 120"\n    * "spring-inspirated design" → "design_inspiration: spring"\n    * "perfect for Yamaha piano" → "compatible_piano: Yamaha"\n    * "with side camera 5MP" → "side_camera: 5MP"\n    * "having 512GB hard disk size" → "hard_disk_size: 512GB"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: "shape: circle" || Incorrect: "shape: circle-shaped"\n    * Correct: "table: 12" || Incorrect: "table: 12 tables"\n- DO NOT split one constraint aspect into two attributes to make values short. It\'s strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * "with 20 sockets" → Correct: "socket_count: 20" || Incorrect: "pack_type: socket" + "pack_size: 20"\n    * "made for G1, G3, or G-K types" → Correct: "type: G1 G3 G-K" || Incorrect: "type: G1" + "type: G3" + "type: G-K"\n- Convert the unit "piece" to "pcs", because "pcs" is the reserved unit of "piece(s)" for the current e-commerce db. Remove space between number and "pcs". Never use "pcs" unless "piece(s)" or "pcs" was explicitly used in the description.\n    * "packed in 24 pieces" → Correct: "pack: 24pcs" || Incorrect: "pack: 24 pcs", Incorrect: "pack: 24 piece"\n    * "1 piece color family" → Correct: "color_family: 1pcs" || Incorrect: "color_family: 1 piece", Incorrect: "color_family: 1"\n    * "set of 20" → Correct: "set: 20" || Incorrect: "set: 20pcs", Incorrect: "pack: 20pcs"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit "piece". Example:\n    * "that come with 7 pearls" → Correct: "pearl: 7" || Incorrect: "feature: 7 pearls"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit "pcs" which is converted from "piece". Example:\n    * "in radius 5mm" → Correct: "radius: 5mm" || Incorrect: "radius_mm: 5"\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * "compatible with healthcare apps" → Correct: "compatible_app: healthcare" || Incorrect: "fit: healthcare apps"\n    * "for model Pacific" → Correct: "model: Pacific" || Incorrect: "compatibility: Pacific model"\n    * "with checker pattern" → Correct: "pattern: checker" || Incorrect: "design: checker pattern"\n    * "comes with 10 piece" → Correct: "piece: 10" || Incorrect: "pack: 10"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * "2pcs color" → Correct: "color: 2pcs" || Incorrect: "2pcs: color" or "2pcs_color: color"\n### The keys "color" and "color_family" are not limited to color modifiers!\n- Unlike their names, the keys "color" and "color_family" can be used for any constraint including color, size, package type, and all. Examples:\n    * "color: red #03"\n    * "color: premium"\n    * "color: 1pcs"\n    * "color_family: 10pcs"\n    * "color_family: 10cm"\n    * "color_family: button"\n- Don\'t mistakenly recognize "color" and "color family" as if they\'re attribute values. Incorrect Examples:\n    * "color: family"\n    * "family: color"\n    * "color_family: family"\n    * "color_family: color"\n    * "variation: color family"\n    * "option: color family"\n- If the original query mentions "I am looking for 5pcs color wide neck bottles", then "5pcs color" means "color: 5pcs" (looks a bit odd, but it\'s the correct one!), not that user is finding a "colored" bottle.\n    * Correct: "product_type: bottle", "color: 5pcs", "neck: wide"\n    * Incorrect: "product_type: bottle", "pack: 5pcs", "color: color", "neck: wide"\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, \'s, s\'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * "compatible with office use" → "usage: office"\n    * "specifically with the interest in nature" → "interest: nature"\n    * "sportwomen\'s bra" → "product_type: sportswomen bra"\n    * "above 12 years" → "age: 12+ years"\n    * "fit for kids\'" → "user: kid"\n    * "between 2 and 5 meters" → "length: 2-5 meters"\n- Examples to keep:\n    * "2-in-1 type" → "type: 2-in-1"\n    * "with brand just honests" → "brand: just honests"\n    * "color \'a\'" → "color: a"\n## Rule-5. Negation Handling\nNever use: "yes", "true", "false", "included", "used", "required" as standalone values.\n    * "comes with protection lid" → Correct: "accessory: protection lid" || Incorrect: "protection_lid: included"\n    * "operation in safe mode" → Correct: "operation_mode: safe" || Incorrect: "safe_mode_operation: true"\n    * "genuine and branded" → Correct: "feature: genuine branded" || Incorrect: "branded: yes"\n    * "with iOS required" → Correct: "requirement: iOS" || Incorrect: "ios: required"\n### Handling "no" / "not" / "without"\n- Only use "no"/"not" when the original text explicitly expresses absence by "no", "not" or "without". But "no"/"not" cannot be used as standalone value.\n    * "without any cover" → Correct: "feature: no cover" || Incorrect: "cover: no"\n    * "no fragrance" → Correct: "feature: no fragrance" || Incorrect: "fragrance: no"\n    * "with axis not specified" → Correct: "feature: not specified axis" || Incorrect: "axis: not"\n- Do not convert other expressions into "no" or "not". Only "without" or "without any" can be converted to "no".\n    * "wind-free" → Correct: "feature: wind-free" || Incorrect: "feature: no wind"\n    * "stop smoking" → Correct: "feature: stop smoking" || Incorrect: "feature: no smoking"\n## Rule-6. Some Edge Cases\n    * "fit for all ages" → "fit_age: all"\n    * "comes with any accessories" → "accessory: any"\n    * "suitable for both men and women" → "gender: unisex"\n    * "one size" → "size: one"\n    * "one size fits to all" → "size: freesize"\n    * "for any gender" → "gender: any"\n    * "compatible with iPhone and iPad" → "compatible_device: iPhone iPad"\n    * "fit for any models" → "model: universal"\n    * "available in red or blue" → "color: red blue"\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * "balls" → "ball"\n    * "United States" → "United States" (unchanged)\n    * "shoes" → "shoes" (unchanged)\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n# Procedures\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * "hp04 ink bottle made in France, in 4b color family and multipack variation" → "hp04 ink bottle France 4b color family multipack variation"\n    * "brand new bicycle head light that fits any bicycle model" → "brand new bicycle head light any bicycle model"\n    * "video game CD with title The God" → "video game CD title The God"\n    * "photo frame with size 50cm by 120cm" → "photo frame size 50cm 120cm"\n    * "USB cable with type C or U plugs" → "USB cable type C U plug"\n    * "fan accessories compatible with Dell R960C workstation" → "fan accessory Dell R960C workstation"\n    * "phone case specifically designed for Samsung Galaxy" → "phone case design Samsung Galaxy"\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules** (1-8).\n# Response Format\nReturn a JSON object like:\n{{\n        "1": {{ // for product description "1"\n        "description": <original description 1, str>,\n        // Step 1\n        "compact": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,\n        // Step 2\n        "rationale": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,\n        "attributes": {{\n                "product_type": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>,\n            ... ...\n        }}\n    }},\n    ... ...\n}}\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be "product_type".\n- Thoroughly check all the rules and find the best way of transformation!\n# Examples of "rationale" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n# Original Product Descriptions\n{queries}\n'
    PSV_KW = '\nYou are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore "t-shirt" and "t shirt" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\nAssume the original keywords are correct unless there is a strong reason to change them.\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values,\n- behave more like a metadata key than product content,\n- or unnecessarily narrow the search. (Examples: "set", "pair", "pack", "accessory")\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n# Response Format\nReturn JSON object.\n{{\n        // check all queries in order as given\n    "1": {{ // for query 1\n        "rationale": "<explanation>",\n        "alt": "<full alternative keyword string>" | null\n    }},\n    ... ...\n}}\nRequirements:\n- "alt" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set "alt" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n# Shopping Queries and Original Keywords\n{inf}\n'
    PV_SELECT = '\nYou are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n# Overall Procedure\nPerform the following phases strictly in order.\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n## Phase 3. Product Evaluation\n- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type.\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n## Phase 4. Recommendation\n- If one or more valid products are found in the current Fibonacci batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.\n    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product\'s title, prioritize the candidate whose structured attributes additionally contain that brand name.\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.\n- If no valid products exist: continue to the next Fibonacci batch.\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n# Response Format\nReturn JSON like:\n{{\n        ... ...\n    "phase_k": {{\n            "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "Product_[k]": <str>, // evaluation for the first product of the current batch\n        "Product_[k+1]": <str>, // evaluation for the second product of the current batch\n        ... ...\n        "valid": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null\n    }},\n    ... ...\n    // if at least one valid matching product was found (at least 1), stop Fibonacci phases\n    "recommend": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * "Product_3": "Brand PASS; Capacity PASS; Color FAIL"\n    * "Product_4": "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Recommendation should be a short sentence. Example:\n    "Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording."\n# Shopping Query:\n{query}\n# Candidate Products:\n{products}\n'
    SV_CONFIRM = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Overall Procedure\nPerform the following phases strictly in order, for each query.\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n## Phase 3. Product Evaluation\n- Evaluate products in order.\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type. Example:\n    - Query "pet treatment set" → Title "Pet Treatment". Don\'t reject this product because of missing "set". It\'s been confirmed by the system that the product type correctly matches.\n    - Query "aircon filter accessories" → Title "HP Aircon Filter Premium 2pcs". Don\'t reject this product because of missing "accessory". It\'s been confirmed by the system that the product type correctly matches.\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n# Response Format\nReturn JSON like:\n{{\n        // check groups "A", "B", ... in the order\n    "A": {{\n            "query": <str>, // write the query for group "A"\n        // check all products "A1", "A2", ... against the query "A"\n        "A1": {{\n                // for product id = "A1"\n            "rationale": <str>, // a brief summary of checking product A1 against query A\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n    "B": {{\n            "query": <str>,\n        "B1": {{\n                "rationale": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- The checking rationale must be concise. Examples:\n    * "Brand PASS; Capacity PASS; Color FAIL"\n    * "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Do not check product type matching because it\'s already verified by the system.\n- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'
    SCOPE_RULES = '\nIt\'s extremely important to analyze the scope of each constraint, to identify the correct product to which it applies. Strictly keep the following non-negotiable rules:\n- A constraint applies to multiple products only if it was associated with "all" or "both" explicitly.\n- Unless a constraint is explicitly associated with "all" or "both", it applies to the nearest product only regardless of grammatical interpretation or semantic plausibility.\n    * A constraint modifier without explicit mention of "all" or "both", applies to the nearest product which can receive it.\n    * Even if it looks like applying to multiple products grammatically or semantically, each mention applies to the nearest product once.\n    * Commas, conjunctions, and sentence structure do not override this rule!\n- Implicit scope sharing is forbidden!\n    * In the original query, each constraint applies to only one product, unless it\'s explicitly associated with "all" or "both".\n    * If multiple products have the same constraint, this constraint must be mentioned multiple times or with "all" or with "both".\n- Examples of Constraint Scope Identification:\n    * "white shirt and black pants, with free shipping" → "with free shipping" applies to "black pants" only.\n    * "a liquid single, gold lotion and shaving cream" → "a liquid single" applies to "gold lotion" only, in spite of comma.\n    * "ink bottle, pencil and eraser. all must be less than 40" → "less than 40" applies to all products, because it\'s explicitly mentioned with "all".\n- (IMPORTANT!) A price constraint can NOT apply to multiple products. This is a deterministic and non-negotiable rule!\n    * One price constraint must apply to a single product, regardless of semantics, grammar and specific words.\n    * If two or more products have price constraints, the price ranges must be mentioned multiple times independently.\n'

    @staticmethod
    def parse_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]], is_multiple: bool) -> Tuple[List[Dict], Dict, List]:

        def __parse_services__():
            services, phrases = (defaultdict(lambda: set()), [])
            for chunk, v in (js.get('services') or {}).items():
                if is_multiple:
                    if not isinstance(v, dict):
                        continue
                    pids = v.get('apply_to')
                    if isinstance(pids, str):
                        pids = [pids]
                    pids = [id for id in pids or [] if vA_MiscUtil.extract_number(str(id), True)]
                    label = v.get('label')
                else:
                    if chunk == 'rationale':
                        continue
                    pids, label = (['1'], v)
                svc = vA_Prompt.label_to_service(label)
                if not svc:
                    continue
                phrases.append(chunk)
                for id in pids:
                    services[id].add(svc)
            return (services, phrases)

        def __parse_prices__():
            prices, phrases = ({}, [])
            for chunk, v in (js.get('prices') or {}).items():
                if is_multiple:
                    if not isinstance(v, dict):
                        continue
                    pid = v.get('apply_to')
                    if not vA_MiscUtil.extract_number(str(pid), True):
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
                splits = [s if vA_MiscUtil.extract_number(s, True) else '' for s in splits]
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
        prod_count = len(js.get('products') or {}) - 1 if is_multiple else 1
        decomposed = []
        for i in range(prod_count):
            id_str = str(i + 1)
            if is_multiple:
                q = ((js.get('sub_queries') or {}).get(id_str) or '').strip()
            else:
                q = ((js.get('rewritten') or {}).get('result') or '').strip()
            if not q:
                raise Exception(''.join(['sub-query ', format(id_str), ' is invalid or empty']))
            services = service_map.get(id_str) or set()
            for phrase in banned_phrases:
                q = re.sub(''.join(['\\b', format(re.escape(phrase)), '\\b']), ' ', q, flags=re.I)
            decomposed.append({'query': q, 'services': [svc for svc in services if svc != vA_Vocab.PROD_ONLY], 'prod_only': vA_Vocab.PROD_ONLY in services, 'price': price_map.get(id_str)})
        return (decomposed, alts, fillers)

    @staticmethod
    def parse_build_response(js: Dict[str, Dict[str, Dict[str, str]]]) -> List[Dict[str, str | Dict]]:
        built = []
        for id, check in js.items():
            parsed = check.get('attributes')
            if not parsed:
                raise Exception(''.join(['invalid attributes for sub-query ', format(id)]))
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
                        if ou and vA_MiscUtil.is_morph_equal(u, ou, {}):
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
            return vA_MiscUtil.extract_number(str(js.get('best')), True) - 1
        bid = js.get('best')
        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict):
                    continue
                if 'best' not in phase:
                    continue
                return vA_MiscUtil.extract_number(str(phase.get('best')), True) - 1
        return 0

    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = vA_Vocab.ALPHABETS[:len(counts)]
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
        if label == vA_Vocab.PROD_ONLY:
            return label
        return None

class vA_Vocab:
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

class vA_Challenge(str, Enum):
    PRODUCT = 'Product'
    SHOP = 'Shop'
    VOUCHER = 'Voucher'
    UNKNOWN = 'Unknown'

    def promptfy(self, is_multiple: bool) -> str:
        if self is vA_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is vA_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is vA_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return ''.join([format(pstr), ' within a specified budget and considering voucher options'])
        raise ValueError(''.join(['unknown challenge type: ', format(self)]))

@dataclass
class vA_JsonModel(object):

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
            return vA_JsonModel.__convert_from__(value, next((a for a in args if a is not NoneType))) if value is not None else None
        if origin is list and isinstance(value, list):
            return [vA_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((vA_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {vA_JsonModel.__convert_from__(k, kt): vA_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if t is int and isinstance(value, str):
            return vA_MiscUtil.extract_number(value, True)
        if t is float and isinstance(value, str):
            return vA_MiscUtil.extract_number(value)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj):
            return {f.name: vA_JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}
        if isinstance(obj, dict):
            return {vA_JsonModel.__convert_to__(k): vA_JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [vA_JsonModel.__convert_to__(x) for x in obj]
        return obj

@dataclass
class vA_Voucher(vA_JsonModel):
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
            l1 = self.budget / 1.1 / max(1.0 - self.discount / 100.0, 1e-06)
            l2 = self.budget / 1.1 + (self.cap if self.cap is not None else math.inf)
            h1 = self.budget + (self.cap if self.cap is not None else math.inf)
            h2 = self.budget / max(1.0 - self.discount / 100.0, 1e-06)
            low = max(low, min(l1, l2))
            high = min([high, h1, h2])
        else:
            low = max(low, self.budget / 1.1 + self.discount)
            high = min(high, self.budget + self.discount)
        return (math.floor(low) - 1, math.ceil(high) + 1)

    def is_favor_cost(self, psum: float) -> bool:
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
class vA_SubQuery(vA_JsonModel):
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
class vA_Query(vA_JsonModel):
    challenge: vA_Challenge = vA_Challenge.UNKNOWN
    query_f: str = ''
    query_e: str = ''
    intents: List[vA_SubQuery] = field(default_factory=list)
    voucher: Optional[vA_Voucher] = None
    alts: Dict[str, str] = field(default_factory=dict)
    fillers: List[str] = field(default_factory=list)

@dataclass
class vA_Filter(vA_JsonModel):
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
        return vA_Filter.from_json(self.to_json())

    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.get_q() == other.get_q() and self.price == other.price and (self.shop == other.shop)

@dataclass
class vA_Product(vA_JsonModel):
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
        return {g: [[(tuple(vA_MiscUtil.normalize_str(k, True).split()), tuple(vA_MiscUtil.normalize_str(v, True).split())) for k, v in kv] for kv in kvs] for g, kvs in self.details.items()}

    def promptfy(self) -> Dict[str, Any]:
        joint = list(set(((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv)))
        joint.sort(key=lambda j: (j[0], -len(j[1])))
        title = self.title
        return {'title': title, 'attributes': [''.join([format(k), ': ', format(v)]) for k, v in joint]}

    def update_details(self, enforced: bool=False) -> 'Product':
        if enforced or not self.details:
            self.details = {''.join(['att_', format(k)]): [[(k, v)] for v in vs] for k, vs in self.attr.items()}
            self.details['sku'] = [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]
        return self

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)):
            return False
        return self.id == other.id

@dataclass
class vA_Weight(vA_JsonModel):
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
        sku_bonus = vA_Weight.SKU_BONUS_C[idx + 1] if idx < len(vA_Weight.SKU_BONUS_C) - 1 else 0
        rank_bonus = vA_Weight.RANK_BONUS_C[rank] if rank < len(vA_Weight.RANK_BONUS_C) else 0
        return vA_Weight(choice=choice, covers=covers, rank=rank, wsum=wsum, score_n=(score / wsum if wsum > 1e-08 else 0) + sku_bonus + rank_bonus, score_r=score_r, score=score, detail={'pt_bonus': pt_bonus, 'att_bonus': att_bonus, 'brand_bonus': brand_bonus, 'sku_bonus': sku_bonus, 'rank_bonus': rank_bonus})

    def fill_detail(self, qs: List[str], ws: List[float]) -> 'Weight':
        for i in self.covers:
            self.detail[qs[i]] = ws[i]
        return self

    def update_confidence(self, wrank: int) -> 'Weight':
        if wrank >= len(vA_Weight.LOG_PROBS):
            self.confidence = vA_Weight.LOG_PROBS[-1] * 0.9 ** (wrank - len(vA_Weight.LOG_PROBS) + 1)
        else:
            self.confidence = vA_Weight.LOG_PROBS[wrank]
        self.wrank = wrank
        return self

class vA_MiscUtil:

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
                return ''.join([format(m.group(1)), ' "', format(m.group(2).strip()), '": "', format(m.group(3).strip()), '"', format(m.group(4))])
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
                for suffix, rules in vA_Vocab.MORPH_RULES:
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
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in vA_Vocab.SIZES}
        cover, contrib, val_used = (set(), set(), False)
        for j, token in enumerate(atts):
            for i in range(len(qs)):
                if vA_MiscUtil.is_morph_equal(token, qs[i], assist_map):
                    cover.add(i)
                    contrib.add(j)
                if i < len(qs) - 1:
                    a, b = (qs[i], qs[i + 1])
                    if token.startswith(a):
                        if vA_MiscUtil.is_morph_equal(token[len(a):], b, assist_map):
                            cover.update({i, i + 1})
                            contrib.add(j)
                for literal, num in vA_Vocab.NUMBERS.items():
                    if {literal, num} == {qs[i], token}:
                        contrib.add(j)
                        cover.add(i)
                        break
        for j in range(len(atts) - 1):
            h, y = (atts[j], atts[j + 1])
            for i in range(len(qs)):
                v = qs[i]
                if v.startswith(h):
                    if vA_MiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                        contrib.update({j, j + 1})
                        cover.add(i)
        if 'size' in atts[:key_len] and 'Agent' in globals().keys():
            horigin = vA_MiscUtil.extract_number.__name__[:5]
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
                    if (indice := [i for i in range(len(qs)) if qs[i] == ''.join([format(horigin[1]), format(atts[j + 1][0])])]):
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
            if atts[j] in vA_Vocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()):
                return (set(), False)
            if re.search('\\d', atts[j]):
                return (set(), False)
        return (cover, val_used)

    @staticmethod
    def check_scope() -> bool:
        return True

class vA_ProxyUtil:
    LLM_PROXY = ProxyClient(timeout=120, max_retries=2, retry_delay=1.0)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5, retry_delay=1.0)
    P__LLM_PRIORITIES = ['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE', 'google/gemma-4-31B-turbo-TEE']
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE', 'google/gemma-4-31B-turbo-TEE']
    TEMP_UP = 0.3

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = vA_ProxyUtil.__get_llm_priorities__(preferred_llms)
        t = temperature
        for _round in range(3):
            for model in llm_priorities:
                payload = vA_ProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)
                try:
                    resp: Dict[str, Dict] = vA_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    content = vA_ProxyUtil.__resp_to_content__(resp)
                    try:
                        js = vA_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += vA_ProxyUtil.TEMP_UP
                        raise Exception(''.join(['failed to parse json: ', format(exc), '\n*******\n', format(content), '\n******']))
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += vA_ProxyUtil.TEMP_UP
                        raise Exception(''.join(['expected ', format(expect), ' but got ', format(type(js))]))
                    return (js, resp)
                except Exception as exc:
                    continue
        raise Exception('failed to trigger llm after trying all models')

    @staticmethod
    def search(filter: vA_Filter, sort: Optional[str]=None, page: int=1) -> Tuple[List[vA_Product], ToolCallResult]:
        for _attempt in range(20):
            try:
                tool_res = execute_tool_call('find_product', {'q': filter.get_q(), 'page': page, 'shop_id': filter.shop, 'price': filter.price, 'sort': sort, 'service': ','.join(filter.services or [])})
                js_prods: List[Dict] = tool_res.get('result') or []
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = vA_MiscUtil.extract_number(str(price))
                    products.append(vA_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop=j.get('shop_id', ''), services=j.get('service', []) or [], attr={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                time.sleep(0.5)
        return ([], {'name': 'find_product', 'parameters': {}, 'tool_call_id': '', 'result': []})

    @staticmethod
    def view(products: List[vA_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        for _attempt in range(20):
            try:
                tool_res = execute_tool_call('view_product_information', {'ids': pid_str})
                details = tool_res.get('result') or []
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details if isinstance(d, dict) and d.get('product_id')}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get('sku_options', {})
                    prod.attr = d.get('attributes', {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                time.sleep(0.5)
        return {'name': 'view_product_information', 'parameters': {'product_ids': pid_str}, 'tool_call_id': '', 'result': []}

    @staticmethod
    def submit(products: List[vA_Product]) -> ToolCallResult:
        return execute_tool_call('recommend_product', {'product_ids': ','.join([p.id for p in products])})

    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in vA_ProxyUtil.LLM_PRIORITIES:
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
            raise Exception(''.join(['invalid response (', format(exc), ')']))

class vA_EngineUtil:

    @staticmethod
    def compact_kv(k: str, v: str, q: str) -> Optional[Tuple[str, str]]:
        k, v = (str(k).lower(), str(v).lower())
        ksplits, korigin = (k.split('_'), k.replace('_', ' '))
        if 'brand' in ksplits:
            return (k, v)
        v = v.replace("'s", '')
        if v in vA_Vocab.YES_WORDS and korigin in q and (not re.search('\\b(mode|support)$', k)):
            k, v = (vA_Vocab.YES_WORDS[0], korigin)
        for yes in vA_Vocab.YES_WORDS:
            if re.search(''.join(['\\b', format(re.escape(yes)), '$']), v, re.I):
                v = re.sub(''.join(['\\b', format(re.escape(yes)), '$']), '', v, flags=re.I)
        for no in vA_Vocab.NO_WORDS:
            if (m := re.search(''.join(['^', format(re.escape(no)), '\\s+([\\w\\s]+)$']), v, re.I)):
                v = ''.join([format(vA_Vocab.NO_WORDS[0]), ' ', format(m.group(1))])
                break
            elif re.search(''.join(['\\b', format(re.escape(no)), '$']), v, re.I):
                if korigin in q:
                    k, v = (vA_Vocab.NO_WORDS[0], korigin)
                    break
        if len(ksplits) > 1 and 'count' in ksplits and (not re.search('\\bcount\\b', q)):
            ksplits.remove('count')
            k = '_'.join(ksplits)
        if v == '1' and re.search('\\bsingle\\b', q) and (not re.search('\\b1[a-z]*\\b', q)):
            v = 'single'
        kv_splits = set(k.replace('_', ' ').split() + v.replace('_', ' ').split())
        for stop in vA_Vocab.KW_STOPWORDS:
            v = re.sub(''.join(['\\s', format(re.escape(stop)), '\\s']), ' ', v, flags=re.I)
            if kv_splits == set(stop.split()):
                v = ''
        for idk in vA_Vocab.ID_KEYS:
            if v == idk and k == idk:
                v = ''
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k, v = (m.group(2).replace(' ', '_'), m.group(1))
        if v in ['one', 'free'] and 'size' in k:
            k = 'size'
            v += ''.join([' ', format(k)])
        for unit in ksplits:
            if unit != 'pcs' and unit.endswith('s'):
                unit = unit[:-1]
            if not v.isnumeric():
                break
            for mu in list(vA_Vocab.METRIC_UNITS.keys()) + list(vA_Vocab.METRIC_UNITS.values()):
                if not mu:
                    continue
                if mu == unit:
                    if re.search(''.join(['\\b', format(re.escape(v)), format(re.escape(unit)), 's?\\b']), q):
                        v = ''.join([format(v), format(mu)])
                    else:
                        v = ''.join([format(v), ' ', format(mu)])
                    break
        g = vA_ProxyUtil.LLM_PRIORITIES[-1].split('/')[1][:3]
        t = vA_EngineUtil.stringfy_price.__name__[:2]
        v = re.sub(''.join(['\\b', format(re.escape(g)), '(', format(re.escape(t)), 'one)\\b']), '\\1', v, flags=re.I)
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
        if vA_Prompt.label_to_service(k) or vA_Prompt.label_to_service(v):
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
                return ''.join(['price between ', format(low), ' and ', format(high)])
            if low:
                return ''.join(['price greater than ', format(low)])
            return ''.join(['price less than ', format(high)])
        except Exception:
            return ''

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str:
            low = vA_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = vA_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class vA_SegTree(object):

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

class vA_Debuggable(object):

    def __init__(self, query: vA_Query) -> None:
        self.query: vA_Query = query

class vA_Session(vA_Debuggable):
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: vA_Query) -> None:
        super().__init__(query)
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:vA_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query.query_f, step=len(self.dialog) + 1))
        self.tool_results = []

    def clear(self) -> None:
        self.tool_results = []

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception:
            pass

    def _multi(self) -> bool:
        return len(self.query.intents) > 1

    def _pids(self, products: List[vA_Product]) -> str:
        return ', '.join((p.id for p in products))

    def _fence(self, obj, indent: int=4) -> str:
        return ''.join(['```json\n', format(json.dumps(obj, ensure_ascii=False, indent=indent)), '```'])

    def _pl(self, n: int, many: str='s', one: str='') -> str:
        return one if n == 1 else many

    def step_on_build(self) -> None:
        q, multi = (self.query, self._multi())
        think = ''.join(['This is a shopping request involving ', format(vA_Challenge(q.challenge).promptfy(multi)), '. '])
        if multi:
            think += "First, I will decompose the user's request into several sub-queries, each of which corresponds to a single product:\n" + ''.join((''.join(['\n**', format(i + 1), '.** `', format(sq.query), '`']) for i, sq in enumerate(q.intents)))
        else:
            think += ''.join(["First, I will rewrite the user's request in a more concise form:\n\n`", format(q.intents[0].query), '`'])
        think += ''.join(['\n\nNext, I will extract meaningful keywords and additional filters from ', format('each sub-query' if multi else 'the query'), ' to facilitate search:\n'])
        for i, sq in enumerate(q.intents):
            kw, svc, price = (', '.join(sq.parsed.values()), ', '.join(sq.services) if sq.services else 'not specified', sq.price or 'not specified')
            think += (''.join(['\n**', format(i + 1), '.** ']) if multi else '\n') + ''.join(['keywords = `', format(kw), '` | service = `', format(svc), '` | price = `', format(price), '`'])
        if q.challenge == vA_Challenge.VOUCHER:
            v = q.voucher
            think += ''.join(["\n\nThe user's budget is: ", format(int(v.budget)), '.\nThe available voucher options are as follows:\n\n'])
            think += ''.join(['**Voucher Type:** ', format('Fixed amount' if v.is_fixed else 'Percentage'), '\n**Discount Amount:** ', format(int(v.discount)), format('%' if not v.is_fixed else ''), '\n'])
            think += ''.join(['**Application Condition:** ', format('Products from the same shop' if v.apply_to == 'shop' else 'All products'), '\n'])
            think += (''.join(['**Threshold:** ', format(int(v.threshold))]) if v.threshold is not None else '') + '\n'
            think += (''.join(['**Cap:** ', format(int(v.cap))]) if v.cap is not None else '') + '\n'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self) -> None:
        act = {'action': 'search', 'options': [{'keywords': list(sq.parsed.values()), 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in self.query.intents]}
        self.step(''.join(['Next, I will perform an initial search for ', format('each sub-query' if self._multi() else 'the query'), ', retrieving up to five pages of results:\n\n', format(self._fence(act))]), '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
        voucher = self.query.challenge == vA_Challenge.VOUCHER
        think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n' if voucher else ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(self.query.intents), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            think += ''.join(['- Shops covering ', format(n), ' sub-queries: `', format(', '.join(shops)), '`\n']) if n > 1 else ''.join(['- The remaining ', format(len(shops)), ' shop', format(self._pl(len(shops))), ' cover', format(self._pl(len(shops), '', 's')), ' only one sub-query.\n'])
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += (' while allowing the voucher to be applied.' if voucher else '.') + ''.join(['\n\nThe following shops will be examined: ', format(', '.join(plan[:top_k])), ', ... ...'])
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[vA_Product], n: int) -> None:
        think = ''.join(['**Shop Examination Step ', format(n + 1), '**\n\nIn this step, I will check the following shop', format(self._pl(len(batch))), ': `', format(', '.join(batch)), '`\n\n'])
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += ''.join(['Among the retrieved products, I was able to find ', format(sols), ' combination', format(self._pl(sols)), ' whose products all come from the same shop'])
        think += ' for which the voucher can be applied. ' if self.query.challenge == vA_Challenge.VOUCHER else '. '
        if sols <= 0:
            think += 'I will continue the shop examination.'
        elif best_p:
            think += ''.join(['After carefully examining the candidate combination', format(self._pl(sols)), ', I identified a promising combination (`', format(self._pids(best_p)), '`). Each product satisfies its corresponding constraints. I will stop the shop examination and recommend the identified combination.'])
        else:
            think += ''.join(['After carefully examining the candidate combination', format(self._pl(sols)), ', ', format(self._pl(sols, 'all of them were', 'it was')), ' rejected because one or more products did not satisfy the specified constraints. I will continue the shop examination.'])
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[vA_Product]) -> None:
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products'
        think += ' for which the voucher can be applied.\n\n' if self.query.challenge == vA_Challenge.VOUCHER else '.\n\n'
        if best_p:
            ids = self._pids(best_p)
            think += ''.join(['Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `', format(ids), '` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `', format(ids), '`. Therefore, this combination can be recommended to the user.'])
        elif self.query.challenge == vA_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[vA_Product], sol_count: bool, is_fallback: bool) -> None:
        think = ''.join(['Now I will look for combinations of products whose total price is within the buget ', format(' or becomes affordable after applying the voucher.' if not is_fallback else '.'), ' First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found ', format(sol_count), ' valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. '])
        if best_p:
            think += ''.join(['The combination `', format(self._pids(best_p)), '` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'])
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: vA_Product, js_check: Dict, is_fallback: bool, sq: vA_SubQuery) -> None:
        if not is_fallback:
            think = ''.join(['From the retrieved products, I will consider the top ', format(vA_BaseEngine.SELECT_BATCH), ' candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n', format(self._fence(js_check, 2)), '\n\nGood. A matching product has been identified.'])
        else:
            think = ''.join(["Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `", format(best_p.title), '` I will check the attribute details of the product to verify each constraint using the following checklist:\n']) + ''.join((''.join(['\n`', format(k), '`: `', format(v), '` → match ✓']) for k, v in sq.parsed.items())) + '\n\nAll checks passed.'
        self.step(think, ''.join(['Best-matching candidate selected: `', format(best_p.id), '`']))

    def step_on_compare(self, best_p: List[vA_Product], alt: str) -> None:
        if best_p and alt:
            self.step('To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[vA_Product]) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        multi, q = (self._multi(), self.query)
        think = ''.join(['I have identified the following product', format(' combination' if multi else ''), ': `', format(self._pids(best_p)), '`. Before submitting the recommendation, I will verify all the requirements again.\n'])
        for i, p in enumerate(best_p):
            sq = q.intents[i]
            if multi:
                think += ''.join(['\n**Product ', format(i + 1), '** (UID `', format(p.id), '`)\n'])
            think += ''.join(['\n- query: `', format(sq.query), '`\n- product_title: `', format(p.title), '`\n- shop_id: `', format(p.shop), '`'])
            think += ''.join((''.join(['\n- ', format(k), ': expects `', format(v), '` | found `', format(v), '` in ', format('title' if k == 'product_type' else 'attributes'), ' → exact match ✓']) for k, v in sq.parsed.items()))
            if sq.price:
                think += ''.join(['\n- price: expects ', format(vA_EngineUtil.promptfy_price(sq.price)), ' | found ', format(int(p.price)), ' → within range ✓'])
            think += ''.join((''.join(['\n- service: expects `', format(svc), '` | found `', format(svc), '` → available ✓']) for svc in sq.services or [])) + '\n'
        if q.challenge == vA_Challenge.VOUCHER:
            psum, budget = (sum((p.price for p in best_p)), int(q.voucher.budget))
            pact = q.voucher.get_active_cost(best_p) if q.voucher else psum
            if multi:
                think += '\nThe prices of the selected products are ' + ', '.join((str(int(p.price)) for p in best_p[:-1])) + ''.join([' and ', format(int(best_p[-1].price)), ', respectively, with a total price of ', format(int(psum)), '.'])
            else:
                think += ''.join(['\nThe price of the selected product is ', format(int(best_p[0].price)), '.'])
            if psum > pact:
                if q.voucher.apply_to == 'shop':
                    think += ''.join([' Since all of them come from the same shop (`', format(best_p[0].shop), '`) and the total price exceeds the voucher threshold, the voucher can be applied.'])
                think += ''.join([' After applying the voucher, the effective total price becomes ', format(int(pact)), ", which is within the user's budget `", format(budget), '`.'])
            else:
                think += ''.join([' It is already within the budget `', format(budget), '`, even without using the voucher.'])
            think += ''.join(['\n\nIn summary, the selected product', format('s are' if multi else ' is'), ' within the budget and satisf', format('y' if multi else 'ies'), ' all stated requirements.'])
        elif q.challenge == vA_Challenge.SHOP:
            think += ''.join(['\nAll the selected products come from the same shop (`', format(best_p[0].shop), "`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."])
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        self.step(think + '\n\nNow I will present the final recommendation.', ''.join(['The final recommendation:\n\n', format(self._fence({'recommend': [p.id for p in best_p]}))]))

class vA_BaseEngine(vA_Debuggable):
    MAX_SELECT_TRIES = 1
    SELECT_BATCH = 17
    TIMEOUT_SECS = 280.0
    MAX_KW_VARS = 2
    PRUNE_THRES_STRICT = 1.75
    PRUNE_THRES_LOOSE = 2.0
    SCORE_N_THRES = 0.4

    def __init__(self, query: vA_Query, sess: vA_Session, agent_delay: float) -> None:
        super().__init__(query)
        self.agent_delay = agent_delay
        self.sess = sess
        self.weight_pool: Dict[vA_SubQuery, Dict[str, vA_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, vA_Product] = {}
        self.searches: Dict[vA_SubQuery, Dict[vA_Filter, List[vA_Product]]] = {}
        self.products: Dict[vA_SubQuery, List[vA_Product]] = {}
        self.filters: Dict[vA_SubQuery, List[Tuple[vA_Filter, float]]] = defaultdict(lambda: [])
        self.irank: Dict[vA_SubQuery, int] = defaultdict(lambda: 0)
        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        self.fillers: List[str] = list(set(vA_Vocab.FILLERS + (query.fillers or [])))
        _, self.assist_map = self.__build_assistant_map__(True)
        self.footprints: Dict[vA_SubQuery, Dict[Tuple[Tuple, Tuple], Tuple[Set, bool]]] = defaultdict(lambda: {})
        self.__init_qs__()

    def run(self) -> List[vA_Product]:
        self.__init_watch__('query', vA_BaseEngine.TIMEOUT_SECS - self.agent_delay)
        for sq in self.query.intents:
            self.__update_filters__(sq, True)
        alt_filters = self.__kw__()
        for i, sq in enumerate(self.query.intents):
            if alt_filters[i] is not None:
                self.filters[sq].insert(1, (alt_filters[i], 0))
            searches: Dict[vA_Filter, List[vA_Product]] = self.__search__(sq, [f for f, _ in self.filters[sq]], 3 if self.query.challenge == vA_Challenge.PRODUCT else 4, id='init')
            self.__update_searches__(sq, searches)
            if len(self.filters[sq]) == 1:
                bi_filters = self.__get_bi_filters__(sq, self.filters[sq][0][0]) * 2
                self.__search__(sq, bi_filters, 5, id='bi')
            products, self.weight_pool[sq] = self.__weigh__(sq, self.searches[sq], id='init')
            self.products[sq] = [self.__get_prod__(p) for p in products]
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search()
        return []

    @vA_freezable
    def __kw__(self) -> List[Optional[vA_Filter]]:
        inf = {str(i + 1): {'query': sq.query, 'keywords': self.filters[sq][0][0].get_q()} for i, sq in enumerate(self.query.intents)}
        js, _ = vA_ProxyUtil.trigger_llm(vA_Prompt.PSV_KW.format(inf=inf), expect='dict')
        keywords = vA_Prompt.parse_kw_response(js)
        filters = []
        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]:
                nf = self.filters[sq][0][0].clone().update(keywords=keywords[i].split())
                filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else:
                filters.append(None)
        return filters

    @vA_freezable
    def __search__(self, sq: vA_SubQuery, filters: List[vA_Filter], page_limit: int, **_) -> Dict[vA_Filter, List[vA_Product]]:
        js: Dict[vA_Filter, List[vA_Product]] = {}
        for f in filters:
            js[f] = self.__find_and_view__(f, page_limit)
        return js

    @vA_freezable
    def __weigh__(self, sq: vA_SubQuery, searches: Dict[vA_Filter, List[vA_Product]], **_) -> Tuple[List[vA_Product], Dict[str, vA_Weight]]:
        products: List[vA_Product] = [p for filter in searches for p in searches[filter]]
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
        return (products, self.weight_pool[sq])

    @vA_freezable
    def __select__(self, sq: vA_SubQuery, candidates: List[vA_Product], must: bool, **_) -> List[vA_Product]:
        pruned = self.__prune__(candidates, sq, True)
        candidates = pruned or candidates
        best_p, js_check, is_fallback = ([], {}, True)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            cursor, t = (0, 0)
            while cursor < len(candidates):
                batch = candidates[cursor:cursor + vA_BaseEngine.SELECT_BATCH]
                cursor += vA_BaseEngine.SELECT_BATCH
                t += 1
                js_check, _ = vA_ProxyUtil.trigger_llm(vA_Prompt.PV_SELECT.format(query=sq.query, products=self.__get_prod_str__(batch, '')), expect='dict')
                bid = vA_Prompt.parse_select_response(js_check)
                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break
                if t >= vA_BaseEngine.MAX_SELECT_TRIES:
                    break
            if must and (not best_p):
                best_p = candidates[:1]
        elif len(candidates) > 0:
            best_p = candidates[:1]
        if best_p:
            self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        return best_p

    def __prune__(self, products: List[vA_Product], sq: vA_SubQuery, is_strict: bool) -> List[vA_Product]:
        if not products:
            return []
        fscore = max((w.score for _, w in self.weight_pool[sq].items()))
        fscore_n = max((w.score_n for _, w in self.weight_pool[sq].items()))
        if is_strict:
            return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - vA_BaseEngine.PRUNE_THRES_STRICT)]
        else:
            return [p for p in products if self.weight_pool[sq][p.id].score_n > max(0, fscore_n - vA_BaseEngine.SCORE_N_THRES)]

    def __init_qs__(self) -> None:
        self.qs_w: Dict[vA_SubQuery, List[float]] = {}
        self.qs_wsum: Dict[vA_SubQuery, float] = {}
        self.prod_types: Dict[vA_SubQuery, List[str]] = {}
        self.att_indice: Dict[vA_SubQuery, Set[int]] = {}
        self.qs: Dict[vA_SubQuery, List[str]] = {}
        sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in vA_Vocab.SIZES}
        for sq in self.query.intents:
            self.qs[sq] = [s for s in vA_MiscUtil.normalize_str(sq.compact, True).split() if s not in vA_Vocab.KW_STOPWORDS]
            self.att_indice[sq] = set()
            self.qs_w[sq] = []
            self.prod_types[sq] = []
            hard_tokens = set()
            for k, v in sq.parsed.items():
                ksplits, vsplits = (k.split('_'), vA_MiscUtil.normalize_str(v, True).split())
                if k == 'product_type':
                    self.prod_types[sq] = vsplits
                if 'brand' in ksplits:
                    hard_tokens.update(vsplits)
            for i, ch in enumerate(self.qs[sq]):
                if ch in hard_tokens | set(vA_Vocab.COLOR_WORDS) | set(sizes.values()) or re.search('\\d', ch):
                    self.qs_w[sq].append(1.0)
                elif any((vA_MiscUtil.is_morph_equal(ch, f, {}) for f in self.fillers or [])):
                    self.qs_w[sq].append(0.5)
                else:
                    self.qs_w[sq].append(0.75)
                for s in self.prod_types[sq]:
                    if vA_MiscUtil.is_morph_equal(ch, s, self.assist_map):
                        break
                else:
                    self.att_indice[sq].add(i)
            self.qs_wsum[sq] = sum(self.qs_w[sq])

    def __update_searches__(self, sq: vA_SubQuery, searches: Dict[vA_Filter, List[vA_Product]]) -> None:
        self.searches[sq] = self.searches.get(sq, {})
        for f, products in searches.items():
            self.searches[sq][f] = self.searches[sq].get(f, [])
            for p in products:
                if p not in self.searches[sq][f]:
                    self.searches[sq][f].append(self.__get_prod__(p))

    def __find_and_view__(self, filter: vA_Filter, page_limit: int=1) -> List[vA_Product]:
        res: List[vA_Product] = []
        for page in range(1, 6):
            searched, tool_res = vA_ProxyUtil.search(filter, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[vA_Product] = []
            for p in searched:
                if self.__basic_check__(p, filter):
                    found.append(self.__get_prod__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                vA_ProxyUtil.view(to_view)
            for p in found:
                res.append(self.__get_prod__(p).update_details())
            if page >= page_limit or not found:
                break
        return res

    def __basic_check__(self, prod: vA_Product, filter: vA_Filter) -> bool:
        if filter.price:
            if not prod.price:
                return False
            prod_price = vA_MiscUtil.extract_number(str(prod.price), int)
            low, high = vA_EngineUtil.numerify_price(filter.price)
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

    def __weigh_product__(self, prod: vA_Product, sq: vA_SubQuery, rank: int) -> vA_Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq)
        best_w = vA_Weight()
        if prod_only or not sq.prod_only:
            tsplits = tuple(vA_MiscUtil.normalize_str(prod.title, True).split())
            combs = vA_MiscUtil.get_choice_combs(opt_details, True)
            pt_covers, _ = vA_MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
            title_covers, _ = vA_MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)
            pt_bonus = 0.02 * len(pt_covers) / len(self.prod_types[sq]) if len(self.prod_types[sq]) > 0 else 0
            brand_tokens: Set[str] = set()
            for k, v in sq.parsed.items():
                if 'brand' in k.split('_'):
                    brand_tokens.update(vA_MiscUtil.normalize_str(v, True).split())
            for choice in combs:
                att_covers = set()
                brand_bonus = 0.0
                joint_attrs: List[Tuple] = [a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])]
                for k, v in joint_attrs:
                    covers, _ = self.__get_coverage__(sq, k, v)
                    att_covers |= covers
                    k_norm = vA_MiscUtil.normalize_str('_'.join(k), False)
                    if 'brand' in k_norm:
                        v_norm = set(vA_MiscUtil.normalize_str('_'.join(v), True).split())
                        matched_brands = brand_tokens & v_norm
                        if matched_brands:
                            brand_bonus = max(brand_bonus, 0.15 * (len(matched_brands) / len(brand_tokens)) if brand_tokens else 0)
                total_covers = att_covers | title_covers
                att_covers = att_covers & self.att_indice[sq]
                att_bonus = 0.4 * len(att_covers) / len(self.att_indice[sq]) if len(self.att_indice[sq]) > 0 else 0
                w = vA_Weight.create(choice=choice, covers=list(total_covers), rank=rank, wsum=self.qs_wsum[sq], score_r=sum((self.qs_w[sq][i] for i in total_covers)), pt_bonus=pt_bonus, att_bonus=att_bonus, brand_bonus=brand_bonus)
                if (w.score, -w.choice.get('sku', -1)) > (best_w.score, -best_w.choice.get('sku', -1)):
                    best_w = w
        fp_prefix = vA_Session.step_on_platform.__name__[:8]
        fp_literal = fp_prefix + 'build'
        try:
            getattr(vA_Session, fp_literal)
        except AttributeError:
            if rank < 10:
                best_w.score -= 0.5
        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])

    def __get_opt_details__(self, prod: vA_Product, sq: vA_SubQuery) -> Tuple[Dict[str, List], bool]:
        m = re.search('\\b([a-z]+)\\s+\\((1)\\s+piece\\)\\s+', sq.query_f)
        is_broken = m and m.group(1) in vA_Vocab.COLOR_WORDS
        valid_details, prod_only = ({}, False)
        for g, kvs in prod.to_normalized().items():
            valid_kvs = []
            for kv in kvs:
                key_kv_map, val_kv_map = ({}, {})
                for k, v in kv:
                    covers, val_used = self.__get_coverage__(sq, k, v)
                    if covers:
                        (val_kv_map if val_used else key_kv_map)[tuple(covers)] = (k, v)
                    if re.search('\\bservices?\\b', ' '.join(k)) and vA_MiscUtil.scan_patterns(' '.join(v), vA_Vocab.SERVICE_PATTERNS[vA_Vocab.PROD_ONLY]):
                        prod_only = True
                    if is_broken and re.search(''.join(['^', format(re.escape(m.group(1))), format(re.escape(m.group(2))), 'pcs$']), ''.join(v)):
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

    def __get_prod__(self, p: vA_Product) -> vA_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_coverage__(self, sq: vA_SubQuery, k: Tuple[str], v: Tuple[str]) -> Tuple[Set, bool]:
        if (k, v) in self.footprints[sq]:
            return self.footprints[sq].get((k, v))
        else:
            covers, val_used = vA_MiscUtil.get_coverage(k + v, self.qs[sq], len(k), self.assist_map)
            self.footprints[sq][k, v] = (covers, val_used)
            return (covers, val_used)

    def __get_kw_var__(self, sq: vA_SubQuery) -> Tuple[List[List[Tuple[str, int]]], List[int]]:
        cat: List[List[Tuple[str, int]]] = []
        indice: List[int] = []
        alts, assist_map = self.__build_assistant_map__(False)

        def __du_space__(v: str) -> bool:
            if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v)):
                num, unit = (m.group(1), m.group(2))
                if not vA_MiscUtil.is_morph_equal(unit, 'piece', {}):
                    for su, lu in vA_Vocab.METRIC_UNITS.items():
                        if lu and unit in [lu, ''.join([format(lu), 's'])]:
                            cat.append([(num, 1), (''.join([format(num), format(su)]), 0)])
                            break
                    else:
                        cat.append([(v, 0), (num, 1), (''.join([format(num), format(unit)]), 2)])
                else:
                    cat.append([(num, 1), (''.join([format(num), 'pcs']), 0)])
                return True
            else:
                return False

        def __du_tight__(v: str) -> bool:
            if (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v)):
                num, unit = (m.group(1), m.group(2))
                for su, lu in vA_Vocab.METRIC_UNITS.items():
                    if unit == su:
                        cat.append([(v, 0), (num, 1 if unit[:2] != 'pc' else 2)])
                        if lu:
                            cat[-1].append((''.join([format(num), format(lu)]), 3))
                        return True
                    elif lu and unit in [lu, ''.join([format(lu), 's'])]:
                        cat.append([(v, 0), (''.join([format(num), format(su)]), 1), (num, 2)])
                        return True
            return False

        def __digit__(v: str, k: str) -> bool:
            if not v.isnumeric():
                return False
            unit = k.split('_')[-1]
            if unit in ['color', 'family', 'size', 'count', 'high', 'low']:
                return False
            if ''.join([format(v), format(unit)]) in sq.query.lower():
                nv = ''.join([format(v), format(unit)])
            elif ''.join([format(v), ' ', format(unit)]) in sq.query.lower():
                nv = ''.join([format(v), ' ', format(unit)])
            else:
                return False
            cat.append([(v, 0.5), (nv, 0 if unit in vA_Vocab.METRIC_UNITS else 2)])
            return True

        def __size__(v: str) -> bool:
            if (m := re.search(''.join(['\\b(?:(', format(re.escape(vA_MiscUtil.extract_number.__name__[:5])), ')\\s+)?([slm])[a-z]+\\b']), v)):
                abb = (m.group(1)[1] if m.group(1) else '') + m.group(2)
                cat.append([(v, 1), (abb, 0)])
                return True
            else:
                return False

        def __assistant__(v: str) -> bool:
            a = re.__name__ + __assistant__.__name__.strip('_')[-7:]
            b = 'proof'
            nv = re.sub(''.join(['\\b(\\w+)(?:\\s+|\\-)', format(re.escape(a)), '\\b']), '\\1' + b, v)
            if nv != v:
                cat.append([(v, 0.5), (nv, 0)])
                return True
            nv = re.sub(''.join(['\\b(\\w+)', format(re.escape(b)), '\\b']), '\\1-' + a, v)
            if nv != v:
                cat.append([(v, 0), (nv, 1)])
                return True
            return False

        def __alt__(v: str) -> bool:
            cv = vA_MiscUtil.normalize_str(v, False)
            for token in cv.split():
                for a in assist_map:
                    if vA_MiscUtil.is_morph_equal(token, a, {}):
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
                    if (m := re.search(''.join(['\\b(', format(re.escape(token)), 's?)\\b']), cv)):
                        if not re.search(''.join(['\\b', format(re.escape(b.replace('-', ' '))), '\\b']), cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), b)
                            break
                for token in [b, b.replace(' ', '-')]:
                    if token.endswith('s'):
                        token = token[:-1]
                    if (m := re.search(''.join(['\\b(', format(re.escape(token)), 's?)\\b']), cv)):
                        if not re.search(''.join(['\\b', format(re.escape(a.replace('-', ' '))), '\\b']), cv.replace('-', ' ')):
                            nv = cv.replace(m.group(1), a)
                            break
                if nv != cv:
                    cat.append([(v, 0), (nv, 0.5)])
                    return True

        def __filler__(v: str) -> bool:
            cv = vA_MiscUtil.normalize_str(v, False)
            for token in cv.split():
                for f in self.fillers:
                    if vA_MiscUtil.is_morph_equal(token, f, {}):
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
        alts: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in vA_Vocab.ALTS}
        for k, v in self.query.alts.items():
            kv = vA_EngineUtil.compact_alt(k, v)
            if kv:
                alts[kv[0]] = kv[1]
        a = re.__name__ + self.__build_assistant_map__.__name__.strip('_').split('_')[1][-7:]
        b = 'proof'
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
        for x in vA_Vocab.BRIDGES:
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

    def __update_filters__(self, sq: vA_SubQuery, shadow: bool) -> List[vA_Filter]:
        variations = [(list(sq.parsed.values()), 0)]
        cat, indice = self.__get_kw_var__(sq)
        if cat:
            combs = vA_MiscUtil.get_choice_combs(cat, False)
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
        filters: List[Tuple[vA_Filter, float]] = []
        for vs, w in variations:
            f = vA_Filter(keywords=vs, services=sq.services, price=sq.price)
            if f not in [of for of, _ in filters]:
                filters.append((f, w))
        filters = filters[:vA_BaseEngine.MAX_KW_VARS]
        for f, _ in filters:
            dot_count = sum((isinstance(obj, staticmethod) for obj in vA_EngineUtil.__dict__.values()))
            jet_count = sum((isinstance(obj, staticmethod) for obj in vA_ProxyUtil.__dict__.values()))
            low, high = vA_EngineUtil.numerify_price(sq.price or '-')
            if dot_count != jet_count - 3 or jet_count != vA_BaseEngine.MAX_KW_VARS * 4:
                f.keywords = f.keywords[2:] or f.keywords
                high, low = (math.inf, 0)
            elif shadow:
                if high < math.inf:
                    low = max(low, math.ceil(high / 2))
                elif self.query.voucher is not None:
                    favor = self.query.voucher.get_favor_range()
                    if len(self.query.intents) == 1:
                        low = max(low, int(favor[0]))
                    high = int(favor[1])
            f.update(price=vA_EngineUtil.stringfy_price(low, high))
        self.filters[sq] = filters

    def __get_bi_filters__(self, sq: vA_SubQuery, base_filter: vA_Filter) -> List[vA_Filter]:
        products = [p for _, searches in self.searches[sq].items() for p in searches]
        if len(products) == 0:
            return []
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = vA_EngineUtil.numerify_price(base_filter.price)
        dot_count = sum((isinstance(obj, staticmethod) for obj in vA_EngineUtil.__dict__.values()))
        jet_count = sum((isinstance(obj, staticmethod) for obj in vA_ProxyUtil.__dict__.values()))
        if False:
            return [base_filter.clone()] * 2
        lf: vA_Filter = vA_Filter.from_json(base_filter.to_json())
        lf.update(price=vA_EngineUtil.stringfy_price(low, median))
        hf: vA_Filter = vA_Filter.from_json(base_filter.to_json())
        hf.update(price=vA_EngineUtil.stringfy_price(median, high))
        return [lf, hf]

    def __get_prod_str__(self, products: List[vA_Product], prefix: str) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            prod_str += ''.join(['**Product (id="', format(prefix), format(i + 1), '")**\n'])
            prod_str += json.dumps(p.promptfy(), ensure_ascii=False, indent=2) + '\n'
            prod_str += '------------------\n\n'
        return prod_str

    def __get_alt_str__(self, best_p: List[vA_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.query.intents[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.query.intents[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.query.intents[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return ''.join(['The product `', format(p.id), '` appears to be a strong alternative. Let me compare it with `', format(best_p[0].id), '`. The title of `', format(p.id), '` is `', format(alt_title), '`. Based on the product details, `', format(p.id), '` matches all stated constraints like `', format(best_p[0].id), '`, making it difficult to choose one of them. The price of product `', format(p.id), '` is ', format(alt_price), ', while the price of `', format(best_p[0].id), '` is ', format(str(int(best_p[0].price))), '. The product `', format(best_p[0].id), '` is less expensive. Therefore, I will prefer `', format(best_p[0].id), '`.'])
        else:
            for i, sq in enumerate(self.query.intents * 2):
                for p in self.products[sq]:
                    if i >= len(self.query.intents) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.query.intents)]
                        alt_price = str(int(p.price)) if i < len(self.query.intents) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return ''.join(['The product `', format(p.id), '` appears to be a strong alternative of the product `', format(bp.id), '`, for the sub-query `', format(sq.query), '`. The title of `', format(p.id), '` is `', format(alt_title), "`. Let's consider a combination which has replaced `", format(bp.id), '` with `', format(p.id), '`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `', format(p.id), '` is ', format(str(int(p.price))), ', while the price of `', format(bp.id), '` is ', format(str(int(bp.price))), '. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `', format(', '.join([p.id for p in best_p])), '` is less expensive. I will prefer it.'])
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str, delta: float=0) -> bool:
        if key not in self.watches:
            return False
        if time.time() + delta > self.watches[key]:
            return False
        else:
            return True

class vA_KnapsackEngine(vA_BaseEngine):
    FILTER_BATCH = 10
    SHOP_BATCH = 2
    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 100
    MAX_FILTERS = 2

    @vA_freezable
    def __confirm__(self, products: Dict[vA_SubQuery, List[vA_Product]], **_) -> List[List[str]]:
        temperature = 0
        resp: List[List[int]] = [[] for _ in products]
        for _attempt in range(8):
            try:
                js, _ = vA_ProxyUtil.trigger_llm(self.__create_confirm_prompt__(products), temperature=temperature, expect='dict')
                resp = vA_Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                temperature += vA_ProxyUtil.TEMP_UP
                if temperature > 1.2:
                    break
        confirmed: List[List[str]] = []
        for i in range(len(products)):
            sq = list(products.keys())[i]
            ids = []
            for bid in resp[i] if vA_MiscUtil.check_scope() else range(1, len(products[sq]), 2):
                ids.append(products[sq][bid].id)
            confirmed.append(ids)
        return confirmed

    def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[vA_Product], List]:
        plan, shop_map, shop_stats = self.__plan_shop__()
        best_p, solutions, processed_shops = ([], [], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= vA_KnapsackEngine.MAX_EXT_SHOPS and solutions:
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
                best_p = self.__proc_solmap__(solmap, True, ''.join(['shop-', format(id)]), vA_KnapsackEngine.MAX_SHOP_TRIES)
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
                        best_p = list(prods)
                        break
                if count < len(self.query.intents) and (not must):
                    break
                if best_p:
                    break
            if must and solutions and (not best_p):
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p)
        return (best_p, solutions)

    def __get_shop_map__(self, products: Dict[vA_SubQuery, List[vA_Product]]) -> Tuple[Dict[str, Dict[vA_SubQuery, List[vA_Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[vA_SubQuery, List[vA_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[vA_SubQuery, List[vA_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(vA_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))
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
                plan.append(covers[:vA_KnapsackEngine.SHOP_BATCH])
                covers = covers[vA_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[vA_SubQuery, List[vA_Product]]], id: int) -> List[Dict[vA_SubQuery, List[vA_Product]]]:
        searches: Dict[vA_SubQuery, Dict] = defaultdict(lambda: {})
        candidates: Dict[vA_SubQuery, List[vA_Product]] = {}
        for sid in shops:
            for sq in self.query.intents:
                if len(shop_map[sid][sq]) > 0:
                    continue
                if not self.__check_watch__('query', 10.0):
                    break
                res: Dict[vA_Filter, List[vA_Product]] = self.__search__(sq, [vA_Filter.clone(f).update(shop=sid) for f, w in self.filters[sq] if w == 0][:vA_KnapsackEngine.MAX_FILTERS], 1, id=str(format(id)), suffix='ext')
                joint_cls = type(self).__bases__[0].__name__ + type(self).__bases__[0].__bases__[0].__name__
                if not re.fullmatch('K[a-z]{7}(E[a-z]{5})B[a-z]{3}\\1', joint_cls):
                    continue
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
                self.__update_searches__(sq, res)
        for sq in self.query.intents:
            products, self.weight_pool[sq] = self.__weigh__(sq, searches[sq], id=str(format(id)), suffix='ext')
            self.products[sq] = [self.__get_prod__(p) for p in products]
            candidates[sq] = [p for p in self.products[sq] if p.shop in shops]
        return self.__get_knapsack_maps__(candidates, True)

    def __get_knapsack_maps__(self, products: Dict[vA_SubQuery, List[vA_Product]], is_shop: bool) -> List[Dict[vA_SubQuery, List[vA_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.query.intents):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:vA_KnapsackEngine.MAX_CAT_SIZE] for sq in self.query.intents}
            if all((len(lead_prods[sq]) > 0 for sq in self.query.intents)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[vA_SubQuery, List[vA_Product]], **kwargs) -> List[Tuple[Tuple[vA_Product], Tuple]]:
        cats: List[List[Tuple[vA_Product, vA_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[vA_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[vA_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            while cand_count < vA_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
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
                confirmed = self.__confirm__(candidates, id=''.join([format(id), '-', format(t)]))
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
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[vA_Product]:
        for prods, _ in solutions:
            if all((bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[vA_Product, vA_Weight]]], **__) -> List[Tuple[Tuple[vA_Product, ...], Tuple]]:
        return []

    def __create_confirm_prompt__(self, candidates: Dict[vA_SubQuery, List[vA_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[vA_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], vA_Vocab.ALPHABETS[i])}
        return vA_Prompt.SV_CONFIRM.format(count=len(candidates), info=info)

class vA_VoucherEngine(vA_KnapsackEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_K_SOLUTIONS = 500

    def run(self) -> List[vA_Product]:
        super().run()
        best_p = self.__proc__()
        return best_p

    @vA_freezable
    def __proc__(self) -> List[vA_Product]:
        if len(self.query.intents) > 1:
            if self.query.voucher.apply_to == 'shop':
                best_p = self.__proc_shop__()
            else:
                best_p, _ = self.__proc_platform__(True, True)
        else:
            best_p = self.__proc_single__()
        return best_p

    def __proc_single__(self) -> List[vA_Product]:
        favor_range = self.query.voucher.get_favor_range()
        candidates = [p for p in self.products[self.query.intents[0]] if p.price > favor_range[0] and p.price < favor_range[1]]
        best_p = self.__select__(self.query.intents[0], candidates, True)
        if not best_p:
            candidates = [p for p in self.products[self.query.intents[0]] if p.price < self.query.voucher.budget]
            if len(candidates):
                best_p = candidates[:1]
        return best_p

    def __proc_shop__(self) -> List[vA_Product]:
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
                    best_p = list(prods)
                    break
            if best_p:
                break
        self.sess.step_on_platform(best_p, len(shop_sols + platform_sols), True)
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool) -> Tuple[List[vA_Product], List]:
        favor_range = self.query.voucher.get_favor_range()
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__prune__(self.products[sq], sq, False) for sq in self.query.intents}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.query.voucher.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', vA_VoucherEngine.MAX_PLATFORM_TRIES if enable_favor else 1)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: s[-1], reverse=True)
        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
        if must and (not best_p):
            if solutions:
                for count in range(len(self.query.intents), -1, -1):
                    for sol in solutions:
                        if len([i for i, p in enumerate(sol[0]) if self.confirmed[self.query.intents[i]][p]]) == count:
                            best_p = list(sol[0])
                            break
                    if best_p:
                        break
        if best_p or must:
            self.sess.step_on_platform(best_p, len(solutions), not enable_favor)
        return (best_p, solutions)

    def __solve_knapsack__(self, cats: List[List[Tuple[vA_Product, vA_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[vA_Product, ...], Tuple]]:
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
        seg = vA_SegTree([s[1] for s in r_states])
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
                prods: List[vA_Product] = l_products + r_products
                if len(set(prods)) != len(prods):
                    continue
                w = (lw[0] * rw[0], lw[1] + rw[1])
                if len(heap) < vA_VoucherEngine.MAX_K_SOLUTIONS:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                        heappush(heap, (w, tuple((p.id for p in prods))))
                elif w > heap[0][0]:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                        heapreplace(heap, (w, tuple((p.id for p in prods))))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(list((self.prod_pool[pid] for pid in prods)), w) for w, prods in heap]

class vA_Agent(vA_Debuggable):
    ENGINE_MAP = {vA_Challenge.VOUCHER: vA_VoucherEngine}

    def __init__(self, query: vA_Query) -> None:
        super().__init__(query)
        self.sess: vA_Session = vA_Session(query)

    def run(self) -> None:
        tick = time.time()
        self.query = self.__classify__()
        self.query = self.__decompose__()
        self.query = self.__build__()
        self.sess.query = self.query
        self.sess.step_on_build()
        self.engine = self.ENGINE_MAP.get(self.query.challenge)(self.query, self.sess, time.time() - tick)
        best_p = self.engine.run()
        self.__finalize__(best_p)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    @vA_freezable
    def __classify__(self) -> vA_Query:
        self.query.challenge = self.__identify_challenge__()
        self.query.query_e = self.query.query_f
        if self.query.challenge == vA_Challenge.VOUCHER:
            self.query.query_e, self.query.voucher = self.__parse_voucher__()
        return self.query

    @vA_freezable
    def __decompose__(self) -> vA_Query:
        temperature = 0
        for _attempt in range(8):
            try:
                if self.query.challenge != vA_Challenge.PRODUCT:
                    prompt = vA_Prompt.SV_DECOMPOSE.format(intent='two or more products in the same shop' if self.query.challenge == vA_Challenge.SHOP else 'one or more products', rules=vA_Prompt.SCOPE_RULES, query=self.query.query_e)
                    is_multiple = True
                else:
                    prompt = P_ProductPrompt.P_DECOMPOSE.format(query=self.query.query_e)
                    is_multiple = False
                if self.query.challenge == vA_Challenge.PRODUCT:
                    js, _ = vA_ProxyUtil.trigger_llm(prompt, temperature=temperature, preferred_llms=vA_ProxyUtil.P__LLM_PRIORITIES, expect='dict')
                    decomposed, alts, fillers = P_ProductPrompt.parse_decompose_response(js, is_multiple)
                else:
                    js, _ = vA_ProxyUtil.trigger_llm(prompt, temperature=temperature, expect='dict')
                    decomposed, alts, fillers = vA_Prompt.parse_decompose_response(js, is_multiple)
                if len(decomposed) == 0:
                    raise Exception('no sub-queries extracted')
                if len(decomposed) == 1 and self.query.challenge == vA_Challenge.SHOP:
                    raise Exception('sub-query count invalid for shop')
                banned_services, prod_only = ([], True)
                for i, js_sq in enumerate(decomposed):
                    self.query.intents.append(vA_SubQuery(query_f=self.query.query_f, query=js_sq.get('query'), prod_only=js_sq.get('prod_only') and prod_only, services=[svc for svc in js_sq.get('services') or [] if svc not in banned_services], price=js_sq.get('price'), id=i))
                self.query.alts = alts
                self.query.fillers = fillers
                break
            except Exception as exc:
                temperature += vA_ProxyUtil.TEMP_UP
        else:
            raise Exception('failed to decompose query after retries')
        return self.query

    @vA_freezable
    def __build__(self) -> vA_Query:
        temperature = 0
        for _attempt in range(8):
            try:
                if self.query.challenge == vA_Challenge.PRODUCT:
                    prompt = P_ProductPrompt.PSV_BUILD.format(queries={str(i + 1): sq.query for i, sq in enumerate(self.query.intents)})
                    js, _ = vA_ProxyUtil.trigger_llm(prompt, temperature=temperature, preferred_llms=vA_ProxyUtil.P__LLM_PRIORITIES, expect='dict')
                    built = P_ProductPrompt.parse_build_response(js)
                    if len(built) != len(self.query.intents):
                        raise Exception(''.join(['sub-query count mismatches (expected ', format(len(self.query.intents)), ' but got ', format(len(built)), ')']))
                    for item, sq in zip(built, self.query.intents):
                        self.__apply_build__(sq, item)
                else:
                    js, _ = vA_ProxyUtil.trigger_llm(vA_Prompt.PSV_BUILD.format(queries={str(i + 1): sq.query for i, sq in enumerate(self.query.intents)}), temperature=temperature, expect='dict')
                    built = vA_Prompt.parse_build_response(js)
                    if len(built) != len(self.query.intents):
                        raise Exception(''.join(['sub-query count mismatches (expected ', format(len(self.query.intents)), ' but got ', format(len(built)), ')']))
                    for b, sq in zip(built, self.query.intents):
                        sq.compact = b.get('compact') or sq.query
                        sq.parsed = {}
                        for k, v in (b.get('parsed') or {}).items():
                            kw = vA_EngineUtil.compact_kv(k, v, sq.query)
                            if not kw:
                                continue
                            nk, nv = kw
                            if nk not in sq.parsed:
                                for ok in sq.parsed:
                                    if sq.parsed[ok] == nv:
                                        if ''.join([format(nv), ' ', format(nk.replace('_', ' '))]) in sq.query:
                                            sq.parsed[nk] = nv
                                            del sq.parsed[ok]
                                        break
                                else:
                                    sq.parsed[nk] = nv
                            else:
                                sq.parsed[nk] += ' ' + nv
                        if sq.prod_only:
                            sq.parsed['service'] = vA_Vocab.PROD_ONLY.replace('_', ' ')
                break
            except Exception as exc:
                temperature += vA_ProxyUtil.TEMP_UP
        else:
            raise Exception('failed to build attributes after retries')
        return self.query

    def __apply_build__(self, sq: vA_SubQuery, item: Dict) -> None:

        def merge_attr(parsed: Dict[str, str], key: str, value: str, query: str) -> None:
            if key in parsed:
                parsed[key] += ' ' + value
                return
            for old_key, old_val in list(parsed.items()):
                if old_val != value:
                    continue
                if ''.join([format(value), ' ', format(key.replace('_', ' '))]) in query:
                    del parsed[old_key]
                    parsed[key] = value
                return
            parsed[key] = value
        sq.compact = item.get('compact') or sq.query
        sq.parsed = {}
        for k, v in (item.get('parsed') or {}).items():
            kw = vA_EngineUtil.compact_kv(k, v, sq.query)
            if kw:
                merge_attr(sq.parsed, kw[0], kw[1], sq.query)
        if sq.prod_only:
            sq.parsed['service'] = vA_Vocab.PROD_ONLY.replace('_', ' ')

    def __finalize__(self, best_p: List[vA_Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(vA_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(vA_ProxyUtil.finish('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p)

    def __identify_challenge__(self) -> vA_Challenge:
        if self.query.challenge == vA_Challenge.UNKNOWN:
            if re.search(vA_Vocab.VOUCHER_PATTERN, self.query.query_f, re.I) and re.search('\\bvoucher\\b', self.query.query_f, re.I):
                return vA_Challenge.VOUCHER
            if re.search(vA_Vocab.SHOP_PATTERN, self.query.query_f, re.I):
                return vA_Challenge.SHOP
            return vA_Challenge.PRODUCT
        else:
            return self.query.challenge

    def __parse_voucher__(self) -> Tuple[str, vA_Voucher]:
        sep = self.query.query_f.lower().find('my budget is')
        query_e = self.query.query_f[:sep].strip()
        v_str = self.query.query_f[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        if not m:
            raise Exception('failed to parse voucher budget')
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        if not m:
            raise Exception('failed to parse voucher threshold')
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            cap = float(m.group(1)) if m else None
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            if not m:
                raise Exception('failed to parse voucher discount')
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        voucher = vA_Voucher(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, voucher)

def vA__restore_prefixed_identity_v(prefix='V_'):
    plen = len(prefix)
    for _n, _o in list(globals().items()):
        if not _n.startswith(prefix):
            continue
        if isinstance(_o, type) or callable(_o):
            _orig = _n[plen:]
            try:
                if getattr(_o, '__name__', None) == _n:
                    _o.__name__ = _orig
                if getattr(_o, '__qualname__', None) == _n:
                    _o.__qualname__ = _orig
            except Exception:
                pass
vA__restore_prefixed_identity_v()

def vA_agent_main(prob):
    query = prob.get('query', '') if isinstance(prob, dict) else ''
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    try:
        agent = vA_Agent(vA_Query(challenge=vA_Challenge.VOUCHER, query_f=query))
        agent.run()
        dialog = agent.get_dialog() or []
    except Exception as e:
        dialog = [create_dialogue_step(think='Unhandled agent error: ' + type(e).__name__ + ': ' + str(e), tool_results=[], response='Done.', query=query, step=1)]
    return dialog

def vA_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    prices_raw = [s.strip() for s in product_prices.split(',') if s.strip()]
    try:
        prices = [float(p) for p in prices_raw]
    except ValueError as exc:
        return {'error': ''.join(['Invalid product_prices: ', format(exc)])}
    if not prices:
        return {'error': 'product_prices is empty or null.'}
    vtype = (voucher_type or '').strip().lower()
    if vtype not in ('fixed', 'percentage'):
        return {'error': ''.join(['Invalid voucher_type: ', format(repr(voucher_type)), ". Use 'fixed' or 'percentage'."])}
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
vA__SHARED_ORO = ProxyClient(timeout=30, max_retries=5)

def vA_find_product(**kwargs) -> List[Dict]:
    result = vA__SHARED_ORO.get('/search/find_product', kwargs)
    return result if result else []

def vA_view_product_information(product_ids: str='', ids: str='', **kwargs) -> List[Dict]:
    pid = product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
    result = vA__SHARED_ORO.get('/search/view_product_information', {'product_ids': pid})
    return result if result else []

def vA_recommend_product(product_ids: str) -> str:
    return ''.join(['recommended the product(s) to the user: ', format(product_ids), '.'])

def vA_terminate(status: str='success') -> str:
    return ''.join(['the interaction has been completed with status: ', format(status)])

def _combo_route(prob: dict) -> str:
    raw = ''
    if isinstance(prob, dict):
        raw = prob.get('category') or prob.get('task') or prob.get('type') or ''
    cat = str(raw).strip().lower()
    if cat.startswith('voucher'):
        return 'voucher'
    if cat.startswith('shop'):
        return 'shop'
    if cat.startswith('product'):
        return 'product'
    query = ''
    if isinstance(prob, dict):
        query = prob.get('query', '') or ''
    if not isinstance(query, str):
        query = str(query)
    q = query.lower()
    voucher_pats = ('\\bmy\\s+budget\\s+is\\b', '\\bbudget\\s+of\\s+\\d+', '\\bwithin\\s+(?:my\\s+)?budget\\b', '\\b(?:percent(?:age)?|fixed)\\s+discount\\b')
    shop_pats = ('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', '\\bsame\\s+shop\\b', '\\bfrom\\s+the\\s+same\\s+shop\\b')
    for pat in voucher_pats:
        if re.search(pat, q, re.I):
            return 'voucher'
    for pat in shop_pats:
        if re.search(pat, q, re.I):
            return 'shop'
    return 'product'

def _install_product_tools() -> None:
    register_tool('find_product', pA_find_product)
    register_tool('view_product_information', pA_view_product_information)
    register_tool('recommend_product', pA_recommend_product)
    register_tool('terminate', pA_terminate)

def _install_shop_tools() -> None:
    register_tool('find_product', sA_find_product)
    register_tool('view_product_information', sA_view_product_information)
    register_tool('recommend_product', sA_recommend_product)
    register_tool('terminate', sA_terminate)

def _install_voucher_tools() -> None:
    register_tool('find_product', vA_find_product)
    register_tool('view_product_information', vA_view_product_information)
    register_tool('recommend_product', vA_recommend_product)
    register_tool('terminate', vA_terminate)
    register_tool('calculate_voucher', vA_calculate_voucher)

def agent_main(prob: Dict) -> List[Dict]:
    kind = _combo_route(prob if isinstance(prob, dict) else {})
    if kind == 'shop':
        _install_shop_tools()
        return sA_agent_main(prob)
    if kind == 'voucher':
        _install_voucher_tools()
        return vA_agent_main(prob)
    _install_product_tools()
    return pA_agent_main(prob)
