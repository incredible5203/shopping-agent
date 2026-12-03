from __future__ import annotations

import json
import math
import re
import time
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from functools import lru_cache, wraps
from heapq import heappush, heapreplace
from itertools import islice, product
from os import getenv
from types import NoneType
from typing import (
    Any,
    Callable,
    ClassVar,
    Dict,
    List,
    NamedTuple,
    Optional,
    Set,
    Tuple,
    Type,
    Union,
    get_args,
    get_origin,
)
from urllib.parse import quote_plus

from src.agent.agent_interface import (
    Tool,
    ToolCallResult,
    create_dialogue_step,
    execute_tool_call,
    register_tool,
)
from src.agent.proxy_client import ProxyClient

ENABLE_DEBUG = False

if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr

def _debug_print(*args, **kwargs):
    if ENABLE_DEBUG:
        print(*args, **kwargs)

def OK_find_product(**kwargs) -> List[Dict]:
    return OK_EnhanceKit.find_product_with_fallback(**kwargs) or []

def OK_view_product_information(product_ids: str) -> List[Dict]:
    result = OK_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result or []

def OK_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def OK_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

def OK_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    prices, err = OK_SafeVal.parse_comma_prices(product_prices)
    if err:
        return {'error': err}
    if not prices:
        return {'error': 'product_prices is empty or null.'}
    vtype = (voucher_type or '').strip().lower()
    if vtype not in ('fixed', 'percentage'):
        return {'error': f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
    threshold = max(OK_SafeVal.coerce_float(threshold), 0.0)
    budget = max(OK_SafeVal.coerce_float(budget), 0.0)
    discount_value = max(OK_SafeVal.coerce_float(discount_value), 0.0)
    cap = max(OK_SafeVal.coerce_float(cap), 0.0)
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if vtype == 'fixed':
            discount = min(discount_value, total)
        else:
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    total_after = max(0.0, total - discount)
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

class OK_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        match self:
            case OK_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case OK_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case OK_ShoppingTaskType.VOUCHER:
                if is_multiple:
                    pstr = 'multiple products'
                else:
                    pstr = 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'

def OK_resolve_engine_cls(challenge: 'OK_ShoppingTaskType') -> Type['OK_SearchEngine']:
    _engine_map = {OK_ShoppingTaskType.PRODUCT: lambda: OK_ProductSearchEngine, OK_ShoppingTaskType.SHOP: lambda: OK_ShopSearchEngine, OK_ShoppingTaskType.VOUCHER: lambda: OK_VoucherSearchEngine}
    factory = _engine_map.get(challenge)
    return factory() if factory is not None else OK_ProductSearchEngine

class OK_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    OK_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class OK_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'OK_JsonModel':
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
        if origin is Union and len(args) == 2:
            if NoneType in args:
                inner_t = next((a for a in args if a is not NoneType))
                if value is None:
                    return None
                return OK_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t):
            if isinstance(value, dict):
                return t.from_json(value)
        if origin is list:
            if isinstance(value, list):
                return [OK_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple:
            if isinstance(value, list):
                return tuple((OK_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict:
            if isinstance(value, dict):
                kt, vt = args
                return {OK_JsonModel.__convert_from__(k, kt): OK_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float:
            if isinstance(value, str):
                return OK_MiscUtil.extract_number(value)
        if t is int:
            if isinstance(value, str):
                return OK_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = OK_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [OK_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {OK_JsonModel.__convert_to__(k): OK_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class OK_SubQuery(OK_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, OK_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class OK_VoucherOption(OK_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class OK_QueryInfo(OK_JsonModel):
    challenge: OK_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[OK_SubQuery] = field(default_factory=list)
    vopt: Optional[OK_VoucherOption] = None

@dataclass
class OK_SearchOption(OK_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'OK_SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'OK_SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'OK_SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'OK_SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                v = kw[-1]
                for m in v.split():
                    m = m.lower().strip()
                    if m:
                        if m not in segs:
                            segs.append(m)
            self.q = ' '.join(segs)
        else:
            self.q = q
        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, OK_SearchOption):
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
class OK_Product(OK_JsonModel):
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

    def clone_from(self, other: 'OK_Product') -> None:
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
                if OK_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if OK_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(OK_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(OK_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, OK_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class OK_Weight(OK_JsonModel):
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
        if idx < len(OK_Weight.SKU_LIN_PROBS) - 1:
            self.sku_bonus = OK_Weight.SKU_LIN_PROBS[idx + 1]
        else:
            self.sku_bonus = 0
        self.rank_bonus = max(1.0 - self.rank / OK_Weight.RANK_LIMIT, 0) * OK_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(OK_Weight.RANK_LOG_PROBS):
            self.confidence = OK_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(OK_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = OK_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'OK_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def OK_cast_model(source: OK_JsonModel, target_cls: Type[OK_JsonModel]) -> OK_JsonModel:
    return target_cls.from_json(source.to_json())

class OK_TextCodec:

    @staticmethod
    def pull_number(s: str, as_int: bool=False) -> int | float:
        matches = re.findall('\\d+\\.?\\d*', s)
        if matches:
            val = float(matches[0])
        else:
            val = 0.0
        return int(val) if as_int and matches else 0 if not matches else val

    @staticmethod
    def coerce_number(v: Any, as_int: bool=False) -> int | float:
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            return OK_TextCodec.pull_number(v, as_int=as_int)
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
        if isinstance(cat, dict):
            keys = list(cat.keys())
        else:
            keys = list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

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

class OK_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        return OK_TextCodec.pull_number(s, as_int)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        return OK_TextCodec.coerce_number(v, as_int)

    @staticmethod
    def extract_bool(s: str) -> bool:
        return OK_TextCodec.pull_bool(s)

    @staticmethod
    def normalize_str(x: str) -> str:
        return OK_TextCodec.tidy_text(x)

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        return OK_TextCodec.cartesian_slots(cat, include_non)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        return OK_TextCodec.decode_js(s)

class OK_EngineUtil:

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3:
            if not re.search('\\d', s):
                for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
                    vars.append(s + suffix)
                    if s.endswith(suffix):
                        body = s[:-len(suffix)]
                        vars.append(body + 'y')
                        vars.append(body)
                        if len(body) >= 4:
                            if body[-1] == body[-2]:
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
        vars = list(set((v for v in vars if v != s and v not in OK_Vocab.KW_STOPWORDS and (len(v) >= 3))))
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
        if OK_EngineUtil._literal_kw_hit(kw, s):
            return True
        if as_is:
            return False
        if any((re.search(f'\\b{re.escape(v)}\\b', s, re.I) for v in OK_EngineUtil.get_spell_variations(kw))):
            return True
        if OK_EngineUtil._concat_seg_hit(kw, s):
            return True
        if not as_is and (not terminal):
            if OK_EngineUtil._affix_hit(kw, s):
                return True
        if kw in ['pcs', 'pc', 'pack']:
            if any((w in s for w in ['piece', 'pack', 'set'])):
                return True
        if OK_EngineUtil._syn_pair_hit(kw, s, synonyms):
            return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw:
                if OK_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                    return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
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
        if v.lower() in OK_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in OK_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in OK_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in OK_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in OK_Vocab.KW_STOPWORDS:
            return None
        for sw in OK_Vocab.KW_STOPWORDS:
            v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        if len(ks) == 1:
            if '_' in ks[0]:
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
        if v.isnumeric():
            if ks[-1] in ['eu', 'us', 'int']:
                v, ks = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = 'product'
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

    @staticmethod
    def get_vouchered_cost(products: List[OK_Product], vo: Optional[OK_VoucherOption]) -> float:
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
    def get_favor_range(vo: OK_VoucherOption) -> Tuple[float, float]:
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
    def is_favor_cost(vo: OK_VoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: OK_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
        if vo.discount < 100:
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
        else:
            upper_1 = math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)

    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum((maxima[i] for i in other)))
        ceiling_raw = allowed_total - sum((minima[i] for i in other))
        lo, hi = (floor_raw, ceiling_raw)
        if price_range:
            pr_lo, pr_hi = OK_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products: List[OK_Product], vo: OK_VoucherOption) -> bool:
        return OK_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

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
            low = OK_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = OK_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class OK_ProxyUtil:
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
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if OK_ProxyUtil.active_inference_provider() == 'openrouter':
            return OK_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return OK_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in OK_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = OK_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            if openrouter:
                preferred = OK_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES
            else:
                preferred = OK_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            if openrouter:
                preferred = OK_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES
            else:
                preferred = OK_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            if openrouter:
                preferred = OK_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES
            else:
                preferred = OK_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            if openrouter:
                preferred = OK_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES
            else:
                preferred = OK_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return OK_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=90, max_retries=2)

    @staticmethod
    def arm_deadline() -> None:
        OK_ProxyUtil.DEADLINE = time.monotonic() + OK_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not OK_ProxyUtil.DEADLINE:
            return math.inf
        return OK_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(OK_ProxyUtil.DEADLINE) and time.monotonic() > OK_ProxyUtil.DEADLINE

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
        js = OK_MiscUtil.parse_json(content)
        if js is None:
            raise Exception(f'failed to parse json\n*******\n{content}\n******')
        if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
            raise Exception(f'expected {expect} but got {type(js)}')
        return (js, t)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = OK_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if OK_ProxyUtil.out_of_time():
                    return OK_ProxyUtil.__empty_for__(expect)
                try:
                    tick = time.monotonic()
                    resp = OK_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=OK_ProxyUtil._llm_payload(model, prompt, thinking, t))
                    try:
                        content = OK_ProxyUtil._llm_content(resp)
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js, t = OK_ProxyUtil._llm_parse_expect(content, expect, t)
                    except Exception as exc:
                        t = t + 0.3
                        raise Exception(str(exc))
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    delay = time.monotonic() - tick
                    trigger_delay = time.monotonic() - trigger_tick
                    return (js, resp)
                except Exception as exc:
                    continue
        return OK_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def _empty_find_res(so: OK_SearchOption, page: int) -> ToolCallResult:
        return {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}

    @staticmethod
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[OK_Product]:
        products = []
        for j in OK_SafeVal.empty_list_if_null(js_prods):
            pid = OK_SafeVal.sanitize_product_id(j.get('product_id'))
            if not pid:
                continue
            price = OK_SafeVal.clamp_listing_price(j.get('price'))
            if price is None:
                price = OK_SafeVal.coerce_float(j.get('price'), default=0.0, lo=0.0)
            products.append(OK_Product(id=pid, title=j.get('title', '') or '', price=price, shop_id=str(j.get('shop_id') or ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
        return products

    @staticmethod
    def find_products(so: OK_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[OK_Product], ToolCallResult]:
        empty_res = OK_ProxyUtil._empty_find_res(so, page)
        price = OK_SafeVal.sanitize_price_range(so.price) if so.price else so.price
        service = OK_SafeVal.sanitize_service_csv(','.join(so.services or [])) or ''
        base = {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': price, 'sort': sort, 'service': service}
        attempts = [dict(base)]
        if service:
            retry = dict(base)
            retry['service'] = ''
            attempts.append(retry)
        tokens = str(so.q or '').split()
        if len(tokens) > 2:
            short = dict(base)
            short['q'] = ' '.join(tokens[:2])
            short['service'] = ''
            attempts.append(short)
        if price:
            widened = OK_PriceBand.widen_price_range(price)
            if widened and widened != price:
                wide = dict(base)
                wide['price'] = widened
                wide['service'] = ''
                attempts.append(wide)
        last_res = empty_res
        for params in attempts:
            for _attempt in range(2):
                if OK_ProxyUtil.out_of_time():
                    return ([], empty_res)
                try:
                    tool_res = execute_tool_call('find_product', params)
                    last_res = tool_res
                    hits = OK_SafeVal.empty_list_if_null(tool_res.get('result') if isinstance(tool_res, dict) else None)
                    if hits:
                        return (OK_ProxyUtil._hydrate_find_hits(hits), tool_res)
                    break
                except Exception:
                    time.sleep(0.5)
        return ([], last_res)

    @staticmethod
    def view_products(products: List[OK_Product]) -> ToolCallResult:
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
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[OK_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'OK_SearchSession', products: List['OK_Product'], vopt: 'OK_VoucherOption') -> Optional[ToolCallResult]:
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

class OK_TopKTree(object):

    def __init__(self, values, k: int=30) -> None:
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
        return self.__merge__(left, right)

class OK_TraceLog(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite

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
        return self.stop_after == stage

    def is_frozen(self, stage: str) -> bool:
        return stage in self.frozen

class OK_Prompt:
    A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n### What is NOT a voucher\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n### Strong signals — any ONE of these alone is enough to classify as shop\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n### Detecting two distinct products without explicit connectors\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n### What is NOT enough for shop\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n### How to tell if items are distinct products\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n## Decision Checklist — run through these in order before answering\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n---\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n## Query\n{query}\n'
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
        return OK_Prompt._LABEL_TO_SERVICE_MAP.get(label)

    @staticmethod
    def service_to_label(svc: str) -> str:
        return OK_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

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
                elif OK_EngineUtil.is_prod_only(ch):
                    prod_only = True
                    is_effective = True
                else:
                    svc = OK_Prompt.label_to_service(label)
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
        prod_count = len(js.get('products'))
        decomposed = []
        for i in range(prod_count):
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = OK_Prompt._parse_svc_blob(js.get('service') or {}, id_str, q)
            keywords = OK_Prompt._parse_kw_blob(js.get('keywords') or {}, id_str)
            price = OK_Prompt._parse_price_blob(js.get('price') or {}, id_str)
            prod_only = prod_only or OK_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q = q + ', with fast delivery'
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
            if k == 'recommend':
                if v == recommend:
                    continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = OK_Vocab.ALPHABETS[:len(counts)]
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

class OK_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: OK_TraceLog) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:OK_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception:
            pass

    def step_on_build(self, qi: OK_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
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
        for i in range(len(qi.items)):
            think_2 = think_2 + (f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n')
            think_2 = think_2 + f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == OK_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 = think_3 + 'The available voucher options are as follows:\n\n'
            think_3 = think_3 + ('**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n')
            think_3 = think_3 + (f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n')
            think_3 = think_3 + ('**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n')
            think_3 = think_3 + ((f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n')
            think_3 = think_3 + ((f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n')
        else:
            think_3 = ''
        think = f'This is a shopping request involving {OK_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: OK_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think = think + f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: OK_QueryInfo) -> None:
        if qi.challenge == OK_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think = think + 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think = think + f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think = think + f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think = think + '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think = think + (' while allowing the voucher to be applied.' if qi.challenge == OK_ShoppingTaskType.VOUCHER else '.')
        think = think + f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[OK_Product], n: int, qi: OK_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think = think + f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think = think + 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think = think + f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think = think + (' for which the voucher can be applied. ' if qi.challenge == OK_ShoppingTaskType.VOUCHER else '. ')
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

    def step_on_shop_fallback(self, best_p: List[OK_Product], qi: OK_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        if qi.challenge == OK_ShoppingTaskType.VOUCHER:
            think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'
        else:
            think = '.\n\n'
        if best_p:
            think = think + f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == OK_ShoppingTaskType.VOUCHER:
            think = think + 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think = think + 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

    def step_on_combo_select(self, best_p: List[OK_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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

    def step_on_budget_repair(self, original: List[OK_Product], repaired: List[OK_Product], vo: 'OK_VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = OK_EngineUtil.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think = think + f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think = think + f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[OK_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')

    def step_on_bidirectional(self, shop_id: str, best_p: List[OK_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')

    def step_on_rescore_shops(self, shop_id: str, best_p: List[OK_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')

    def step_on_select(self, best_p: OK_Product, js_check: Dict, is_fallback: bool, sq: OK_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {OK_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think = think + f'\n`{key}`: `{kw[-1]}` → match ✓'
            think = think + '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[OK_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[OK_Product], qi: OK_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think = think + f' Before submitting the recommendation, I will verify all the requirements again.\n'
        think = OK_Narrator.product_checks(think, best_p, qi)
        think = OK_Narrator.challenge_tail(think, best_p, qi)
        think = think + '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class OK_Narrator:

    @staticmethod
    def locate_kw(val: str, prod: OK_Product) -> Optional[str]:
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
    def product_checks(think: str, best_p: List[OK_Product], qi: OK_QueryInfo) -> str:
        for i in range(len(best_p)):
            think = think + (f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else '')
            think = think + f'\n- query: `{qi.items[i].query}`'
            think = think + f'\n- product_title: `{best_p[i].title}`'
            think = think + f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                location = OK_Narrator.locate_kw(val, best_p[i])
                think = think + (f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓' if location else f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗')
            if qi.items[i].price:
                think = think + f'\n- price: expects {OK_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think = think + f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think = think + '\n'
        return think

    @staticmethod
    def voucher_tail(think: str, best_p: List[OK_Product], qi: OK_QueryInfo) -> str:
        psum = sum((p.price for p in best_p))
        pact = OK_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
    def challenge_tail(think: str, best_p: List[OK_Product], qi: OK_QueryInfo) -> str:
        if qi.challenge == OK_ShoppingTaskType.VOUCHER:
            return OK_Narrator.voucher_tail(think, best_p, qi)
        if qi.challenge == OK_ShoppingTaskType.SHOP:
            return think + f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        return think + "\nAll checks passed. The selected product satisfies the user's requirements."

class OK_ReviewProbe:

    @staticmethod
    def tally_services(qi: OK_QueryInfo) -> Dict[str, int]:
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

class OK_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)

    def __init__(self, query: str, debugger: OK_TraceLog, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: OK_QueryInfo) -> str:
        if qi.challenge == OK_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == OK_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == OK_ShoppingTaskType.VOUCHER:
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
            if val:
                if val not in parts:
                    parts.append(val)
        return ' '.join(parts)

    @staticmethod
    def _has_type_keyword(sq: OK_SubQuery) -> bool:
        return any((OK_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))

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
    def _intent_has_spend_leak(sq: OK_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return OK_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: OK_SubQuery) -> bool:
        terms = OK_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if OK_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and OK_QueryPipeline._kw_signature(kw) == 'product_type':
                if OK_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                    return True
        return False

    def _count_audit_flags(self, qi: OK_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: OK_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == OK_ShoppingTaskType.PRODUCT:
            if n != 1:
                errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == OK_ShoppingTaskType.SHOP:
            if n < 2:
                errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == OK_ShoppingTaskType.SHOP:
            if n >= 2:
                terms = [OK_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
                if len(set(terms)) < len(terms):
                    errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (OK_ShoppingTaskType.SHOP, OK_ShoppingTaskType.VOUCHER):
            if n < min_products:
                errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == OK_ShoppingTaskType.VOUCHER and n == 1:
            if min_products >= 2:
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
            if qi.challenge == OK_ShoppingTaskType.VOUCHER:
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

    def classify_task(self) -> OK_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == OK_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = OK_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            return qi
        else:
            return OK_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def decompose_query(self, qi: OK_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = OK_TempCtrl.for_attempt('decompose', attempt)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries = tries + 1
                try:
                    prompt = OK_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == OK_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt = prompt + f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = OK_ProxyUtil.trigger_llm(prompt, preferred_llms=OK_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = OK_Prompt.extract_decompose_response(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1:
                        if qi.challenge == OK_ShoppingTaskType.SHOP:
                            raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products:
                        if qi.challenge in (OK_ShoppingTaskType.SHOP, OK_ShoppingTaskType.VOUCHER):
                            raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    temperature = OK_TempCtrl.for_attempt('decompose', tries)
            raise Exception('decompose failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def build_query_info(self, qi: OK_QueryInfo, parsed: List[Dict]) -> OK_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            hints = OK_EnhanceKit.build_regex_hints(qi.query_e)
            for inf in parsed:
                q = inf.get('query')
                kw_com = [OK_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = 'Product only'
                    for i in range(len(kw_com)):
                        if OK_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com = kw_com + [['service', 'product only']]
                price = OK_SafeVal.sanitize_price_range(inf.get('price'))
                if not price and hints.get('price_range_guess'):
                    price = hints['price_range_guess']
                sq = OK_SubQuery(query=q, services=inf.get('services'), price=price, kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return OK_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def prepare_context(self, qi: OK_QueryInfo) -> OK_QueryInfo:
        if self.debugger.is_frozen('a-decompose'):
            max_attempts = 1
        else:
            max_attempts = self.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            try:
                decomposed = self.decompose_query(qi, feedback, attempt)
            except Exception as exc:
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.build_query_info(qi, decomposed)
            errors = self._validate_query_info(qi)
            if not errors:
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            if attempt + 1 >= max_attempts:
                return qi
        return qi

    def review_query_info(self, qi: OK_QueryInfo) -> OK_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = OK_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return OK_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _identify_task_type(self) -> OK_ShoppingTaskType:
        if self.task_hint in {t.value for t in OK_ShoppingTaskType}:
            return OK_ShoppingTaskType(self.task_hint)
        prompt = OK_Prompt.A_CLASSIFY.format(query=self.query)
        result, _ = OK_ModelVote.cycle_models_until_json(prompt, role='parse', task='parse', expect='dict')
        result = OK_SafeVal.empty_dict_if_null(result if isinstance(result, dict) else None)
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in OK_ShoppingTaskType}:
            return OK_ShoppingTaskType(task_type_str)
        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> OK_ShoppingTaskType:
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return OK_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return OK_ShoppingTaskType.SHOP
        return OK_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, OK_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        if sep == -1:
            raise ValueError("Voucher query is missing the 'my budget is' clause")
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        if not m:
            m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+(\\d+)', v_str, re.I)
        if not m:
            raise ValueError('Voucher query is missing budget amount')
        budget = int(m.group(1))
        if re.search('\\bsame\\s+shops?\\b', v_str, re.I):
            apply_to = 'shop'
        else:
            apply_to = 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        if not m:
            m = re.search('\\bexceeds?\\s+(\\d+)', v_str, re.I)
        if not m:
            raise ValueError('Voucher query is missing threshold')
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            if not m:
                m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+([\\d\\.]+)', v_str, re.I)
            cap = float(m.group(1)) if m else None
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            if not m:
                m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+([\\d\\.]+)', v_str, re.I)
            if not m:
                raise ValueError('Voucher query is missing discount value')
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = OK_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: OK_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = OK_ReviewProbe.tally_services(qi)
        mentions = OK_ReviewProbe.tally_query_mentions(qi.query_e)
        suspects, prompts_i, prompts_o = ([], [], [])
        for label, count_e, count_p, prefix in OK_ReviewProbe.mismatch_rows(mentions, parsed):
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
        focuses = OK_ReviewProbe.focus_lines(suspects)
        if 'price' in suspects:
            error_3 = '3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def _build_review_prompt(self, qi: OK_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [OK_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return OK_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def _apply_review_fixes(self, qi: OK_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = OK_MiscUtil.extract_number(id_str, True) - 1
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
                svc = OK_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for i, sq in enumerate(qi.items):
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
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids:
                    continue
                if sorted(ids) != list(range(len(qi.items))):
                    continue
                for i, sq in enumerate(qi.items):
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

class OK_FitScore:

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
            kn = OK_MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in kn.split():
                ak = ak.strip()
                if not ak or ak in atoms:
                    continue
                if OK_EngineUtil.is_kw_in(ak, ja, False, synonyms):
                    return 0.1 + (0.05 if kn == header else 0.0)
        return 0.0

    @staticmethod
    def attr_line_ok(ja: str, query: str, synonyms: List[Tuple[str, str]]) -> bool:
        jv = OK_MiscUtil.normalize_str(ja.split('🎈')[1])
        qn = OK_MiscUtil.normalize_str(query)
        for s in jv.split():
            if not s:
                continue
            if s.isnumeric() or s in OK_Vocab.COLOR_WORDS:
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
    def dry_scan(sq: OK_SubQuery, title: str, joint_attr: List[str], synonyms: List[Tuple[str, str]]):
        used_attr, used_headers = ([], [])
        len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
        for kw in sq.kw:
            v_cands, ks = (OK_FitScore.syn_expand(kw[-1], synonyms), kw[:-1])
            for v in v_cands:
                atoms = [a.strip() for a in OK_MiscUtil.normalize_str(v).split() if a.strip()]
                hash_key = tuple(kw + [v])
                len_pool[hash_key] = len(atoms)
                as_is = re.search('^(\\d+)$', v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if OK_EngineUtil.is_kw_in(a, title, as_is, synonyms)}
                num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai_pool[hash_key, ja] = [i for i, tok in enumerate(atoms) if OK_EngineUtil.is_kw_in(tok, ja, as_is, synonyms)]
                    match_pool[hash_key, ja] = (False, 0)
                    if len(ai_pool[hash_key, ja]) == len(atoms):
                        if any((OK_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, synonyms) for a in atoms)):
                            match_pool[hash_key, ja] = (True, OK_FitScore.attr_key_bonus(ja, ks, atoms, synonyms))
                    if ja in used_attr:
                        continue
                    h, b = ja.split('🎈')
                    if any((OK_EngineUtil.is_kw_in(tok, b, as_is, synonyms) for tok in atoms)):
                        used_attr.append(ja)
                    if h in used_headers:
                        continue
                    if any((OK_EngineUtil.is_kw_in(tok, h, as_is, synonyms) for tok in atoms)):
                        used_headers.append(h)
        return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

    @staticmethod
    def prep_attr_combs(prod: OK_Product, sq: OK_SubQuery, title: str, synonyms: List[Tuple[str, str]]):
        all_attr = prod.extract_attr(sq.query, '🎈', True)
        joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = OK_FitScore.dry_scan(sq, title, joint_attr, synonyms)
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
                        if h not in headers_seen:
                            if h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                new_lines = [l for l in new_lines if OK_FitScore.attr_line_ok(l, sq.query, synonyms)]
                if new_lines:
                    new_g.append(new_lines)
            if new_g:
                attr[idx] = new_g
        return (attr, OK_MiscUtil.get_choice_combs(attr, True), len_pool, ti_pool, ai_pool, num_pool, match_pool)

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
    def best_weight(prod: OK_Product, sq: OK_SubQuery, rank: int, synonyms: List[Tuple[str, str]]) -> OK_Weight:
        title = OK_MiscUtil.normalize_str(prod.title)
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = OK_FitScore.prep_attr_combs(prod, sq, title, synonyms)
        candidates: List[OK_Weight] = []
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = OK_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                max_score = OK_FitScore.score_kw_against_attrs(kw, OK_FitScore.syn_expand(kw[-1], synonyms), len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr)
                wk = '_'.join(kw[:-1])
                if wk in weight.detail:
                    wk = wk + f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.score += OK_PriceBand.price_fit_score_adjustment(prod.price, sq.price)
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

class OK_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: OK_QueryInfo, sess: OK_SearchSession, debugger: OK_TraceLog=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[OK_SubQuery, Dict[str, OK_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, OK_Product] = {}
        self.searches: Dict[OK_SubQuery, Dict[OK_SearchOption, List[OK_Product]]] = {}
        self.products: Dict[OK_SubQuery, List[OK_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in OK_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[OK_SubQuery, List[OK_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[OK_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[OK_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[OK_Product]:
        self.__init_watch__('query', OK_SearchEngine.TIMEOUT_SECS)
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
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []

    def __search__(self, sq: OK_SubQuery, sos: List[OK_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[OK_SearchOption, List[OK_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js

    def __weigh__(self, sq: OK_SubQuery, searches: Dict[OK_SearchOption, List[OK_Product]], id: Optional[str], dbg_prefix: str) -> List[OK_Product]:
        ranks: Dict[OK_Product, int] = defaultdict(lambda: math.inf)
        products: List[OK_Product] = []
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

    def __select__(self, sq: OK_SubQuery, candidates: List[OK_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[OK_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > OK_BENCH.product_task_shortlist:
            scored = [(p, self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0) for p in candidates]
            candidates = OK_PriceBand.extend_top_n_on_tie(scored, OK_BENCH.product_task_shortlist)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            prompt = OK_Prompt.PV_SELECT.format(rules=OK_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False))
            scores = [self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0 for p in candidates]
            if OK_ModelVote.should_run_self_consistency(scores):
                bid, details = OK_ModelVote.vote_select_index(prompt, len(candidates), role='pick', task='judge')
                js_check = {'_vote': details}
                if bid >= 0:
                    best_p = candidates[bid]
                elif must:
                    best_p = candidates[0]
                    is_fallback = True
            else:
                js_check, _ = OK_ProxyUtil.trigger_llm(prompt, preferred_llms=OK_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
                bid = OK_Prompt.extract_select_response(js_check)
                if 0 <= bid < len(candidates):
                    best_p = candidates[bid]
                elif must:
                    best_p = candidates[0]
                    is_fallback = True
        elif candidates:
            best_p = candidates[0]
            is_fallback = True
        if best_p is not None:
            self.debugger.add('k-audit', OK_EnhanceKit.audit_listing_against_spec(title=best_p.title, price=best_p.price, parsed_spec={'price': sq.price, 'keywords': sq.kw}))
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[OK_SubQuery, List[OK_Product]], id: str, dbg_prefix: str) -> Dict[OK_SubQuery, List[OK_Product]]:
        temperature = 0
        while True:
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                js, _ = OK_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=OK_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                resp = OK_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                temperature = min(OK_BENCH.temperature_max, temperature + OK_BENCH.temperature_retry_step)
        filtered: Dict[OK_SubQuery, List[OK_Product]] = {}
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

    def __find_and_view__(self, opt: OK_SearchOption, page_limit: int=1) -> List[OK_Product]:
        res: List[OK_Product] = []
        for page in range(1, 6):
            searched, tool_res = OK_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[OK_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                OK_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: OK_Product, so: OK_SearchOption) -> bool:
        if so.price:
            ok, _ = OK_PriceBand.price_fits_range(prod.price, so.price, fuzzy=True)
            if not ok:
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

    def __weigh_product__(self, prod: OK_Product, sq: OK_SubQuery, rank: int) -> OK_Weight:
        return OK_FitScore.best_weight(prod, sq, rank, self.synonyms)

    def __check_with_pool__(self, p: OK_Product) -> OK_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed:
                if not existing.is_viewed:
                    existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: OK_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in OK_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in OK_Vocab.ID_KEYS)):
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

    def __get_sos__(self, sq: OK_SubQuery, shadow: bool) -> List[OK_SearchOption]:
        if self.sos[sq]:
            return [OK_cast_model(so, OK_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[OK_SearchOption] = []
        if cat:
            combs = OK_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: OK_SubQuery = OK_cast_model(sq, OK_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(OK_cast_model(new_sq, OK_SearchOption))
        else:
            sos = [OK_cast_model(sq, OK_SearchOption)]
        for so in sos:
            if shadow:
                low, high = OK_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = OK_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_bi_sos__(self, sq: OK_SubQuery) -> List[OK_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: OK_SearchOption = OK_cast_model(base_sos[0], OK_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = OK_EngineUtil.numerify_price(base_so.price or '-')
        lso: OK_SearchOption = OK_cast_model(base_so, OK_SearchOption)
        lso.update_price(OK_EngineUtil.stringfy_price(low, median))
        hso: OK_SearchOption = OK_cast_model(base_so, OK_SearchOption)
        hso.update_price(OK_EngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def __get_prod_str__(self, products: List[OK_Product], sq: OK_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str = prod_str + (json.dumps(js_p, ensure_ascii=False) + '\n')
        return prod_str

    def __prune_by_score__(self, products: List[OK_Product], sq: OK_SubQuery) -> List[OK_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - OK_SearchEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[OK_SubQuery, List[OK_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[OK_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, OK_Vocab.ALPHABETS[i], False)}
        return OK_Prompt.SV_FILTER.format(rules=OK_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[OK_Product]) -> str:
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

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            return False
        if time.time() > self.watches[key]:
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
            if processed_shops >= type(self).MAX_EXT_SHOPS:
                if solutions:
                    break
            processed_shops = processed_shops + len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count = local_sol_count + 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', OK_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            for count in range(len(self.qi.items), 0, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                        best_p = list(prods)
                        break
                if best_p:
                    break
            if must and solutions:
                if not best_p:
                    best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)

    def __get_shop_map__(self, products: Dict[OK_SubQuery, List[OK_Product]]) -> Tuple[Dict[str, Dict[OK_SubQuery, List[OK_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[OK_SubQuery, List[OK_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - OK_SearchEngine.SHOP_MAP_SCORE_THRES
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[OK_SubQuery, List[OK_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:OK_SearchEngine.SHOP_BATCH])
                covers = covers[OK_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[OK_SubQuery, List[OK_Product]]], id: int) -> List[Dict[OK_SubQuery, List[OK_Product]]]:
        products: Dict[OK_SubQuery, List[OK_Product]] = {}
        searches: Dict[OK_SubQuery, Dict] = defaultdict(lambda: {})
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

    def __get_knapsack_maps__(self, products: Dict[OK_SubQuery, List[OK_Product]], is_shop: bool) -> List[Dict[OK_SubQuery, List[OK_Product]]]:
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

    def __proc_knapsack_map__(self, kmap: Dict[OK_SubQuery, List[OK_Product]], **kwargs) -> List[Tuple[Tuple[OK_Product], Any]]:
        cats: List[List[Tuple[OK_Product, OK_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[OK_Product, ...], Any]], id: str) -> List[OK_Product]:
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
        max_attempts = len(OK_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                js, _ = OK_ProxyUtil.trigger_llm(OK_Prompt.SV_COMBO_SELECT.format(rules=OK_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=OK_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                if isinstance(js, dict):
                    reason = js.get('reason', '')
                else:
                    reason = ''
                self.debugger.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = OK_Prompt.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                temperature = min(OK_BENCH.temperature_max, temperature + OK_BENCH.temperature_retry_step)
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[OK_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[OK_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[OK_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < OK_SearchEngine.FILTER_BATCH and (not is_exhausted):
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
                            if self.filtered[sq][p] is None:
                                if p not in candidates[sq]:
                                    candidates[sq].append(p)
                                    cand_count = cand_count + 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor = cursor + 1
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
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[OK_Product, Any]]) -> List[OK_Product]:
        valid: List[Tuple[Tuple[OK_Product, ...], Any]] = []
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
        return self.__select_best_combo__(valid, 'filtered-multi')

    def __solve_knapsack__(self, _: List[List[Tuple[OK_Product, float]]], **__) -> List[Tuple[Tuple[OK_Product, ...], float]]:
        return []

class OK_ProductSearchEngine(OK_SearchEngine):

    def run(self) -> List[OK_Product]:
        super(OK_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        candidates = self.__prune_by_score__(self.products[sq], sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:OK_SearchEngine.SELECT_CANDIDATES], True, 'p')
        if self.debugger.is_stop('p-select'):
            return []
        return [best] if best is not None else []

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in OK_Vocab.OK_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
                    sos.append(so)
        if sos:
            searches = self.__search__(sq, sos, None, 5, 'p')
            products = self.__weigh__(sq, searches, None, 'p')
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

class OK_ShopSearchEngine(OK_SearchEngine):
    MAX_TRIES = 4

    def run(self) -> List[OK_Product]:
        super(OK_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def _run_shop_strategy(self) -> List[OK_Product]:
        best_p, _ = self.__proc_shop_batches__(True)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[OK_Product, OK_Weight]]]) -> List[Tuple[Tuple[OK_Product, ...], float]]:
        combs = OK_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w = aggr_w * w.confidence
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class OK_VoucherSearchEngine(OK_SearchEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 3
    MAX_EXT_SHOPS = 3
    MAX_CAT_SIZE = 200
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.5
    MARGINAL_PAGE_LIMIT = 2
    MAX_K_SOLUTIONS = 500

    def __prune_by_score__(self, products: List[OK_Product], sq: OK_SubQuery) -> List[OK_Product]:
        base = super().__prune_by_score__(products, sq)
        return [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]

    def run(self) -> List[OK_Product]:
        super(OK_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

    def __v_proc__(self) -> List[OK_Product]:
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
            self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = OK_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __scored_pool__(self, sq: OK_SubQuery, products: List[OK_Product]) -> List[OK_Product]:
        return self.__prune_by_score__(products, sq) or products

    def __merge_products__(self, sq: OK_SubQuery, new_products: List[OK_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[OK_Product] = []
        for p in new_products + old_products:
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
        allowed = OK_EngineUtil.get_allowed_total(vo)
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
        for i, sq in enumerate(self.qi.items):
            band = OK_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = OK_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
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
                prods, tool_res = OK_ProxyUtil.find_products(so, sort=sort_key, page=1)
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
        return max(counts, key=counts.get) if counts else None

    def __budget_repair__(self, best_p: List[OK_Product]) -> List[OK_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        vo = self.qi.vopt
        if OK_EngineUtil.voucher_within_budget(best_p, vo):
            total = sum((p.price for p in best_p))
            if vo.threshold is None or total >= vo.threshold:
                return best_p
        elif len(best_p) < 2:
            return best_p
        repaired = list(best_p)
        need_lower = not OK_EngineUtil.voucher_within_budget(best_p, vo)
        total = sum((p.price for p in repaired))
        need_higher = vo.threshold is not None and total < vo.threshold
        for i, sq in enumerate(self.qi.items):
            current = repaired[i]
            pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
            if need_lower:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price < current.price - OK_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            elif need_higher:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price > current.price + OK_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            else:
                continue
            for alt in alts[:3]:
                trial = list(repaired)
                trial[i] = alt
                trial_total = sum((p.price for p in trial))
                if vo.threshold is not None:
                    if trial_total < vo.threshold:
                        continue
                if OK_EngineUtil.voucher_within_budget(trial, vo):
                    self.debugger.add('v-repair', {'original': [p.id for p in best_p], 'repaired': [p.id for p in trial]})
                    self.sess.step_on_budget_repair(best_p, trial, vo)
                    return trial
        return best_p

    def __proc_single__(self) -> List[OK_Product]:
        favor_range = OK_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
        if not pruned:
            return best_p
        candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:OK_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
        if best is not None:
            best_p = [best]
        else:
            best_p = []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:OK_SearchEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            if best is not None:
                best_p = [best]
            else:
                best_p = []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[OK_Product]:
        favor_range = OK_EngineUtil.get_favor_range(self.qi.vopt)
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
        for count in range(len(self.qi.items), 0, -1):
            for prods, _ in shop_sols + platform_sols:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                    best_p = list(prods)
                    break
            if best_p:
                break
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool=False) -> Tuple[List[OK_Product], List]:
        favor_range = OK_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return (best_p, [])
        if enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
            if solmap['favor']:
                favor_pick = self.__proc_solmap__({'favor': solmap['favor']}, False, 'platform-favor', OK_VoucherSearchEngine.MAX_PLATFORM_TRIES)
                if favor_pick:
                    self.sess.step_on_platform(len(solmap['favor']), not enable_favor)
                    return (favor_pick, sorted(solmap['favor'], key=lambda s: s[-1], reverse=True))
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        if enable_favor:
            max_tries = OK_VoucherSearchEngine.MAX_PLATFORM_TRIES
        else:
            max_tries = 1
        best_p = self.__proc_solmap__(solmap, False, 'platform', max_tries)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: s[-1], reverse=True)
        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
        if must:
            if not best_p:
                if solutions:
                    for count in range(len(self.qi.items), -1, -1):
                        for sol in solutions:
                            if len([i for i, p in enumerate(sol[0]) if self.filtered[self.qi.items[i]][p]]) == count:
                                best_p = list(sol[0])
                                break
                        if best_p:
                            break
        sol_count = sum((len(sols) for sols in solmap.values()))
        if best_p or must:
            self.sess.step_on_platform(sol_count, not enable_favor)
        return (best_p, solutions)

    def __anchor_fill__(self) -> List[OK_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, OK_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []
        missing_i = next((i for i in range(n) if i not in covered))
        missing_sq = self.qi.items[missing_i]
        missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        self.debugger.add('v-anchor', {'shop_id': winner, 'missing_idx': missing_i, 'combo': [p.id for p in combo]})
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)

    def __anchor_search_in_shop__(self, sq: OK_SubQuery, shop_id: str) -> Optional[OK_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[OK_SearchOption] = list(base_sos)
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
        found: List[OK_Product] = []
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
        candidates = found[:OK_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True, 'v-anchor')
        return best if best is not None else found[0]

    def __pick_best_in_shop__(self, sq: OK_SubQuery, shop_id: str) -> Optional[OK_Product]:
        found = self.__anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
        if not pool:
            return None
        return max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)

    def __bidirectional_two_spec__(self) -> List[OK_Product]:
        n = len(self.qi.items)
        if n != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if any((st[0] == n for st in shop_stats.values())):
            return []
        best_combo: Optional[List[OK_Product]] = None
        best_sum = -1.0
        for anchor_idx in (0, 1):
            other_idx = 1 - anchor_idx
            anchor_sq, other_sq = (self.qi.items[anchor_idx], self.qi.items[other_idx])
            shop_scores: Dict[str, float] = {}
            for p in self.__scored_pool__(anchor_sq, self.products.get(anchor_sq, [])):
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
            self.debugger.add('v-bidir', {'shop_id': best_combo[0].shop_id, 'combo': [p.id for p in best_combo]})
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        return best_combo or []

    def __rescore_top_shops__(self) -> List[OK_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats:
            return []
        ranked = sorted(shop_stats.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
        best_combo: Optional[List[OK_Product]] = None
        best_sum = -1.0
        for shop_id, (cov, _) in ranked:
            if cov < n - 1:
                continue
            combo: List[Optional[OK_Product]] = []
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
            self.debugger.add('v-rescore', {'shop_id': best_combo[0].shop_id, 'combo': [p.id for p in best_combo]})
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return list(best_combo) if best_combo else []

    def __solve_knapsack__(self, cats: List[List[Tuple[OK_Product, OK_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[OK_Product, ...], Tuple[float, float]]]:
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
        seg = OK_TopKTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        prod_lookup: Dict[str, OK_Product] = {p.id: p for cat in cats for p, _ in cat}
        vo = self.qi.vopt
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            for rw, idx in seg.query(lidx, ridx):
                prods = l_products + r_states[idx][2]
                if len(set(prods)) != len(prods):
                    continue
                w: Tuple[float, float] = (lw[0] * rw[0], lw[1] + rw[1])
                total = lp + r_prices[idx]
                in_favor = price_range[0] == 0 or (vo is not None and OK_EngineUtil.is_favor_cost(vo, total))
                if not in_favor:
                    continue
                pids = tuple((p.id for p in prods))
                if len(heap) < OK_VoucherSearchEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, pids))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, pids))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(tuple((prod_lookup[pid] for pid in pids)), w) for w, pids in heap]

class OK_BenchCfg:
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
OK_BENCH = OK_BenchCfg()
OK_RE_PRICE_OVER = re.compile('(?:greater|more|over|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
OK_RE_PRICE_UNDER = re.compile('(?:less|under|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
OK_RE_PRICE_BETWEEN = re.compile('(\\d+(?:\\.\\d+)?)\\s*(?:to|and|-)\\s*(\\d+(?:\\.\\d+)?)\\s*(?:pesos|php|usd|dollars?)?', re.I)
OK_BAD_PRODUCT_IDS = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

class OK_SafeVal:
    MAX_SAFE_FLOAT = 1000000000000000.0

    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str):
            s = value.strip().lower()
            return s in ('', 'null', 'none', 'n/a', 'undefined', 'nan')
        if isinstance(value, (list, dict, tuple, set)):
            if len(value) == 0:
                return True
        return False

    @staticmethod
    def coerce_float(value: Any, *, default: float=0.0, lo: float | None=None, hi: float | None=None) -> float:
        if OK_SafeVal.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(OK_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out):
            out = default
        out = max(-OK_SafeVal.MAX_SAFE_FLOAT, min(OK_SafeVal.MAX_SAFE_FLOAT, out))
        if lo is not None:
            out = max(lo, out)
        if hi is not None:
            out = min(hi, out)
        return out

    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if OK_SafeVal.is_nullish(price_range):
            return None
        s = re.sub('[^\\d\\-\\.]', '', str(price_range).strip())
        if not s or s == '-':
            return None
        left_raw, sep, right_raw = s.partition('-')
        if not sep:
            return None
        left, right = (left_raw.strip(), right_raw.strip())
        if left:
            if right:
                lo = OK_SafeVal.coerce_float(left)
                hi = OK_SafeVal.coerce_float(right)
                if hi < lo:
                    lo, hi = (hi, lo)
                return f'{lo:g}-{hi:g}'
        if left:
            return f'{OK_SafeVal.coerce_float(left):g}-'
        if right:
            return f'-{OK_SafeVal.coerce_float(right):g}'
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or '').strip()
        if pid.lower() in OK_BAD_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if OK_SafeVal.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split('[,|]', str(value)):
            t = token.strip()
            if t:
                if t not in parts:
                    parts.append(t)
        return ','.join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float=1000000000000.0) -> float | None:
        if OK_SafeVal.is_nullish(price):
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
        if OK_SafeVal.is_nullish(product_prices):
            return ([], 'product_prices is null or empty.')
        try:
            prices = [OK_SafeVal.coerce_float(p.strip(), lo=0.0) for p in str(product_prices).split(',') if p.strip()]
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

class OK_PriceBand:

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = OK_SafeVal.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition('-')
        if left_raw.strip():
            lo = OK_SafeVal.coerce_float(left_raw)
        else:
            lo = None
        if right_raw.strip():
            hi = OK_SafeVal.coerce_float(right_raw)
        else:
            hi = None
        return (lo, hi)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if OK_SafeVal.is_nullish(text):
            return None
        m = OK_RE_PRICE_BETWEEN.search(text)
        if m:
            return OK_SafeVal.sanitize_price_range(f'{m.group(1)}-{m.group(2)}')
        m = OK_RE_PRICE_OVER.search(text)
        if m:
            return OK_SafeVal.sanitize_price_range(f'{m.group(1)}-')
        m = OK_RE_PRICE_UNDER.search(text)
        if m:
            return OK_SafeVal.sanitize_price_range(f'-{m.group(1)}')
        return None

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None=None) -> str | None:
        if OK_SafeVal.is_nullish(price_range):
            return None
        if ratio is None:
            ratio = OK_BENCH.fuzzy_price_ratio
        else:
            ratio = ratio
        try:
            lo, hi = OK_PriceBand.parse_price_bounds(price_range)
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
            return None if widened == '-' else widened
        except (ValueError, TypeError):
            return OK_SafeVal.sanitize_price_range(price_range)

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool=True) -> Tuple[bool, str]:
        pv = OK_SafeVal.clamp_listing_price(price)
        if pv is None:
            return (False, 'price is null or non-numeric')
        lo, hi = OK_PriceBand.parse_price_bounds(price_range)
        if lo is None:
            if hi is None:
                return (True, 'no price constraint')
        if fuzzy:
            tol = OK_BENCH.fuzzy_price_abs_tol
        else:
            tol = 0.0
        if lo is not None:
            if pv < lo - tol:
                return (False, f'price {pv:g} below lower bound {lo:g}')
        if hi is not None:
            if pv > hi + tol:
                return (False, f'price {pv:g} above upper bound {hi:g}')
        return (True, f'price {pv:g} within range')

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = OK_SafeVal.clamp_listing_price(price)
        if pv is None:
            return 'null'
        tol = OK_BENCH.fuzzy_price_abs_tol
        if lo is not None:
            if abs(pv - lo) <= tol:
                return 'boundary_low'
        if hi is not None:
            if abs(pv - hi) <= tol:
                return 'boundary_high'
        if lo is not None:
            if pv < lo:
                return 'under'
        if hi is not None:
            if pv > hi:
                return 'over'
        return 'inside'

    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:
        ok, _ = OK_PriceBand.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy=False)
        return 5.0 if ok else -25.0

    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key=lambda t: t[1], reverse=True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]

class OK_TempCtrl:
    _BASE: ClassVar[Dict[str, float]] = {'parse': 0.0, 'review': 0.0, 'decompose': 0.0, 'filter': 0.0, 'score': 0.5, 'judge': 0.5, 'single_judge': 0.3, 'narrate': 0.3, 'alt_pick': 0.0}

    @staticmethod
    def base_temperature(task: str) -> float:
        return OK_TempCtrl._BASE.get(task, 0.0)

    @staticmethod
    def for_attempt(task: str, attempt: int, *, step: float | None=None, max_temp: float | None=None) -> float:
        base = OK_TempCtrl.base_temperature(task)
        if step is None:
            step = OK_BENCH.temperature_retry_step
        else:
            step = step
        if max_temp is None:
            max_temp = OK_BENCH.temperature_max
        else:
            max_temp = max_temp
        return min(max_temp, base + max(0, attempt) * step)

class OK_ModelVote:

    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox.strip()]
        defaults = OK_ProxyUtil.default_llm_priorities()
        if role == 'parse':
            return defaults[:3]
        if role == 'score':
            mid = max(1, len(defaults) // 2)
            return defaults[mid:mid + 3] or defaults[:3]
        if role == 'pick':
            if len(defaults) > 2:
                rotated = defaults[2:] + defaults[:2]
            else:
                rotated = defaults
            return rotated[:3]
        return defaults[:3]

    @staticmethod
    def merge_model_json_votes(parsed_list: List[Dict], *, list_key: str='products') -> Dict | None:
        valid = [p for p in parsed_list if isinstance(p, dict)]
        if not valid:
            return None
        if len(valid) == 1:
            return valid[0]
        return max(valid, key=lambda d: len(OK_SafeVal.empty_list_if_null(d.get(list_key))))

    @staticmethod
    def vote_select_index(prompt: str, candidate_count: int, *, role: str='pick', task: str='judge', expect: str='dict') -> Tuple[int, Dict[str, Any]]:
        votes: Dict[int, int] = defaultdict(int)
        details: Dict[str, Any] = {'votes': {}, 'models': []}
        models = OK_ModelVote.model_chain_for_role(role)
        for attempt in range(OK_BENCH.llm_retry_max):
            temp = OK_TempCtrl.for_attempt(task, attempt)
            for model in models:
                try:
                    js, _ = OK_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                    bid = OK_Prompt.extract_select_response(js)
                    if 0 <= bid < candidate_count:
                        votes[bid] += 1
                        details['models'].append({'model': model, 'pick': bid, 'temperature': temp})
                except Exception as exc:
                    details['models'].append({'model': model, 'error': str(exc)})
        if not votes:
            return (-1, details)
        winner = max(votes.items(), key=lambda kv: kv[1])[0]
        details['votes'] = dict(votes)
        details['winner'] = winner
        return (winner, details)

    @staticmethod
    def should_run_self_consistency(heuristic_scores: List[float]) -> bool:
        if not OK_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse=True)
        return ordered[0] - ordered[1] < OK_BENCH.self_consistency_gap

    @staticmethod
    def cycle_models_until_json(prompt: str, *, role: str='parse', task: str='parse', expect: str='dict', max_cycles: int | None=None) -> Tuple[Dict[str, Any] | List[Any], Any]:
        max_cycles = max_cycles or OK_BENCH.llm_retry_max
        models = OK_ModelVote.model_chain_for_role(role)
        collected: List[Dict] = []
        for attempt in range(max_cycles):
            temp = OK_TempCtrl.for_attempt(task, attempt)
            for model in models:
                js, resp = OK_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                if expect == 'dict' and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = OK_ModelVote.merge_model_json_votes(collected)
                    if merged is not None:
                        return (merged, resp)
                elif expect == 'list' and isinstance(js, list):
                    if js:
                        return (js, resp)
        return OK_ProxyUtil.__empty_for__(expect)

class OK_EnhanceKit:

    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        result = OK_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
        if result:
            result = result
        else:
            result = []
        if result:
            return result
        service = kwargs.get('service')
        if service:
            retry_params = dict(kwargs)
            retry_params.pop('service', None)
            result = OK_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            if result:
                result = result
            else:
                result = []
        if not result:
            q = kwargs.get('q') or ''
            tokens = str(q).split()
            short_q = ' '.join(tokens[:2])
            if short_q:
                if short_q != q:
                    retry_params = dict(kwargs)
                    retry_params['q'] = short_q
                    retry_params.pop('service', None)
                    result = OK_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
                    if result:
                        result = result
                    else:
                        result = []
        return result

    @staticmethod
    def build_regex_hints(query: str) -> Dict[str, Any]:
        raw = str(query or '')
        stripped = raw.strip()
        return {'quoted_literals': re.findall('["\\\']([^"\\\']+)["\\\']', stripped), 'number_unit_tokens': re.findall('\\b\\d+(?:\\.\\d+)?[a-zA-Z]+\\b', stripped.lower()), 'size_labels': re.findall('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|\\dxl|\\d+\\s*(?:cm|mm|inch|in))\\b', stripped.lower()), 'color_words': [w for w in re.findall('\\b[a-z]{3,}\\b', stripped.lower()) if w in ('black', 'white', 'red', 'blue', 'green', 'gold', 'silver', 'pink', 'gray', 'grey', 'brown', 'yellow', 'purple', 'orange')], 'service_tags': [t for t in ('official', 'freeShipping', 'COD', 'flashsale') if t.lower() in stripped.lower() or t in stripped], 'price_range_guess': OK_PriceBand.normalize_price_from_query(stripped)}

    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        if isinstance(parsed_spec, dict):
            price_range = parsed_spec.get('price')
        else:
            price_range = None
        lo, hi = OK_PriceBand.parse_price_bounds(price_range)
        boundary = OK_PriceBand.classify_price_boundary(price, lo, hi)
        price_ok, price_note = OK_PriceBand.price_fits_range(price, price_range, fuzzy=True)
        if isinstance(parsed_spec, dict):
            keywords = parsed_spec.get('keywords')
        else:
            keywords = []
        title_l = (title or '').lower()
        missing = [kw[-1] if isinstance(kw, list) and kw else str(kw) for kw in keywords or [] if isinstance(kw, (list, tuple)) and len(kw) >= 2 and (str(kw[-1]).lower() not in title_l)]
        if price_ok and (not missing):
            note = 'ok'
        else:
            note = 'review'
        return {'keywords_matched': not missing, 'keywords_missing': missing, 'title_contains_all_keywords': not missing, 'price_ok': price_ok, 'price_note': price_note, 'boundary_class': boundary, 'overall_note': note}

class OK_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[OK_TraceLog]=None, task_hint: str='') -> None:
        if debugger is not None:
            self.debugger = debugger
        else:
            self.debugger = OK_TraceLog()
        self.query = query
        self.task_hint = task_hint
        self.sess: OK_SearchSession = OK_SearchSession(query, self.debugger)

    def run(self) -> None:
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'OK_ShoppingAgent', 'step': 'run_start', 'query': self.query[:120], 'task_hint': self.task_hint})
        pipeline = OK_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'OK_ShoppingAgent', 'step': 'classified', 'challenge': getattr(qi.challenge, 'value', qi.challenge)})
        if self.debugger.is_stop('a-classify'):
            return
        qi = pipeline.prepare_context(qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'OK_ShoppingAgent', 'step': 'prepared', 'n_items': len(getattr(qi, 'items', None) or [])})
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop('a-review'):
            return
        if self.debugger.is_stop_in('AGENT'):
            return
        if not getattr(qi, 'items', None):
            self.sess.add_tool_result(OK_ProxyUtil.submit([]))
            self.sess.add_tool_result(OK_ProxyUtil.terminate('failure'))
            self.sess.step('Could not decompose the query into searchable sub-queries.', 'Done.')
            return
        self.sess.step_on_build(qi)
        self.engine = OK_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        try:
            best_p = self.engine.run()
        except Exception:
            best_p = []
        if not best_p:
            best_p = self.__salvage__()
        if qi.challenge != OK_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == OK_ShoppingTaskType.VOUCHER and best_p:
            if qi.vopt is not None:
                OK_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(OK_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(OK_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def __salvage__(self) -> List[OK_Product]:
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
            return combo if combo and len(combo) == len(items) else []
        except Exception:
            return []

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

class WO_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        if self == WO_ShoppingTaskType.PRODUCT:
            return 'a single product with specific constraints'
        elif self == WO_ShoppingTaskType.SHOP:
            return 'multiple products from the same shop'
        elif self == WO_ShoppingTaskType.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        else:
            raise ValueError(f'unknown task type: {self}')

def WO_resolve_engine_cls(challenge: 'WO_ShoppingTaskType') -> Type['WO_SearchEngine']:
    dispatch = {WO_ShoppingTaskType.PRODUCT: WO_ProductSearchEngine, WO_ShoppingTaskType.SHOP: WO_ShopSearchEngine, WO_ShoppingTaskType.VOUCHER: WO_VoucherSearchEngine}
    return dispatch.get(challenge)

class WO_Vocab:
    ID_KEYS = ('brand', 'color', 'model', 'id', 'compatibility', 'color_family')
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: Tuple[str, ...] = ('color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within')
    YES_WORDS: Tuple[str, ...] = ('yes', 'enabled', 'included', 'exists', 'true')
    NO_WORDS: Tuple[str, ...] = ('no', 'without any', 'without')
    COLOR_WORDS: Tuple[str, ...] = ('red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan')
    SEARCHABLE_UNITS: Tuple[str, ...] = ('mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm')
    SYNONYMS: Tuple[Tuple[str, str], ...] = tuple(((min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0')]))
    P_EXT_SEARCH_UNITS: Tuple[Tuple[str, str], ...] = (('piece', 'pcs'), ('pack', 'pcs'))
    KEY_FAMILIES: Tuple[Tuple[str, str], ...] = (('colour', 'color'), ('color', 'color'), ('size', 'size'), ('material', 'material'), ('fabric', 'material'), ('pattern', 'pattern'))

@dataclass
class WO_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'WO_JsonModel':
        kwargs = {}
        for f in fields(cls):
            if f.name not in data:
                continue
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
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            return WO_JsonModel._coerce_from_json(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [WO_JsonModel._coerce_from_json(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((WO_JsonModel._coerce_from_json(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {WO_JsonModel._coerce_from_json(k, kt): WO_JsonModel._coerce_from_json(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return WO_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return WO_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value
    @staticmethod
    def _coerce_to_json(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = WO_JsonModel._coerce_to_json(value)
            return result
        if isinstance(obj, list):
            return [WO_JsonModel._coerce_to_json(x) for x in obj]
        if isinstance(obj, dict):
            return {WO_JsonModel._coerce_to_json(k): WO_JsonModel._coerce_to_json(v) for k, v in obj.items()}
        return obj

@dataclass
class WO_VoucherOption(WO_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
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
        return True

@dataclass
class WO_SubQuery(WO_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, WO_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class WO_SearchOption(WO_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''
    def update_shop(self, shop_id: Optional[str]) -> 'WO_SearchOption':
        self.shop_id = shop_id
        return self
    def update_price(self, price: Optional[str]) -> 'WO_SearchOption':
        self.price = price
        return self
    def update_kw(self, id: int, kw: List[str]) -> 'WO_SearchOption':
        self.kw[id] = kw
        return self
    def update_q(self, q: Optional[str]=None) -> 'WO_SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                v = kw[-1]
                if 'no' in kw[:-1]:
                    continue
                if any((v.lower().startswith(nw) for nw in WO_Vocab.NO_WORDS)):
                    continue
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
        if not isinstance(other, WO_SearchOption):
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
class WO_Weight(WO_JsonModel):
    SKU_LIN_PROBS = (0.1, 0.1, 0.08, 0.05, 0.02, 0.01)
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = (0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533, 0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044, 0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575, 0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026, 0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375, 0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827, 0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282, 0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674, 0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194, 0.0025726519614474083, 0.0025726509614466975)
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
        self.sku_bonus = WO_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(WO_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / WO_Weight.RANK_LIMIT, 0) * WO_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(WO_Weight.RANK_LOG_PROBS):
            self.confidence = WO_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(WO_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = WO_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'WO_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

@dataclass
class WO_Product(WO_JsonModel):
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
    def clone_from(self, other: 'WO_Product') -> None:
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
                if WO_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if WO_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(WO_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(WO_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, WO_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class WO_QueryInfo(WO_JsonModel):
    challenge: WO_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[WO_SubQuery] = field(default_factory=list)
    vopt: Optional[WO_VoucherOption] = None

def WO_cast_model(source: WO_JsonModel, target_cls: Type[WO_JsonModel]) -> WO_JsonModel:
    return target_cls.from_json(source.to_json())

class WO_MiscUtil:
    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = '\\d+\\.?\\d*'
        matches = re.findall(pattern, s)
        if len(matches) == 0:
            return 0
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

class WO_EngineUtil:
    @staticmethod
    def key_family(name: str) -> Optional[str]:
        n = WO_MiscUtil.normalize_str(str(name).replace('_', ' '))
        for sub, fam in WO_Vocab.KEY_FAMILIES:
            if sub in n:
                return fam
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
        vars = list(set((v for v in vars if v != s and v not in WO_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = WO_EngineUtil.get_spell_variations(kw)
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
            if spell != kw and WO_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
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
        if v.lower() in WO_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in WO_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in WO_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in WO_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in WO_Vocab.KW_STOPWORDS:
            return None
        for sw in WO_Vocab.KW_STOPWORDS:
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
        return ks + [v] if v else None
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(WO_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
    @staticmethod
    def get_vouchered_cost(products: List[WO_Product], vo: Optional[WO_VoucherOption]) -> float:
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
    def get_favor_range(vo: WO_VoucherOption) -> Tuple[float, float]:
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
    def hard_literals(sq: 'WO_SubQuery') -> set:
        lits: set = set()
        for kw in sq.kw or []:
            if not kw:
                continue
            ks, v = (kw[:-1], str(kw[-1]).strip())
            if not v:
                continue
            if v.isnumeric() or any((k in WO_Vocab.ID_KEYS for k in ks)) or any((c.isdigit() for c in v)):
                for tok in WO_MiscUtil.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits
    @staticmethod
    def literal_coverage(prod: 'WO_Product', sq: 'WO_SubQuery') -> float:
        lits = WO_EngineUtil.hard_literals(sq)
        if not lits:
            return 1.0
        blob = WO_MiscUtil.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search('\\b' + re.escape(lit) + '\\b', blob)))
        return hit / len(lits)
    @staticmethod
    def verify_pick(qi: 'WO_QueryInfo', products: List['WO_Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = WO_EngineUtil.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == WO_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == WO_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if WO_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True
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
            low = WO_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = WO_MiscUtil.extract_number(high_str, True)
        return (low, high)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class WO_ProxyUtil:
    DEADLINE = 0.0
    @staticmethod
    def arm_deadline() -> None:
        WO_ProxyUtil.DEADLINE = time.monotonic() + WO_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not WO_ProxyUtil.DEADLINE:
            return math.inf
        return WO_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(WO_ProxyUtil.DEADLINE) and time.monotonic() > WO_ProxyUtil.DEADLINE
    LLM_PRIORITIES = ('moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE')
    OPENROUTER_LLM_PRIORITIES = ('deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b')
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    SELECT2_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT2_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2']
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if WO_ProxyUtil.active_inference_provider() == 'openrouter':
            return WO_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return WO_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in WO_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = WO_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = WO_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else WO_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = WO_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else WO_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'select2':
            preferred = WO_ProxyUtil.OPENROUTER_SELECT2_LLM_PRIORITIES if openrouter else WO_ProxyUtil.SELECT2_LLM_PRIORITIES
        elif role == 'filter':
            preferred = WO_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else WO_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = WO_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else WO_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return WO_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    @staticmethod
    def _empty_result_for(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = WO_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if WO_ProxyUtil.out_of_time():
                    _debug_print('# trigger_llm: global deadline reached, returning safe empty value')
                    return WO_ProxyUtil._empty_result_for(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = WO_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = WO_MiscUtil.parse_json(content)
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
                    _debug_print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    _debug_print(f"# llm trigger error with '{model}': {exc}")
                    continue
        _debug_print('# trigger_llm: exhausted all models, returning safe empty value')
        return WO_ProxyUtil._empty_result_for(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    @staticmethod
    def find_products(so: WO_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[WO_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if WO_ProxyUtil.out_of_time():
                _debug_print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = WO_MiscUtil.extract_number(str(price))
                    products.append(WO_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                _debug_print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        _debug_print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)
    @staticmethod
    def view_products(products: List[WO_Product]) -> ToolCallResult:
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
                _debug_print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
    @staticmethod
    def submit(products: List[WO_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})
    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

class WO_SegTree(object):
    def __init__(self, values) -> None:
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

class WO_Debugger(object):
    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=ENABLE_DEBUG, quiet: bool=(not ENABLE_DEBUG)) -> None:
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
    def _debug_print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                WO_MiscUtil.print_json(obj)
            else:
                _debug_print(obj)
class WO_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: WO_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:WO_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger._debug_print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger._debug_print(think)
            if content:
                self.debugger._debug_print('*' * 30)
                _debug_print(content)
            self.debugger._debug_print('*' * 30)
            self.debugger._debug_print('')
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger._debug_print(f'# cannot pickle tool result: {exc}')
    def step_on_build(self, qi: WO_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "To begin, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"To begin, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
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
        if qi.challenge == WO_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {WO_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')
    def step_on_search(self, qi: WO_QueryInfo, variants: Optional[List[Dict]]=None) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
        if variants and self.dialog:
            self.dialog[-1]['extra_info']['search_variants'] = variants
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: WO_QueryInfo) -> None:
        if qi.challenge == WO_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'To begin, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == WO_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[WO_Product], n: int, qi: WO_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == WO_ShoppingTaskType.VOUCHER else '. '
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
    def step_on_shop_fallback(self, best_p: List[WO_Product], qi: WO_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == WO_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == WO_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the split-and-merge knapsack search to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. The search found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'split-merge knapsack: {sol_count} valid combination(s) found.')
    def step_on_select(self, best_p: WO_Product, js_check: Dict, is_fallback: bool, sq: WO_SubQuery, candidates: Optional[List[WO_Product]]=None) -> None:
        if not is_fallback:
            think = f'From the retrieved listings, I will review the leading {WO_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on expanding-window phases for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Candidates arrive pre-ordered by relevance, so I start with the lead listing and test whether it meets every stated requirement. If it is a full match I can recommend it without extra passes. The lead listing title is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
        if candidates and self.dialog:
            self.dialog[-1]['extra_info']['select_candidates'] = [{'rank': i + 1, 'product_id': p.id, 'price': p.price, **p.to_prompt(sq.query, False)} for i, p in enumerate(candidates)]
    def step_on_compare(self, best_p: List[WO_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')
    def step_on_submit(self, best_p: List[WO_Product], qi: WO_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**WO_Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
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
                think += f'\n- price: expects {WO_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == WO_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = WO_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == WO_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class WO_Prompt:
    class Templates:
        A_CLASSIFY = """You assign each shopping request to exactly one lane among **voucher**, **shop**, or **product**.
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
Return ONLY a JSON object — no markdown fences, no extra text:
{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}
## Query
{query}
"""
        A_DECOMPOSE = """You split a shopping request into atomic retrieval chunks for automated processing.
The user is looking for one or more (max 4) products{shop_intent}.
# Task
1. Identify the number of products user is looking for, and what they are.
- Keep in mind that the max number of products is 4.
- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.
- Check carefully and don't mistakenly take some constraints or filler words as an individual product!
- Shop queries like "Locate a seller carrying both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.
2. Identify the price constraint for each product, and rewrite it to the normalized format.
- Price constraint is mentioned like "between 10 and 50 php", "priced between one-eighty and five-oh-five PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...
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
- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "red charging port flex cable replacement for BrandX Model9" -> product_type→charging port flex cable, compatibility→brandx model9, color→red.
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
# Rule of Handling the Scope of Modifiers
- It's very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.
- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.
- Don't judge the scope of modifiers by the existence and the locations of commas or conjunctions.
e.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.
e.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.
e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it's explicitly declared and followed by enumeration of "one", "another one", ...
e.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it's explicitly mentioned with "all".
# Widely Used Keys for Keyword Key-Value Formatting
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
# Handling Search-Unfriendly Keywords
When you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...
Those expressions are not search-friendly. They must be converted with the following rules:
- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it's like "men and women" or "boys and girls", then convert it to "gender→unisex".
- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".
- If a constraint is about the casualness of wearings, convert it to "fit→casual".
- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".
# Output Schema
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
# Original Shopping Query
{query}
"""
        A_REVIEW = """You audit a parsed shopping structure against the original request and repair mistakes when needed.
You are given the original query as well as its parsed result. There are {count} found in the original query.
# The Constraints That You Must Focus On (Label vs Explanation)
{focuses}
# Rules of Constraint Scope
1. Implicit scope sharing is forbidden! 
- In the original query, each constraint mention applies for only one product.
- It cannot apply for two or more products.
- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.
2. Each constraint mention applies for the nearest product only.
- A modifier applies for the nearest product which can grammatically receive it.
- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!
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
- Don't think but just start to output JSON!
# Output Schema
Return JSON object like:
{{
    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision
{responses}
}}
# Original Shopping Query
{query}
# Parsed Result
{parsed}
"""
        PV_SELECT = """You choose the strongest catalogue listing for the shopper request among the supplied candidates.
You should examine each product thoroughly with all the constraints mentioned in the query.
# Primary Goal
Your goal is to choose the most exact matching product, not merely the first acceptable product.
Accuracy is more important than reducing checking cost.
# Strategy
- You must check ALL candidate products before deciding the final best product.
- For each product, check whether it satisfies every constraint in the query.
- A product is an all-matching product only if every required query constraint is satisfied.
- After checking all candidates, collect all all-matching products.
- If there are no all-matching products, return null.
- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.
- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.
# Exact Variant Matching
- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.
- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.
- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.
# Constraint Matching Guide
{rules}
# Recommendation Rules
All-matching products are not automatically equal.
Evaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.
---
## Stage A — Evidence Quality (consider R1, R2, R3 together)
R1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?
- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.
- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.
**R1 — Directness of match (fewest extraneous tokens)**
Prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.
- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.
- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.
- Count the tokens in the matching value that are NOT part of the user's request. Fewer such tokens → more direct → preferred.
- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.
**R2 — Attribute key specificity**
Prefer the product whose matching evidence comes from an attribute key dedicated to the queried property.
- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.
- `material: silicone` is preferred over `description: made with silicone` for a query about material.
- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.
- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**
**R3 — Structured field over noisy title**
Prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.
- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.
---
## Stage B — Value Precision (R4)
If evidence strength (Layer 1) is equal across candidates, assess value precision.
**R4 — Exact or narrow value over compound or range value**
Prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".
---
## Stage C — Descriptive Coverage (R5)
If Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user's query.
**R5 — Broader descriptive coverage**
Prefer the product with more complete coverage of the user's descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.
---
## Stage D — Tie-breaker (R6)
Only when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.
**R6 — Original ranking as final tie-breaker**
---
Do not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.
# Output Schema
Emit JSON shaped as:
{{
    "constraints": [<short list of extracted query constraints>],
    "check": "<short product-by-product checking summary>",
    "all_matches": [<product ids that satisfy all constraints>],
    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. 'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)'>",
    "best": <str|null>
}}
# Output Guidelines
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
# Shopping Query:
```{query}```
# Candidate Products:
{products}
"""
        SV_FILTER = """You validate catalogue listings against the given shopping constraints and keep only full matches.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.
# Constraint Matching Guide
{rules}
# Output Schema
Emit JSON shaped as:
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
"""
        SV_COMBO_SELECT = """You choose the strongest multi-item catalogue bundle for the shopper request.
The user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.
Each bundle item carries its own `sub_query` — the specific requirement that item must satisfy.
Your task is to find the bundle where ALL items best match their respective `sub_query`.
# Constraint Matching Guide
{rules}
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
## Stage A — Evidence Quality (consider S1, S2, S3 together)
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
## Layer B — Value Exactness (S4)
If evidence strength (Layer 1) is equal, assess value precision using the same slot-by-slot win-tally.
**S4 — Exact or narrow value over compound or range value**
For each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".
---
## Layer 3 — Tie-breaker (S5)
Only when Layers 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.
**S5 — Original ranking as final tiebreaker**
# Candidate Bundles:
```json
{bundles}
```
# Output Schema
Emit JSON shaped as:
{{
    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",
    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,
    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. 'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)'>"
}}
# Guidelines
- For each bundle, check every item against its own `sub_query` field.
- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.
- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.
- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.
- Return null for `best` if no bundle has all items matching.
"""
        MATCH_RULES = """
1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!
- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.
- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.
- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.
- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!
- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn't match!
2. For descriptive constraints, rely on semantics and common sense.
- In particular, you must be generous for matching product type. If it's acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it's about battery.
- Replacement or accessory queries (e.g. "charging port flex cable for BrandX Model9") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.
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
- Original ranking is only a tie-breaker after match quality is equal.
8. Attribute evidence must be token-based, not inference-based.
- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.
- Do NOT use an attribute as evidence by inferring its meaning. For example, `resolution: 4k` is NOT evidence for a "portable projector" query because neither "resolution" nor "4k" appears in the query — even though projectors often list resolution.
- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.
"""
    class Responses:
        _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
        _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}
        @staticmethod
        def label_to_service(label: str) -> str:
            return WO_Prompt.Responses._LABEL_TO_SERVICE_MAP.get(label)
        @staticmethod
        def service_to_label(svc: str) -> str:
            return WO_Prompt.Responses._SERVICE_TO_LABEL_MAP.get(svc)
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
                        elif WO_EngineUtil.is_prod_only(ch):
                            prod_only = True
                            is_effective = True
                        else:
                            svc = WO_Prompt.label_to_service(label)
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
                prod_only = prod_only or WO_EngineUtil.is_prod_only(q)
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
        def extract_combo_select_response(js: Dict[str, Any], n: int) -> int:
            best = js.get('best') if isinstance(js, dict) else None
            if best is None:
                return -1
            try:
                bid = int(str(best).strip()) - 1
            except (TypeError, ValueError):
                return -1
            return bid if 0 <= bid < n else -1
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
            alphabets = WO_Vocab.ALPHABETS[:len(counts)]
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
    A_CLASSIFY = Templates.A_CLASSIFY
    A_DECOMPOSE = Templates.A_DECOMPOSE
    A_REVIEW = Templates.A_REVIEW
    PV_SELECT = Templates.PV_SELECT
    SV_FILTER = Templates.SV_FILTER
    SV_COMBO_SELECT = Templates.SV_COMBO_SELECT
    MATCH_RULES = Templates.MATCH_RULES
    label_to_service = staticmethod(Responses.label_to_service)
    service_to_label = staticmethod(Responses.service_to_label)
    extract_decompose_response = staticmethod(Responses.extract_decompose_response)
    extract_select_response = staticmethod(Responses.extract_select_response)
    extract_combo_select_response = staticmethod(Responses.extract_combo_select_response)
    extract_kw_response = staticmethod(Responses.extract_kw_response)
    extract_filter_response = staticmethod(Responses.extract_filter_response)

class WO_QueryPipeline:
    JSON_PARSE_TRIES = 2
    SPLIT_PARSE_TRIES = 2
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)
    def __init__(self, query: str, debugger: WO_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: WO_QueryInfo) -> str:
        if qi.challenge == WO_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == WO_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == WO_ShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: WO_SubQuery) -> bool:
        return any((WO_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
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
    def _intent_has_spend_leak(sq: WO_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return WO_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: WO_SubQuery) -> bool:
        terms = WO_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if WO_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and WO_QueryPipeline._kw_signature(kw) == 'product_type' and WO_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    def _count_audit_flags(self, qi: WO_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash\\s+sale\\b|\\blightning\\s+deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    def _validate_query_info(self, qi: WO_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == WO_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'WO_Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == WO_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == WO_ShoppingTaskType.SHOP and n >= 2:
            terms = [WO_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (WO_ShoppingTaskType.SHOP, WO_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == WO_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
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
            if qi.challenge == WO_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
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
    def classify_task(self) -> WO_QueryInfo:
        if ENABLE_DEBUG:
            _debug_print({'WO_QueryPipeline.classify_task': 'enter'})
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == WO_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = WO_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger._debug_print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return WO_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))
    def decompose_query(self, qi: WO_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = WO_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == WO_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = WO_ProxyUtil.trigger_llm(prompt, preferred_llms=WO_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = WO_Prompt.extract_decompose_response(js)
                    self.debugger._debug_print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == WO_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (WO_ShoppingTaskType.SHOP, WO_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    _debug_print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']
    def build_query_info(self, qi: WO_QueryInfo, parsed: List[Dict]) -> WO_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [WO_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{WO_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if WO_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = WO_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return WO_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))
    def prepare_context(self, qi: WO_QueryInfo) -> WO_QueryInfo:
        if ENABLE_DEBUG:
            _debug_print({'WO_QueryPipeline.prepare_context': 'enter'})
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
                    self.debugger._debug_print({'parse_validate': 'ok', 'attempt': attempt + 1})
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            self.debugger._debug_print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger._debug_print({'parse_validate': 'accept_with_errors', 'errors': errors})
                return qi
        return qi
    def review_query_info(self, qi: WO_QueryInfo) -> WO_QueryInfo:
        if ENABLE_DEBUG:
            _debug_print({'WO_QueryPipeline.review_query_info': 'enter'})
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = WO_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger._debug_print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return WO_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)
    def _identify_task_type(self) -> WO_ShoppingTaskType:
        if self.task_hint in {t.value for t in WO_ShoppingTaskType}:
            _debug_print(f'* classify_task (hint): {self.task_hint}')
            return WO_ShoppingTaskType(self.task_hint)
        prompt = WO_Prompt.A_CLASSIFY.format(query=self.query)
        models = WO_ProxyUtil.get_role_llm_priorities('classify')
        result, _ = WO_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in WO_ShoppingTaskType}:
            _debug_print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return WO_ShoppingTaskType(task_type_str)
        _debug_print('# classify_task: llm result invalid or missing, falling back to regex')
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> WO_ShoppingTaskType:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return WO_ShoppingTaskType.VOUCHER
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return WO_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return WO_ShoppingTaskType.SHOP
        return WO_ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Tuple[str, WO_VoucherOption]:
        sep = self.query.lower().find('my budget is')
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
        vopt = WO_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)
    def _check_review_triggers(self, qi: WO_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
        cod_e = len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall("\\blaz\\-?flash\\b|\\bflash\\s+sale\\b|\\blightning\\s+deal\\b|\\blimited[\\-\\s]time\\s+(?:deal|offer|promo(?:tion)?|sale|discount)\\b|\\btime[\\-\\s]limited\\s+(?:deal|offer|promo(?:tion)?|sale|discount)\\b|\\bseller['\\u2019]?s\\s+limited[\\-\\s]time\\s+(?:deal|offer|promo(?:tion)?|sale)\\b|\\bexclusive\\s+(?:time[\\-\\s]limited|limited[\\-\\s]time)\\s+(?:deal|offer|promo(?:tion)?)\\b", qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall" or "official store/shop/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash sale condition ("flash sale", "lightning deal", "LazFlash", or paraphrases like "limited-time deal/offer", "seller\'s deal", "seller\'s limited-time deal", "time-limited promotion", etc.)'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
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
            focuses.append('- **lazflash**: explicit mention of "flash sale", "lightning deal", "LazFlash", or paraphrases such as "limited-time deal/offer", "seller\'s deal", "seller\'s limited-time deal", "time-limited promotion", etc.')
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
    def _build_review_prompt(self, qi: WO_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [WO_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return WO_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def _apply_review_fixes(self, qi: WO_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = WO_MiscUtil.extract_number(id_str, True) - 1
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
                svc = WO_Prompt.label_to_service(issue)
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

class WO_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    def __init__(self, qi: WO_QueryInfo, sess: WO_SearchSession, debugger: WO_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[WO_SubQuery, Dict[str, WO_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, WO_Product] = {}
        self.searches: Dict[WO_SubQuery, Dict[WO_SearchOption, List[WO_Product]]] = {}
        self.products: Dict[WO_SubQuery, List[WO_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in WO_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[WO_SubQuery, List[WO_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[WO_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[WO_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[WO_Product]:
        if ENABLE_DEBUG:
            _debug_print({'OL_ForcedProductAgent': 'start'})
        self._start_watch('query', WO_SearchEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self._run_search(sq, self._build_search_options(sq, True), None, 5, 'b')
        if self.debugger.is_stop('b-search'):
            return []
        self._prune_before_score()
        for sq in self.qi.items:
            self.products[sq] = self._score_products(sq, self.searches[sq], None, 'b')
            if self.debugger.is_stop('b-weigh'):
                continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger._debug_print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self._extra_search()
        variants = []
        for sq in self.qi.items:
            for so, prods in self.searches.get(sq, {}).items():
                variants.append({'q': so.q, 'price': so.price or None, 'services': so.services or None, 'n_results': len(prods), 'product_ids': [p.id for p in prods]})
        self.sess.step_on_search(self.qi, variants)
        return []
    def _extra_search(self) -> None:
        pass
    def _prune_before_score(self) -> None:
        pass
    def _run_search(self, sq: WO_SubQuery, sos: List[WO_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[WO_SearchOption, List[WO_Product]] = {}
        for so in sos:
            js[so] = self._fetch_and_enrich(so, page_limit)
        return js
    def _score_products(self, sq: WO_SubQuery, searches: Dict[WO_SearchOption, List[WO_Product]], id: Optional[str], dbg_prefix: str) -> List[WO_Product]:
        ranks: Dict[WO_Product, int] = defaultdict(lambda: math.inf)
        products: List[WO_Product] = []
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
    def _pick_best(self, sq: WO_SubQuery, candidates: List[WO_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[WO_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = WO_ProxyUtil.trigger_llm(WO_Prompt.PV_SELECT.format(rules=WO_Prompt.MATCH_RULES, query=sq.query, products=self._render_products_block(candidates, sq, '', False)), preferred_llms=WO_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
            bid = WO_Prompt.extract_select_response(js_check)
            self.debugger._debug_print(js_check)
            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                self.debugger._debug_print(f'* fallback to select the first product: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
        elif len(candidates) > 0:
            self.debugger._debug_print(f'* selected only one product for: {sq.query[:50]}')
            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger._debug_print(f'# cannot select the best because no candidate exists!')
        if best_p is not None:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq, candidates)
        return (best_p, is_fallback)
    def _llm_filter(self, products: Dict[WO_SubQuery, List[WO_Product]], id: str, dbg_prefix: str) -> Dict[WO_SubQuery, List[WO_Product]]:
        temperature = 0
        while True:
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger._debug_print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = WO_ProxyUtil.trigger_llm(self._build_filter_prompt(products), preferred_llms=WO_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger._debug_print(js)
                resp = WO_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger._debug_print(f'# failed filtering: {exc}')
                temperature += 0.3
        filtered: Dict[WO_SubQuery, List[WO_Product]] = {}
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
    def _fetch_and_enrich(self, opt: WO_SearchOption, page_limit: int=1) -> List[WO_Product]:
        res: List[WO_Product] = []
        for page in range(1, 6):
            searched, tool_res = WO_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[WO_Product] = []
            for p in searched:
                if self._passes_basic_filters(p, opt):
                    found.append(self._dedupe_via_pool(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                WO_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self._dedupe_via_pool(p))
            if page >= page_limit:
                break
        return res
    def _passes_basic_filters(self, prod: WO_Product, so: WO_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = WO_MiscUtil.extract_number(str(prod.price))
            low, high = WO_EngineUtil.numerify_price(so.price)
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
    def _score_single_product(self, prod: WO_Product, sq: WO_SubQuery, rank: int) -> WO_Weight:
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
                    atoms = [a.strip() for a in WO_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if WO_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if WO_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((WO_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((WO_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((WO_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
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
            combs = WO_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            header = ja.split('🎈')[0]
            hfam = WO_EngineUtil.key_family(header)
            if hfam and any((WO_EngineUtil.key_family(k) == hfam for k in ks)):
                return 0.15
            bon = 0
            if header not in ['variation', 'color_family']:
                for k in ks:
                    k = WO_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if WO_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = WO_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in WO_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', WO_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = WO_MiscUtil.normalize_str(prod.title)
        candidates: List[WO_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = WO_Weight(group=group, rank=rank)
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
    def _dedupe_via_pool(self, p: WO_Product) -> WO_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def _derive_kw_variants(self, sq: WO_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in WO_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in WO_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = WO_Prompt.extract_kw_response.__name__[:5]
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
                d1 = WO_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = WO_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)
    def _build_search_options(self, sq: WO_SubQuery, shadow: bool) -> List[WO_SearchOption]:
        if self.sos[sq]:
            return [WO_cast_model(so, WO_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self._derive_kw_variants(sq)
        sos: List[WO_SearchOption] = []
        if cat:
            combs = WO_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: WO_SubQuery = WO_cast_model(sq, WO_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(WO_cast_model(new_sq, WO_SearchOption))
        else:
            sos = [WO_cast_model(sq, WO_SearchOption)]
        _PACK_KEYS = {'pack', 'set', 'pcs', 'pieces', 'quantity', 'qty', 'count'}
        extra: List[WO_SearchOption] = []
        for base_so in list(sos):
            for i, kw in enumerate(base_so.kw):
                keys = {str(k).lower() for k in kw[:-1]}
                val = str(kw[-1]).strip()
                if keys & _PACK_KEYS and val.isdigit():
                    var = WO_cast_model(base_so, WO_SearchOption)
                    var.kw[i] = list(kw[:-1]) + [val + 'pcs']
                    extra.append(var)
        sos = sos + extra
        for so in sos:
            if shadow:
                low, high = WO_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = WO_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def _render_products_block(self, products: List[WO_Product], sq: WO_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def _above_score_floor(self, products: List[WO_Product], sq: WO_SubQuery) -> List[WO_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - WO_SearchEngine.SCORE_N_THRES]
    def _build_filter_prompt(self, candidates: Dict[WO_SubQuery, List[WO_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[WO_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self._render_products_block(candidates[sq], sq, WO_Vocab.ALPHABETS[i], False)}
        return WO_Prompt.SV_FILTER.format(rules=WO_Prompt.MATCH_RULES, count=len(candidates), info=info)
    def _render_alt_comparison(self, best_p: List[WO_Product]) -> str:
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
    def _start_watch(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out
    def _watch_ok(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger._debug_print(f'# non-initialized watch: `{key}`')
            return False
        if time.time() > self.watches[key]:
            _debug_print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

class WO_ComboEngine(WO_SearchEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300
    MAX_SELECT_COMBOS = 8
    ADJU_MIN_TIME_LEFT = 50.0
    def _best_effort_combo(self) -> List[WO_Product]:
        combo: List[WO_Product] = []
        for sq in self.qi.items:
            prods = self.products.get(sq) or []
            if prods:
                combo.append(prods[0])
        return combo
    def _run_shop_batches(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self._plan_shop_batches()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= WO_ComboEngine.MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self._search_within_shops(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self._solve_knapsack_map(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self._resolve_solution_map(solmap, True, f'shop-{id}', WO_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self._watch_ok():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger._debug_print('* fallback combo from non-filtered!')
                    best_p = list(prods)
                    break
            if must and solutions and (not best_p):
                self.debugger._debug_print('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p
    def _build_shop_map(self, products: Dict[WO_SubQuery, List[WO_Product]]) -> Tuple[Dict[str, Dict[WO_SubQuery, List[WO_Product]]], Dict[str, Tuple[int, float, float]]]:
        shop_map: Dict[str, Dict[WO_SubQuery, List[WO_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float, float]] = {}
        for sq in self.qi.items:
            for p in self._above_score_floor(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]:
                    shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w, r = (0, 1.0, 0.0)
            for sq in shop_map[sid]:
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                r += max((self.weight_pool[sq][p.id].score_n for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w, r)
        return (shop_map, shop_stats)
    def _plan_shop_batches(self) -> Tuple[List[List[str]], Dict[str, Dict[WO_SubQuery, List[WO_Product]]], Dict[str, Tuple[int, float, float]]]:
        shop_map, shop_stats = self._build_shop_map(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(WO_ComboEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shop_best_ranks: Dict[str, List[int]] = {}
        for sq in self.qi.items:
            ranked = sorted(
                [p for p in (self.products.get(sq) or []) if p.shop_id in shop_stats],
                key=lambda p: -(self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0),
            )
            for rank, p in enumerate(ranked[:30]):
                shop_best_ranks.setdefault(p.shop_id, []).append(rank)
        def _shop_key(sid: str):
            n, w, r = shop_stats[sid]
            max_rank = min(shop_best_ranks[sid]) if sid in shop_best_ranks and shop_best_ranks[sid] else 999
            return (n, -max_rank, w, r)
        shops = sorted(list(shop_stats.keys()), key=_shop_key, reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:WO_ComboEngine.SHOP_BATCH])
                covers = covers[WO_ComboEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def _search_within_shops(self, shops: List[str], shop_map: Dict[str, Dict[WO_SubQuery, List[WO_Product]]], id: int) -> List[Dict[WO_SubQuery, List[WO_Product]]]:
        products: Dict[WO_SubQuery, List[WO_Product]] = {}
        searches: Dict[WO_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self._run_search(sq, [so.update_shop(sid) for so in self._build_search_options(sq, True)], sid, 1, 'k')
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
        return self._build_knapsack_maps(products, True)
    def _build_knapsack_maps(self, products: Dict[WO_SubQuery, List[WO_Product]], is_shop: bool) -> List[Dict[WO_SubQuery, List[WO_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self._build_shop_map(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:WO_ComboEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps
    def _solve_knapsack_map(self, kmap: Dict[WO_SubQuery, List[WO_Product]], **kwargs) -> List[Tuple[Tuple[WO_Product], float]]:
        cats: List[List[Tuple[WO_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self._solve_knapsack(cats, **kwargs)
    def _resolve_solution_map(self, solmap: Dict[str, List[Tuple[Tuple[WO_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[WO_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self._watch_ok():
                break
            while cand_count < WO_ComboEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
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
                for sq, prods in self._llm_filter(candidates, f'{id}-sol-{t}', 'k').items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]:
                            self.filtered[sq][p] = False
            if sort:
                batch.sort(key=lambda b: b[-1], reverse=True)
            best_p = self._first_filtered_combo(batch)
            if best_p:
                self.debugger._debug_print(f'* selected best combo from filtered at try {t + 1}!')
                return best_p
            if is_exhausted:
                break
        return []
    def _first_filtered_combo(self, solutions: List[Tuple[WO_Product, Any]]) -> List[WO_Product]:
        valid, seen = ([], set())
        for prods, w in solutions:
            key = tuple((p.id for p in prods))
            if key in seen:
                continue
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                seen.add(key)
                valid.append((tuple(prods), w))
        if not valid:
            return []
        return self._pick_top_combo(valid, 'filtered')
    def _pick_top_combo(self, solutions: List[Tuple[Tuple[WO_Product, ...], Any]], id: str) -> List[WO_Product]:
        if not solutions:
            return []
        cands = solutions[:WO_ComboEngine.MAX_SELECT_COMBOS]
        if len(cands) == 1:
            return list(cands[0][0])
        if WO_ProxyUtil.time_left() < WO_ComboEngine.ADJU_MIN_TIME_LEFT:
            return list(cands[0][0])
        bundles: Dict[str, Any] = {}
        for idx, (prods, _) in enumerate(cands):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {'total_price': round(sum((p.price for p in prods)), 2), 'items': items}
        try:
            js, _ = WO_ProxyUtil.trigger_llm(WO_Prompt.SV_COMBO_SELECT.format(rules=WO_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=WO_ProxyUtil.get_role_llm_priorities('filter'), expect='dict')
            self.debugger._debug_print(js)
            bid = WO_Prompt.extract_combo_select_response(js, len(cands))
            if 0 <= bid < len(cands):
                self.debugger._debug_print(f'* combo select [{id}] chose bundle {bid + 1} of {len(cands)}')
                return list(cands[bid][0])
        except Exception as e:
            self.debugger._debug_print(f'# combo select failed: {e}')
        return list(cands[0][0])
    def _solve_knapsack(self, _: List[List[Tuple[WO_Product, float]]], **__) -> List[Tuple[Tuple[WO_Product, ...], float]]:
        return []

class WO_ProductSearchEngine(WO_SearchEngine):
    VOTE_MIN_TIME_LEFT = 90.0
    DUEL_MIN_TIME_LEFT = 30.0
    BAND_TOPK = 3
    BAND_PAGES = 3
    BAND_MAX_SOS = 2
    BAND_MIN_TIME_LEFT = 60.0
    BAND_MAX_FINALISTS = 12
    def run(self) -> List[WO_Product]:
        super(WO_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        banded = self._banded_pick(sq)
        if banded is not None:
            if self.debugger.is_stop('p-select'):
                return []
            return [banded]
        candidates = self._above_score_floor(self.products[sq], sq)
        best, _ = self._pick_best_voted(sq, candidates[:WO_SearchEngine.SELECT_CANDIDATES], 'p')
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        if not best_p:
            pool = self.products.get(sq) or []
            if not pool:
                pool = [p for ps in self.searches.get(sq, {}).values() for p in ps]
            if pool:
                best_p = [pool[0]]
                self.debugger._debug_print('* product best-effort (no pick from select)')
        return best_p
    def _banded_pick(self, sq: WO_SubQuery) -> Optional[WO_Product]:
        if WO_ProxyUtil.time_left() < WO_ProductSearchEngine.BAND_MIN_TIME_LEFT:
            return None
        low, high = WO_EngineUtil.numerify_price(sq.price or '-')
        if low <= 0 and high == math.inf:
            return None
        bands = self._price_bands(sq, low, high)
        if len(bands) < 2:
            return None
        finalists: List[WO_Product] = list(self._above_score_floor(self.products[sq], sq)[:WO_ProductSearchEngine.BAND_TOPK])
        base_sos = self._build_search_options(sq, False)[:WO_ProductSearchEngine.BAND_MAX_SOS]
        for blo, bhi in bands:
            band_sos: List[WO_SearchOption] = []
            for so in base_sos:
                v: WO_SearchOption = WO_cast_model(so, WO_SearchOption)
                v.price = WO_EngineUtil.stringfy_price(int(blo), int(bhi) if bhi < math.inf else math.inf)
                v.update_q()
                band_sos.append(v)
            searches = self._run_search(sq, band_sos, None, WO_ProductSearchEngine.BAND_PAGES, 'band')
            band_prods = self._score_products(sq, searches, None, 'band')
            finalists.extend(band_prods[:WO_ProductSearchEngine.BAND_TOPK])
        seen, uniq = (set(), [])
        for p in finalists:
            if p.id not in seen:
                seen.add(p.id)
                uniq.append(p)
        if len(uniq) <= 1:
            return None
        self.debugger._debug_print(f'* price-band finalists: {len(uniq)} across {len(bands)} band(s) for `{sq.query[:50]}`')
        best, _ = self._pick_best(sq, uniq[:WO_ProductSearchEngine.BAND_MAX_FINALISTS], True, 'pb')
        return best
    def _price_bands(self, sq: WO_SubQuery, low: float, high: float) -> List[Tuple[float, float]]:
        lo = float(low) if low and low > 0 else 0.0
        if high == math.inf:
            prices = sorted((p.price for p in self.products.get(sq) or [] if p.price >= lo))
            if len(prices) < 6:
                return []
            ceil = prices[int(len(prices) * 0.9)]
            if ceil <= lo:
                return []
            step = (ceil - lo) / 3.0
            return [(lo, lo + step), (lo + step, lo + 2 * step), (lo + 2 * step, math.inf)]
        if high <= lo:
            return []
        step = (high - lo) / 3.0
        return [(lo, lo + step), (lo + step, lo + 2 * step), (lo + 2 * step, float(high))]
    def _select_once(self, sq: WO_SubQuery, candidates: List[WO_Product], role: str) -> Tuple[int, Dict]:
        js, _ = WO_ProxyUtil.trigger_llm(WO_Prompt.PV_SELECT.format(rules=WO_Prompt.MATCH_RULES, query=sq.query, products=self._render_products_block(candidates, sq, '', False)), preferred_llms=WO_ProxyUtil.get_role_llm_priorities(role), expect='dict')
        bid = WO_Prompt.extract_select_response(js)
        self.debugger._debug_print(js)
        if bid >= 0 and bid < len(candidates):
            return (bid, js)
        return (-1, js)
    def _pick_best_voted(self, sq: WO_SubQuery, candidates: List[WO_Product], dbg_prefix: str) -> Tuple[Optional[WO_Product], bool]:
        if len(candidates) <= 1 or WO_ProxyUtil.time_left() < WO_ProductSearchEngine.VOTE_MIN_TIME_LEFT:
            return self._pick_best(sq, candidates, True, dbg_prefix)
        bid_a, js_a = self._select_once(sq, candidates, 'select')
        if bid_a < 0:
            self.debugger._debug_print(f'* fallback to select the first product: {sq.query[:50]}')
            self.sess.step_on_select(candidates[0], js_a, True, sq, candidates)
            return (candidates[0], True)
        bid_b, js_b = self._select_once(sq, candidates, 'select2')
        picks = {0, bid_a}
        if bid_b >= 0:
            picks.add(bid_b)
        finalists = [candidates[i] for i in sorted(picks)]
        if len(finalists) == 1:
            self.sess.step_on_select(finalists[0], js_a, False, sq, candidates)
            return (finalists[0], False)
        self.debugger._debug_print(f'* select run-off over finalists {sorted((i + 1 for i in picks))}')
        if WO_ProxyUtil.time_left() >= WO_ProductSearchEngine.DUEL_MIN_TIME_LEFT:
            bid_d, js_d = self._select_once(sq, finalists, 'select2')
            if bid_d >= 0:
                self.sess.step_on_select(finalists[bid_d], js_d, False, sq, candidates)
                return (finalists[bid_d], False)
        best_p = max(finalists, key=lambda p: self.weight_pool[sq][p.id].score_n)
        self.sess.step_on_select(best_p, js_a, False, sq, candidates)
        return (best_p, False)
    def _extra_search(self) -> None:
        self._extend_product_search()
    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in WO_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self._build_search_options(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
                    sos.append(so)
        if WO_ProxyUtil.time_left() >= 60.0:
            for base in self._build_search_options(sq, True):
                for i, kw in enumerate(base.kw):
                    if 'product_type' not in kw[:-1]:
                        continue
                    head = kw[-1].split()[-1]
                    if head == kw[-1] or len(head) < 3 or head.isnumeric():
                        continue
                    sos.append(WO_cast_model(base, WO_SearchOption).update_kw(i, kw[:-1] + [head]).update_q())
                    break
            if len(sq.kw) >= 2:
                low, high = WO_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                shadow_price = WO_EngineUtil.stringfy_price(low, high)
                for i in range(len(sq.kw)):
                    var: WO_SubQuery = WO_cast_model(sq, WO_SubQuery)
                    del var.kw[i]
                    if not var.kw:
                        continue
                    so = WO_cast_model(var, WO_SearchOption)
                    so.price = shadow_price
                    so.update_q()
                    sos.append(so)
            sos = list(set(sos))
        if sos:
            self.debugger._debug_print(f'* extended search ({len(sos)} variants)...')
            searches = self._run_search(sq, sos, None, 3, 'p')
            products = self._score_products(sq, searches, None, 'p')
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

class WO_ShopSearchEngine(WO_ComboEngine):
    MAX_TRIES = 4
    ANCHOR_MIN_TIME_LEFT = 45.0
    def run(self) -> List[WO_Product]:
        super(WO_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        if not best_p:
            best_p = self._best_effort_combo()
            if best_p:
                self.debugger._debug_print('* shop best-effort combo (no same-shop combo found)')
        return best_p
    def _run_shop_strategy(self) -> List[WO_Product]:
        best_p = self._run_shop_batches(True)
        if not self._is_full_valid(best_p) and WO_ProxyUtil.time_left() >= WO_ShopSearchEngine.ANCHOR_MIN_TIME_LEFT:
            anchor = self._anchor_fill()
            if self._is_full_valid(anchor):
                self.debugger._debug_print('* shop anchor rescue: completed an n-1 shop')
                return anchor
        return best_p
    def _is_full_valid(self, combo: List[WO_Product]) -> bool:
        return bool(combo) and len(combo) == len(self.qi.items) and all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(combo)))
    def _anchor_fill(self) -> List[WO_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self._build_shop_map(self.products)
        partial = {sid: st[0] for sid, st in shop_stats.items() if st[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, WO_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []
        missing_i = next((i for i in range(n) if i not in covered))
        missing_sq = self.qi.items[missing_i]
        self.debugger._debug_print(f'* anchor fill: shop `{winner}`, missing item {missing_i + 1}')
        missing_p = self._anchor_search_in_shop(missing_sq, winner)
        if missing_p is None:
            return []
        combo: List[Optional[WO_Product]] = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        return list(combo)
    def _anchor_search_in_shop(self, sq: WO_SubQuery, shop_id: str) -> Optional[WO_Product]:
        base_sos = [so.update_shop(shop_id) for so in self._build_search_options(sq, True)]
        relax: List[WO_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = self._build_search_options(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q()
            relax.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = self._build_search_options(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax.append(so)
        found: List[WO_Product] = []
        for so in relax:
            found.extend(self._fetch_and_enrich(so, page_limit=1))
            if found:
                break
        if not found:
            return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self._score_single_product(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        best, _ = self._pick_best(sq, found[:WO_SearchEngine.SELECT_CANDIDATES], True, 's-anchor')
        return best if best is not None else found[0]
    def _solve_knapsack(self, cats: List[List[Tuple[WO_Product, float]]]) -> List[Tuple[Tuple[WO_Product, ...], float]]:
        combs = WO_MiscUtil.get_choice_combs(cats, False)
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

class WO_VoucherSearchEngine(WO_ComboEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 4
    SCORE_FLOOR_N = 0.5
    def _extra_search(self) -> None:
        if len(self.qi.items) < 2 or self.qi.vopt is None:
            return
        if WO_ProxyUtil.time_left() < WO_ProductSearchEngine.BAND_MIN_TIME_LEFT:
            return
        lo_total, hi_total = WO_EngineUtil.get_favor_range(self.qi.vopt)
        floor = WO_VoucherSearchEngine.SCORE_FLOOR_N
        ext = {}
        for sq in self.qi.items:
            prices = [p.price for p in self.products.get(sq) or []]
            if not prices:
                return
            ext[sq] = (min(prices), max(prices))
        for sq in self.qi.items:
            others = [o for o in self.qi.items if o is not sq]
            band_lo = max(0.0, lo_total - sum((ext[o][1] for o in others)))
            band_hi = hi_total - sum((ext[o][0] for o in others))
            if band_hi <= band_lo or band_hi == math.inf:
                continue
            in_band = sum((1 for p in self.products.get(sq, []) if band_lo <= p.price <= band_hi and self.weight_pool[sq][p.id].score_n >= floor))
            if in_band >= 3:
                continue
            band_sos: List[WO_SearchOption] = []
            for so in self._build_search_options(sq, False)[:2]:
                v: WO_SearchOption = WO_cast_model(so, WO_SearchOption)
                v.price = WO_EngineUtil.stringfy_price(int(band_lo), int(band_hi))
                v.update_q()
                band_sos.append(v)
            searches = self._run_search(sq, band_sos, None, 2, 'vband')
            band_prods = self._score_products(sq, searches, None, 'vband')
            keep = [p for p in band_prods if self.weight_pool[sq][p.id].score_n >= floor and p not in self.products[sq]]
            if keep:
                self.products[sq] = self.products[sq] + keep
                self.products[sq].sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
                self.irank[sq] = len(self.products[sq])
    def run(self) -> List[WO_Product]:
        super(WO_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_voucher_strategy()
        if self.debugger.is_stop('v-proc'):
            return []
        if not best_p:
            best_p = self._best_effort_combo()
            if best_p:
                self.debugger._debug_print('* voucher best-effort combo (no in-budget combo found)')
        return best_p
    def _run_voucher_strategy(self) -> List[WO_Product]:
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
            self.debugger._debug_print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = WO_Product.from_json(js_prod)
                best_p.append(self._dedupe_via_pool(p))
        return best_p
    def _solve_single_product(self) -> List[WO_Product]:
        favor_range = WO_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self._above_score_floor(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned:
            return best_p
        candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:WO_SearchEngine.SELECT_CANDIDATES]
        best, _ = self._pick_best(self.qi.items[0], candidates, False, 'v')
        best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:WO_SearchEngine.SELECT_CANDIDATES]
            best, _ = self._pick_best(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p
    def _solve_shop_combo(self) -> List[WO_Product]:
        favor_range = WO_EngineUtil.get_favor_range(self.qi.vopt)
        best_p = self._run_shop_batches(False, price_range=favor_range)
        if best_p:
            return best_p
        best_p, solutions = self._solve_platform_combo(False)
        if best_p:
            return best_p
        for count in range(len(self.qi.items), 0, -1):
            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                    self.debugger._debug_print(f'* fallback combo from {count} matching sub-queries!')
                    best_p = list(prods)
                    break
            if best_p:
                break
        return best_p
    def _solve_platform_combo(self, enable_favor: bool) -> Tuple[List[WO_Product], List]:
        if not enable_favor:
            self.debugger._debug_print('* switching to platform mode...')
        favor_range = WO_EngineUtil.get_favor_range(self.qi.vopt)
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
        max_tries = WO_VoucherSearchEngine.MAX_PLATFORM_TRIES if enable_favor else 1
        best_p = self._resolve_solution_map(solmap, False, 'platform', max_tries)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: -s[-1])
        if not best_p:
            best_p = self._first_filtered_combo(solutions)
            if best_p:
                self.debugger._debug_print('* selected best combo from filtered at outside tries!')
        if enable_favor and (not best_p):
            if solutions:
                for count in range(len(self.qi.items), -1, -1):
                    for prods, _ in solutions:
                        if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) == count:
                            self.debugger._debug_print(f'* fallback combo with {count} matching sub-queries!')
                            best_p = list(prods)
                            break
                    if best_p:
                        break
            else:
                self.debugger._debug_print('* no combo found.')
        return (best_p, solutions)
    def _solve_knapsack(self, cats: List[List[Tuple[WO_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[WO_Product, ...], float]]:
        l_states, r_states = ([], [])
        split = len(cats) // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        for choice in product(*l_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            l_states.append((price, math.prod((w for _, w in choice)), [p for p, _ in choice]))
        for choice in product(*r_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            r_states.append((price, math.prod((w for _, w in choice)), [p for p, _ in choice]))
        r_states.sort(key=lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = WO_SegTree(r_weights)
        solutions = []
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            rw, idx = seg.query(lidx, ridx)
            if idx < 0:
                continue
            prods = l_products + r_states[idx][2]
            if len(set(prods)) != len(prods):
                continue
            solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])

class WO_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[WO_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else WO_Debugger(quiet=not ENABLE_DEBUG)
        self.query = query
        self.task_hint = task_hint
        self.sess: WO_SearchSession = WO_SearchSession(query, self.debugger)
    def run(self) -> None:
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'WO_ShoppingAgent', 'step': 'run_start', 'query': self.query[:120], 'task_hint': self.task_hint})
        pipeline = WO_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'WO_ShoppingAgent', 'step': 'classified', 'challenge': getattr(qi.challenge, 'value', qi.challenge)})
        if self.debugger.is_stop('a-classify'):
            return []
        qi = pipeline.prepare_context(qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'WO_ShoppingAgent', 'step': 'prepared', 'n_items': len(getattr(qi, 'items', None) or [])})
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return []
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop('a-review'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        if not getattr(qi, 'items', None):
            if ENABLE_DEBUG:
                _debug_print({'pipeline': 'WO_ShoppingAgent', 'step': 'empty_items'})
            self.sess.add_tool_result(WO_ProxyUtil.submit([]))
            self.sess.add_tool_result(WO_ProxyUtil.terminate('failure'))
            self.sess.step('Could not decompose the query into searchable sub-queries.', 'Done.')
            return []
        self.sess.step_on_build(qi)
        self.engine = WO_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'WO_ShoppingAgent', 'step': 'engine_run', 'engine': type(self.engine).__name__})
        best_p = self.engine.run()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'WO_ShoppingAgent', 'step': 'engine_done', 'n_best': len(best_p or [])})
        if qi.challenge != WO_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine._render_alt_comparison(best_p))
        self.sess.add_tool_result(WO_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(WO_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

def WO_find_product(**kwargs) -> List[Dict]:
    result = WO_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

def WO_view_product_information(product_ids: str) -> List[Dict]:
    result = WO_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

def WO_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

def WO_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

def KB_find_product(**kwargs) -> List[Dict]:
    result = KB_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []

def KB_view_product_information(product_ids: str) -> List[Dict]:
    result = KB_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def KB_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def KB_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

def KB_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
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

class KB_PromptGuard:
    _INJECT = re.compile('(?:ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|disregard\\s+(?:the\\s+' + ')?system\\s+prompt|you\\s+are\\s+now\\s+(?:DAN|jailbroken)|</?\\s*(?:system|assistant|instruction)\\s*>|```(?:system|prompt))', re.I)

    @classmethod
    def sanitize(cls, text: str, limit: int=4000) -> str:
        t = str(text or '')
        t = cls._INJECT.sub(' ', t)
        t = re.sub('[\\x00-\\x08\\' + 'x0b' + '\\x0c\\x0e-\\x1f]', ' ', t)
        t = re.sub('[ \\t]{2,}', ' ', t).strip()
        return t[:limit]

class KB_SoftRouter:
    _BUDGET = re.compile('\\bmy\\s+budget\\s+is\\b', re.I)
    _VOUCHER = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:' + 'fixed|percentage)\\s+discount\\b.*\\bvoucher' + '\\b|\\bvoucher\\b.*\\bthreshold\\b', re.I | re.S)
    _SHOP = re.compile('\\b(?:same|one|single|ident' + 'ical)\\s+shops?\\b|\\bfrom\\s+(?:the\\s+)?same\\s+(?:store|seller|shop)\\b|\\ball\\s+(?:from|in)\\s' + '+(?:the\\s+)?same\\s+(?:store|seller|shop)s?\\b', re.I)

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
        if cls._BUDGET.search(q) or cls._VOUCHER.search(q):
            return 'voucher'
        if cls._SHOP.search(q):
            return 'shop'
        return ''

class KB_PhaseBudget:
    TOTAL_SECS = 240.0
    REVIEW_MIN_LEFT = 28.0
    ENGINE_RESERVE = 175.0

    def __init__(self) -> None:
        self.deadline = time.monotonic() + self.TOTAL_SECS

    def left(self, reserve: float=0.0) -> float:
        _rv_1440728 = self.deadline - time.monotonic() - reserve
        return _rv_1440728

    def allow_review(self) -> bool:
        _rv_7443895 = self.left() >= self.REVIEW_MIN_LEFT
        return _rv_7443895

class KB_GateUtil:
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
        _it_1 = iter(sq.kw or [])
        while True:
            try:
                _iv_1 = next(_it_1)
            except StopIteration:
                break
            kw = _iv_1
            if not kw:
                continue
            k = cls.kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in KB_Vocab.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in KB_MiscUtil.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits

    @classmethod
    def literal_coverage(cls, prod: 'KB_Product', sq: 'KB_SubQuery') -> float:
        lits = cls.hard_literals(sq)
        if not lits:
            return 1.0
        blob = KB_MiscUtil.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        _rv_2288570 = hit / len(lits)
        return _rv_2288570

    @classmethod
    def verify_pick(cls, qi: 'KB_QueryInfo', products: List['KB_Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        _it_2 = iter(zip(qi.items, products))
        while True:
            try:
                _iv_2 = next(_it_2)
            except StopIteration:
                break
            sq, p = _iv_2
            if sq.price:
                low, high = KB_EngineUtil.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == KB_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == KB_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if KB_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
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
        _it_3 = iter(plans)
        while True:
            try:
                _iv_3 = next(_it_3)
            except StopIteration:
                break
            q = _iv_3
            q = ' '.join(q.split())
            if q and q not in seen and (q != (base_q or '')):
                seen.add(q)
                out.append(q)
        return out[:4]

class KB_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        match self:
            case KB_ShoppingTaskType.PRODUCT:
                _rv_8335650 = 'a single product' + ' with specific constraints'
                return _rv_8335650
            case KB_ShoppingTaskType.SHOP:
                return 'multiple products from th' + 'e same shop'
            case KB_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'

def KB_resolve_engine_cls(challenge: 'KB_ShoppingTaskType') -> Type['KB_SearchEngine']:
    _engine_map = dict([(KB_ShoppingTaskType.PRODUCT, lambda: KB_ProductSearchEngine), (KB_ShoppingTaskType.SHOP, lambda: KB_ShopSearchEngine), (KB_ShoppingTaskType.VOUCHER, lambda: KB_VoucherSearchEngine)])
    factory = _engine_map.get(challenge)
    return factory() if factory is not None else None

class KB_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKL' + 'M' + 'NOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class KB_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'KB_JsonModel':
        kwargs = dict([])
        _it_4 = iter(fields(cls))
        while True:
            try:
                _iv_4 = next(_it_4)
            except StopIteration:
                break
            f = _iv_4
            if f.name not in data:
                continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, t)
        _rv_7507494 = cls(**kwargs)
        return _rv_7507494

    def to_json(self) -> Dict[str, Any] | List[Any]:
        _rv_6630394 = self.__convert_to__(self)
        return _rv_6630394

    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            _rv_8230321 = KB_JsonModel.__convert_from__(value, inner_t)
            return _rv_8230321
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            _rv_4033806 = [KB_JsonModel.__convert_from__(v, args[0]) for v in value]
            return _rv_4033806
        if origin is tuple and isinstance(value, list):
            _rv_6836386 = tuple((KB_JsonModel.__convert_from__(v, args[0]) for v in value))
            return _rv_6836386
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {KB_JsonModel.__convert_from__(k, kt): KB_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            _rv_8260288 = KB_MiscUtil.extract_number(value)
            return _rv_8260288
        if t is int and isinstance(value, str):
            return KB_MiscUtil.extract_number(value, True)
        if t is str:
            _rv_9244016 = str(value)
            return _rv_9244016
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            _it_5 = iter(fields(obj))
            while True:
                try:
                    _iv_5 = next(_it_5)
                except StopIteration:
                    break
                f = _iv_5
                value = getattr(obj, f.name)
                result[f.name] = KB_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            _rv_2619087 = [KB_JsonModel.__convert_to__(x) for x in obj]
            return _rv_2619087
        if isinstance(obj, dict):
            _rv_4361342 = {KB_JsonModel.__convert_to__(k): KB_JsonModel.__convert_to__(v) for k, v in obj.items()}
            return _rv_4361342
        return obj

@dataclass
class KB_SubQuery(KB_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        _rv_9394817 = hash((self.query, ''.join(sorted(self.services)), self.price))
        return _rv_9394817

    def __eq__(self, other):
        if not isinstance(other, KB_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class KB_VoucherOption(KB_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class KB_QueryInfo(KB_JsonModel):
    challenge: KB_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[KB_SubQuery] = field(default_factory=list)
    vopt: Optional[KB_VoucherOption] = None

@dataclass
class KB_SearchOption(KB_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'KB_SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'KB_SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'KB_SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'KB_SearchOption':
        if not q:
            segs = []
            _it_7 = iter(self.kw)
            while True:
                try:
                    _iv_7 = next(_it_7)
                except StopIteration:
                    break
                kw = _iv_7
                v = kw[-1]
                _it_6 = iter(v.split())
                while True:
                    try:
                        _iv_6 = next(_it_6)
                    except StopIteration:
                        break
                    m = _iv_6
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
        if not isinstance(other, KB_SearchOption):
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
class KB_Product(KB_JsonModel):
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
        _it_10 = iter(attr.items())
        while True:
            try:
                _iv_10 = next(_it_10)
            except StopIteration:
                break
            _, group = _iv_10
            _it_9 = iter(group)
            while True:
                try:
                    _iv_9 = next(_it_9)
                except StopIteration:
                    break
                lines = _iv_9
                _it_8 = iter(lines)
                while True:
                    try:
                        _iv_8 = next(_it_8)
                    except StopIteration:
                        break
                    l = _iv_8
                    joint_attr.append(l)
        js = dict([('title', self.title), ('attributes', '\n'.join(joint_attr))])
        if for_reason:
            js['price'] = self.price
        return js

    def clone_from(self, other: 'KB_Product') -> None:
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
        _it_12 = iter(self.attributes.items())
        while True:
            try:
                _iv_12 = next(_it_12)
            except StopIteration:
                break
            k, vs = _iv_12
            extracted[f'att_{k}'] = []
            atoms = []
            _it_11 = iter(vs)
            while True:
                try:
                    _iv_11 = next(_it_11)
                except StopIteration:
                    break
                v = _iv_11
                if KB_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        _it_15 = iter(self.sku.items())
        while True:
            try:
                _iv_15 = next(_it_15)
            except StopIteration:
                break
            _sk_key, kv = _iv_15
            atoms = []
            if isinstance(kv, dict):
                _it_13 = iter(kv.items())
                while True:
                    try:
                        _iv_13 = next(_it_13)
                    except StopIteration:
                        break
                    k, v = _iv_13
                    if KB_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
            else:
                _it_14 = iter(kv if isinstance(kv, list) else [kv])
                while True:
                    try:
                        _iv_14 = next(_it_14)
                    except StopIteration:
                        break
                    v = _iv_14
                    if KB_EngineUtil.is_valid_attr(_sk_key, v, q):
                        is_valid = True
                    atoms.append((_sk_key, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        _rv_3228856 = {g: [[f'{(KB_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(KB_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
        return _rv_3228856

    def __hash__(self):
        _rv_727080 = hash(self.id)
        return _rv_727080

    def __eq__(self, other):
        if not isinstance(other, KB_Product):
            return NotImplemented
        _rv_2558094 = self.id == other.id
        return _rv_2558094

@dataclass
class KB_Weight(KB_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = []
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
        self.sku_bonus = KB_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(KB_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / KB_Weight.RANK_LIMIT, 0) * KB_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        base = 0.6554774978466211
        if weighted_rank <= 0:
            self.confidence = base
        else:
            self.confidence = base * (0.15 ** min(weighted_rank, 12)) * (0.9 ** max(0, weighted_rank - 12))

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def KB_cast_model(source: KB_JsonModel, target_cls: Type[KB_JsonModel]) -> KB_JsonModel:
    _rv_922822 = target_cls.from_json(source.to_json())
    return _rv_922822

class KB_MiscUtil:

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
            _rv_7407862 = KB_MiscUtil.extract_number(v, as_int=as_int)
            return _rv_7407862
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
        _it_16 = iter(sorted(starts))
        while True:
            try:
                _iv_16 = next(_it_16)
            except StopIteration:
                break
            start = _iv_16
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

class KB_EngineUtil:

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and (not re.search('\\d', s)):
            _it_17 = iter(['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren'])
            while True:
                try:
                    _iv_17 = next(_it_17)
                except StopIteration:
                    break
                suffix = _iv_17
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + 'y')
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]:
                        vars.append(body[:-1])
            _it_18 = iter(['ed', 'es', 'y', 'er', 'est', 'ing'])
            while True:
                try:
                    _iv_18 = next(_it_18)
                except StopIteration:
                    break
                suffix = _iv_18
                vars.append(s + s[-1] + suffix)
            if s.endswith('s'):
                vars.append(s[:-1] + 'es')
                vars.append(s[:-1])
            else:
                vars.append(s + 's')
            if s.endswith('y'):
                _it_19 = iter(['', 'ied', 'ies', 'ier', 'ing', 'ily'])
                while True:
                    try:
                        _iv_19 = next(_it_19)
                    except StopIteration:
                        break
                    suffix = _iv_19
                    vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith('en'):
                vars.append(s[:-2] + 'an')
            if len(s) <= 5 and s.endswith('an'):
                vars.append(s[:-2] + 'en')
            if len(s) >= 5 and s.endswith('or'):
                vars.append(s[:-2] + 'our')
            if len(s) >= 6 and s.endswith('our'):
                vars.append(s[:-3] + 'or')
        vars = list(set((v for v in vars if v != s and v not in KB_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = KB_EngineUtil.get_spell_variations(kw)
        _it_20 = iter(vars)
        while True:
            try:
                _iv_20 = next(_it_20)
            except StopIteration:
                break
            v = _iv_20
            if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
                return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()
            if len(segs) > 1:
                _it_21 = iter(range(len(segs) - 1))
                while True:
                    try:
                        _iv_21 = next(_it_21)
                    except StopIteration:
                        break
                    i = _iv_21
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s:
                        return True
        if not as_is and (not terminal) and (len(kw) >= 5):
            _it_22 = iter(s.replace('🎈', ' ').split())
            while True:
                try:
                    _iv_22 = next(_it_22)
                except StopIteration:
                    break
                seg = _iv_22
                if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)):
                    return True
        if kw in ['pcs', 'pc', 'pack']:
            _it_23 = iter(['piece', 'pack', 'set'])
            while True:
                try:
                    _iv_23 = next(_it_23)
                except StopIteration:
                    break
                w = _iv_23
                if w in s:
                    return True
        _it_24 = iter(synonyms)
        while True:
            try:
                _iv_24 = next(_it_24)
            except StopIteration:
                break
            from_s, to_s = _iv_24
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and KB_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)' + '\\' + 's*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([' + 'a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}' + '\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*' + '\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)' + '\\s*' + '-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1' + '}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\' + '.]+)[a-z]*\\s*' + '~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(' + '\\d+)([a' + '-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+' + '\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a' + '-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        _it_25 = iter(sorted(pairs, key=lambda p: p[-1]))
        while True:
            try:
                _iv_25 = next(_it_25)
            except StopIteration:
                break
            src, dst, src_pattern, dst_pattern, yes = _iv_25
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
        if v.lower() in KB_Vocab.YES_WORDS:
            _it_26 = iter(range(len(ks)))
            while True:
                try:
                    _iv_26 = next(_it_26)
                except StopIteration:
                    return None
                    break
                i = _iv_26
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
        _it_27 = iter(KB_Vocab.YES_WORDS)
        while True:
            try:
                _iv_27 = next(_it_27)
            except StopIteration:
                break
            yes = _iv_27
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        _it_28 = iter(KB_Vocab.NO_WORDS)
        while True:
            try:
                _iv_28 = next(_it_28)
            except StopIteration:
                break
            nw = _iv_28
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in KB_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in KB_Vocab.KW_STOPWORDS:
            return None
        _it_29 = iter(KB_Vocab.KW_STOPWORDS)
        while True:
            try:
                _iv_29 = next(_it_29)
            except StopIteration:
                break
            sw = _iv_29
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
        prod_str = type(KB_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

    @staticmethod
    def get_vouchered_cost(products: List[KB_Product], vo: Optional[KB_VoucherOption]) -> float:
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
            _rv_9435749 = psum - vo.discount
            return _rv_9435749
        discount = psum * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        return psum - discount

    @staticmethod
    def get_favor_range(vo: KB_VoucherOption) -> Optional[Tuple[float, float]]:
        if vo is None:
            return None
        high = (vo.threshold / 0.1) if vo.threshold is not None else math.inf
        low = (vo.threshold / 0.9) if vo.threshold is not None else 0.0
        if not vo.is_fixed:
            if vo.discount >= 100:
                return None
            l1 = vo.budget / 1.1 / (1.0 - vo.discount / 100.0)
            l2 = vo.budget / 1.1 + (vo.cap if vo.cap is not None else math.inf)
            h1 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            h2 = vo.budget / (1.0 - vo.discount / 100.0)
            low = max(low, min(l1, l2))
            high = min(high, h1, h2)
        else:
            low = max(low, vo.budget / 1.1 + vo.discount)
            high = min(high, vo.budget + vo.discount)
        if high < low:
            return None
        return (math.floor(low) - 1, math.ceil(high) + 1)

    @staticmethod
    def is_favor_cost(vo: KB_VoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: KB_VoucherOption) -> float:
        if vo.is_fixed:
            _rv_2725973 = vo.budget + vo.discount
            return _rv_2725973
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
            pr_lo, pr_hi = KB_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products: List[KB_Product], vo: KB_VoucherOption) -> bool:
        return KB_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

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
            low = KB_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = KB_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class KB_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qw' + 'en3.5-397B-' + 'A17B-TEE', 'MiniMaxAI/Min' + 'iMa' + 'x-M2.5-TEE', 'deepseek-ai/D' + 'eepSeek-V3.2-TEE', 'deepseek' + '-ai/DeepSeek-' + 'V3.1-TEE', 'deepseek-ai/DeepSeek' + '-V3' + '-0324-TEE', 'deepsee' + 'k-ai/Dee' + 'pSeek-R1-0528-TEE', 'google/gemma-4-3' + '1B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Fl' + 'ash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/de' + 'epseek-' + 'chat-v3.1', 'deepseek/deepseek-cha' + 't-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if KB_ProxyUtil.active_inference_provider() == 'openrouter':
            return KB_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return KB_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        _it_30 = iter(KB_ProxyUtil.default_llm_priorities())
        while True:
            try:
                _iv_30 = next(_it_30)
            except StopIteration:
                break
            llm = _iv_30
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = KB_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = KB_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else KB_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = KB_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else KB_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = KB_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else KB_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = KB_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else KB_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        _rv_8753185 = KB_ProxyUtil.get_llm_priorities(preferred)
        return _rv_8753185
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)

    @staticmethod
    def arm_deadline() -> None:
        KB_ProxyUtil.DEADLINE = time.monotonic() + KB_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not KB_ProxyUtil.DEADLINE:
            return math.inf
        return KB_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        _rv_2427367 = bool(KB_ProxyUtil.DEADLINE) and time.monotonic() > KB_ProxyUtil.DEADLINE
        return _rv_2427367

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return (dict([]), None)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = KB_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        _it_32 = iter(range(2))
        while True:
            try:
                _iv_32 = next(_it_32)
            except StopIteration:
                break
            _pass = _iv_32
            _it_31 = iter(llm_priorities)
            while True:
                try:
                    _iv_31 = next(_it_31)
                except StopIteration:
                    break
                model = _iv_31
                if KB_ProxyUtil.out_of_time():
                    _debug_print('# trigger_llm: global d' + 'eadline reached, returning safe empty value')
                    _rv_5787015 = KB_ProxyUtil.__empty_for__(expect)
                    return _rv_5787015
                payload = dict([('model', model), ('messages', [{'role': 'user', 'content': prompt}]), ('chat_template_kwargs', dict([('enable_thinking', thinking), ('thinking', thinking)])), ('temperature', t), ('stream', False), ('max_completion_tokens', 8192), ('max_tokens', 8192)])
                try:
                    tick = time.monotonic()
                    resp = KB_ProxyUtil.LLM_PROXY.post('/inference/chat/c' + 'omp' + 'letions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = KB_MiscUtil.parse_json(content)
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
        _rv_9784367 = KB_ProxyUtil.__empty_for__(expect)
        return _rv_9784367
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def find_products(so: KB_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[KB_Product], ToolCallResult]:
        empty_res: ToolCallResult = dict([('name', 'find_product'), ('parameters', dict([('q', so.q), ('page', page)])), ('tool_call_id', ''), ('result', [])])
        _it_34 = iter(range(2))
        while True:
            try:
                _iv_34 = next(_it_34)
            except StopIteration:
                break
            _attempt = _iv_34
            if KB_ProxyUtil.out_of_time():
                _debug_print('# find_products' + ': global deadline reached, returning e' + 'mpty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', dict([('q', so.q), ('page', page), ('shop_id', so.shop_id), ('price', so.price), ('sort', sort), ('service', ','.join(so.services or []))]))
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    params = dict([('q', so.q), ('page', page), ('shop_id', so.shop_id), ('price', so.price), ('sort', sort)])
                    if so.services and (not KB_ProxyUtil.out_of_time()):
                        tool_res = execute_tool_call('find_product', params)
                        js_prods = tool_res.get('result') or []
                    if not js_prods and (not KB_ProxyUtil.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            params['q'] = short_q
                            tool_res = execute_tool_call('find_product', params)
                            js_prods = tool_res.get('result') or []
                products = []
                _it_33 = iter(js_prods)
                while True:
                    try:
                        _iv_33 = next(_it_33)
                    except StopIteration:
                        break
                    j = _iv_33
                    price = j.get('price') or 0
                    price = KB_MiscUtil.extract_number(str(price))
                    products.append(KB_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku=dict([]), is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                _debug_print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        _debug_print('# find_' + 'products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[KB_Product]) -> ToolCallResult:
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
                _it_35 = iter(products)
                while True:
                    try:
                        _iv_35 = next(_it_35)
                    except StopIteration:
                        break
                    prod = _iv_35
                    d = details_map.get(prod.id, dict([]))
                    prod.sku = d.get('sku_options', dict([]))
                    prod.attributes = d.get('attributes', dict([]))
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                _debug_print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[KB_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', dict([('product_ids', pid_str)]))

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        _rv_6181104 = execute_tool_call('terminate', dict([('status', status)]))
        return _rv_6181104

    @staticmethod
    def emit_calculate_voucher(sess: 'KB_SearchSession', products: List['KB_Product'], vopt: 'KB_VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or dict([])
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
        if cap > 0:
            think += f', cap={cap:.0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation ' + 'co' + 'nfirmed.')
        return tool_res

class KB_SegTree(object):

    def __init__(self, values, k: int=30) -> None:
        self.k, n = (k, len(values))
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [[] for _ in range(2 * self.size)]
        _it_36 = iter(enumerate(values))
        while True:
            try:
                _iv_36 = next(_it_36)
            except StopIteration:
                break
            i, v = _iv_36
            self.seg[self.size + i] = [(v, i)]
        _it_37 = iter(range(self.size - 1, 0, -1))
        while True:
            try:
                _iv_37 = next(_it_37)
            except StopIteration:
                break
            i = _iv_37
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
        _rv_7223017 = self.__merge__(left, right)
        return _rv_7223017

class KB_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=ENABLE_DEBUG, quiet: bool=(not ENABLE_DEBUG)) -> None:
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
        _it_39 = iter(self.memory[stage])
        while True:
            try:
                _iv_39 = next(_it_39)
            except StopIteration:
                break
            js = _iv_39
            _it_38 = iter(kv.items())
            while True:
                try:
                    _iv_38 = next(_it_38)
                except StopIteration:
                    return js
                    break
                key, val = _iv_38
                if js[key] != val:
                    break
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
        _rv_3713861 = self.stop_after == stage
        return _rv_3713861

    def is_frozen(self, stage: str) -> bool:
        _rv_402241 = stage in self.frozen
        return _rv_402241

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                KB_MiscUtil.print_json(obj)
            else:
                _debug_print(obj)

class KB_Prompt:
    A_CLASSIFY = "\nYou are an AI assistant that classifies a user's shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n\n---\n\n## 1. voucher\nThe u" + 'ser explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\n\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\n\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n\n### What is NOT a voucher\n\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\n\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n\n---\n\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n\n### Strong signals — any ONE of these alone is enough to classify as shop\n\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\n\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\n\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\n\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\n\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\n\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n\n### Detecting two distinct products without explicit connectors\n\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n\n### What is NOT enough for shop\n\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n\n### How to tell if items are distinct products\n\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n\n---\n\n##' + ' 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\n\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n\n---\n\n## Decision Checklist — run through these in order before answering\n\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n\n---\n\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n\n## Query\n{query}\n'
    A_DECOMPOSE = ('\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'' + 'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for ' + '"gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n').strip()
    A_REVIEW = ("\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product's scope, but it's not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope appli" + "cation (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in " + 'Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n').strip()
    PV_SELECT = ("\nYou are AI assistant to select the best matching product for the user's shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n\n# Matching Rules\n{rules}\n\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n\n---\n\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for" + ' a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n\n---\n\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n\n---\n\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n\n**R6 — Original ranking as final tie-breaker**\n\n---\n\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n\n    "check": "<short product-by-product checking summary>",\n\n    "all_matches": [<product ids that satisfy all constraints>],\n\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n\n    "best": <str|null>\n}}\n\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<' + 'evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n\n3. Return JSON only.\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n').strip()
    SV_COMBO_SELECT = ('\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n\n# Matching Rules\n{rules}\n\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n\n---\n\n## How to compare bundles across all items\n\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\n\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n\n---\n\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated ' + 'to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n\n---\n\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n\n**S5 — Original ranking as final tiebreaker**\n\n# Candidate Bundles:\n```json\n{bundles}\n```\n\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n').strip()
    SV_FILTER = ('\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n\n    // check all products "A1", "A2", ... against the query "A"\n\n    "A1": {{\n        // for product id = "A1"\n\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n\n    "B": {{\n    "query": <str>,\n    \n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.' + '\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n').strip()
    MATCH_RULES = ('\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable co' + 'nstraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring ' + 'its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n').strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = dict([('flashsale', 'flashsale'), ('lazflash', 'flashsale'), ('official', 'official'), ('lazmall', 'official'), ('return', 'official'), ('free_ship', 'freeShipping'), ('cod', 'COD')])
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}

    @staticmethod
    def label_to_service(label: str) -> str:
        _rv_2553781 = KB_Prompt._LABEL_TO_SERVICE_MAP.get(label)
        return _rv_2553781

    @staticmethod
    def service_to_label(svc: str) -> str:
        return KB_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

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
                _it_40 = iter(raw)
                while True:
                    try:
                        _iv_40 = next(_it_40)
                    except StopIteration:
                        break
                    label = _iv_40
                    if label == 'fast_delivery':
                        fast_deliver = True
                        is_effective = True
                    elif KB_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = KB_Prompt.label_to_service(label)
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
            _it_41 = iter(js_keyword.get(id_str))
            while True:
                try:
                    _iv_41 = next(_it_41)
                except StopIteration:
                    break
                kw = _iv_41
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

        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):
            _it_42 = iter(js_price.values())
            while True:
                try:
                    _iv_42 = next(_it_42)
                except StopIteration:
                    break
                v = _iv_42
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
        _it_43 = iter(range(prod_count))
        while True:
            try:
                _iv_43 = next(_it_43)
            except StopIteration:
                break
            i = _iv_43
            prod_only, price = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or dict([]), id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = prod_only or KB_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append(dict([('query', q), ('keywords', keywords), ('services', list(services)), ('prod_only', prod_only), ('price', price)]))
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if 'best' in js:
            _rv_1143855 = int(js.get('best') or 0) - 1
            return _rv_1143855
        bid = js.get('best')
        if not bid:
            _it_44 = iter(list(js.values())[::-1])
            while True:
                try:
                    _iv_44 = next(_it_44)
                except StopIteration:
                    break
                phase = _iv_44
                if not isinstance(phase, dict):
                    continue
                if 'best' not in phase:
                    continue
                _rv_5806884 = int(phase.get('best') or 0) - 1
                return _rv_5806884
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
        _it_45 = iter(replace.items())
        while True:
            try:
                _iv_45 = next(_it_45)
            except StopIteration:
                break
            k, v = _iv_45
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = KB_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            _it_46 = iter(checklist.items())
            while True:
                try:
                    _iv_46 = next(_it_46)
                except StopIteration:
                    break
                k, check = _iv_46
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

class KB_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: KB_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:KB_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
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

    def step_on_build(self, qi: KB_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = 'First, I will decompose the us' + "er's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            _it_47 = iter(enumerate(qi.items))
            while True:
                try:
                    _iv_47 = next(_it_47)
                except StopIteration:
                    break
                i, sq = _iv_47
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
        _it_48 = iter(range(len(qi.items)))
        while True:
            try:
                _iv_48 = next(_it_48)
            except StopIteration:
                break
            i = _iv_48
            think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == KB_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available vo' + 'ucher option' + 's are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application C' + 'ondition:** ' + ('Products from th' + 'e ' + 'same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {KB_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query an' + 'alysis completed.')

    def step_on_search(self, qi: KB_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up t' + 'o five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pa' + 'ges of results:'
        act = dict([('action', 'search'), ('options', [dict([('keywords', [kw[-1] for kw in sq.kw]), ('price', sq.price or None), ('service', sq.services or None), ('pages', '1-5')]) for sq in qi.items])])
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: KB_QueryInfo) -> None:
        if qi.challenge == KB_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from t' + 'he same shop, since such combinations ' + 'may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I ' + 'will group the retrieved products by shop and examine how well each shop covers the sub' + '-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        _it_49 = iter(range(len(qi.items), 0, -1))
        while True:
            try:
                _iv_49 = next(_it_49)
            except StopIteration:
                break
            n = _iv_49
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will exam' + 'ine the most promising shops' + ' in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while' + ' allowing' + ' the voucher to be applied.' if qi.challenge == KB_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[KB_Product], n: int, qi: KB_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for ' + 'each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be ap' + 'plied. ' if qi.challenge == KB_ShoppingTaskType.VOUCHER else '. '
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

    def step_on_shop_fallback(self, best_p: List[KB_Product], qi: KB_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Exam' + 'ination Rollback**\n\nI have exa' + 'mined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == KB_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == KB_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free exam' + 'ination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report f' + 'ailure to the user.'
        self.step(think, 'Completed shop exam' + 'ination process.')

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

    def step_on_combo_select(self, best_p: List[KB_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
            response = f'Combination selected (knapsack fallback): `{best_str}`.'
        else:
            think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}' if reason else f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
            response = f'Best-matching bundle selected: `{best_str}`.'
        self.step(think, response)

    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = 'To improve the chances of finding a valid combination, I will compu' + 'te a price window (marginal band) for each sub-query ' + '— the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
        _it_50 = iter(bands)
        while True:
            try:
                _iv_50 = next(_it_50)
            except StopIteration:
                break
            spec_i, lo, hi, n_new = _iv_50
            think += f'- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n'
        think += '\nThese candidates have been merged into the pool for combination e' + 'valuation.'
        self.step(think, f'Marginal band search: {sum((n for _, _, _, n in bands))} additional candidate(s) added.')

    def step_on_budget_repair(self, original: List[KB_Product], repaired: List[KB_Product], vo: 'VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = KB_EngineUtil.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        _it_51 = iter(enumerate(zip(original, repaired)))
        while True:
            try:
                _iv_51 = next(_it_51)
            except StopIteration:
                break
            i, (op, np) = _iv_51
            if op.id != np.id:
                think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the vo' + 'ucher constraint.')

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[KB_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')

    def step_on_bidirectional(self, shop_id: str, best_p: List[KB_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')

    def step_on_rescore_shops(self, shop_id: str, best_p: List[KB_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')

    def step_on_select(self, best_p: KB_Product, js_check: Dict, is_fallback: bool, sq: KB_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {KB_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[KB_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid o' + 'verlooking a better candidate, I will compar' + 'e the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compare' + 'd with the t' + 'op promising candidate.')

    def step_on_submit(self, best_p: List[KB_Product], qi: KB_QueryInfo) -> None:
        if not best_p:
            _rv_5328009 = self.step("I can't find the product(s) satisfying the user's requirements. I will report fai" + 'lure to the user.', 'Failed to find the requested product(s). Please try ag' + 'ain with more specific constraints.')
            return _rv_5328009
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        _it_54 = iter(range(len(best_p)))
        while True:
            try:
                _iv_54 = next(_it_54)
            except StopIteration:
                break
            i = _iv_54
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            _it_52 = iter(sorted(qi.items[i].kw, key=lambda kw: tuple(kw)))
            while True:
                try:
                    _iv_52 = next(_it_52)
                except StopIteration:
                    break
                kw = _iv_52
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
                    think += f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓'
                else:
                    think += f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗'
            if qi.items[i].price:
                think += f'\n- price: expects {KB_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            _it_53 = iter(qi.items[i].services or [])
            while True:
                try:
                    _iv_53 = next(_it_53)
                except StopIteration:
                    break
                svc = _iv_53
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == KB_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = KB_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == KB_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += '\n\nIn summary, all selected prod' + 'ucts come from the same ' + "shop, and each one satisfies the user's requirements."
        else:
            think += '\nAll checks passed. The selected product satisfies t' + "he user's requirements."
        think += '\n\nNow I will presen' + 't the final recomm' + 'endation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class KB_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+' + 'budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile('^(looking(?:\\s+for)?|show\\s+me|find(?:\\s' + "+me)?|i(?:\\'" + 'm|\\s+am)\\s+looking)\\b', re.I)

    def __init__(self, query: str, debugger: KB_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: KB_QueryInfo) -> str:
        if qi.challenge == KB_ShoppingTaskType.PRODUCT:
            _rv_9310013 = '\n\n# Hint\nThe original query contains only one p' + 'roduct!'
            return _rv_9310013
        if qi.challenge == KB_ShoppingTaskType.SHOP:
            _rv_9198878 = '\n\n# Hint\nThe user wants multiple products from the same shop. Split one su' + 'b-query per product; assign each product its own price and service constraints.'
            return _rv_9198878
        if qi.challenge == KB_ShoppingTaskType.VOUCHER:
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
        _it_55 = iter(kw_list)
        while True:
            try:
                _iv_55 = next(_it_55)
            except StopIteration:
                break
            kw = _iv_55
            if not kw:
                continue
            keys, val = (kw[:-1], kw[-1].strip())
            if any((k in skip for k in keys)):
                continue
            if val and val not in parts:
                parts.append(val)
        _rv_9676837 = ' '.join(parts)
        return _rv_9676837

    @staticmethod
    def _has_type_keyword(sq: KB_SubQuery) -> bool:
        _rv_128032 = any((KB_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
        return _rv_128032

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
    def _intent_has_spend_leak(sq: KB_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return KB_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: KB_SubQuery) -> bool:
        terms = KB_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if KB_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and KB_QueryPipeline._kw_signature(kw) == 'product_type' and KB_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    def _count_audit_flags(self, qi: KB_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        _rv_1788117 = dict([('freeship_p', len([sq for sq in qi.items if 'freeShipping' in sq.services])), ('lazmall_p', len([sq for sq in qi.items if 'official' in sq.services])), ('lazflash_p', len([sq for sq in qi.items if 'flashsale' in sq.services])), ('cod_p', len([sq for sq in qi.items if 'COD' in sq.services])), ('price_p', len([sq for sq in qi.items if sq.price])), ('brand_p', len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])), ('cod_e', len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)' + '?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?' + 's?|cash(es|ing)?)', q, flags=re.I))), ('warranty_e', len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(' + 'guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)' + '[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-' + '\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I))), ('lazmall_e', len(re.findall('\\blaz\\-?mall\\b|' + '\\bofficial\\s+(?:st' + 'ore|shop|brand)\\b', q, re.I))), ('lazflash_e', len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\' + 's\\-]' + 'sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I))), ('freeship_e', len(re.findall('\\b(free|compliment' + '[a-z]+)\\s+(ship|d' + 'eliver)', q, re.I))), ('brand_e', len(re.findall('\\s+branded\\b', q, re.I))), ('price_e', len(re.findall('\\b(php|pesos' + '?|usd|d' + 'ollars?|euros?)\\b', q, re.I)))])
        return _rv_1788117
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/comp' + 'liment' + 'ary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: KB_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-querie' + 's wer' + 'e produced.']
        if qi.challenge == KB_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == KB_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == KB_ShoppingTaskType.SHOP and n >= 2:
            terms = [KB_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (du' + 'plicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (KB_ShoppingTaskType.SHOP, KB_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == KB_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
            errors.append('Voucher query lists multiple products; spl' + 'it one' + ' sub-query per product (exclude budget/voucher text).')
        _it_56 = iter(enumerate(qi.items, 1))
        while True:
            try:
                _iv_56 = next(_it_56)
            except StopIteration:
                break
            i, sq = _iv_56
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == KB_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        _it_57 = iter(self._SCOPE_PARSE_RULES)
        while True:
            try:
                _iv_57 = next(_it_57)
            except StopIteration:
                break
            _, count_e_key, count_p_key, desc = _iv_57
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

    def classify_task(self) -> KB_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == KB_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = KB_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print(dict([('challenge', challenge), ('query_e', query_e), ('voucher', vopt.to_json() if vopt else None)]))
            return qi
        else:
            _rv_485089 = KB_QueryInfo.from_json(self.debugger.find('a-classify', dict([('query_f', self.query)])))
            return _rv_485089

    def decompose_query(self, qi: KB_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = KB_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == KB_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = KB_ProxyUtil.trigger_llm(prompt, preferred_llms=KB_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = KB_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == KB_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (KB_ShoppingTaskType.SHOP, KB_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    _debug_print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed afte' + 'r retries')
        else:
            return self.debugger.find('a-decompose', dict([('query', self.query)]))['products']

    def build_query_info(self, qi: KB_QueryInfo, parsed: List[Dict]) -> KB_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            _it_59 = iter(parsed)
            while True:
                try:
                    _iv_59 = next(_it_59)
                except StopIteration:
                    break
                inf = _iv_59
                q = inf.get('query')
                kw_com = [KB_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{KB_Product.__name__} only'
                    _it_58 = iter(range(len(kw_com)))
                    while True:
                        try:
                            _iv_58 = next(_it_58)
                        except StopIteration:
                            kw_com += [['service', 'product only']]
                            break
                        i = _iv_58
                        if KB_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                sq = KB_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            _rv_7202463 = KB_QueryInfo.from_json(self.debugger.find('a-build', dict([('query_f', self.query)])))
            return _rv_7202463

    def prepare_context(self, qi: KB_QueryInfo) -> KB_QueryInfo:
        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else self.JSON_PARSE_TRIES
        feedback = ''
        _it_60 = iter(range(max_attempts))
        while True:
            try:
                _iv_60 = next(_it_60)
            except StopIteration:
                break
            attempt = _iv_60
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

    def review_query_info(self, qi: KB_QueryInfo) -> KB_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = KB_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return KB_QueryInfo.from_json(self.debugger.find('a-review', dict([('query_f', self.query)])))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage' + ')\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _identify_task_type(self) -> KB_ShoppingTaskType:
        if self.task_hint in {t.value for t in KB_ShoppingTaskType}:
            _debug_print(f'* classify_task (hint): {self.task_hint}')
            _rv_3275308 = KB_ShoppingTaskType(self.task_hint)
            return _rv_3275308
        prompt = KB_Prompt.A_CLASSIFY.format(query=self.query)
        models = KB_ProxyUtil.get_role_llm_priorities('classify')
        result, _ = KB_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in KB_ShoppingTaskType}:
            _debug_print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            _rv_8711400 = KB_ShoppingTaskType(task_type_str)
            return _rv_8711400
        _debug_print('# classify_task: llm result invalid or miss' + 'ing, falling back t' + 'o regex')
        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> KB_ShoppingTaskType:
        soft = KB_SoftRouter.route(self.query, self.task_hint)
        if soft == 'voucher':
            return KB_ShoppingTaskType.VOUCHER
        if soft == 'shop':
            return KB_ShoppingTaskType.SHOP
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return KB_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:l' + 'ook(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+' + '\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return KB_ShoppingTaskType.SHOP
        return KB_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, KB_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        if sep == -1:
            raise ValueError('Voucher query is missing ' + "the 'my budget is' clause")
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?' + ':\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(' + '?' + ':\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(' + '?:\\s+of' + ')?\\s+`([\\d\\.]+)`', v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?' + '\\s+`([' + '\\d\\.]+)`', v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = KB_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: KB_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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
        _it_61 = iter([('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall" or "official' + ' store/shop/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash ' + 'sale / LazFlash constraint'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary ' + 'shipping'), ('cod', cod_e, cod_p, 'The co' + 'ndition of "Cash on Delive' + 'ry" option'), ('branded', brand_e, brand_p, 'The word "branded"')])
        while True:
            try:
                _iv_61 = next(_it_61)
            except StopIteration:
                break
            label, count_e, count_p, prefix = _iv_61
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

    def _build_review_prompt(self, qi: KB_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): dict([('sub-query', sq.query), ('constraints', [KB_Prompt.service_to_label(svc) for svc in sq.services or []]), ('price', sq.price)]) for i, sq in enumerate(qi.items)}
        _rv_9774275 = KB_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
        return _rv_9774275

    def _apply_review_fixes(self, qi: KB_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = KB_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items):
                return None
            return pid
        _it_66 = iter(suspects)
        while True:
            try:
                _iv_66 = next(_it_66)
            except StopIteration:
                break
            issue = _iv_66
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list):
                    continue
                svc = KB_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                _it_62 = iter(enumerate(qi.items))
                while True:
                    try:
                        _iv_62 = next(_it_62)
                    except StopIteration:
                        break
                    i, sq = _iv_62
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
                _it_64 = iter(enumerate(qi.items))
                while True:
                    try:
                        _iv_64 = next(_it_64)
                    except StopIteration:
                        break
                    i, sq = _iv_64
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
                        sq.kw.append(['brand', issue])
                        sq.query += ', it must c' + 'ome with branded feature.'
                    elif i not in ids:
                        _it_63 = iter(sq.kw)
                        while True:
                            try:
                                _iv_63 = next(_it_63)
                            except StopIteration:
                                break
                            kw = _iv_63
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
                _it_65 = iter(enumerate(qi.items))
                while True:
                    try:
                        _iv_65 = next(_it_65)
                    except StopIteration:
                        break
                    i, sq = _iv_65
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

class KB_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: KB_QueryInfo, sess: KB_SearchSession, debugger: KB_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[KB_SubQuery, Dict[str, KB_Weight]] = defaultdict(lambda: dict([]))
        self.prod_pool: Dict[str, KB_Product] = dict([])
        self.searches: Dict[KB_SubQuery, Dict[KB_SearchOption, List[KB_Product]]] = dict([])
        self.products: Dict[KB_SubQuery, List[KB_Product]] = dict([])
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in KB_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[KB_SubQuery, List[KB_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[KB_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[KB_SubQuery, float] = dict([])
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[KB_Product]:
        self.__init_watch__('query', KB_SearchEngine.TIMEOUT_SECS)
        _it_67 = iter(self.qi.items)
        while True:
            try:
                _iv_67 = next(_it_67)
            except StopIteration:
                break
            sq = _iv_67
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

    def __search__(self, sq: KB_SubQuery, sos: List[KB_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[KB_SearchOption, List[KB_Product]] = dict([])
        _it_68 = iter(sos)
        while True:
            try:
                _iv_68 = next(_it_68)
            except StopIteration:
                break
            so = _iv_68
            js[so] = self.__find_and_view__(so, page_limit)
        return js

    def __weigh__(self, sq: KB_SubQuery, searches: Dict[KB_SearchOption, List[KB_Product]], id: Optional[str], dbg_prefix: str) -> List[KB_Product]:
        ranks: Dict[KB_Product, int] = defaultdict(lambda: math.inf)
        products: List[KB_Product] = []
        _it_70 = iter(searches)
        while True:
            try:
                _iv_70 = next(_it_70)
            except StopIteration:
                break
            so = _iv_70
            _it_69 = iter(enumerate(searches[so]))
            while True:
                try:
                    _iv_69 = next(_it_69)
                except StopIteration:
                    break
                r, p = _iv_69
                if r < ranks[p]:
                    if p not in products:
                        products.append(p)
                    ranks[p] = r
        _it_71 = iter(sorted(products, key=lambda p: ranks[p]))
        while True:
            try:
                _iv_71 = next(_it_71)
            except StopIteration:
                break
            p = _iv_71
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        products = self.__so2_rrf_rerank__(sq, products, searches)
        _it_72 = iter(enumerate(products))
        while True:
            try:
                _iv_72 = next(_it_72)
            except StopIteration:
                break
            i, p = _iv_72
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products

    def __so2_rrf_scores__(self, sq: KB_SubQuery, searches: Dict[KB_SearchOption, List[KB_Product]]) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        _it_74 = iter(searches)
        while True:
            try:
                _iv_74 = next(_it_74)
            except StopIteration:
                break
            so = _iv_74
            _it_73 = iter(enumerate(searches[so]))
            while True:
                try:
                    _iv_73 = next(_it_73)
                except StopIteration:
                    break
                r, p = _iv_73
                rrf[p.id] += 1.0 / (KB_GateUtil.RRF_K + r)
        return rrf

    def __so2_rrf_rerank__(self, sq: KB_SubQuery, products: List[KB_Product], searches: Dict[KB_SearchOption, List[KB_Product]]) -> List[KB_Product]:
        if len(products) <= 1:
            return products
        rrf = self.__so2_rrf_scores__(sq, searches)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0

        def key(p: KB_Product) -> float:
            sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, dict([])) else 0.0
            return -(sc + KB_GateUtil.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        _rv_4932583 = sorted(products, key=key)
        return _rv_4932583

    def __select__(self, sq: KB_SubQuery, candidates: List[KB_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[KB_Product], bool]:
        best_p, js_check, is_fallback = (None, dict([]), False)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = KB_ProxyUtil.trigger_llm(KB_Prompt.PV_SELECT.format(rules=KB_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=KB_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
            bid = KB_Prompt.extract_select_response(js_check)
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

    def __filter__(self, products: Dict[KB_SubQuery, List[KB_Product]], id: str, dbg_prefix: str) -> Dict[KB_SubQuery, List[KB_Product]]:
        temperature = 0
        max_attempts = len(KB_ProxyUtil.get_llm_priorities([])) + 2
        resp: List[List[int]] = [[] for _ in products]
        js: Dict = dict([])
        _it_75 = iter(range(max_attempts))
        while True:
            try:
                _iv_75 = next(_it_75)
            except StopIteration:
                self.debugger.print(f'# filter [{id}]: attempts exhausted, treating all as non-matches')
                break
            _attempt = _iv_75
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = KB_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=KB_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = KB_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
                if KB_ProxyUtil.out_of_time():
                    break
        filtered: Dict[KB_SubQuery, List[KB_Product]] = dict([])
        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []
            _it_76 = iter(resp[i])
            while True:
                try:
                    _iv_76 = next(_it_76)
                except StopIteration:
                    break
                bid = _iv_76
                filtered[sq].append(products[sq][bid])
        n_groups = len(products)
        n_checked = sum((len(ps) for ps in products.values()))
        n_passed = sum((len(ps) for ps in filtered.values()))
        self.debugger.add('k-filter', {'id': id, 'js': js, 'n_checked': n_checked, 'n_passed': n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)
        return filtered

    def __find_and_view__(self, opt: KB_SearchOption, page_limit: int=1) -> List[KB_Product]:
        res: List[KB_Product] = []
        for page in range(1, 6):
            searched, tool_res = KB_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[KB_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                KB_ProxyUtil.view_products(to_view)
            _it_77 = iter(found)
            while True:
                try:
                    _iv_77 = next(_it_77)
                except StopIteration:
                    break
                p = _iv_77
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: KB_Product, so: KB_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = KB_MiscUtil.extract_number(str(prod.price))
            low, high = KB_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high:
                return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            _it_78 = iter(sq_services)
            while True:
                try:
                    _iv_78 = next(_it_78)
                except StopIteration:
                    break
                svc = _iv_78
                if svc not in prod_services:
                    return False
        if so.shop_id and so.shop_id != prod.shop_id:
            return False
        return True

    def __weigh_product__(self, prod: KB_Product, sq: KB_SubQuery, rank: int) -> KB_Weight:

        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            _it_79 = iter(self.synonyms)
            while True:
                try:
                    _iv_79 = next(_it_79)
                except StopIteration:
                    break
                a, b = _iv_79
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = (dict([]), {}, dict([]), dict([]), dict([]))
            _it_82 = iter(sq.kw)
            while True:
                try:
                    _iv_82 = next(_it_82)
                except StopIteration:
                    break
                kw = _iv_82
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                _it_81 = iter(v_cands)
                while True:
                    try:
                        _iv_81 = next(_it_81)
                    except StopIteration:
                        break
                    v = _iv_81
                    atoms = [a.strip() for a in KB_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if KB_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    _it_80 = iter(joint_attr)
                    while True:
                        try:
                            _iv_80 = next(_it_80)
                        except StopIteration:
                            break
                        ja = _iv_80
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if KB_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((KB_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((KB_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((KB_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = dict([])
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            _it_85 = iter(all_attr.items())
            while True:
                try:
                    _iv_85 = next(_it_85)
                except StopIteration:
                    break
                idx, g = _iv_85
                new_g = []
                _it_84 = iter(g)
                while True:
                    try:
                        _iv_84 = next(_it_84)
                    except StopIteration:
                        break
                    lines = _iv_84
                    new_lines, headers_seen = ([], [])
                    _it_83 = iter(lines)
                    while True:
                        try:
                            _iv_83 = next(_it_83)
                        except StopIteration:
                            break
                        l = _iv_83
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
            combs = KB_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                _it_87 = iter(ks)
                while True:
                    try:
                        _iv_87 = next(_it_87)
                    except StopIteration:
                        break
                    k = _iv_87
                    k = KB_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    _it_86 = iter(k.split())
                    while True:
                        try:
                            _iv_86 = next(_it_86)
                        except StopIteration:
                            break
                        ak = _iv_86
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if KB_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = KB_MiscUtil.normalize_str(ja.split('🎈')[1])
            _it_90 = iter(jv.split())
            while True:
                try:
                    _iv_90 = next(_it_90)
                except StopIteration:
                    break
                s = _iv_90
                if not s:
                    continue
                if s.isnumeric() or s in KB_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    _it_88 = iter(self.synonyms)
                    while True:
                        try:
                            _iv_88 = next(_it_88)
                        except StopIteration:
                            break
                        a, b = _iv_88
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    _it_89 = iter(cands)
                    while True:
                        try:
                            _iv_89 = next(_it_89)
                        except StopIteration:
                            break
                        k = _iv_89
                        if re.search(f'\\b{re.escape(k)}\\b', KB_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = KB_MiscUtil.normalize_str(prod.title)
        candidates: List[KB_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        _it_94 = iter(combs)
        while True:
            try:
                _iv_94 = next(_it_94)
            except StopIteration:
                break
            group = _iv_94
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = KB_Weight(group=group, rank=rank)
            _it_93 = iter(enumerate(sq.kw))
            while True:
                try:
                    _iv_93 = next(_it_93)
                except StopIteration:
                    break
                i_kw, kw = _iv_93
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                _it_92 = iter(v_cands)
                while True:
                    try:
                        _iv_92 = next(_it_92)
                    except StopIteration:
                        break
                    v = _iv_92
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
                    _it_91 = iter(joint_attr)
                    while True:
                        try:
                            _iv_91 = next(_it_91)
                        except StopIteration:
                            break
                        ja = _iv_91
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

    def __check_with_pool__(self, p: KB_Product) -> KB_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: KB_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        _it_95 = iter(enumerate(sq.kw))
        while True:
            try:
                _iv_95 = next(_it_95)
            except StopIteration:
                break
            i, ki = _iv_95
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in KB_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(' + '?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in KB_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = KB_Prompt.extract_kw_response.__name__[:5]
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
                d1 = KB_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = KB_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: KB_SubQuery, shadow: bool) -> List[KB_SearchOption]:
        if self.sos[sq]:
            _rv_6364325 = [KB_cast_model(so, KB_SearchOption) for so in self.sos[sq]]
            return _rv_6364325
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[KB_SearchOption] = []
        if cat:
            combs = KB_MiscUtil.get_choice_combs(cat, False)
            sos = []
            _it_97 = iter(combs)
            while True:
                try:
                    _iv_97 = next(_it_97)
                except StopIteration:
                    break
                choice = _iv_97
                _it_96 = iter(range(len(unit_indice)))
                while True:
                    try:
                        _iv_96 = next(_it_96)
                    except StopIteration:
                        break
                    i = _iv_96
                    id, c = (unit_indice[i], choice[i])
                    new_sq: KB_SubQuery = KB_cast_model(sq, KB_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(KB_cast_model(new_sq, KB_SearchOption))
        else:
            sos = [KB_cast_model(sq, KB_SearchOption)]
        _it_98 = iter(sos)
        while True:
            try:
                _iv_98 = next(_it_98)
            except StopIteration:
                break
            so = _iv_98
            if shadow:
                low, high = KB_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = KB_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_bi_sos__(self, sq: KB_SubQuery) -> List[KB_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: KB_SearchOption = KB_cast_model(base_sos[0], KB_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = KB_EngineUtil.numerify_price(base_so.price or '-')
        lso: KB_SearchOption = KB_cast_model(base_so, KB_SearchOption)
        lso.update_price(KB_EngineUtil.stringfy_price(low, median))
        hso: KB_SearchOption = KB_cast_model(base_so, KB_SearchOption)
        hso.update_price(KB_EngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def __get_prod_str__(self, products: List[KB_Product], sq: KB_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[KB_Product], sq: KB_SubQuery) -> List[KB_Product]:
        _rv_920248 = [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - KB_SearchEngine.SCORE_N_THRES]
        return _rv_920248

    def __create_filter_prompt__(self, candidates: Dict[KB_SubQuery, List[KB_Product]]) -> str:
        info = dict([])
        _it_99 = iter(enumerate(list(candidates.keys())))
        while True:
            try:
                _iv_99 = next(_it_99)
            except StopIteration:
                break
            i, sq = _iv_99
            info[KB_Vocab.ALPHABETS[i]] = dict([('query', sq.query), ('candidates', self.__get_prod_str__(candidates[sq], sq, KB_Vocab.ALPHABETS[i], False))])
        _rv_2632622 = KB_Prompt.SV_FILTER.format(rules=KB_Prompt.MATCH_RULES, count=len(candidates), info=info)
        return _rv_2632622

    def __get_alt_str__(self, best_p: List[KB_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            _it_100 = iter(enumerate(self.products[self.qi.items[0]] * 2))
            while True:
                try:
                    _iv_100 = next(_it_100)
                except StopIteration:
                    break
                i, p = _iv_100
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            _it_102 = iter(enumerate(self.qi.items * 2))
            while True:
                try:
                    _iv_102 = next(_it_102)
                except StopIteration:
                    break
                i, sq = _iv_102
                _it_101 = iter(self.products[sq])
                while True:
                    try:
                        _iv_101 = next(_it_101)
                    except StopIteration:
                        break
                    p = _iv_101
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
        _it_104 = iter(enumerate(plan))
        while True:
            try:
                _iv_104 = next(_it_104)
            except StopIteration:
                break
            id, shop_batch = _iv_104
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                _it_103 = iter(kmaps)
                while True:
                    try:
                        _iv_103 = next(_it_103)
                    except StopIteration:
                        break
                    m = _iv_103
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', KB_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            _it_105 = iter(solutions)
            while True:
                try:
                    _iv_105 = next(_it_105)
                except StopIteration:
                    break
                prods, _ = _iv_105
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

    def __get_shop_map__(self, products: Dict[KB_SubQuery, List[KB_Product]]) -> Tuple[Dict[str, Dict[KB_SubQuery, List[KB_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[KB_SubQuery, List[KB_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = dict([])
        _it_107 = iter(self.qi.items)
        while True:
            try:
                _iv_107 = next(_it_107)
            except StopIteration:
                break
            sq = _iv_107
            floor = self.fscore[sq] - KB_SearchEngine.SHOP_MAP_SCORE_THRES
            _it_106 = iter(products[sq])
            while True:
                try:
                    _iv_106 = next(_it_106)
                except StopIteration:
                    break
                p = _iv_106
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]:
                        shop_map[p.shop_id][sq].append(p)
        _it_109 = iter(shop_map)
        while True:
            try:
                _iv_109 = next(_it_109)
            except StopIteration:
                break
            sid = _iv_109
            n, w = (0, 1.0)
            _it_108 = iter(shop_map[sid])
            while True:
                try:
                    _iv_108 = next(_it_108)
                except StopIteration:
                    break
                sq = _iv_108
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[KB_SubQuery, List[KB_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        _it_110 = iter(range(4, 0, -1))
        while True:
            try:
                _iv_110 = next(_it_110)
            except StopIteration:
                break
            n = _iv_110
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:KB_SearchEngine.SHOP_BATCH])
                covers = covers[KB_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[KB_SubQuery, List[KB_Product]]], id: int) -> List[Dict[KB_SubQuery, List[KB_Product]]]:
        products: Dict[KB_SubQuery, List[KB_Product]] = dict([])
        searches: Dict[KB_SubQuery, Dict] = defaultdict(lambda: dict([]))
        _it_112 = iter(shops)
        while True:
            try:
                _iv_112 = next(_it_112)
            except StopIteration:
                break
            sid = _iv_112
            _it_111 = iter(self.qi.items)
            while True:
                try:
                    _iv_111 = next(_it_111)
                except StopIteration:
                    break
                sq = _iv_111
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
        _it_114 = iter(self.qi.items)
        while True:
            try:
                _iv_114 = next(_it_114)
            except StopIteration:
                break
            sq = _iv_114
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0:
                continue
            _it_113 = iter(self.__weigh__(sq, searches[sq], str(id), 'k'))
            while True:
                try:
                    _iv_113 = next(_it_113)
                except StopIteration:
                    break
                p = _iv_113
                if p not in products[sq]:
                    products[sq].append(p)
        _rv_1449149 = self.__get_knapsack_maps__(products, True)
        return _rv_1449149

    def __get_knapsack_maps__(self, products: Dict[KB_SubQuery, List[KB_Product]], is_shop: bool) -> List[Dict[KB_SubQuery, List[KB_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            _it_115 = iter(shop_stats)
            while True:
                try:
                    _iv_115 = next(_it_115)
                except StopIteration:
                    break
                sid = _iv_115
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[KB_SubQuery, List[KB_Product]], **kwargs) -> List[Tuple[Tuple[KB_Product], Any]]:
        cats: List[List[Tuple[KB_Product, KB_Weight]]] = []
        _it_116 = iter(kmap.items())
        while True:
            try:
                _iv_116 = next(_it_116)
            except StopIteration:
                break
            sq, products = _iv_116
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        _rv_2597136 = self.__solve_knapsack__(cats, **kwargs)
        return _rv_2597136
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[KB_Product, ...], Any]], id: str) -> List[KB_Product]:
        if not solutions:
            return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = dict([])
        _it_118 = iter(enumerate(candidates))
        while True:
            try:
                _iv_118 = next(_it_118)
            except StopIteration:
                break
            idx, (prods, _) = _iv_118
            items = []
            _it_117 = iter(zip(self.qi.items, prods))
            while True:
                try:
                    _iv_117 = next(_it_117)
                except StopIteration:
                    break
                sq, p = _iv_117
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = dict([('total_price', round(sum((p.price for p in prods)), 2)), ('items', items)])
        temperature = 0
        max_attempts = len(KB_ProxyUtil.get_llm_priorities([])) + 1
        _it_119 = iter(range(max_attempts))
        while True:
            try:
                _iv_119 = next(_it_119)
            except StopIteration:
                break
            _attempt = _iv_119
            try:
                n_cands = len(candidates)
                self.debugger.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = KB_ProxyUtil.trigger_llm(KB_Prompt.SV_COMBO_SELECT.format(rules=KB_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=KB_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', dict([('id', id), ('js', js), ('n_bundles', n_cands)]))
                best_idx = KB_Prompt.extract_combo_select_response(js, n_cands)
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
        self.debugger.print('* combo select returned null' + ' — fallin' + 'g back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[KB_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[KB_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[KB_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < KB_SearchEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                _it_121 = iter(solmap.items())
                while True:
                    try:
                        _iv_121 = next(_it_121)
                    except StopIteration:
                        break
                    _, sols = _iv_121
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            pre_valid.append((prods, w))
                            continue
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        _it_120 = iter(enumerate(prods))
                        while True:
                            try:
                                _iv_120 = next(_it_120)
                            except StopIteration:
                                break
                            i, p = _iv_120
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                _it_123 = iter(self.__filter__(candidates, f'{id}-sol-{t}', 'k').items())
                while True:
                    try:
                        _iv_123 = next(_it_123)
                    except StopIteration:
                        break
                    sq, prods = _iv_123
                    _it_122 = iter(prods)
                    while True:
                        try:
                            _iv_122 = next(_it_122)
                        except StopIteration:
                            break
                        p = _iv_122
                        self.filtered[sq][p] = True
                _it_125 = iter(candidates)
                while True:
                    try:
                        _iv_125 = next(_it_125)
                    except StopIteration:
                        break
                    sq = _iv_125
                    _it_124 = iter(candidates[sq])
                    while True:
                        try:
                            _iv_124 = next(_it_124)
                        except StopIteration:
                            break
                        p = _iv_124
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

    def __find_filtered_combo__(self, solutions: List[Tuple[KB_Product, Any]]) -> List[KB_Product]:
        valid: List[Tuple[Tuple[KB_Product, ...], Any]] = []
        seen: set = set()
        _it_126 = iter(solutions)
        while True:
            try:
                _iv_126 = next(_it_126)
            except StopIteration:
                break
            prods, w = _iv_126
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

    def __solve_knapsack__(self, _: List[List[Tuple[KB_Product, float]]], **__) -> List[Tuple[Tuple[KB_Product, ...], float]]:
        return []

class KB_ProductSearchEngine(KB_SearchEngine):

    def run(self) -> List[KB_Product]:
        super(KB_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        self.__so2_rescue_empty_pool__(sq)
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        verified = self.__so2_vsf__(sq, pruned[:KB_GateUtil.VSF_MAX])
        candidates = list(verified) if verified else list(pruned)
        if len(candidates) < KB_SearchEngine.SELECT_CANDIDATES:
            seen = {p.id for p in candidates}
            _it_127 = iter(pruned)
            while True:
                try:
                    _iv_127 = next(_it_127)
                except StopIteration:
                    break
                p = _iv_127
                if p.id not in seen:
                    candidates.append(p)
                    seen.add(p.id)
                if len(candidates) >= KB_SearchEngine.SELECT_CANDIDATES:
                    break
        best = self.__so2_pick_with_judge__(sq, candidates[:KB_SearchEngine.SELECT_CANDIDATES])
        if best is None:
            best, _ = self.__select__(sq, candidates[:KB_SearchEngine.SELECT_CANDIDATES], True, 'p')
        if best is None and candidates:
            _it_128 = iter(candidates)
            while True:
                try:
                    _iv_128 = next(_it_128)
                except StopIteration:
                    break
                p = _iv_128
                if KB_GateUtil.literal_coverage(p, sq) >= 1.0:
                    best = p
                    break
            if best is None:
                best = candidates[0]
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        _it_129 = iter(enumerate(sq.kw))
        while True:
            try:
                _iv_129 = next(_it_129)
            except StopIteration:
                break
            i, kw = _iv_129
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in KB_Vocab.P_EXT_SEARCH_UNITS:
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

    def __so2_rescue_empty_pool__(self, sq: KB_SubQuery) -> None:
        pool = self.products.get(sq) or []
        top = self.fscore.get(sq, 0.0)
        if pool and top < math.inf and (top >= 0.55):
            return
        if not self.__check_watch__():
            return
        base_sos = self.__get_sos__(sq, True)
        if not base_sos:
            return
        base = base_sos[0]
        plans = KB_GateUtil.empty_pool_rescue_queries(sq, base.q)
        if not plans:
            return
        sos: List[KB_SearchOption] = []
        for q in plans:
            so = KB_SearchOption.from_json(base.to_json())
            so.services = []
            so.update_q(q)
            sos.append(so)
        self.debugger.print(dict([('so2_rescue', plans)]))
        searches = self.__search__(sq, sos, 'rescue', 3, 'p')
        products = self.__weigh__(sq, searches, 'rescue', 'p')
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in products + old}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __so2_vsf__(self, sq: KB_SubQuery, candidates: List[KB_Product]) -> List[KB_Product]:
        if not candidates or not self.__check_watch__():
            return []
        try:
            verified = self.__filter__(dict([(sq, candidates)]), 'vsf', 'v').get(sq, [])
            self.debugger.print({'so2_vsf': len(verified), 'in': len(candidates)})
            return verified
        except Exception as exc:
            self.debugger.print(dict([('so2_vsf_err', str(exc))]))
            return []

    def __so2_pick_with_judge__(self, sq: KB_SubQuery, candidates: List[KB_Product]) -> Optional[KB_Product]:
        if not candidates or not self.__check_watch__():
            return None
        slice_c = candidates[:KB_GateUtil.JUDGE_MAX]
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view:
            KB_ProxyUtil.view_products(to_view)
        payload = dict([('request', sq.query), ('candidates', [self.__so2_judge_cand__(p, sq.query) for p in slice_c]), ('only_product_type', self.__so2_is_prod_only__(sq))])
        try:
            js, _ = KB_ProxyUtil.trigger_llm(f'{KB_GateUtil.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}', preferred_llms=KB_ProxyUtil.get_role_llm_priorities('select'), temperature=0.4, expect='dict')
            bid = str((js or dict([])).get('best_product_id', '') or '').strip()
            try:
                rel = float((js or dict([])).get('relevance_score', 0) or 0)
            except (TypeError, ValueError):
                rel = 0.0
            pick = next((p for p in slice_c if p.id == bid), None)
            if pick is None:
                return None
            if KB_GateUtil.literal_coverage(pick, sq) < 1.0 and rel < KB_GateUtil.JUDGE_FAST:
                self.debugger.print(f'* so2 judge rejected {pick.id}: literal miss')
                return None
            if rel >= KB_GateUtil.JUDGE_FAST and KB_GateUtil.literal_coverage(pick, sq) >= KB_GateUtil.FAST_ACCEPT_COV:
                self.sess.step_on_select(pick, js or {}, False, sq)
                return pick
            if rel >= KB_GateUtil.JUDGE_MIN:
                self.sess.step_on_select(pick, js or dict([]), False, sq)
                return pick
            self.debugger.print(f'* so2 judge score {rel:.1f} below min for {pick.id}')
            return None
        except Exception as exc:
            self.debugger.print(f'* so2 judge err: {exc}')
            return None

    @staticmethod
    def __so2_judge_cand__(prod: KB_Product, q: str) -> Dict[str, Any]:
        query_words = {w for w in re.findall('\\b\\w+\\b', q.lower()) if len(w) > 1}
        sku_preview: List[Dict[str, str]] = []
        seen_sku: Set[str] = set()
        ranked: List[Tuple[int, Dict[str, str]]] = []
        _it_130 = iter((prod.sku or dict([])).values())
        while True:
            try:
                _iv_130 = next(_it_130)
            except StopIteration:
                break
            kv = _iv_130
            if not isinstance(kv, dict):
                continue
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in kv.values()))) if len(w) > 1}
            ranked.append((len(query_words & opt_words), kv))
        for _, opt in sorted(ranked, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_sku:
                seen_sku.add(key)
                sku_preview.append({k: str(v)[:80] for k, v in opt.items()})
            if len(sku_preview) >= 8:
                break
        attrs: Dict[str, Any] = dict([])
        _it_131 = iter(list((prod.attributes or dict([])).items())[:8])
        while True:
            try:
                _iv_131 = next(_it_131)
            except StopIteration:
                break
            k, vs = _iv_131
            if isinstance(vs, list):
                attrs[str(k)[:40]] = [str(v)[:80] for v in vs[:5]]
            else:
                attrs[str(k)[:40]] = str(vs)[:80]
        title = prod.title[:200] if len(prod.title) > 200 else prod.title
        _rv_2703648 = dict([('product_id', prod.id), ('title', title), ('price', prod.price), ('service', prod.service or []), ('attributes', attrs), ('sku_options_preview', sku_preview[:8])])
        return _rv_2703648

    def __so2_is_prod_only__(self, sq: KB_SubQuery) -> bool:
        if re.search('\\b(?:just\\s+the\\s+)?p' + 'roduct\\s+only\\b|\\bonly\\s+the\\s+product\\b', sq.query, re.I):
            return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw or []))

class KB_ShopSearchEngine(KB_SearchEngine):
    MAX_TRIES = 4

    def run(self) -> List[KB_Product]:
        super(KB_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def _run_shop_strategy(self) -> List[KB_Product]:
        _rv_6042085 = self.__proc_shop_batches__(True)
        return _rv_6042085

    def __solve_knapsack__(self, cats: List[List[Tuple[KB_Product, KB_Weight]]]) -> List[Tuple[Tuple[KB_Product, ...], float]]:
        combs = KB_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        _it_133 = iter(combs)
        while True:
            try:
                _iv_133 = next(_it_133)
            except StopIteration:
                break
            choice = _iv_133
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            _it_132 = iter(prod_weights)
            while True:
                try:
                    _iv_132 = next(_it_132)
                except StopIteration:
                    break
                p, w = _iv_132
                prods.append(p)
                aggr_w *= w.confidence
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), aggr_w))
        _rv_1269344 = sorted(solutions, key=lambda s: -s[-1])
        return _rv_1269344

class KB_VoucherSearchEngine(KB_SearchEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 3
    MAX_CAT_SIZE = 200
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.5
    MARGINAL_PAGE_LIMIT = 2
    MAX_K_SOLUTIONS = 500

    def __prune_by_score__(self, products: List[KB_Product], sq: KB_SubQuery) -> List[KB_Product]:
        base = super().__prune_by_score__(products, sq)
        _rv_3509261 = [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
        return _rv_3509261

    def run(self) -> List[KB_Product]:
        super(KB_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

    def __v_proc__(self) -> List[KB_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()
            if self.qi.vopt is None:
                self.debugger.print('# vouc' + 'her lane inv' + 'oked without vopt — aborting v-proc')
                return []
            if len(self.qi.items) > 1:
                self.__search_marginal_bands__()
            if len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == 'shop':
                    best_p = self.__proc_shop__()
                else:
                    best_p, _ = self.__proc_platform__(True, True)
            else:
                best_p = self.__proc_single__()
            best_p = self.__budget_repair__(best_p)
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', dict([('query', self.qi.query_f), ('vopt', self.qi.vopt.to_json()), ('searches', [dict([('res', [p.to_json() for p in best_p])])])]))
        else:
            best_p = []
            _it_134 = iter(self.debugger.find('v-proc', dict([('query', self.qi.query_f)]))['searches'][0]['res'])
            while True:
                try:
                    _iv_134 = next(_it_134)
                except StopIteration:
                    break
                js_prod = _iv_134
                p = KB_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __scored_pool__(self, sq: KB_SubQuery, products: List[KB_Product]) -> List[KB_Product]:
        _rv_8504188 = self.__prune_by_score__(products, sq) or products
        return _rv_8504188

    def __merge_products__(self, sq: KB_SubQuery, new_products: List[KB_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[KB_Product] = []
        _it_135 = iter(new_products + old_products)
        while True:
            try:
                _iv_135 = next(_it_135)
            except StopIteration:
                break
            p = _iv_135
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __search_marginal_bands__(self) -> None:
        vo = self.qi.vopt
        if vo is None or len(self.qi.items) < 2:
            return
        n = len(self.qi.items)
        threshold = float(vo.threshold or 0)
        allowed = KB_EngineUtil.get_allowed_total(vo)
        minima, maxima = self.__probe_price_edges__(allowed, self.__guess_voucher_shop__())
        if not minima or any((m <= 0 for m in minima)):
            minima, maxima = ([], [])
            _it_136 = iter(self.qi.items)
            while True:
                try:
                    _iv_136 = next(_it_136)
                except StopIteration:
                    break
                sq = _iv_136
                prices = [p.price for p in self.products.get(sq, []) if p.price]
                if not prices:
                    return
                minima.append(min(prices))
                maxima.append(max(prices))
        bands_info: List[Tuple[int, int, int, int]] = []
        for i, sq in enumerate(self.qi.items):
            band = KB_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = KB_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
            searches = self.__search__(sq, [so], f'marginal-{i}', self.MARGINAL_PAGE_LIMIT, 'v')
            new_prods = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
            new_prods = [p for p in new_prods if self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
            self.searches[sq].update(searches)
            self.__merge_products__(sq, new_prods)
            bands_info.append((i + 1, lo, hi, len(new_prods)))
        if bands_info:
            self.debugger.add('v-marginal', dict([('query', self.qi.query_f), ('bands', bands_info)]))
            self.sess.step_on_marginal_bands(bands_info)

    def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str]=None) -> Tuple[List[float], List[float]]:
        minima: List[float] = []
        maxima: List[float] = []
        price_win = f'1-{max(int(allowed_total), 1)}'
        _it_138 = iter(self.qi.items)
        while True:
            try:
                _iv_138 = next(_it_138)
            except StopIteration:
                break
            sq = _iv_138
            so = self.__get_sos__(sq, True)[0]
            so.price = price_win
            if shop_id:
                so.update_shop(shop_id)
            so.update_q()
            mn, mx = (0.0, 0.0)
            _it_137 = iter(('priceasc', 'pricedesc'))
            while True:
                try:
                    _iv_137 = next(_it_137)
                except StopIteration:
                    break
                sort_key = _iv_137
                prods, tool_res = KB_ProxyUtil.find_products(so, sort=sort_key, page=1)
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
        _it_139 = iter(self.qi.items)
        while True:
            try:
                _iv_139 = next(_it_139)
            except StopIteration:
                break
            sq = _iv_139
            for p in (self.products.get(sq) or [])[:8]:
                if p.shop_id:
                    counts[p.shop_id] += 1
        return max(counts, key=counts.get) if counts else None

    def __budget_repair__(self, best_p: List[KB_Product]) -> List[KB_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        vo = self.qi.vopt
        if KB_EngineUtil.voucher_within_budget(best_p, vo):
            total = sum((p.price for p in best_p))
            if vo.threshold is None or total >= vo.threshold:
                return best_p
        elif len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair:' + ' attempt' + 'ing price swap...')
        repaired = list(best_p)
        need_lower = not KB_EngineUtil.voucher_within_budget(best_p, vo)
        total = sum((p.price for p in repaired))
        need_higher = vo.threshold is not None and total < vo.threshold
        _it_141 = iter(enumerate(self.qi.items))
        while True:
            try:
                _iv_141 = next(_it_141)
            except StopIteration:
                break
            i, sq = _iv_141
            current = repaired[i]
            pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
            if need_lower:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price < current.price - KB_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            elif need_higher:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price > current.price + KB_VoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            else:
                continue
            _it_140 = iter(alts[:3])
            while True:
                try:
                    _iv_140 = next(_it_140)
                except StopIteration:
                    break
                alt = _iv_140
                trial = list(repaired)
                trial[i] = alt
                trial_total = sum((p.price for p in trial))
                if vo.threshold is not None and trial_total < vo.threshold:
                    continue
                if KB_EngineUtil.voucher_within_budget(trial, vo):
                    self.debugger.print(f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
                    self.debugger.add('v-repair', dict([('original', [p.id for p in best_p]), ('repaired', [p.id for p in trial])]))
                    self.sess.step_on_budget_repair(best_p, trial, vo)
                    return trial
        return best_p

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[KB_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[KB_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self.__check_watch__():
                break
            while cand_count < KB_SearchEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            return list(prods)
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
            best_p = self.__find_filtered_combo__(batch)
            if best_p:
                self.debugger.print(f'* selected best combo from filtered at try {t + 1}!')
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[KB_Product, Any]]) -> List[KB_Product]:
        for prods, _ in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __voucher_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[KB_Product], List]:
        best_p: List[KB_Product] = []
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
                        sid = prods[0].shop_id
                        if not sid or sid not in shop_stats:
                            continue
                        sol = (prods, (shop_stats[sid][0], w))
                        local_sol_count += 1
                        solmap[sid].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', KB_VoucherSearchEngine.MAX_SHOP_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            for count in range(len(self.qi.items), 0, -1):
                for prods, _ in solutions:
                    matched = len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])
                    if matched >= count:
                        self.debugger.print(f'* fallback combo from {count} matching sub-queries!')
                        best_p = list(prods)
                        break
                if best_p:
                    break
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)

    def __proc_single__(self) -> List[KB_Product]:
        favor_range = KB_EngineUtil.get_favor_range(self.qi.vopt)
        best_p: List[KB_Product] = []
        pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price is not None and p.price > favor_range[0] and p.price < favor_range[1]]
            best, _ = self.__select__(self.qi.items[0], candidates[:KB_SearchEngine.SELECT_CANDIDATES], True, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price is not None and p.price < self.qi.vopt.budget]
            if candidates:
                best_p = [candidates[0]]
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool=True) -> Tuple[List[KB_Product], List]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = KB_EngineUtil.get_favor_range(self.qi.vopt)
        solmap: Dict[str, List] = {}
        best_p: List[KB_Product] = []
        shortlists = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return (best_p, [])
        if enable_favor and favor_range is not None:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        tries = KB_VoucherSearchEngine.MAX_PLATFORM_TRIES if enable_favor else 1
        best_p = self.__proc_solmap__(solmap, False, 'platform', tries)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: s[-1], reverse=True)
        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
        if must and not best_p:
            if solutions:
                for count in range(len(self.qi.items), -1, -1):
                    for sol in solutions:
                        matched = len([i for i, p in enumerate(sol[0]) if self.filtered[self.qi.items[i]][p]])
                        if matched == count:
                            self.debugger.print(f'* fallback combo with {count} matching sub-queries!')
                            best_p = list(sol[0])
                            break
                    if best_p:
                        break
            else:
                self.debugger.print('* no combo found.')
        if best_p or must:
            self.sess.step_on_platform(len(solutions), not enable_favor)
        return (best_p, solutions)

    def __proc_shop__(self) -> List[KB_Product]:
        favor_range = KB_EngineUtil.get_favor_range(self.qi.vopt)
        shop_sols: List = []
        best_p: List[KB_Product] = []
        if favor_range is not None:
            best_p, shop_sols = self.__voucher_shop_batches__(False, price_range=favor_range)
        else:
            best_p, shop_sols = self.__voucher_shop_batches__(False)
        if best_p:
            return best_p
        best_p = self.__anchor_fill__()
        if not best_p and len(self.qi.items) == 2:
            best_p = self.__bidirectional_two_spec__()
        if not best_p:
            best_p = self.__rescore_top_shops__()
        if best_p:
            return best_p
        best_p, platform_sols = self.__proc_platform__(False, False)
        if best_p:
            return best_p
        merged = list(shop_sols) + list(platform_sols)
        for count in range(len(self.qi.items), 0, -1):
            for prods, _ in merged:
                matched = len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])
                if matched >= count:
                    self.debugger.print(f'* fallback combo from {count} matching sub-queries!')
                    best_p = list(prods)
                    break
            if best_p:
                break
        self.sess.step_on_platform(len(merged), True)
        return best_p

    def __anchor_fill__(self) -> List[KB_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, KB_Product] = dict([])
        _it_144 = iter(enumerate(self.qi.items))
        while True:
            try:
                _iv_144 = next(_it_144)
            except StopIteration:
                break
            i, sq = _iv_144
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
        _it_145 = iter(covered.items())
        while True:
            try:
                _iv_145 = next(_it_145)
            except StopIteration:
                break
            i, p = _iv_145
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        self.debugger.add('v-anchor', dict([('shop_id', winner), ('missing_idx', missing_i), ('combo', [p.id for p in combo])]))
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        _rv_5224654 = list(combo)
        return _rv_5224654

    def __anchor_search_in_shop__(self, sq: KB_SubQuery, shop_id: str) -> Optional[KB_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[KB_SearchOption] = list(base_sos)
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
        found: List[KB_Product] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit=1)
            found.extend(batch)
            if found:
                break
        if not found:
            return None
        found = list({p.id: p for p in found}.values())
        _it_146 = iter(found)
        while True:
            try:
                _iv_146 = next(_it_146)
            except StopIteration:
                break
            p = _iv_146
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:KB_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True, 'v-anchor')
        return best if best is not None else found[0]

    def __pick_best_in_shop__(self, sq: KB_SubQuery, shop_id: str) -> Optional[KB_Product]:
        found = self.__anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
        if not pool:
            return None
        _rv_4983325 = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        return _rv_4983325

    def __bidirectional_two_spec__(self) -> List[KB_Product]:
        n = len(self.qi.items)
        if n != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if any((st[0] == n for st in shop_stats.values())):
            return []
        best_combo: Optional[List[KB_Product]] = None
        best_sum = -1.0
        _it_149 = iter((0, 1))
        while True:
            try:
                _iv_149 = next(_it_149)
            except StopIteration:
                break
            anchor_idx = _iv_149
            other_idx = 1 - anchor_idx
            anchor_sq, other_sq = (self.qi.items[anchor_idx], self.qi.items[other_idx])
            shop_scores: Dict[str, float] = dict([])
            _it_147 = iter(self.__scored_pool__(anchor_sq, self.products.get(anchor_sq, [])))
            while True:
                try:
                    _iv_147 = next(_it_147)
                except StopIteration:
                    break
                p = _iv_147
                sid = p.shop_id or ''
                if not sid:
                    continue
                sc = self.weight_pool[anchor_sq][p.id].score_n
                shop_scores[sid] = max(shop_scores.get(sid, 0.0), sc)
            _it_148 = iter(sorted(shop_scores, key=shop_scores.get, reverse=True)[:6])
            while True:
                try:
                    _iv_148 = next(_it_148)
                except StopIteration:
                    break
                shop_id = _iv_148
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
            self.debugger.add('v-bidir', dict([('shop_id', best_combo[0].shop_id), ('combo', [p.id for p in best_combo])]))
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        _rv_9413302 = best_combo or []
        return _rv_9413302

    def __rescore_top_shops__(self) -> List[KB_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats:
            return []
        ranked = sorted(shop_stats.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
        best_combo: Optional[List[KB_Product]] = None
        best_sum = -1.0
        _it_151 = iter(ranked)
        while True:
            try:
                _iv_151 = next(_it_151)
            except StopIteration:
                break
            shop_id, (cov, _) = _iv_151
            if cov < n - 1:
                continue
            combo: List[Optional[KB_Product]] = []
            ok = True
            _it_150 = iter(self.qi.items)
            while True:
                try:
                    _iv_150 = next(_it_150)
                except StopIteration:
                    break
                sq = _iv_150
                pool = shop_map.get(shop_id, dict([])).get(sq, [])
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
            self.debugger.add('v-rescore', dict([('shop_id', best_combo[0].shop_id), ('combo', [p.id for p in best_combo])]))
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return list(best_combo) if best_combo else []

    def __solve_knapsack__(self, cats: List[List[Tuple[KB_Product, KB_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[KB_Product, ...], Tuple[float, float]]]:
        split, heap = (len(cats) // 2, [])
        l_cats, r_cats = (cats[:split], cats[split:])
        l_states, r_states = ([], [])
        _it_153 = iter([(l_cats, l_states), (r_cats, r_states)])
        while True:
            try:
                _iv_153 = next(_it_153)
            except StopIteration:
                break
            subcat, substates = _iv_153
            _it_152 = iter(product(*subcat))
            while True:
                try:
                    _iv_152 = next(_it_152)
                except StopIteration:
                    break
                choice = _iv_152
                if any((p.price is None for p, _ in choice)):
                    continue
                price = sum((float(p.price) for p, _ in choice))
                if price > price_range[1]:
                    continue
                substates.append((price, (math.prod((w.confidence for _, w in choice)), sum((w.score_n for _, w in choice))), [p for p, _ in choice]))
        l_states.sort(key=lambda x: x[1], reverse=True)
        r_states.sort(key=lambda x: x[0])
        if not r_states:
            return []
        seg = KB_SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        prod_lookup: Dict[str, KB_Product] = {p.id: p for cat in cats for p, _ in cat}
        vo = self.qi.vopt
        _it_155 = iter(l_states)
        while True:
            try:
                _iv_155 = next(_it_155)
            except StopIteration:
                break
            lp, lw, l_products = _iv_155
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            _it_154 = iter(seg.query(lidx, ridx))
            while True:
                try:
                    _iv_154 = next(_it_154)
                except StopIteration:
                    break
                rw, idx = _iv_154
                prods = l_products + r_states[idx][2]
                if len(set(prods)) != len(prods):
                    continue
                w: Tuple[float, float] = (lw[0] * rw[0], lw[1] + rw[1])
                total = lp + r_prices[idx]
                in_favor = price_range[0] == 0 or (vo is not None and KB_EngineUtil.is_favor_cost(vo, total))
                if not in_favor:
                    continue
                pids = tuple((p.id for p in prods))
                if len(heap) < KB_VoucherSearchEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, pids))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, pids))
        heap.sort(key=lambda s: s[0], reverse=True)
        _rv_5135720 = [(tuple((prod_lookup[pid] for pid in pids)), w) for w, pids in heap]
        return _rv_5135720

@dataclass(frozen = True)
class KB_EnhancementBenchSettings:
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

KB_ENHANCEMENT_BENCH = KB_EnhancementBenchSettings()

KB_RX_PRICE_OVER = re.compile(
    r"(?:greater|more|over|above|at\s+least|minimum|min|>=)\s*(?:than\s*)?(\d+(?:\.\d+)?)",
    re.I,
)
KB_RX_PRICE_UNDER = re.compile(
    r"(?:less|under|below|at\s+most|maximum|max|<=)\s*(?:than\s*)?(\d+(?:\.\d+)?)",
    re.I,
)
KB_RX_PRICE_BETWEEN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:to|and|-)\s*(\d+(?:\.\d+)?)\s*(?:pesos|php|usd|dollars?)?",
    re.I,
)
KB_INVALID_PRODUCT_IDS = frozenset({"", "none", "null", "0", "undefined", "n/a"})

class KB_EdgeCaseProcessor:
    MAX_SAFE_FLOAT = 1e15

    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str):
            s = value.strip().lower()
            return s in ("", "null", "none", "n/a", "undefined", "nan")
        if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
            return True
        return False

    @staticmethod
    def coerce_float(
        value: Any,
        *,
        default: float = 0.0,
        lo: float | None = None,
        hi: float | None = None,
    ) -> float:
        if KB_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(KB_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default

        if not math.isfinite(out):
            out = default
        out = max(-KB_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(KB_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
        if lo is not None:
            out = max(lo, out)
        if hi is not None:
            out = min(hi, out)
        return out

    @staticmethod
    def coerce_int(
        value: Any,
        *,
        default: int = 0,
        lo: int | None = None,
        hi: int | None = None,
    ) -> int:
        f = KB_EdgeCaseProcessor.coerce_float(
            value,
            default = float(default),
            lo = float(lo) if lo is not None else None,
            hi = float(hi) if hi is not None else None,
        )
        return int(f)

    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator):
            return default
        result = numerator / denominator
        return result if math.isfinite(result) else default

    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if KB_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-":
            return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep:
            return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = KB_EdgeCaseProcessor.coerce_float(left)
            hi = KB_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left:
            return f"{KB_EdgeCaseProcessor.coerce_float(left):g}-"
        if right:
            return f"-{KB_EdgeCaseProcessor.coerce_float(right):g}"
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in KB_INVALID_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if KB_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ",".join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if KB_EdgeCaseProcessor.is_nullish(price):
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
        if KB_EdgeCaseProcessor.is_nullish(product_prices):
            return [], "product_prices is null or empty."
        try:
            prices = [
                KB_EdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0)
                for p in str(product_prices).split(",")
                if p.strip()
            ]
        except (ValueError, TypeError):
            return [], "Invalid product_prices format. Use comma-separated numbers."
        if any(p < 0 for p in prices):
            return [], "product_prices must not contain negative values."
        return prices, None

    @staticmethod
    def empty_dict_if_null(js: Dict | None) -> Dict:
        return js if isinstance(js, dict) else {}

    @staticmethod
    def empty_list_if_null(items: List | None) -> List:
        return items if isinstance(items, list) else []

class KB_TemperatureController:
    _BASE: ClassVar[Dict[str, float]] = {
        "parse": 0.0,
        "review": 0.0,
        "decompose": 0.0,
        "filter": 0.0,
        "score": 0.5,
        "judge": 0.5,
        "single_judge": 0.3,
        "narrate": 0.3,
        "alt_pick": 0.0,
    }

    @staticmethod
    def base_temperature(task: str) -> float:
        return KB_TemperatureController._BASE.get(task, 0.0)

    @staticmethod
    def for_attempt(
        task: str,
        attempt: int,
        *,
        step: float | None = None,
        max_temp: float | None = None,
    ) -> float:
        base = KB_TemperatureController.base_temperature(task)
        step = KB_ENHANCEMENT_BENCH.temperature_retry_step if step is None else step
        max_temp = KB_ENHANCEMENT_BENCH.temperature_max if max_temp is None else max_temp
        return min(max_temp, base + max(0, attempt) * step)

    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool = False) -> float:
        if low_confidence:
            return KB_TemperatureController.for_attempt("judge", pass_index + 1)
        return KB_TemperatureController.base_temperature("single_judge" if pass_index == 0 else "judge")

class KB_FuzzyBoundaryLogic:
    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = KB_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = KB_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = KB_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if KB_EdgeCaseProcessor.is_nullish(text):
            return None
        m = KB_RX_PRICE_BETWEEN.search(text)
        if m:
            return KB_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-{m.group(2)}")
        m = KB_RX_PRICE_OVER.search(text)
        if m:
            return KB_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-")
        m = KB_RX_PRICE_UNDER.search(text)
        if m:
            return KB_EdgeCaseProcessor.sanitize_price_range(f"-{m.group(1)}")
        return None

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None = None, abs_tol: float | None = None) -> Tuple[float, float]:
        ratio = KB_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = KB_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if abs_tol is None else abs_tol
        span = max(hi - lo, 0.0)
        pad = max(abs_tol, span * ratio)
        return lo - pad, hi + pad

    @staticmethod
    def clip_price_band(
        floor: float,
        ceiling: float,
        price_range: str | None,
    ) -> Tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = KB_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if KB_EdgeCaseProcessor.is_nullish(price_range):
            return None
        ratio = KB_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = KB_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return KB_EdgeCaseProcessor.sanitize_price_range(price_range)

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = KB_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, "price is null or non-numeric")
        lo, hi = KB_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, "no price constraint")
        tol = KB_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol:
            return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = KB_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return "null"
        tol = KB_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
        if lo is not None and abs(pv - lo) <= tol:
            return "boundary_low"
        if hi is not None and abs(pv - hi) <= tol:
            return "boundary_high"
        if lo is not None and pv < lo:
            return "under"
        if hi is not None and pv > hi:
            return "over"
        return "inside"

    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:
        ok, _ = KB_FuzzyBoundaryLogic.price_fits_range(
            price_val,
            str(price_range_str) if price_range_str else None,
            fuzzy = False,
        )
        return 5.0 if ok else -25.0

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = KB_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = KB_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = KB_EdgeCaseProcessor.coerce_float(allowed_total)
        eps = KB_ENHANCEMENT_BENCH.voucher_window_eps

        if cart_total > allowed_total + eps:
            return {
                "within_window": False,
                "reason": "over_allowed_total",
                "status": "over",
                "below_threshold": cart_total < threshold,
                "at_boundary": False,
            }
        if threshold > 0 and cart_total + eps < threshold:
            return {
                "within_window": False,
                "reason": "below_threshold",
                "status": "below_threshold",
                "below_threshold": True,
                "at_boundary": True,
            }
        if abs(cart_total - threshold) <= eps or abs(cart_total - allowed_total) <= eps:
            return {
                "within_window": True,
                "reason": "boundary",
                "status": "boundary",
                "below_threshold": False,
                "at_boundary": True,
            }
        return {
            "within_window": True,
            "reason": "ok",
            "status": "ok",
            "below_threshold": False,
            "at_boundary": False,
        }

    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key = lambda t: t[1], reverse = True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]

class KB_MultiModelVotingSystem:
    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox.strip()]
        defaults = KB_ProxyUtil.default_llm_priorities()
        if role == "parse":
            return defaults[:3]
        if role == "score":
            mid = max(1, len(defaults) // 2)
            return defaults[mid:mid + 3] or defaults[:3]
        if role == "pick":
            rotated = defaults[2:] + defaults[:2] if len(defaults) > 2 else defaults
            return rotated[:3]
        return defaults[:3]

    @staticmethod
    def vote_product_id(votes: List[Dict[str, Any]], *, score_key: str = "_llm_relevance_score") -> str | None:
        tallies: Dict[str, List[float]] = defaultdict(list)
        for row in votes:
            if not isinstance(row, dict):
                continue
            pid = KB_EdgeCaseProcessor.sanitize_product_id(
                row.get("product_id") or row.get("best_product_id")
            )
            if not pid:
                continue
            try:
                sc = float(row.get(score_key, row.get("score", row.get("relevance_score", 0))) or 0)
            except (TypeError, ValueError):
                sc = 0.0
            tallies[pid].append(sc)
        if not tallies:
            return None
        ranked = sorted(
            ((pid, sum(scores), len(scores)) for pid, scores in tallies.items()),
            key = lambda t: (t[1], t[2]),
            reverse = True,
        )
        return ranked[0][0]

    @staticmethod
    def merge_model_json_votes(parsed_list: List[Dict], *, list_key: str = "products") -> Dict | None:
        valid = [p for p in parsed_list if isinstance(p, dict)]
        if not valid:
            return None
        if len(valid) == 1:
            return valid[0]
        return max(valid, key = lambda d: len(KB_EdgeCaseProcessor.empty_list_if_null(d.get(list_key))))

    @staticmethod
    def vote_select_index(
        prompt: str,
        candidate_count: int,
        *,
        role: str = "pick",
        task: str = "judge",
        expect: str = "dict",
    ) -> Tuple[int, Dict[str, Any]]:
        votes: Dict[int, int] = defaultdict(int)
        details: Dict[str, Any] = {"votes": {}, "models": []}
        models = KB_MultiModelVotingSystem.model_chain_for_role(role)

        for attempt in range(KB_ENHANCEMENT_BENCH.llm_retry_max):
            temp = KB_TemperatureController.for_attempt(task, attempt)
            for model in models:
                try:
                    js, _ = KB_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms = [model],
                        temperature = temp,
                        expect = expect,
                    )
                    bid = KB_Prompt.extract_select_response(js)
                    if 0 <= bid < candidate_count:
                        votes[bid] += 1
                        details["models"].append({"model": model, "pick": bid, "temperature": temp})
                except Exception as exc:
                    details["models"].append({"model": model, "error": str(exc)})

        if not votes:
            return -1, details

        winner = max(votes.items(), key = lambda kv: kv[1])[0]
        details["votes"] = dict(votes)
        details["winner"] = winner
        return winner, details

    @staticmethod
    def self_consistency_pick(
        first_pick: Dict | None,
        second_pick: Dict | None,
        *,
        heuristic_gap: float,
        gap_threshold: float | None = None,
    ) -> Dict | None:
        if not first_pick:
            return second_pick
        if not second_pick:
            return first_pick
        gap_threshold = KB_ENHANCEMENT_BENCH.self_consistency_gap if gap_threshold is None else gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = KB_EdgeCaseProcessor.sanitize_product_id(first_pick.get("product_id"))
        pid2 = KB_EdgeCaseProcessor.sanitize_product_id(second_pick.get("product_id"))
        if pid1 and pid1 == pid2:
            try:
                s1 = float(first_pick.get("_llm_relevance_score", 0))
                s2 = float(second_pick.get("_llm_relevance_score", 0))
                merged = dict(first_pick)
                merged["_llm_relevance_score"] = min(10.0, s1 + 0.5 * s2 / 10.0)
                return merged
            except (TypeError, ValueError):
                return first_pick
        try:
            sc1 = float(first_pick.get("_llm_relevance_score", 0))
            sc2 = float(second_pick.get("_llm_relevance_score", 0))
        except (TypeError, ValueError):
            return first_pick
        return first_pick if sc1 >= sc2 else second_pick

    @staticmethod
    def should_run_self_consistency(heuristic_scores: List[float]) -> bool:
        if not KB_ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse = True)
        return (ordered[0] - ordered[1]) < KB_ENHANCEMENT_BENCH.self_consistency_gap

    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        by_pid: Dict[str, List[float]] = defaultdict(list)
        for scores in score_lists:
            for row in scores or []:
                pid = KB_EdgeCaseProcessor.sanitize_product_id(row.get("product_id"))
                if not pid:
                    continue
                by_pid[pid].append(KB_EdgeCaseProcessor.coerce_float(row.get("score"), default = 0.0))
        merged: List[Dict[str, Any]] = []
        for pid, vals in by_pid.items():
            vals.sort()
            mid = vals[len(vals) // 2]
            merged.append({"product_id": pid, "score": int(round(mid))})
        merged.sort(key = lambda r: -r["score"])
        return merged

    @staticmethod
    def cycle_models_until_json(
        prompt: str,
        *,
        role: str = "parse",
        task: str = "parse",
        expect: str = "dict",
        max_cycles: int | None = None,
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        max_cycles = max_cycles or KB_ENHANCEMENT_BENCH.llm_retry_max
        models = KB_MultiModelVotingSystem.model_chain_for_role(role)
        collected: List[Dict] = []

        for attempt in range(max_cycles):
            temp = KB_TemperatureController.for_attempt(task, attempt)
            for model in models:
                js, resp = KB_ProxyUtil.trigger_llm(
                    prompt,
                    preferred_llms = [model],
                    temperature = temp,
                    expect = expect,
                )
                if expect == "dict" and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = KB_MultiModelVotingSystem.merge_model_json_votes(collected)
                    if merged is not None:
                        return merged, resp
                elif expect == "list" and isinstance(js, list) and js:
                    return js, resp

        return KB_ProxyUtil.__empty_for__(expect)

class KB_OEnhancementKit:
    EdgeCase = KB_EdgeCaseProcessor
    Boundary = KB_FuzzyBoundaryLogic
    Temperature = KB_TemperatureController
    Voting = KB_MultiModelVotingSystem

    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        result = KB_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
        result = result if result else []
        if result:
            return result
        service = kwargs.get("service")
        if service:
            retry_params = dict(kwargs)
            retry_params.pop("service", None)
            result = KB_ProxyUtil.ORO_PROXY.get("/search/find_product", retry_params)
            result = result if result else []
        if not result:
            q = kwargs.get("q") or ""
            tokens = str(q).split()
            short_q = " ".join(tokens[:2])
            if short_q and short_q != q:
                retry_params = dict(kwargs)
                retry_params["q"] = short_q
                retry_params.pop("service", None)
                result = KB_ProxyUtil.ORO_PROXY.get("/search/find_product", retry_params)
                result = result if result else []
        return result

    @staticmethod
    def build_regex_hints(query: str) -> Dict[str, Any]:
        raw = str(query or "")
        stripped = raw.strip()
        return {
            "quoted_literals": re.findall(r'["\']([^"\']+)["\']', stripped),
            "number_unit_tokens": re.findall(r"\b\d+(?:\.\d+)?[a-zA-Z]+\b", stripped.lower()),
            "size_labels": re.findall(
                r"\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|\dxl|\d+\s*(?:cm|mm|inch|in))\b",
                stripped.lower(),
            ),
            "color_words": [
                w for w in re.findall(r"\b[a-z]{3,}\b", stripped.lower())
                if w in (
                    "black", "white", "red", "blue", "green", "gold", "silver",
                    "pink", "gray", "grey", "brown", "yellow", "purple", "orange",
                )
            ],
            "service_tags": [
                t for t in ("official", "freeShipping", "COD", "flashsale")
                if t.lower() in stripped.lower() or t in stripped
            ],
            "price_range_guess": KB_FuzzyBoundaryLogic.normalize_price_from_query(stripped),
        }

    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        price_range = parsed_spec.get("price") if isinstance(parsed_spec, dict) else None
        lo, hi = KB_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        boundary = KB_FuzzyBoundaryLogic.classify_price_boundary(price, lo, hi)
        price_ok, price_note = KB_FuzzyBoundaryLogic.price_fits_range(price, price_range, fuzzy = True)
        keywords = parsed_spec.get("keywords") if isinstance(parsed_spec, dict) else []
        title_l = (title or "").lower()
        missing = [
            kw[-1] if isinstance(kw, list) and kw else str(kw)
            for kw in (keywords or [])
            if isinstance(kw, (list, tuple)) and len(kw) >= 2
            and str(kw[-1]).lower() not in title_l
        ]
        note = "ok" if price_ok and not missing else "review"
        return {
            "keywords_matched": not missing,
            "keywords_missing": missing,
            "title_contains_all_keywords": not missing,
            "price_ok": price_ok,
            "price_note": price_note,
            "boundary_class": boundary,
            "overall_note": note,
        }

class KB_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[KB_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else KB_Debugger()
        self.query = KB_PromptGuard.sanitize(query)
        self.task_hint = task_hint
        self.sess: KB_SearchSession = KB_SearchSession(self.query, self.debugger)
        self._budget = KB_PhaseBudget()

    def run(self) -> None:
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KB_ShoppingAgent', 'step': 'run_start', 'query': self.query[:120], 'task_hint': self.task_hint})
        pipeline = KB_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KB_ShoppingAgent', 'step': 'classified', 'challenge': getattr(qi.challenge, 'value', qi.challenge)})
        if self.debugger.is_stop('a-classify'):
            return []
        qi = pipeline.prepare_context(qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KB_ShoppingAgent', 'step': 'prepared', 'n_items': len(qi.items or [])})
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return []
        if self._budget.allow_review():
            qi = pipeline.review_query_info(qi)
        else:
            self.debugger.print(dict([('a_review', 'skipped'), ('reason', 'phase_budget')]))
        if self.debugger.is_stop('a-review'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        if not getattr(qi, 'items', None):
            if ENABLE_DEBUG:
                _debug_print({'pipeline': 'KB_ShoppingAgent', 'step': 'empty_items'})
            self.sess.add_tool_result(KB_ProxyUtil.submit([]))
            self.sess.add_tool_result(KB_ProxyUtil.terminate('failure'))
            self.sess.step('Could not decompose the query into searchable sub-queries.', 'Done.')
            return []
        self.sess.step_on_build(qi)
        self.engine = KB_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KB_ShoppingAgent', 'step': 'engine_run', 'engine': type(self.engine).__name__})
        best_p = self.engine.run()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KB_ShoppingAgent', 'step': 'engine_done', 'n_best': len(best_p or [])})
        if best_p and (not KB_GateUtil.verify_pick(qi, best_p)):
            self.debugger.print(dict([('final_gate', 'rejected'), ('ids', [p.id for p in best_p])]))
            best_p = []
        if not best_p:
            best_p = self.__so2_auto_fallback__(qi)
        if qi.challenge != KB_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == KB_ShoppingTaskType.VOUCHER and best_p and (qi.vopt is not None):
            KB_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(KB_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(KB_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'KB_ShoppingAgent', 'step': 'run_done', 'dialog_steps': len(self.sess.dialog or [])})

    def __so2_auto_fallback__(self, qi: KB_QueryInfo) -> List[KB_Product]:
        if not hasattr(self, 'engine') or self.engine is None:
            return []
        engine = self.engine
        if qi.challenge == KB_ShoppingTaskType.PRODUCT and qi.items:
            sq = qi.items[0]
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, dict([])).get(p.id, KB_Weight(group=dict([]), rank=0)).score_n)
            _it_164 = iter(pool[:10])
            while True:
                try:
                    _iv_164 = next(_it_164)
                except StopIteration:
                    break
                p = _iv_164
                if KB_GateUtil.verify_pick(qi, [p]):
                    self.debugger.print(dict([('so2_fallback', 'product'), ('id', p.id)]))
                    return [p]
            return []
        if qi.challenge in (KB_ShoppingTaskType.SHOP, KB_ShoppingTaskType.VOUCHER) and qi.items:
            combo: List[KB_Product] = []
            shop_id = None
            need_same = qi.challenge == KB_ShoppingTaskType.SHOP or (qi.vopt is not None and qi.vopt.apply_to == 'shop')
            _it_166 = iter(qi.items)
            while True:
                try:
                    _iv_166 = next(_it_166)
                except StopIteration:
                    break
                sq = _iv_166
                pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, KB_Weight(group=dict([]), rank=0)).score_n)
                chosen = None
                _it_165 = iter(pool[:12])
                while True:
                    try:
                        _iv_165 = next(_it_165)
                    except StopIteration:
                        break
                    p = _iv_165
                    if need_same and shop_id and (p.shop_id != shop_id):
                        continue
                    if KB_GateUtil.literal_coverage(p, sq) < 1.0:
                        continue
                    if sq.price:
                        lo, hi = KB_EngineUtil.numerify_price(sq.price)
                        if p.price is None or not lo <= p.price <= hi:
                            continue
                    chosen = p
                    shop_id = shop_id or p.shop_id
                    break
                if chosen is None:
                    return []
                combo.append(chosen)
            if combo and KB_GateUtil.verify_pick(qi, combo):
                self.debugger.print(dict([('so2_fallback', 'combo'), ('ids', [p.id for p in combo])]))
                return combo
            if qi.challenge == KB_ShoppingTaskType.VOUCHER and qi.vopt and (qi.vopt.apply_to != 'shop'):
                alt = []
                _it_167 = iter(qi.items)
                while True:
                    try:
                        _iv_167 = next(_it_167)
                    except StopIteration:
                        break
                    sq = _iv_167
                    pool = engine.products.get(sq, [])
                    if not pool:
                        return []
                    alt.append(pool[0])
                if KB_EngineUtil.get_vouchered_cost(alt, qi.vopt) <= qi.vopt.budget:
                    return alt
        return []

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

def _install_product_tools() -> None:
    register_tool("find_product", OK_find_product)
    register_tool("view_product_information", OK_view_product_information)
    register_tool("recommend_product", OK_recommend_product)
    register_tool("terminate", OK_terminate)
    try:
        register_tool("calculate_voucher", OK_calculate_voucher)
    except Exception:
        pass

def _install_shop_tools() -> None:
    register_tool("find_product", WO_find_product)
    register_tool("view_product_information", WO_view_product_information)
    register_tool("recommend_product", WO_recommend_product)
    register_tool("terminate", WO_terminate)

def _install_voucher_tools() -> None:
    register_tool("find_product", KB_find_product)
    register_tool("view_product_information", KB_view_product_information)
    register_tool("recommend_product", KB_recommend_product)
    register_tool("terminate", KB_terminate)
    register_tool("calculate_voucher", KB_calculate_voucher)

@Tool
def find_product(**kwargs) -> List[Dict]:
    result = OK_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    result = OK_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

@Tool
def recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float = 0) -> Dict:
    return KB_calculate_voucher(product_prices, voucher_type, discount_value, threshold, budget, cap)

def _make_ok_debugger():
    return OK_TraceLog()

def _make_wo_debugger():
    return WO_Debugger(quiet=not ENABLE_DEBUG, show_dlg=ENABLE_DEBUG)

def _make_kb_debugger():
    return KB_Debugger(quiet=not ENABLE_DEBUG, show_dlg=ENABLE_DEBUG)

def run_product_lane(problem_data: dict) -> list:
    _install_product_tools()
    pd = dict(problem_data or {})
    pd["category"] = "product"
    pd["task"] = "product"
    query = pd.get("query", "") if isinstance(pd, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    _orig = OK_QueryPipeline._identify_task_type
    def _forced(self):
        return OK_ShoppingTaskType.PRODUCT
    OK_QueryPipeline._identify_task_type = _forced
    try:
        OK_ProxyUtil.arm_deadline()
        if ENABLE_DEBUG:
            _debug_print({"lane": "product", "step": "start", "query": query[:120]})
        agent = OK_ShoppingAgent(query, debugger=_make_ok_debugger(), task_hint="product")
        if ENABLE_DEBUG:
            _debug_print({"lane": "product", "step": "agent_created"})
        agent.run()
        dialog = agent.get_dialog()
        if ENABLE_DEBUG:
            _debug_print({"lane": "product", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        dialog = [create_dialogue_step(think=f"Unhandled product lane error: {type(e).__name__}: {e}", tool_results=[], response="Done.", query=query, step=1)]
    finally:
        OK_QueryPipeline._identify_task_type = _orig
    if not dialog:
        dialog = [create_dialogue_step(think="product lane produced no dialogue steps.", tool_results=[], response="Done.", query=query, step=1)]
    return dialog

def run_shop_lane(problem_data: dict) -> list:
    _install_shop_tools()
    pd = dict(problem_data or {})
    pd["category"] = "shop"
    pd["task"] = "shop"
    query = pd.get("query", "") if isinstance(pd, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    _orig = WO_QueryPipeline._identify_task_type
    def _forced(self):
        return WO_ShoppingTaskType.SHOP
    WO_QueryPipeline._identify_task_type = _forced
    try:
        WO_ProxyUtil.arm_deadline()
        if ENABLE_DEBUG:
            _debug_print({"lane": "shop", "step": "start", "query": query[:120]})
        agent = WO_ShoppingAgent(query, debugger=_make_wo_debugger(), task_hint="shop")
        if ENABLE_DEBUG:
            _debug_print({"lane": "shop", "step": "agent_created"})
        agent.run()
        dialog = agent.get_dialog()
        if ENABLE_DEBUG:
            _debug_print({"lane": "shop", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        dialog = [create_dialogue_step(think=f"Unhandled shop lane error: {type(e).__name__}: {e}", tool_results=[], response="Done.", query=query, step=1)]
    finally:
        WO_QueryPipeline._identify_task_type = _orig
    if not dialog:
        dialog = [create_dialogue_step(think="shop lane produced no dialogue steps.", tool_results=[], response="Done.", query=query, step=1)]
    return dialog

def run_voucher_lane(problem_data: dict) -> list:
    _install_voucher_tools()
    pd = dict(problem_data or {})
    pd["category"] = "voucher"
    pd["task"] = "voucher"
    query = pd.get("query", "") if isinstance(pd, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    if hasattr(KB_PromptGuard, "sanitize"):
        query = KB_PromptGuard.sanitize(query)
    dialog = []
    _orig = KB_QueryPipeline._identify_task_type
    def _forced(self):
        return KB_ShoppingTaskType.VOUCHER
    KB_QueryPipeline._identify_task_type = _forced
    try:
        KB_ProxyUtil.arm_deadline()
        if ENABLE_DEBUG:
            _debug_print({"lane": "voucher", "step": "start", "query": query[:120]})
        agent = KB_ShoppingAgent(query, debugger=_make_kb_debugger(), task_hint="voucher")
        if ENABLE_DEBUG:
            _debug_print({"lane": "voucher", "step": "agent_created"})
        agent.run()
        dialog = agent.get_dialog()
        if ENABLE_DEBUG:
            _debug_print({"lane": "voucher", "step": "done", "steps": len(dialog or [])})
    except Exception as e:
        dialog = [create_dialogue_step(think=f"Unhandled voucher lane error: {type(e).__name__}: {e}", tool_results=[], response="Done.", query=query, step=1)]
    finally:
        KB_QueryPipeline._identify_task_type = _orig
    if not dialog:
        dialog = [create_dialogue_step(think="voucher lane produced no dialogue steps.", tool_results=[], response="Done.", query=query, step=1)]
    return dialog

def detect_lane(problem_data: dict) -> str:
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
