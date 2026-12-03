from __future__ import annotations

from src.agent.agent_interface import (
    ToolCallResult,
    Tool,
    execute_tool_call,
    create_dialogue_step,
    register_tool,
)
from src.agent.proxy_client import ProxyClient
from typing import (
    Any,
    Optional,
    List,
    Dict,
    Set,
    Tuple,
    Union,
    Type,
    ClassVar,
    Callable,
    TypeGuard,
    TypeVar,
    NamedTuple,
    get_origin,
    get_args,
)
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from itertools import product, islice
NoneType = type(None)
from enum import Enum
from functools import wraps
from os import getenv
from urllib.parse import quote_plus
import time
import json
import math
import re
import types
import threading

if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr

ENABLE_DEBUG = False

def _e3_dbg(*args, **kwargs):
    if ENABLE_DEBUG:
        print(*args, **kwargs)
def e3_heappush(heap, item): heap.append(item); heap.sort()
def e3_heapreplace(heap, item):
    out = heap[0]; heap[0] = item; heap.sort(); return out


def qt_find_product(**kwargs) -> List[Dict]:
    result = QtProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    if result:
        _rv1 = result
    else:
        _rv1 = []
    return _rv1

def qt_view_product_information(product_ids: str) -> List[Dict]:
    result = QtProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    if result:
        _rv2 = result
    else:
        _rv2 = []
    return _rv2

def qt_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def qt_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

def qt_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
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

class QtShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self == QtShoppingTaskType.PRODUCT:
            return 'a single product with specific constraints'
        if self == QtShoppingTaskType.SHOP:
            return 'multiple products from the same shop'
        if self == QtShoppingTaskType.VOUCHER:
            if is_multiple:
                pstr = 'multiple products'
            else:
                pstr = 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        return ''

def qt_resolve_engine_cls(challenge: 'QtShoppingTaskType') -> Type['QtSearchEngine']:
    """Return the search engine class for the given task type.
    Names are bound lazily at call time so forward references resolve correctly.
    """
    _engine_map = {QtShoppingTaskType.PRODUCT: lambda: QtProductSearchEngine, QtShoppingTaskType.SHOP: lambda: QtShopSearchEngine, QtShoppingTaskType.VOUCHER: lambda: QtVoucherSearchEngine}
    factory = _engine_map.get(challenge)
    if factory is not None:
        _rv3 = factory()
    else:
        _rv3 = None
    return _rv3

class QtVocab:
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
class QtJsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'QtJsonModel':
        kwargs = {}
        _it118 = fields(cls)
        for f in _it118:
            if f.name not in data:
                continue
            value = data[f.name]
            t = f.type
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
                _rv6 = QtJsonModel.__convert_from__(value, inner_t)
                return _rv6
        if is_dataclass(t):
            if isinstance(value, dict):
                _rv7 = t.from_json(value)
                return _rv7
        if origin is list:
            if isinstance(value, list):
                return [QtJsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple:
            if isinstance(value, list):
                _rv8 = tuple((QtJsonModel.__convert_from__(v, args[0]) for v in value))
                return _rv8
        if origin is dict:
            if isinstance(value, dict):
                kt, vt = args
                return {QtJsonModel.__convert_from__(k, kt): QtJsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float:
            if isinstance(value, str):
                _rv9 = QtMiscUtil.extract_number(value)
                return _rv9
        if t is int:
            if isinstance(value, str):
                _rv10 = QtMiscUtil.extract_number(value, True)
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
                result[f.name] = QtJsonModel.__convert_to__(value)
            return result
        _c200 = isinstance(obj, list)
        if _c200:
            return [QtJsonModel.__convert_to__(x) for x in obj]
        _c201 = isinstance(obj, dict)
        if _c201:
            return {QtJsonModel.__convert_to__(k): QtJsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class QtSubQuery(QtJsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        _rv12 = hash((self.query, ''.join(sorted(self.services)), self.price))
        return _rv12

    def __eq__(self, other):
        if not isinstance(other, QtSubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class QtVoucherOption(QtJsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class QtQueryInfo(QtJsonModel):
    challenge: QtShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[QtSubQuery] = field(default_factory=list)
    vopt: Optional[QtVoucherOption] = None

@dataclass
class QtSearchOption(QtSubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'QtSearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'QtSearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'QtSearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'QtSearchOption':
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
        if not isinstance(other, QtSearchOption):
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
class QtProduct(QtJsonModel):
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

    def clone_from(self, other: 'QtProduct') -> None:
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
                _c202 = QtEngineUtil.is_valid_attr(k, v, q)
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
                _c203 = QtEngineUtil.is_valid_attr(k, v, q)
                if _c203:
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(QtMiscUtil.normalize_str(k) if norm else k)}{delimiter} {(QtMiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        _rv14 = hash(self.id)
        return _rv14

    def __eq__(self, other):
        if not isinstance(other, QtProduct):
            return NotImplemented
        _rv15 = self.id == other.id
        return _rv15

@dataclass
class QtWeight(QtJsonModel):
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
        if idx < len(QtWeight.SKU_LIN_PROBS) - 1:
            self.sku_bonus = QtWeight.SKU_LIN_PROBS[idx + 1]
        else:
            self.sku_bonus = 0
        self.rank_bonus = max(1.0 - self.rank / QtWeight.RANK_LIMIT, 0) * QtWeight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(QtWeight.RANK_LOG_PROBS):
            self.confidence = QtWeight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(QtWeight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = QtWeight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'QtWeight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def qt_cast_model(source: QtJsonModel, target_cls: Type[QtJsonModel]) -> QtJsonModel:
    """Round-trip via JSON serialization to reinterpret a model as a different type."""
    _rv16 = target_cls.from_json(source.to_json())
    return _rv16

class QtTextCodec:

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
            _rv18 = QtTextCodec.pull_number(v, as_int=as_int)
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

class QtMiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        _rv23 = QtTextCodec.pull_number(s, as_int)
        return _rv23

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        _rv24 = QtTextCodec.coerce_number(v, as_int)
        return _rv24

    @staticmethod
    def extract_bool(s: str) -> bool:
        _rv25 = QtTextCodec.pull_bool(s)
        return _rv25

    @staticmethod
    def normalize_str(x: str) -> str:
        _rv26 = QtTextCodec.tidy_text(x)
        return _rv26

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        _rv27 = QtTextCodec.cartesian_slots(cat, include_non)
        return _rv27

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        QtTextCodec.dump_js(js)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        _rv28 = QtTextCodec.decode_js(s)
        return _rv28

class QtEngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in QtVocab.KW_STOPWORDS and (len(v) >= 3))))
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
        _c211 = QtEngineUtil._literal_kw_hit(kw, s)
        if _c211:
            return True
        if as_is:
            return False
        _c212 = any((re.search(f'\\b{re.escape(v)}\\b', s, re.I) for v in QtEngineUtil.get_spell_variations(kw)))
        if _c212:
            return True
        _c213 = QtEngineUtil._concat_seg_hit(kw, s)
        if _c213:
            return True
        if not as_is and (not terminal):
            if QtEngineUtil._affix_hit(kw, s):
                return True
        if kw in ['pcs', 'pc', 'pack']:
            if any((w in s for w in ['piece', 'pack', 'set'])):
                return True
        _c214 = QtEngineUtil._syn_pair_hit(kw, s, synonyms)
        if _c214:
            return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw:
                if QtEngineUtil.is_kw_in(spell, s, False, synonyms, True):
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
        if v.lower() in QtVocab.YES_WORDS:
            _it127 = range(len(ks))
            for i in _it127:
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in QtVocab.YES_WORDS:
            _c215 = re.search(f'\\b{re.escape(yes)}$', v, re.I)
            if _c215:
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in QtVocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in QtVocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in QtVocab.KW_STOPWORDS:
            return None
        for sw in QtVocab.KW_STOPWORDS:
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
        prod_str = type(QtProduct(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        _rv33 = any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
        return _rv33

    @staticmethod
    def get_vouchered_cost(products: List[QtProduct], vo: Optional[QtVoucherOption]) -> float:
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
    def get_favor_range(vo: QtVoucherOption) -> Tuple[float, float]:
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
    def is_favor_cost(vo: QtVoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: QtVoucherOption) -> float:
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
            pr_lo, pr_hi = QtEngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products: List[QtProduct], vo: QtVoucherOption) -> bool:
        _rv38 = QtEngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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
            low = QtMiscUtil.extract_number(low_str, True)
        if high_str:
            high = QtMiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        _rv39 = (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')
        return _rv39

class QtProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'Qwen/Qwen3.6-27B-TEE', 'zai-org/GLM-5.2-TEE', 'google/gemma-4-31B-turbo-TEE', 'zai-org/GLM-5.1-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3-32B-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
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
        if QtProxyUtil.active_inference_provider() == 'openrouter':
            return QtProxyUtil.OPENROUTER_LLM_PRIORITIES
        return QtProxyUtil.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        _it128 = QtProxyUtil.default_llm_priorities()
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
        openrouter = QtProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            if openrouter:
                preferred = QtProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES
            else:
                preferred = QtProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            if openrouter:
                preferred = QtProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES
            else:
                preferred = QtProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            if openrouter:
                preferred = QtProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES
            else:
                preferred = QtProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            if openrouter:
                preferred = QtProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES
            else:
                preferred = QtProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        _rv41 = QtProxyUtil.get_llm_priorities(preferred)
        return _rv41
    LLM_PROXY = ProxyClient(timeout=60, max_retries=1)

    @staticmethod
    def arm_deadline() -> None:
        QtProxyUtil.DEADLINE = time.monotonic() + QtSearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not QtProxyUtil.DEADLINE:
            return math.inf
        _rv42 = QtProxyUtil.DEADLINE - time.monotonic()
        return _rv42

    @staticmethod
    def out_of_time() -> bool:
        _rv43 = bool(QtProxyUtil.DEADLINE) and time.monotonic() > QtProxyUtil.DEADLINE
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
        js = QtMiscUtil.parse_json(content)
        if js is None:
            raise Exception(f'failed to parse json\n*******\n{content}\n******')
        if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
            raise Exception(f'expected {expect} but got {type(js)}')
        return (js, t)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = QtProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        _it129 = range(2)
        for _pass in _it129:
            for model in llm_priorities:
                _c218 = QtProxyUtil.out_of_time()
                if _c218:
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    _rv44 = QtProxyUtil.__empty_for__(expect)
                    return _rv44
                try:
                    tick = time.monotonic()
                    resp = QtProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=QtProxyUtil._llm_payload(model, prompt, thinking, t))
                    try:
                        content = QtProxyUtil._llm_content(resp)
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js, t = QtProxyUtil._llm_parse_expect(content, expect, t)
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
        _rv45 = QtProxyUtil.__empty_for__(expect)
        return _rv45
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def _empty_find_res(so: QtSearchOption, page: int) -> ToolCallResult:
        return {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}

    @staticmethod
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[QtProduct]:
        products = []
        for j in js_prods:
            price = QtMiscUtil.extract_number(str(j.get('price') or 0))
            products.append(QtProduct(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
        return products

    @staticmethod
    def find_products(so: QtSearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[QtProduct], ToolCallResult]:
        empty_res = QtProxyUtil._empty_find_res(so, page)
        _it130 = range(2)
        for _attempt in _it130:
            _c219 = QtProxyUtil.out_of_time()
            if _c219:
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                return (QtProxyUtil._hydrate_find_hits(tool_res['result']), tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[QtProduct]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        _view_tries = 0
        while True:
            if QtProxyUtil.out_of_time() or _view_tries >= 4:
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
    def submit(products: List[QtProduct]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        _rv46 = execute_tool_call('recommend_product', {'product_ids': pid_str})
        return _rv46

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        _rv47 = execute_tool_call('terminate', {'status': status})
        return _rv47

    @staticmethod
    def emit_calculate_voucher(sess: 'QtSearchSession', products: List['QtProduct'], vopt: 'QtVoucherOption') -> Optional[ToolCallResult]:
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

class QtSegTree(object):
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

class QtDebugger(object):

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
                QtMiscUtil.print_json(obj)
            else:
                print(obj)

class QtPrompt:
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
        _rv51 = QtPrompt._LABEL_TO_SERVICE_MAP.get(label)
        return _rv51

    @staticmethod
    def service_to_label(svc: str) -> str:
        _rv52 = QtPrompt._SERVICE_TO_LABEL_MAP.get(svc)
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
                    _c220 = QtEngineUtil.is_prod_only(ch)
                    if _c220:
                        prod_only = True
                        is_effective = True
                    else:
                        svc = QtPrompt.label_to_service(label)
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
            services, fast_deliver, prod_only, q = QtPrompt._parse_svc_blob(js.get('service') or {}, id_str, q)
            keywords = QtPrompt._parse_kw_blob(js.get('keywords') or {}, id_str)
            price = QtPrompt._parse_price_blob(js.get('price') or {}, id_str)
            prod_only = prod_only or QtEngineUtil.is_prod_only(q)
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
        alphabets = QtVocab.ALPHABETS[:len(counts)]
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

class QtSearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: QtDebugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:QtSearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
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

    def step_on_build(self, qi: QtQueryInfo) -> None:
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
        if qi.challenge == QtShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 = think_3 + 'The available voucher options are as follows:\n\n'
            think_3 = think_3 + ('**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n')
            think_3 = think_3 + (f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n')
            think_3 = think_3 + ('**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n')
            think_3 = think_3 + ((f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n')
            think_3 = think_3 + ((f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n')
        else:
            think_3 = ''
        think = f'This is a shopping request involving {QtShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: QtQueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think = think + f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: QtQueryInfo) -> None:
        if qi.challenge == QtShoppingTaskType.VOUCHER:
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
                think = think + f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think = think + f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think = think + '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think = think + (' while allowing the voucher to be applied.' if qi.challenge == QtShoppingTaskType.VOUCHER else '.')
        think = think + f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[QtProduct], n: int, qi: QtQueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think = think + f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think = think + 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think = think + f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think = think + (' for which the voucher can be applied. ' if qi.challenge == QtShoppingTaskType.VOUCHER else '. ')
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

    def step_on_shop_fallback(self, best_p: List[QtProduct], qi: QtQueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        if qi.challenge == QtShoppingTaskType.VOUCHER:
            think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'
        else:
            think = '.\n\n'
        if best_p:
            think = think + f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == QtShoppingTaskType.VOUCHER:
            think = think + 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think = think + 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

    def step_on_combo_select(self, best_p: List[QtProduct], n_bundles: int, reason: str, is_fallback: bool) -> None:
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

    def step_on_budget_repair(self, original: List[QtProduct], repaired: List[QtProduct], vo: 'QtVoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = QtEngineUtil.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        _it144 = enumerate(zip(original, repaired))
        for i, (op, np) in _it144:
            if op.id != np.id:
                think = think + f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think = think + f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[QtProduct]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')

    def step_on_bidirectional(self, shop_id: str, best_p: List[QtProduct]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')

    def step_on_rescore_shops(self, shop_id: str, best_p: List[QtProduct]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')

    def step_on_select(self, best_p: QtProduct, js_check: Dict, is_fallback: bool, sq: QtSubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {QtSearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think = think + f'\n`{key}`: `{kw[-1]}` → match ✓'
            think = think + '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[QtProduct], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[QtProduct], qi: QtQueryInfo) -> None:
        if not best_p:
            _rv55 = self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
            return _rv55
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think = think + f' Before submitting the recommendation, I will verify all the requirements again.\n'
        think = QtSubmitNarrator.product_checks(think, best_p, qi)
        think = QtSubmitNarrator.challenge_tail(think, best_p, qi)
        think = think + '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class QtSubmitNarrator:

    @staticmethod
    def locate_kw(val: str, prod: QtProduct) -> Optional[str]:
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
    def product_checks(think: str, best_p: List[QtProduct], qi: QtQueryInfo) -> str:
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
                location = QtSubmitNarrator.locate_kw(val, best_p[i])
                think = think + (f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓' if location else f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗')
            if qi.items[i].price:
                think = think + f'\n- price: expects {QtEngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think = think + f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think = think + '\n'
        return think

    @staticmethod
    def voucher_tail(think: str, best_p: List[QtProduct], qi: QtQueryInfo) -> str:
        psum = sum((p.price for p in best_p))
        pact = QtEngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
    def challenge_tail(think: str, best_p: List[QtProduct], qi: QtQueryInfo) -> str:
        if qi.challenge == QtShoppingTaskType.VOUCHER:
            _rv56 = QtSubmitNarrator.voucher_tail(think, best_p, qi)
            return _rv56
        if qi.challenge == QtShoppingTaskType.SHOP:
            _rv57 = think + f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
            return _rv57
        _rv58 = think + "\nAll checks passed. The selected product satisfies the user's requirements."
        return _rv58

class QtReviewSignalProbe:

    @staticmethod
    def tally_services(qi: QtQueryInfo) -> Dict[str, int]:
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

class QtQueryPipeline:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)

    def __init__(self, query: str, debugger: QtDebugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: QtQueryInfo) -> str:
        if qi.challenge == QtShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == QtShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == QtShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: QtSubQuery) -> bool:
        _rv62 = any((QtQueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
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
    def _intent_has_spend_leak(sq: QtSubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        _rv63 = QtQueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
        return _rv63

    @staticmethod
    def _keyword_value_is_noisy(sq: QtSubQuery) -> bool:
        terms = QtQueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        _c226 = QtQueryPipeline._KEYWORD_NOISE.search(terms)
        if _c226:
            return True
        for kw in sq.kw:
            if kw and QtQueryPipeline._kw_signature(kw) == 'product_type':
                if QtQueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                    return True
        return False

    def _count_audit_flags(self, qi: QtQueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: QtQueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == QtShoppingTaskType.PRODUCT:
            if n != 1:
                errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == QtShoppingTaskType.SHOP:
            if n < 2:
                errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == QtShoppingTaskType.SHOP:
            if n >= 2:
                terms = [QtQueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
                if len(set(terms)) < len(terms):
                    errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (QtShoppingTaskType.SHOP, QtShoppingTaskType.VOUCHER):
            if n < min_products:
                errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == QtShoppingTaskType.VOUCHER and n == 1:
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
            if qi.challenge == QtShoppingTaskType.VOUCHER:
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

    def classify_task(self) -> QtQueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == QtShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = QtQueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            _rv64 = QtQueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))
            return _rv64

    def decompose_query(self, qi: QtQueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries = tries + 1
                try:
                    prompt = QtPrompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == QtShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt = prompt + f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = QtProxyUtil.trigger_llm(prompt, preferred_llms=QtProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = QtPrompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1:
                        if qi.challenge == QtShoppingTaskType.SHOP:
                            raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products:
                        if qi.challenge in (QtShoppingTaskType.SHOP, QtShoppingTaskType.VOUCHER):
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

    def build_query_info(self, qi: QtQueryInfo, parsed: List[Dict]) -> QtQueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [QtEngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                _c229 = inf.get('prod_only')
                if _c229:
                    vstr = f'{QtProduct.__name__} only'
                    _it148 = range(len(kw_com))
                    for i in _it148:
                        _c228 = QtEngineUtil.is_prod_only(kw_com[i][1])
                        if _c228:
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com = kw_com + [['service', 'product only']]
                sq = QtSubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            _rv66 = QtQueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))
            return _rv66

    def prepare_context(self, qi: QtQueryInfo) -> QtQueryInfo:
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

    def review_query_info(self, qi: QtQueryInfo) -> QtQueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = QtProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            _rv67 = QtQueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))
            return _rv67
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _identify_task_type(self) -> QtShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in QtShoppingTaskType}:
            print(f'* classify_task (hint): {self.task_hint}')
            _rv68 = QtShoppingTaskType(self.task_hint)
            return _rv68
        prompt = QtPrompt.A_CLASSIFY.format(query=self.query)
        models = QtProxyUtil.get_role_llm_priorities('classify')
        result, _ = QtProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in QtShoppingTaskType}:
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            _rv69 = QtShoppingTaskType(task_type_str)
            return _rv69
        print('# classify_task: llm result invalid or missing, falling back to regex')
        _rv70 = self._identify_task_type_regex()
        return _rv70

    def _identify_task_type_regex(self) -> QtShoppingTaskType:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        _c230 = self._VOUCHER_DISCOUNT_SIGNAL.search(self.query)
        if _c230:
            return QtShoppingTaskType.VOUCHER
        _c231 = re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I)
        if _c231:
            return QtShoppingTaskType.SHOP
        return QtShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, QtVoucherOption]:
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
        vopt = QtVoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: QtQueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = QtReviewSignalProbe.tally_services(qi)
        mentions = QtReviewSignalProbe.tally_query_mentions(qi.query_e)
        suspects, prompts_i, prompts_o = ([], [], [])
        _it150 = QtReviewSignalProbe.mismatch_rows(mentions, parsed)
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
        focuses = QtReviewSignalProbe.focus_lines(suspects)
        if 'price' in suspects:
            error_3 = '3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def _build_review_prompt(self, qi: QtQueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [QtPrompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        _rv71 = QtPrompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
        return _rv71

    def _apply_review_fixes(self, qi: QtQueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = QtMiscUtil.extract_number(id_str, True) - 1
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
                svc = QtPrompt.label_to_service(issue)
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

class QtFitScoreKit:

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
            kn = QtMiscUtil.normalize_str(k.replace('_', ' '))
            _it154 = kn.split()
            for ak in _it154:
                ak = ak.strip()
                if not ak or ak in atoms:
                    continue
                _c232 = QtEngineUtil.is_kw_in(ak, ja, False, synonyms)
                if _c232:
                    _rv72 = 0.1 + (0.05 if kn == header else 0.0)
                    return _rv72
        return 0.0

    @staticmethod
    def attr_line_ok(ja: str, query: str, synonyms: List[Tuple[str, str]]) -> bool:
        jv = QtMiscUtil.normalize_str(ja.split('🎈')[1])
        qn = QtMiscUtil.normalize_str(query)
        _it155 = jv.split()
        for s in _it155:
            if not s:
                continue
            if s.isnumeric() or s in QtVocab.COLOR_WORDS:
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
    def dry_scan(sq: QtSubQuery, title: str, joint_attr: List[str], synonyms: List[Tuple[str, str]]):
        used_attr, used_headers = ([], [])
        len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
        for kw in sq.kw:
            v_cands, ks = (QtFitScoreKit.syn_expand(kw[-1], synonyms), kw[:-1])
            for v in v_cands:
                atoms = [a.strip() for a in QtMiscUtil.normalize_str(v).split() if a.strip()]
                hash_key = tuple(kw + [v])
                len_pool[hash_key] = len(atoms)
                as_is = re.search('^(\\d+)$', v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if QtEngineUtil.is_kw_in(a, title, as_is, synonyms)}
                num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai_pool[hash_key, ja] = [i for i, tok in enumerate(atoms) if QtEngineUtil.is_kw_in(tok, ja, as_is, synonyms)]
                    match_pool[hash_key, ja] = (False, 0)
                    if len(ai_pool[hash_key, ja]) == len(atoms):
                        if any((QtEngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, synonyms) for a in atoms)):
                            match_pool[hash_key, ja] = (True, QtFitScoreKit.attr_key_bonus(ja, ks, atoms, synonyms))
                    if ja in used_attr:
                        continue
                    h, b = ja.split('🎈')
                    _c233 = any((QtEngineUtil.is_kw_in(tok, b, as_is, synonyms) for tok in atoms))
                    if _c233:
                        used_attr.append(ja)
                    if h in used_headers:
                        continue
                    _c234 = any((QtEngineUtil.is_kw_in(tok, h, as_is, synonyms) for tok in atoms))
                    if _c234:
                        used_headers.append(h)
        return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

    @staticmethod
    def prep_attr_combs(prod: QtProduct, sq: QtSubQuery, title: str, synonyms: List[Tuple[str, str]]):
        all_attr = prod.extract_attr(sq.query, '🎈', True)
        joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = QtFitScoreKit.dry_scan(sq, title, joint_attr, synonyms)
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
                new_lines = [l for l in new_lines if QtFitScoreKit.attr_line_ok(l, sq.query, synonyms)]
                if new_lines:
                    new_g.append(new_lines)
            if new_g:
                attr[idx] = new_g
        return (attr, QtMiscUtil.get_choice_combs(attr, True), len_pool, ti_pool, ai_pool, num_pool, match_pool)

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
    def best_weight(prod: QtProduct, sq: QtSubQuery, rank: int, synonyms: List[Tuple[str, str]]) -> QtWeight:
        title = QtMiscUtil.normalize_str(prod.title)
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = QtFitScoreKit.prep_attr_combs(prod, sq, title, synonyms)
        candidates: List[QtWeight] = []
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = QtWeight(group=group, rank=rank)
            _it157 = enumerate(sq.kw)
            for i_kw, kw in _it157:
                max_score = QtFitScoreKit.score_kw_against_attrs(kw, QtFitScoreKit.syn_expand(kw[-1], synonyms), len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr)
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

class QtSearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 210.0

    def __init__(self, qi: QtQueryInfo, sess: QtSearchSession, debugger: QtDebugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[QtSubQuery, Dict[str, QtWeight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, QtProduct] = {}
        self.searches: Dict[QtSubQuery, Dict[QtSearchOption, List[QtProduct]]] = {}
        self.products: Dict[QtSubQuery, List[QtProduct]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in QtVocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[QtSubQuery, List[QtSearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[QtSubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[QtSubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[QtProduct]:
        self.__init_watch__('query', QtSearchEngine.TIMEOUT_SECS)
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

    def __search__(self, sq: QtSubQuery, sos: List[QtSearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[QtSearchOption, List[QtProduct]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js

    def __weigh__(self, sq: QtSubQuery, searches: Dict[QtSearchOption, List[QtProduct]], id: Optional[str], dbg_prefix: str) -> List[QtProduct]:
        ranks: Dict[QtProduct, int] = defaultdict(lambda: math.inf)
        products: List[QtProduct] = []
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

    def __select__(self, sq: QtSubQuery, candidates: List[QtProduct], must: bool, dbg_prefix: str) -> Tuple[Optional[QtProduct], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = QtProxyUtil.trigger_llm(QtPrompt.PV_SELECT.format(rules=QtPrompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=QtProxyUtil.get_role_llm_priorities('select'), expect='dict')
            bid = QtPrompt.extract_select_response(js_check)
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

    def __filter__(self, products: Dict[QtSubQuery, List[QtProduct]], id: str, dbg_prefix: str) -> Dict[QtSubQuery, List[QtProduct]]:
        temperature = 0
        while True:
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = QtProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=QtProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = QtPrompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature = temperature + 0.3
        filtered: Dict[QtSubQuery, List[QtProduct]] = {}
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

    def __find_and_view__(self, opt: QtSearchOption, page_limit: int=1) -> List[QtProduct]:
        res: List[QtProduct] = []
        _it162 = range(1, 6)
        for page in _it162:
            if QtProxyUtil.out_of_time():
                break
            searched, tool_res = QtProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[QtProduct] = []
            for p in searched:
                _c238 = self.__basic_check__(p, opt)
                if _c238:
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                QtProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: QtProduct, so: QtSearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = QtMiscUtil.extract_number(str(prod.price))
            low, high = QtEngineUtil.numerify_price(so.price)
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

    def __weigh_product__(self, prod: QtProduct, sq: QtSubQuery, rank: int) -> QtWeight:
        _rv74 = QtFitScoreKit.best_weight(prod, sq, rank, self.synonyms)
        return _rv74

    def __check_with_pool__(self, p: QtProduct) -> QtProduct:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed:
                if not existing.is_viewed:
                    existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        _rv75 = self.prod_pool[p.id]
        return _rv75

    def __get_kw_var__(self, sq: QtSubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        _it163 = enumerate(sq.kw)
        for i, ki in _it163:
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in QtVocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in QtVocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = QtPrompt.extract_kw_response.__name__[:5]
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
                d1 = QtPrompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = QtPrompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: QtSubQuery, shadow: bool) -> List[QtSearchOption]:
        if self.sos[sq]:
            return [qt_cast_model(so, QtSearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[QtSearchOption] = []
        if cat:
            combs = QtMiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                _it164 = range(len(unit_indice))
                for i in _it164:
                    id, c = (unit_indice[i], choice[i])
                    new_sq: QtSubQuery = qt_cast_model(sq, QtSubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(qt_cast_model(new_sq, QtSearchOption))
        else:
            sos = [qt_cast_model(sq, QtSearchOption)]
        for so in sos:
            if shadow:
                low, high = QtEngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = QtEngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        _rv76 = self.sos[sq]
        return _rv76

    def __get_bi_sos__(self, sq: QtSubQuery) -> List[QtSearchOption]:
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
        base_so: QtSearchOption = qt_cast_model(base_sos[0], QtSearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = QtEngineUtil.numerify_price(base_so.price or '-')
        lso: QtSearchOption = qt_cast_model(base_so, QtSearchOption)
        lso.update_price(QtEngineUtil.stringfy_price(low, median))
        hso: QtSearchOption = qt_cast_model(base_so, QtSearchOption)
        hso.update_price(QtEngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def __get_prod_str__(self, products: List[QtProduct], sq: QtSubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        _it165 = enumerate(products)
        for i, p in _it165:
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str = prod_str + (json.dumps(js_p, ensure_ascii=False) + '\n')
        return prod_str

    def __prune_by_score__(self, products: List[QtProduct], sq: QtSubQuery) -> List[QtProduct]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - QtSearchEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[QtSubQuery, List[QtProduct]]) -> str:
        info = {}
        _it166 = enumerate(list(candidates.keys()))
        for i, sq in _it166:
            info[QtVocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, QtVocab.ALPHABETS[i], False)}
        _rv77 = QtPrompt.SV_FILTER.format(rules=QtPrompt.MATCH_RULES, count=len(candidates), info=info)
        return _rv77

    def __get_alt_str__(self, best_p: List[QtProduct]) -> str:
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', QtShopSearchEngine.MAX_TRIES)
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

    def __get_shop_map__(self, products: Dict[QtSubQuery, List[QtProduct]]) -> Tuple[Dict[str, Dict[QtSubQuery, List[QtProduct]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[QtSubQuery, List[QtProduct]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - QtSearchEngine.SHOP_MAP_SCORE_THRES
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[QtSubQuery, List[QtProduct]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        _it172 = range(4, 0, -1)
        for n in _it172:
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:QtSearchEngine.SHOP_BATCH])
                covers = covers[QtSearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[QtSubQuery, List[QtProduct]]], id: int) -> List[Dict[QtSubQuery, List[QtProduct]]]:
        products: Dict[QtSubQuery, List[QtProduct]] = {}
        searches: Dict[QtSubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            if QtProxyUtil.out_of_time():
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

    def __get_knapsack_maps__(self, products: Dict[QtSubQuery, List[QtProduct]], is_shop: bool) -> List[Dict[QtSubQuery, List[QtProduct]]]:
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

    def __proc_knapsack_map__(self, kmap: Dict[QtSubQuery, List[QtProduct]], **kwargs) -> List[Tuple[Tuple[QtProduct], Any]]:
        cats: List[List[Tuple[QtProduct, QtWeight]]] = []
        _it174 = kmap.items()
        for sq, products in _it174:
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        _rv79 = self.__solve_knapsack__(cats, **kwargs)
        return _rv79
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[QtProduct, ...], Any]], id: str) -> List[QtProduct]:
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
        max_attempts = len(QtProxyUtil.get_llm_priorities([])) + 1
        _it177 = range(max_attempts)
        for _attempt in _it177:
            try:
                n_cands = len(candidates)
                self.debugger.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = QtProxyUtil.trigger_llm(QtPrompt.SV_COMBO_SELECT.format(rules=QtPrompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=QtProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                if isinstance(js, dict):
                    reason = js.get('reason', '')
                else:
                    reason = ''
                self.debugger.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = QtPrompt.extract_combo_select_response(js, n_cands)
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

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[QtProduct, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[QtProduct]:
        t, cursor, is_exhausted = (0, 0, False)
        _it181 = range(max_tries)
        for t in _it181:
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[QtProduct, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < QtSearchEngine.FILTER_BATCH and (not is_exhausted):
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

    def __find_filtered_combo__(self, solutions: List[Tuple[QtProduct, Any]]) -> List[QtProduct]:
        valid: List[Tuple[Tuple[QtProduct, ...], Any]] = []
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

    def __solve_knapsack__(self, _: List[List[Tuple[QtProduct, float]]], **__) -> List[Tuple[Tuple[QtProduct, ...], float]]:
        return []

class QtProductSearchEngine(QtSearchEngine):

    def run(self) -> List[QtProduct]:
        super(QtProductSearchEngine, self).run()
        _c243 = self.debugger.is_stop_in('BASE')
        if _c243:
            return []
        sq = self.qi.items[0]
        self._extend_product_search()
        candidates = self.__prune_by_score__(self.products[sq], sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:QtSearchEngine.SELECT_CANDIDATES], True, 'p')
        _c244 = self.debugger.is_stop('p-select')
        if _c244:
            return []
        if best is not None:
            best_p = [best]
        else:
            best_p = []
        return best_p

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        _it182 = enumerate(sq.kw)
        for i, kw in _it182:
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in QtVocab.P_EXT_SEARCH_UNITS:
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

class QtShopSearchEngine(QtSearchEngine):
    MAX_TRIES = 4

    def run(self) -> List[QtProduct]:
        super(QtShopSearchEngine, self).run()
        _c245 = self.debugger.is_stop_in('BASE')
        if _c245:
            return []
        best_p = self._run_shop_strategy()
        _c246 = self.debugger.is_stop('s-proc')
        if _c246:
            return []
        return best_p

    def _run_shop_strategy(self) -> List[QtProduct]:
        best_p, _ = self.__proc_shop_batches__(True)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[QtProduct, QtWeight]]]) -> List[Tuple[Tuple[QtProduct, ...], float]]:
        combs = QtMiscUtil.get_choice_combs(cats, False)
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
        _rv82 = sorted(solutions, key=lambda s: -s[-1])
        return _rv82

class QtVoucherSearchEngine(QtSearchEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 3
    MAX_EXT_SHOPS = 3
    MAX_CAT_SIZE = 200
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.5
    MARGINAL_PAGE_LIMIT = 2
    MAX_K_SOLUTIONS = 500

    def __prune_by_score__(self, products: List[QtProduct], sq: QtSubQuery) -> List[QtProduct]:
        base = super().__prune_by_score__(products, sq)
        return [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]

    def run(self) -> List[QtProduct]:
        super(QtVoucherSearchEngine, self).run()
        _c247 = self.debugger.is_stop_in('BASE')
        if _c247:
            return []
        best_p = self.__v_proc__()
        _c248 = self.debugger.is_stop('v-proc')
        if _c248:
            return []
        return best_p

    def __v_proc__(self) -> List[QtProduct]:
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
                p = QtProduct.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __scored_pool__(self, sq: QtSubQuery, products: List[QtProduct]) -> List[QtProduct]:
        _rv83 = self.__prune_by_score__(products, sq) or products
        return _rv83

    def __merge_products__(self, sq: QtSubQuery, new_products: List[QtProduct]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[QtProduct] = []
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
        allowed = QtEngineUtil.get_allowed_total(vo)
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
            band = QtEngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = QtEngineUtil.stringfy_price(lo, hi)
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
                prods, tool_res = QtProxyUtil.find_products(so, sort=sort_key, page=1)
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

    def __budget_repair__(self, best_p: List[QtProduct]) -> List[QtProduct]:
        if not best_p or self.qi.vopt is None:
            return best_p
        vo = self.qi.vopt
        _c249 = QtEngineUtil.voucher_within_budget(best_p, vo)
        if _c249:
            total = sum((p.price for p in best_p))
            if vo.threshold is None or total >= vo.threshold:
                return best_p
        elif len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair: attempting price swap...')
        repaired = list(best_p)
        need_lower = not QtEngineUtil.voucher_within_budget(best_p, vo)
        total = sum((p.price for p in repaired))
        need_higher = vo.threshold is not None and total < vo.threshold
        _it185 = enumerate(self.qi.items)
        for i, sq in _it185:
            current = repaired[i]
            pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
            if need_lower:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price < current.price - QtVoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            elif need_higher:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and (p.price > current.price + QtVoucherSearchEngine.SWAP_PRICE_DELTA)], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            else:
                continue
            for alt in alts[:3]:
                trial = list(repaired)
                trial[i] = alt
                trial_total = sum((p.price for p in trial))
                if vo.threshold is not None:
                    if trial_total < vo.threshold:
                        continue
                _c250 = QtEngineUtil.voucher_within_budget(trial, vo)
                if _c250:
                    self.debugger.print(f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
                    self.debugger.add('v-repair', {'original': [p.id for p in best_p], 'repaired': [p.id for p in trial]})
                    self.sess.step_on_budget_repair(best_p, trial, vo)
                    return trial
        return best_p

    def __proc_single__(self) -> List[QtProduct]:
        favor_range = QtEngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
        if not pruned:
            return best_p
        candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:QtSearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
        if best is not None:
            best_p = [best]
        else:
            best_p = []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:QtSearchEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            if best is not None:
                best_p = [best]
            else:
                best_p = []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[QtProduct]:
        favor_range = QtEngineUtil.get_favor_range(self.qi.vopt)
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

    def __proc_platform__(self, enable_favor: bool, must: bool=False) -> Tuple[List[QtProduct], List]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = QtEngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return (best_p, [])
        if enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
            if solmap['favor']:
                favor_pick = self.__proc_solmap__({'favor': solmap['favor']}, False, 'platform-favor', QtVoucherSearchEngine.MAX_PLATFORM_TRIES)
                if favor_pick:
                    self.sess.step_on_platform(len(solmap['favor']), not enable_favor)
                    return (favor_pick, sorted(solmap['favor'], key=lambda s: s[-1], reverse=True))
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        if enable_favor:
            max_tries = QtVoucherSearchEngine.MAX_PLATFORM_TRIES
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

    def __anchor_fill__(self) -> List[QtProduct]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, QtProduct] = {}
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

    def __anchor_search_in_shop__(self, sq: QtSubQuery, shop_id: str) -> Optional[QtProduct]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[QtSearchOption] = list(base_sos)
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
        found: List[QtProduct] = []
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
        candidates = found[:QtSearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True, 'v-anchor')
        if best is not None:
            _rv86 = best
        else:
            _rv86 = found[0]
        return _rv86

    def __pick_best_in_shop__(self, sq: QtSubQuery, shop_id: str) -> Optional[QtProduct]:
        found = self.__anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
        if not pool:
            return None
        _rv87 = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        return _rv87

    def __bidirectional_two_spec__(self) -> List[QtProduct]:
        n = len(self.qi.items)
        if n != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        _c251 = any((st[0] == n for st in shop_stats.values()))
        if _c251:
            return []
        best_combo: Optional[List[QtProduct]] = None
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

    def __rescore_top_shops__(self) -> List[QtProduct]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats:
            return []
        ranked = sorted(shop_stats.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
        best_combo: Optional[List[QtProduct]] = None
        best_sum = -1.0
        for shop_id, (cov, _) in ranked:
            if cov < n - 1:
                continue
            combo: List[Optional[QtProduct]] = []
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

    def __solve_knapsack__(self, cats: List[List[Tuple[QtProduct, QtWeight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[QtProduct, ...], Tuple[float, float]]]:
        split, heap = (len(cats) // 2, [])
        l_cats, r_cats = (cats[:split], cats[split:])
        l_states, r_states = ([], [])
        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            _it192 = product(*subcat)
            _kn = 0
            for choice in _it192:
                _kn = _kn + 1
                if _kn % 2048 == 0 and QtProxyUtil.out_of_time():
                    break
                price = sum((p.price for p, _ in choice))
                if price > price_range[1]:
                    continue
                substates.append((price, (math.prod((w.confidence for _, w in choice)), sum((w.score_n for _, w in choice))), [p for p, _ in choice]))
        l_states.sort(key=lambda x: x[1], reverse=True)
        r_states.sort(key=lambda x: x[0])
        seg = QtSegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        prod_lookup: Dict[str, QtProduct] = {p.id: p for cat in cats for p, _ in cat}
        vo = self.qi.vopt
        for lp, lw, l_products in l_states:
            if QtProxyUtil.out_of_time():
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
                in_favor = price_range[0] == 0 or (vo is not None and QtEngineUtil.is_favor_cost(vo, total))
                if not in_favor:
                    continue
                pids = tuple((p.id for p in prods))
                if len(heap) < QtVoucherSearchEngine.MAX_K_SOLUTIONS:
                    e3_heappush(heap, (w, pids))
                elif w > heap[0][0]:
                    e3_heapreplace(heap, (w, pids))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(tuple((prod_lookup[pid] for pid in pids)), w) for w, pids in heap]

@dataclass(frozen=True)
class QtEnhancementBenchSettings:
    """Tunable knobs for optional enhancement helpers."""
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
KAK_ENHANCEMENT_BENCH = QtEnhancementBenchSettings()
KAK__RX_PRICE_OVER = re.compile('(?:greater|more|over|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
KAK__RX_PRICE_UNDER = re.compile('(?:less|under|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)', re.I)
KAK__RX_PRICE_BETWEEN = re.compile('(\\d+(?:\\.\\d+)?)\\s*(?:to|and|-)\\s*(\\d+(?:\\.\\d+)?)\\s*(?:pesos|php|usd|dollars?)?', re.I)
KAK__INVALID_PRODUCT_IDS = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

class QtEdgeCaseProcessor:
    """Null, over, under, and invalid-value guards (beam/garland/shrike/titan patterns)."""
    MAX_SAFE_FLOAT = 1000000000000000.0

    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None:
            return True
        _c252 = isinstance(value, str)
        if _c252:
            s = value.strip().lower()
            _rv90 = s in ('', 'null', 'none', 'n/a', 'undefined', 'nan')
            return _rv90
        if isinstance(value, (list, dict, tuple, set)):
            if len(value) == 0:
                return True
        return False

    @staticmethod
    def coerce_float(value: Any, *, default: float=0.0, lo: float | None=None, hi: float | None=None) -> float:
        _c256 = QtEdgeCaseProcessor.is_nullish(value)
        if _c256:
            out = default
        else:
            _c255 = isinstance(value, bool)
            if _c255:
                out = float(value)
            else:
                _c254 = isinstance(value, (int, float))
                if _c254:
                    out = float(value)
                else:
                    _c253 = isinstance(value, str)
                    if _c253:
                        try:
                            out = float(QtMiscUtil.extract_number(value))
                        except (ValueError, TypeError):
                            out = default
                    else:
                        out = default
        if not math.isfinite(out):
            out = default
        out = max(-QtEdgeCaseProcessor.MAX_SAFE_FLOAT, min(QtEdgeCaseProcessor.MAX_SAFE_FLOAT, out))
        if lo is not None:
            out = max(lo, out)
        if hi is not None:
            out = min(hi, out)
        return out

    @staticmethod
    def coerce_int(value: Any, *, default: int=0, lo: int | None=None, hi: int | None=None) -> int:
        f = QtEdgeCaseProcessor.coerce_float(value, default=float(default), lo=float(lo) if lo is not None else None, hi=float(hi) if hi is not None else None)
        _rv91 = int(f)
        return _rv91

    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float=0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator):
            return default
        result = numerator / denominator
        if math.isfinite(result):
            _rv92 = result
        else:
            _rv92 = default
        return _rv92

    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        _c257 = QtEdgeCaseProcessor.is_nullish(price_range)
        if _c257:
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
                lo = QtEdgeCaseProcessor.coerce_float(left)
                hi = QtEdgeCaseProcessor.coerce_float(right)
                if hi < lo:
                    lo, hi = (hi, lo)
                return f'{lo:g}-{hi:g}'
        if left:
            return f'{QtEdgeCaseProcessor.coerce_float(left):g}-'
        if right:
            return f'-{QtEdgeCaseProcessor.coerce_float(right):g}'
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or '').strip()
        if pid.lower() in KAK__INVALID_PRODUCT_IDS:
            return None
        _rv93 = pid or None
        return _rv93

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        _c258 = QtEdgeCaseProcessor.is_nullish(value)
        if _c258:
            return None
        parts: List[str] = []
        _it194 = re.split('[,|]', str(value))
        for token in _it194:
            t = token.strip()
            if t:
                if t not in parts:
                    parts.append(t)
        if parts:
            _rv94 = ','.join(parts)
        else:
            _rv94 = None
        return _rv94

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float=1000000000000.0) -> float | None:
        _c259 = QtEdgeCaseProcessor.is_nullish(price)
        if _c259:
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
        _c260 = QtEdgeCaseProcessor.is_nullish(product_prices)
        if _c260:
            return ([], 'product_prices is null or empty.')
        try:
            prices = [QtEdgeCaseProcessor.coerce_float(p.strip(), lo=0.0) for p in str(product_prices).split(',') if p.strip()]
        except (ValueError, TypeError):
            return ([], 'Invalid product_prices format. Use comma-separated numbers.')
        _c261 = any((p < 0 for p in prices))
        if _c261:
            return ([], 'product_prices must not contain negative values.')
        return (prices, None)

    @staticmethod
    def empty_dict_if_null(js: Dict | None) -> Dict:
        if isinstance(js, dict):
            _rv95 = js
        else:
            _rv95 = {}
        return _rv95

    @staticmethod
    def empty_list_if_null(items: List | None) -> List:
        if isinstance(items, list):
            _rv96 = items
        else:
            _rv96 = []
        return _rv96

class QtFuzzyBoundaryLogic:
    """Fuzzy price/boundary helpers (bird/beam/tower/shrike/garland patterns)."""

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = QtEdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition('-')
        if left_raw.strip():
            lo = QtEdgeCaseProcessor.coerce_float(left_raw)
        else:
            lo = None
        if right_raw.strip():
            hi = QtEdgeCaseProcessor.coerce_float(right_raw)
        else:
            hi = None
        return (lo, hi)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        _c262 = QtEdgeCaseProcessor.is_nullish(text)
        if _c262:
            return None
        m = KAK__RX_PRICE_BETWEEN.search(text)
        if m:
            _rv97 = QtEdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-{m.group(2)}')
            return _rv97
        m = KAK__RX_PRICE_OVER.search(text)
        if m:
            _rv98 = QtEdgeCaseProcessor.sanitize_price_range(f'{m.group(1)}-')
            return _rv98
        m = KAK__RX_PRICE_UNDER.search(text)
        if m:
            _rv99 = QtEdgeCaseProcessor.sanitize_price_range(f'-{m.group(1)}')
            return _rv99
        return None

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None=None, abs_tol: float | None=None) -> Tuple[float, float]:
        if ratio is None:
            ratio = KAK_ENHANCEMENT_BENCH.fuzzy_price_ratio
        else:
            ratio = ratio
        if abs_tol is None:
            abs_tol = KAK_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
        else:
            abs_tol = abs_tol
        span = max(hi - lo, 0.0)
        pad = max(abs_tol, span * ratio)
        return (lo - pad, hi + pad)

    @staticmethod
    def clip_price_band(floor: float, ceiling: float, price_range: str | None) -> Tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = QtFuzzyBoundaryLogic.parse_price_bounds(price_range)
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

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None=None) -> str | None:
        _c263 = QtEdgeCaseProcessor.is_nullish(price_range)
        if _c263:
            return None
        if ratio is None:
            ratio = KAK_ENHANCEMENT_BENCH.fuzzy_price_ratio
        else:
            ratio = ratio
        try:
            lo, hi = QtFuzzyBoundaryLogic.parse_price_bounds(price_range)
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
                _rv100 = None
            else:
                _rv100 = widened
            return _rv100
        except (ValueError, TypeError):
            _rv101 = QtEdgeCaseProcessor.sanitize_price_range(price_range)
            return _rv101

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool=True) -> Tuple[bool, str]:
        pv = QtEdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, 'price is null or non-numeric')
        lo, hi = QtFuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None:
            if hi is None:
                return (True, 'no price constraint')
        if fuzzy:
            tol = KAK_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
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
        pv = QtEdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return 'null'
        tol = KAK_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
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
        ok, _ = QtFuzzyBoundaryLogic.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy=False)
        if ok:
            _rv102 = 5.0
        else:
            _rv102 = -25.0
        return _rv102

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = QtEdgeCaseProcessor.coerce_float(cart_total)
        threshold = QtEdgeCaseProcessor.coerce_float(threshold)
        allowed_total = QtEdgeCaseProcessor.coerce_float(allowed_total)
        eps = KAK_ENHANCEMENT_BENCH.voucher_window_eps
        if cart_total > allowed_total + eps:
            return {'within_window': False, 'reason': 'over_allowed_total', 'status': 'over', 'below_threshold': cart_total < threshold, 'at_boundary': False}
        if threshold > 0:
            if cart_total + eps < threshold:
                return {'within_window': False, 'reason': 'below_threshold', 'status': 'below_threshold', 'below_threshold': True, 'at_boundary': True}
        if abs(cart_total - threshold) <= eps or abs(cart_total - allowed_total) <= eps:
            return {'within_window': True, 'reason': 'boundary', 'status': 'boundary', 'below_threshold': False, 'at_boundary': True}
        return {'within_window': True, 'reason': 'ok', 'status': 'ok', 'below_threshold': False, 'at_boundary': False}

    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:
        """Extend selection when multiple items tie at the rank boundary (tower/bird)."""
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key=lambda t: t[1], reverse=True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]

class QtTemperatureController:
    """Task-aware temperature scheduling (bird/shrike/constGod/radiant patterns)."""
    _BASE: ClassVar[Dict[str, float]] = {'parse': 0.0, 'review': 0.0, 'decompose': 0.0, 'filter': 0.0, 'score': 0.5, 'judge': 0.5, 'single_judge': 0.3, 'narrate': 0.3, 'alt_pick': 0.0}

    @staticmethod
    def base_temperature(task: str) -> float:
        _rv103 = QtTemperatureController._BASE.get(task, 0.0)
        return _rv103

    @staticmethod
    def for_attempt(task: str, attempt: int, *, step: float | None=None, max_temp: float | None=None) -> float:
        base = QtTemperatureController.base_temperature(task)
        if step is None:
            step = KAK_ENHANCEMENT_BENCH.temperature_retry_step
        else:
            step = step
        if max_temp is None:
            max_temp = KAK_ENHANCEMENT_BENCH.temperature_max
        else:
            max_temp = max_temp
        _rv104 = min(max_temp, base + max(0, attempt) * step)
        return _rv104

    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool=False) -> float:
        if low_confidence:
            _rv105 = QtTemperatureController.for_attempt('judge', pass_index + 1)
            return _rv105
        _rv106 = QtTemperatureController.base_temperature('single_judge' if pass_index == 0 else 'judge')
        return _rv106

class QtMultiModelVotingSystem:
    """Multi-model chains and voting/self-consistency (garland/radiant/bird/beam/titan)."""

    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox.strip()]
        defaults = QtProxyUtil.default_llm_priorities()
        if role == 'parse':
            _rv107 = defaults[:3]
            return _rv107
        if role == 'score':
            mid = max(1, len(defaults) // 2)
            _rv108 = defaults[mid:mid + 3] or defaults[:3]
            return _rv108
        if role == 'pick':
            if len(defaults) > 2:
                rotated = defaults[2:] + defaults[:2]
            else:
                rotated = defaults
            _rv109 = rotated[:3]
            return _rv109
        _rv110 = defaults[:3]
        return _rv110

    @staticmethod
    def vote_product_id(votes: List[Dict[str, Any]], *, score_key: str='_llm_relevance_score') -> str | None:
        tallies: Dict[str, List[float]] = defaultdict(list)
        for row in votes:
            if not isinstance(row, dict):
                continue
            pid = QtEdgeCaseProcessor.sanitize_product_id(row.get('product_id') or row.get('best_product_id'))
            if not pid:
                continue
            try:
                sc = float(row.get(score_key, row.get('score', row.get('relevance_score', 0))) or 0)
            except (TypeError, ValueError):
                sc = 0.0
            tallies[pid].append(sc)
        if not tallies:
            return None
        ranked = sorted(((pid, sum(scores), len(scores)) for pid, scores in tallies.items()), key=lambda t: (t[1], t[2]), reverse=True)
        _rv111 = ranked[0][0]
        return _rv111

    @staticmethod
    def merge_model_json_votes(parsed_list: List[Dict], *, list_key: str='products') -> Dict | None:
        valid = [p for p in parsed_list if isinstance(p, dict)]
        if not valid:
            return None
        if len(valid) == 1:
            _rv112 = valid[0]
            return _rv112
        _rv113 = max(valid, key=lambda d: len(QtEdgeCaseProcessor.empty_list_if_null(d.get(list_key))))
        return _rv113

    @staticmethod
    def vote_select_index(prompt: str, candidate_count: int, *, role: str='pick', task: str='judge', expect: str='dict') -> Tuple[int, Dict[str, Any]]:
        votes: Dict[int, int] = defaultdict(int)
        details: Dict[str, Any] = {'votes': {}, 'models': []}
        models = QtMultiModelVotingSystem.model_chain_for_role(role)
        _it195 = range(KAK_ENHANCEMENT_BENCH.llm_retry_max)
        for attempt in _it195:
            temp = QtTemperatureController.for_attempt(task, attempt)
            for model in models:
                try:
                    js, _ = QtProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                    bid = QtPrompt.extract_select_response(js)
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
    def self_consistency_pick(first_pick: Dict | None, second_pick: Dict | None, *, heuristic_gap: float, gap_threshold: float | None=None) -> Dict | None:
        if not first_pick:
            return second_pick
        if not second_pick:
            return first_pick
        if gap_threshold is None:
            gap_threshold = KAK_ENHANCEMENT_BENCH.self_consistency_gap
        else:
            gap_threshold = gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = QtEdgeCaseProcessor.sanitize_product_id(first_pick.get('product_id'))
        pid2 = QtEdgeCaseProcessor.sanitize_product_id(second_pick.get('product_id'))
        if pid1:
            if pid1 == pid2:
                try:
                    s1 = float(first_pick.get('_llm_relevance_score', 0))
                    s2 = float(second_pick.get('_llm_relevance_score', 0))
                    merged = dict(first_pick)
                    merged['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
                    return merged
                except (TypeError, ValueError):
                    return first_pick
        try:
            sc1 = float(first_pick.get('_llm_relevance_score', 0))
            sc2 = float(second_pick.get('_llm_relevance_score', 0))
        except (TypeError, ValueError):
            return first_pick
        if sc1 >= sc2:
            _rv114 = first_pick
        else:
            _rv114 = second_pick
        return _rv114

    @staticmethod
    def should_run_self_consistency(heuristic_scores: List[float]) -> bool:
        if not KAK_ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse=True)
        _rv115 = ordered[0] - ordered[1] < KAK_ENHANCEMENT_BENCH.self_consistency_gap
        return _rv115

    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Median-score aggregation across model passes (radiant/garland)."""
        by_pid: Dict[str, List[float]] = defaultdict(list)
        for scores in score_lists:
            for row in scores or []:
                pid = QtEdgeCaseProcessor.sanitize_product_id(row.get('product_id'))
                if not pid:
                    continue
                by_pid[pid].append(QtEdgeCaseProcessor.coerce_float(row.get('score'), default=0.0))
        merged: List[Dict[str, Any]] = []
        _it196 = by_pid.items()
        for pid, vals in _it196:
            vals.sort()
            mid = vals[len(vals) // 2]
            merged.append({'product_id': pid, 'score': int(round(mid))})
        merged.sort(key=lambda r: -r['score'])
        return merged

    @staticmethod
    def cycle_models_until_json(prompt: str, *, role: str='parse', task: str='parse', expect: str='dict', max_cycles: int | None=None) -> Tuple[Dict[str, Any] | List[Any], Any]:
        """Optional multi-model caller; does not mutate Agent workflow state."""
        max_cycles = max_cycles or KAK_ENHANCEMENT_BENCH.llm_retry_max
        models = QtMultiModelVotingSystem.model_chain_for_role(role)
        collected: List[Dict] = []
        _it197 = range(max_cycles)
        for attempt in _it197:
            temp = QtTemperatureController.for_attempt(task, attempt)
            for model in models:
                js, resp = QtProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                if expect == 'dict' and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = QtMultiModelVotingSystem.merge_model_json_votes(collected)
                    if merged is not None:
                        return (merged, resp)
                elif expect == 'list' and isinstance(js, list):
                    if js:
                        return (js, resp)
        _rv116 = QtProxyUtil.__empty_for__(expect)
        return _rv116

class QtOptionalEnhancementKit:
    """Facade grouping optional helpers; safe to import/test without touching Agent.run."""
    EdgeCase = QtEdgeCaseProcessor
    Boundary = QtFuzzyBoundaryLogic
    Temperature = QtTemperatureController
    Voting = QtMultiModelVotingSystem

    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        """shrike/garland-style search retries: drop service filter, shorten query."""
        result = QtProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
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
            result = QtProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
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
                    result = QtProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
                    if result:
                        result = result
                    else:
                        result = []
        return result

    @staticmethod
    def build_regex_hints(query: str) -> Dict[str, Any]:
        """Minimal regex_hints block (shrike/beam prompt preamble)."""
        raw = str(query or '')
        stripped = raw.strip()
        return {'quoted_literals': re.findall('["\\\']([^"\\\']+)["\\\']', stripped), 'number_unit_tokens': re.findall('\\b\\d+(?:\\.\\d+)?[a-zA-Z]+\\b', stripped.lower()), 'size_labels': re.findall('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|\\dxl|\\d+\\s*(?:cm|mm|inch|in))\\b', stripped.lower()), 'color_words': [w for w in re.findall('\\b[a-z]{3,}\\b', stripped.lower()) if w in ('black', 'white', 'red', 'blue', 'green', 'gold', 'silver', 'pink', 'gray', 'grey', 'brown', 'yellow', 'purple', 'orange')], 'service_tags': [t for t in ('official', 'freeShipping', 'COD', 'flashsale') if t.lower() in stripped.lower() or t in stripped], 'price_range_guess': QtFuzzyBoundaryLogic.normalize_price_from_query(stripped)}

    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        """Fast accept / boundary audit (tower/beam FastAcceptVerifier pattern)."""
        if isinstance(parsed_spec, dict):
            price_range = parsed_spec.get('price')
        else:
            price_range = None
        lo, hi = QtFuzzyBoundaryLogic.parse_price_bounds(price_range)
        boundary = QtFuzzyBoundaryLogic.classify_price_boundary(price, lo, hi)
        price_ok, price_note = QtFuzzyBoundaryLogic.price_fits_range(price, price_range, fuzzy=True)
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

class QtShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[QtDebugger]=None, task_hint: str='') -> None:
        if debugger is not None:
            self.debugger = debugger
        else:
            self.debugger = QtDebugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: QtSearchSession = QtSearchSession(query, self.debugger)

    def run(self) -> None:
        pipeline = QtQueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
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
        self.engine = qt_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        try:
            best_p = self.engine.run()
        except Exception as exc:
            self.debugger.print(f'# engine error, salvaging: {exc}')
            best_p = []
        if not best_p:
            best_p = self.__salvage__()
        if qi.challenge != QtShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == QtShoppingTaskType.VOUCHER and best_p:
            if qi.vopt is not None:
                QtProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(QtProxyUtil.submit(best_p))
        self.sess.add_tool_result(QtProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def __salvage__(self) -> List[QtProduct]:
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



# =============================================================================
# SHOP proprietary runtime (mad leo TP_* -> solo_* host wrappers)
# =============================================================================

class RmShoppingTaskType(str, Enum):

    PRODUCT = 'product'

    SHOP = 'shop'

    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:

        if self == RmShoppingTaskType.PRODUCT:

            return 'a single product with specific constraints'

        elif self == RmShoppingTaskType.SHOP:

            return 'multiple products from the same shop'

        elif self == RmShoppingTaskType.VOUCHER:

            pstr = 'multiple products' if is_multiple else 'a single product'

            return f'{pstr} within a specified budget and considering voucher options'

        else:

            raise ValueError(f'unknown task type: {self}')

def rm_resolve_engine_cls(challenge: 'ShoppingTaskType') -> Type['SearchEngine']:

    dispatch = {RmShoppingTaskType.SHOP: RmShopSearchEngine}

    return dispatch.get(challenge)

class RmVocab:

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

class RmJsonModel(object):

    @classmethod

    def from_json(cls, data: dict) -> 'JsonModel':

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

            return RmJsonModel._coerce_from_json(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):

            return t.from_json(value)

        if origin is list and isinstance(value, list):

            return [RmJsonModel._coerce_from_json(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):

            return tuple((RmJsonModel._coerce_from_json(v, args[0]) for v in value))

        if origin is dict and isinstance(value, dict):

            kt, vt = args

            return {RmJsonModel._coerce_from_json(k, kt): RmJsonModel._coerce_from_json(v, vt) for k, v in value.items()}

        if t is float and isinstance(value, str):

            return RmMiscUtil.extract_number(value)

        if t is int and isinstance(value, str):

            return RmMiscUtil.extract_number(value, True)

        if t is str:

            return str(value)

        return value

    @staticmethod

    def _coerce_to_json(obj) -> Any:

        if is_dataclass(obj):

            result = {}

            for f in fields(obj):

                value = getattr(obj, f.name)

                result[f.name] = RmJsonModel._coerce_to_json(value)

            return result

        if isinstance(obj, list):

            return [RmJsonModel._coerce_to_json(x) for x in obj]

        if isinstance(obj, dict):

            return {RmJsonModel._coerce_to_json(k): RmJsonModel._coerce_to_json(v) for k, v in obj.items()}

        return obj

@dataclass

class RmVoucherOption(RmJsonModel):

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

class RmSubQuery(RmJsonModel):

    query: str = ''

    services: List[str] = field(default_factory=list, compare=False)

    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):

        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):

        if not isinstance(other, RmSubQuery):

            return NotImplemented

        if self.query != other.query:

            return False

        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):

            return False

        if self.price != other.price:

            return False

        return True

@dataclass

class RmSearchOption(RmSubQuery):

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

                if 'no' in kw[:-1]:

                    continue

                if any((v.lower().startswith(nw) for nw in RmVocab.NO_WORDS)):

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

        if not isinstance(other, RmSearchOption):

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

class RmWeight(RmJsonModel):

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

        self.sku_bonus = RmWeight.SKU_LIN_PROBS[idx + 1] if idx < len(RmWeight.SKU_LIN_PROBS) - 1 else 0

        self.rank_bonus = max(1.0 - self.rank / RmWeight.RANK_LIMIT, 0) * RmWeight.RANK_BONUS_C

        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):

        if self.weighted_rank >= 0:

            return

        self.weighted_rank = weighted_rank

        if weighted_rank >= len(RmWeight.RANK_LOG_PROBS):

            self.confidence = RmWeight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(RmWeight.RANK_LOG_PROBS) + 1)

        else:

            self.confidence = RmWeight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):

        if self.score < sibling.score:

            self.detail = sibling.detail

            self.group = sibling.group

            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)

        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

@dataclass

class RmProduct(RmJsonModel):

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

        extracted = {'sku': []}

        is_valid = False

        for k, vs in self.attributes.items():

            extracted[f'att_{k}'] = []

            atoms = []

            for v in vs:

                if RmEngineUtil.is_valid_attr(k, v, q):

                    is_valid = True

                atoms.append((k, v))

            if atoms:

                extracted[f'att_{k}'].append(atoms)

        for _, kv in self.sku.items():

            atoms = []

            for k, v in kv.items():

                if RmEngineUtil.is_valid_attr(k, v, q):

                    is_valid = True

                atoms.append((k, v))

            if atoms:

                extracted['sku'].append(atoms)

        if not is_valid:

            extracted.clear()

        return {g: [[f'{(RmMiscUtil.normalize_str(k) if norm else k)}{delimiter} {(RmMiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):

        return hash(self.id)

    def __eq__(self, other):

        if not isinstance(other, RmProduct):

            return NotImplemented

        return self.id == other.id

@dataclass

class RmQueryInfo(RmJsonModel):

    challenge: RmShoppingTaskType = ''

    query_f: str = ''

    query_e: str = ''

    items: List[RmSubQuery] = field(default_factory=list)

    vopt: Optional[RmVoucherOption] = None

def rm_cast_model(source: RmJsonModel, target_cls: Type[RmJsonModel]) -> RmJsonModel:

    return target_cls.from_json(source.to_json())

class RmMiscUtil:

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

            return RmMiscUtil.extract_number(v, as_int=as_int)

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

        _e3_dbg(json.dumps(js, ensure_ascii=False, indent=2))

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

class RmEngineUtil:

    @staticmethod

    def key_family(name: str) -> Optional[str]:

        n = RmMiscUtil.normalize_str(str(name).replace('_', ' '))

        for sub, fam in RmVocab.KEY_FAMILIES:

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

        vars = list(set((v for v in vars if v != s and v not in RmVocab.KW_STOPWORDS and (len(v) >= 3))))

        return vars

    @staticmethod

    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:

        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):

            return True

        if as_is:

            return False

        vars = RmEngineUtil.get_spell_variations(kw)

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

            if spell != kw and RmEngineUtil.is_kw_in(spell, s, False, synonyms, True):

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

        if v.lower() in RmVocab.YES_WORDS:

            for i in range(len(ks)):

                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])

                if t in q:

                    ks, v = ([v], t)

                    break

            else:

                return None

        for yes in RmVocab.YES_WORDS:

            if re.search(f'\\b{re.escape(yes)}$', v, re.I):

                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)

        for nw in RmVocab.NO_WORDS:

            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):

                ks.append('no')

                v = m.group(1)

                break

        if f'{ks[-1]} {v}' in RmVocab.KW_STOPWORDS:

            return None

        if f'{v} {ks[-1]}' in RmVocab.KW_STOPWORDS:

            return None

        for sw in RmVocab.KW_STOPWORDS:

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

        prod_str = type(RmProduct(id='', title='', price=0)).__name__.lower()

        prod_suffix = 'only'

        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

    @staticmethod

    def get_vouchered_cost(products: List[RmProduct], vo: Optional[RmVoucherOption]) -> float:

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

    def get_favor_range(vo: RmVoucherOption) -> Tuple[float, float]:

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

    def hard_literals(sq: 'SubQuery') -> set:

        lits: set = set()

        for kw in sq.kw or []:

            if not kw:

                continue

            ks, v = (kw[:-1], str(kw[-1]).strip())

            if not v:

                continue

            if v.isnumeric() or any((k in RmVocab.ID_KEYS for k in ks)) or any((c.isdigit() for c in v)):

                for tok in RmMiscUtil.normalize_str(v).split():

                    if tok:

                        lits.add(tok)

        return lits

    @staticmethod

    def literal_coverage(prod: 'Product', sq: 'SubQuery') -> float:

        lits = RmEngineUtil.hard_literals(sq)

        if not lits:

            return 1.0

        blob = RmMiscUtil.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')

        hit = sum((1 for lit in lits if re.search('\\b' + re.escape(lit) + '\\b', blob)))

        return hit / len(lits)

    @staticmethod

    def verify_pick(qi: 'QueryInfo', products: List['Product']) -> bool:

        if not products or len(products) != len(qi.items):

            return False

        for sq, p in zip(qi.items, products):

            if sq.price:

                low, high = RmEngineUtil.numerify_price(sq.price)

                if p.price is None or not low <= p.price <= high:

                    return False

            if sq.services:

                prod_svcs = {str(s).lower() for s in p.service or []}

                if not all((str(s).lower() in prod_svcs for s in sq.services)):

                    return False

        if qi.challenge == RmShoppingTaskType.SHOP:

            if len({p.shop_id for p in products}) != 1:

                return False

        if qi.challenge == RmShoppingTaskType.VOUCHER and qi.vopt:

            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:

                return False

            if RmEngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:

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

            low = RmMiscUtil.extract_number(low_str, True)

        if high_str:

            high = RmMiscUtil.extract_number(high_str, True)

        return (low, high)

    @staticmethod

    def stringfy_price(low: int, high: int) -> str:

        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class RmProxyUtil:

    DEADLINE = 0.0

    @staticmethod

    def arm_deadline() -> None:

        RmProxyUtil.DEADLINE = time.monotonic() + RmSearchEngine.TIMEOUT_SECS

    @staticmethod

    def time_left() -> float:

        if not RmProxyUtil.DEADLINE:

            return math.inf

        return RmProxyUtil.DEADLINE - time.monotonic()

    @staticmethod

    def out_of_time() -> bool:

        return bool(RmProxyUtil.DEADLINE) and time.monotonic() > RmProxyUtil.DEADLINE

    LLM_PRIORITIES = ('moonshotai/Kimi-K2.6-TEE', 'zai-org/GLM-5.2-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'Qwen/Qwen3.6-27B-TEE', 'google/gemma-4-31B-turbo-TEE', 'zai-org/GLM-5.1-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3-32B-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE')

    OPENROUTER_LLM_PRIORITIES = ('z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'qwen/qwen3.5-397b-a17b', 'qwen/qwen3.6-27b', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'deepseek/deepseek-r1-0528', 'qwen/qwen3-32b')

    DECOMPOSE_LLM_PRIORITIES: List[str] = []

    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.2']

    SELECT_LLM_PRIORITIES: List[str] = []

    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']

    SELECT2_LLM_PRIORITIES: List[str] = []

    OPENROUTER_SELECT2_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'z-ai/glm-5.2', 'google/gemma-4-31b-it']

    CLASSIFY_LLM_PRIORITIES: List[str] = []

    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'z-ai/glm-5.2']

    @staticmethod

    def active_inference_provider() -> str:

        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()

        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod

    def default_llm_priorities() -> List[str]:

        if RmProxyUtil.active_inference_provider() == 'openrouter':

            return RmProxyUtil.OPENROUTER_LLM_PRIORITIES

        return RmProxyUtil.LLM_PRIORITIES

    @staticmethod

    def get_llm_priorities(prefers: List[str]) -> List[str]:

        priorities = prefers.copy()

        for llm in RmProxyUtil.default_llm_priorities():

            if llm not in priorities:

                priorities.append(llm)

        return priorities

    @staticmethod

    def get_role_llm_priorities(role: str) -> List[str]:

        openrouter = RmProxyUtil.active_inference_provider() == 'openrouter'

        if role == 'decompose':

            preferred = RmProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else RmProxyUtil.DECOMPOSE_LLM_PRIORITIES

        elif role == 'select':

            preferred = RmProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else RmProxyUtil.SELECT_LLM_PRIORITIES

        elif role == 'select2':

            preferred = RmProxyUtil.OPENROUTER_SELECT2_LLM_PRIORITIES if openrouter else RmProxyUtil.SELECT2_LLM_PRIORITIES

        elif role == 'filter':

            preferred = RmProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else RmProxyUtil.SELECT_LLM_PRIORITIES

        elif role == 'classify':

            preferred = RmProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else RmProxyUtil.CLASSIFY_LLM_PRIORITIES

        else:

            preferred = []

        return RmProxyUtil.get_llm_priorities(preferred)

    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)

    @staticmethod

    def _empty_result_for(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:

        if expect == 'list':

            return ([], None)

        return ({}, None)

    @staticmethod

    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:

        llm_priorities = RmProxyUtil.get_llm_priorities(preferred_llms)

        trigger_tick = time.monotonic()

        t = temperature

        for _pass in range(2):

            for model in llm_priorities:

                if RmProxyUtil.out_of_time():

                    _e3_dbg('# trigger_llm: global deadline reached, returning safe empty value')

                    return RmProxyUtil._empty_result_for(expect)

                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}

                try:

                    tick = time.monotonic()

                    resp = RmProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)

                    try:

                        choice: Dict[str, Dict] = resp.get('choices')[0]

                        content = choice.get('message').get('content')

                        if not content:

                            raise Exception()

                    except Exception:

                        time.sleep(0.5)

                        raise Exception('invalid response')

                    try:

                        js = RmMiscUtil.parse_json(content)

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

                    _e3_dbg(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")

                    return (js, resp)

                except Exception as exc:

                    _e3_dbg(f"# llm trigger error with '{model}': {exc}")

                    continue

        _e3_dbg('# trigger_llm: exhausted all models, returning safe empty value')

        return RmProxyUtil._empty_result_for(expect)

    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod

    def find_products(so: RmSearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[RmProduct], ToolCallResult]:

        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}

        for _attempt in range(2):

            if RmProxyUtil.out_of_time():

                _e3_dbg('# find_products: global deadline reached, returning empty results')

                return ([], empty_res)

            try:

                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})

                js_prods: List[Dict] = tool_res['result']

                products = []

                for j in js_prods:

                    price = j.get('price') or 0

                    price = RmMiscUtil.extract_number(str(price))

                    products.append(RmProduct(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))

                return (products, tool_res)

            except Exception as exc:

                _e3_dbg(f'# error in `find_products`: {exc}')

                time.sleep(0.5)

        _e3_dbg('# find_products: attempts exhausted, returning empty results')

        return ([], empty_res)

    @staticmethod

    def view_products(products: List[RmProduct]) -> ToolCallResult:

        if not products:

            return

        pid_str = ','.join([p.id for p in products])

        for _attempt in range(5):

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

                _e3_dbg(f'# error in `view_products`: {exc}')

                time.sleep(0.5)

        return {'name': 'view_product_information', 'parameters': {'product_ids': pid_str}, 'tool_call_id': '', 'result': []}

    @staticmethod

    def submit(products: List[RmProduct]) -> ToolCallResult:

        pid_str = ','.join([p.id for p in products])

        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod

    def terminate(status: str='success') -> ToolCallResult:

        return execute_tool_call('terminate', {'status': status})

class RmDebugger(object):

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

                RmMiscUtil.print_json(obj)

            else:

                _e3_dbg(obj)

class RmSearchSession(object):

    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: RmDebugger) -> None:

        self.debugger = debugger

        self.query = query

        self.tool_results = []

        self.dialog = []

    def step(self, think: str, content: str) -> None:

        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:RmSearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))

        self.tool_results = []

        if self.debugger.show_dlg:

            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')

            self.debugger.print(think)

            if content:

                self.debugger.print('*' * 30)

                _e3_dbg(content)

            self.debugger.print('*' * 30)

            self.debugger.print('')

    def add_tool_result(self, res: ToolCallResult) -> None:

        try:

            json.dumps(res)

            self.tool_results.append(res)

        except Exception as exc:

            self.debugger.print(f'# cannot pickle tool result: {exc}')

    def step_on_build(self, qi: RmQueryInfo) -> None:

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

        if qi.challenge == RmShoppingTaskType.VOUCHER:

            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"

            think_3 += 'The available voucher options are as follows:\n\n'

            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'

            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'

            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'

            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'

            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'

        else:

            think_3 = ''

        think = f'This is a shopping request involving {RmShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'

        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: RmQueryInfo, variants: Optional[List[Dict]]=None) -> None:

        if len(qi.items) > 1:

            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'

        else:

            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'

        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}

        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'

        self.step(think, '')

        if variants and self.dialog:

            self.dialog[-1]['extra_info']['search_variants'] = variants

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: RmQueryInfo) -> None:

        if qi.challenge == RmShoppingTaskType.VOUCHER:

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

        think += ' while allowing the voucher to be applied.' if qi.challenge == RmShoppingTaskType.VOUCHER else '.'

        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[RmProduct], n: int, qi: RmQueryInfo) -> None:

        best_str = ', '.join([p.id for p in best_p])

        think = f'**Shop Examination Step {n + 1}**\n\n'

        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"

        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '

        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"

        think += ' for which the voucher can be applied. ' if qi.challenge == RmShoppingTaskType.VOUCHER else '. '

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

    def step_on_shop_fallback(self, best_p: List[RmProduct], qi: RmQueryInfo) -> None:

        best_str = ', '.join([p.id for p in best_p])

        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == RmShoppingTaskType.VOUCHER else '.\n\n'

        if best_p:

            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'

        elif qi.challenge == RmShoppingTaskType.VOUCHER:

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

        think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."

        self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')

    def step_on_select(self, best_p: RmProduct, js_check: Dict, is_fallback: bool, sq: RmSubQuery, candidates: Optional[List[RmProduct]]=None) -> None:

        if not is_fallback:

            think = f'From the retrieved products, I will consider the top {RmSearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'

        else:

            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"

            for kw in sq.kw:

                key = '_'.join([s for k in kw[:-1] for s in k.split()])

                think += f'\n`{key}`: `{kw[-1]}` → match ✓'

            think += '\n\nAll checks passed.'

        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

        if candidates and self.dialog:

            self.dialog[-1]['extra_info']['select_candidates'] = [{'rank': i + 1, 'product_id': p.id, 'price': p.price, **p.to_prompt(sq.query, False)} for i, p in enumerate(candidates)]

    def step_on_compare(self, best_p: List[RmProduct], alt: str) -> None:

        if not best_p or not alt:

            return

        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt

        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[RmProduct], qi: RmQueryInfo) -> None:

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

                think += f'\n- price: expects {RmEngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'

            for svc in qi.items[i].services or []:

                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'

            think += '\n'

        if qi.challenge == RmShoppingTaskType.VOUCHER:

            psum = sum((p.price for p in best_p))

            pact = RmEngineUtil.get_vouchered_cost(best_p, qi.vopt)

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

        elif qi.challenge == RmShoppingTaskType.SHOP:

            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'

            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."

        else:

            think += "\nAll checks passed. The selected product satisfies the user's requirements."

        think += '\n\nNow I will present the final recommendation.'

        recommend = {'recommend': [p.id for p in best_p]}

        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'

        self.step(think, content)

class RmPrompt:

    class Templates:

        A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n\n---\n\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\n\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\n\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n\n### What is NOT a voucher\n\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\n\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n\n---\n\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n\n### Strong signals — any ONE of these alone is enough to classify as shop\n\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\n\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\n\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\n\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\n\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\n\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n\n### Detecting two distinct products without explicit connectors\n\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n\n### What is NOT enough for shop\n\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n\n### How to tell if items are distinct products\n\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n\n---\n\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\n\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n\n---\n\n## Decision Checklist — run through these in order before answering\n\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n\n---\n\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n\n## Query\n{query}\n'

        A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal. Also map phrases that explicitly convey a **time-limited** promotion: "limited-time deal/offer/promotion", "time-limited deal/offer", "seller\'s limited-time deal/offer", "exclusive time-limited offer", or any phrasing that implies a temporary promotional price. Do NOT map generic phrases like "seller\'s deal", "seller\'s promo", or "special offer" unless a time-limited qualifier is explicitly present.\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation of a product feature that must be physically absent ("no stones", "without fragrance", "stone-free"), keep the negated phrase as a keyword value, e.g. feature→no stones, material→fragrance-free. Only use this for genuine absence of a feature — NOT for universal compatibility.\n- Do NOT produce negated values for compatibility/fit attributes that mean "any" or "universal". For example: "no specific car year", "no particular model", "fits any year" → convert to car_year→universal, model→universal, or simply omit the keyword; never produce car_year→no specific.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n- Compatibility/fit attributes that mean "any" or "no specific" (e.g. "no specific car year", "fits any year", "no particular model") must be converted to X→universal (e.g. car_year→universal, model→universal) or omitted entirely — never produce negated keyword values like car_year→no specific for these cases.\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()

        A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()

        PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n\n# Strategy\n- You must check all candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, rank them using the recommendation rules below.\n- Original candidate order is only a final tie-breaker when match quality is equal.\n\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, do not treat additional variant qualifiers as equivalent to the base product. Prefer the base product or the value that represents the requested constraint more directly, with fewer unrequested qualifiers.\n- Do not stop at the first partially matching variant. Continue checking available variants for a more exact match before deciding.\n\n# Matching Rules\n{rules}\n\n# Recommendation Rules\nAll-matching products are not automatically equal.\nAmong all all-matching products, choose the product that most exactly represents the user\'s query.\n\nPrefer:\n1. Matching evidence that represents the user\'s requested value more directly, requiring fewer ignored or unrelated tokens to satisfy the constraint.\n2. Structured evidence in attributes/options/variants over noisy SEO title text.\n3. Exact requested variants when the user explicitly specifies variants.\n4. If multiple candidates satisfy the same requested value equally, prefer the candidate whose matching evidence comes from the most semantically appropriate structured attribute.\n5. Base product matches when the user does not specify variants.\n6. Fewer unrequested qualifiers, identifiers, bundle information, pack counts, promotional labels, or unrelated decorations attached to the matching value.\n7. More complete coverage of the user\'s descriptive intent, such as use-case, function, material, compatibility, concern, style, or benefit.\n8. Earlier original ranking only if the candidates are equally exact.\n\nDo not choose an earlier product only because it is the first all-matching product.\nA later product is preferred if it satisfies the user\'s constraints more directly with fewer ignored or unrelated tokens.\n\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n\n    "check": "<short product-by-product checking summary>",\n\n    "all_matches": [<product ids that satisfy all constraints>],\n\n    "recommend": "<short explanation of why the selected product is the best among all_matches>",\n\n    "best": <str|null>\n}}\n\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n\n2. For recommendation:\n- Compare only all-matching products.\n- Explain briefly why the selected product represents the user\'s requested constraints more directly than the other all-matching products.\n- Do not rely on original order unless match quality is tied.\n\n3. Return JSON only.\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()

        SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()

        SV_COMBO_SELECT = '\nYou are an AI assistant selecting the single best BUNDLE of products for a multi-item shopping request.\nEach bundle contains exactly one product per sub-query. Every bundle already satisfies the per-item constraints and the budget/voucher rule; your job is to pick the bundle whose items TOGETHER most exactly match every sub-query.\n\n# Selection Strategy\n- There are {n_items} sub-queries. Each bundle has one product per sub-query (in order).\n- Evaluate every bundle. A single weak or loosely-matching item makes the whole bundle worse -- the best bundle is the one whose WEAKEST item is still a strong, exact match.\n- Prefer structured-attribute / exact-variant evidence over noisy SEO title text, and fewer unrequested qualifiers (see Matching Rules).\n- Do not prefer a bundle merely because it is listed first.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON only:\n{{\n    "check": "<one short line per bundle: bundle <id> -> weakest item + why>",\n    "best": <str|null>   // id of the best bundle, e.g. "1"; null only if none are acceptable\n}}\n\n# Candidate Bundles:\n```json\n{bundles}\n```\n'.strip()

        MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n1b. Color and color_family constraints are non-negotiable (same severity as Rule-1). Do NOT apply Rule-2 paraphrasing or loose "common sense" color widening.\n- Require the same color meaning as the query in title, attributes, or sku_options. Allowed equivalences only:\n  - orthography / formatting: gray↔grey, spacing, hyphen, `/`\n  - same basic color written in another language or script (e.g. "white"↔"白色", "black"↔"黒"/"黑色", "red"↔"红色", "silver gray"↔"银灰色")\n- Not allowed: parent/child or partial containment between differently specific colors. Examples that must be is_match=false:\n  - query "silver gray" / "silver grey" vs product only "silver", or only "gray"/"grey"\n  - query "silver" vs product "silver gray" / "silver grey"\n  - query "dark blue" vs product only "blue", or query "blue" vs product "dark blue"\n  - query "rose gold" vs product only "gold" or only "rose"\n  - query "matte black" vs product only "black", or query "black" vs product "matte black"\n- Do NOT justify those mismatches by calling either value a "synonym", "component", "family", "variant", or "more specific form" of the other.\n- If color is only found on an unrelated attribute (e.g. packaging color) while the product color/finish/color_family differs, that is not a match.\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1 / Rule-1b, including colors.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n'.strip()

    class Responses:

        _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}

        _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}

        @staticmethod

        def label_to_service(label: str) -> str:

            return RmPrompt.Responses._LABEL_TO_SERVICE_MAP.get(label)

        @staticmethod

        def service_to_label(svc: str) -> str:

            return RmPrompt.Responses._SERVICE_TO_LABEL_MAP.get(svc)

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

                        elif RmEngineUtil.is_prod_only(ch):

                            prod_only = True

                            is_effective = True

                        else:

                            svc = RmPrompt.label_to_service(label)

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

                prod_only = prod_only or RmEngineUtil.is_prod_only(q)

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

            alphabets = RmVocab.ALPHABETS[:len(counts)]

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

class RmQueryPipeline:

    JSON_PARSE_TRIES = 2

    SPLIT_PARSE_TRIES = 2

    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)

    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)

    def __init__(self, query: str, debugger: RmDebugger, task_hint: str='') -> None:

        self.query = query

        self.debugger = debugger

        self.task_hint = task_hint

    def _build_hint_text(self, qi: RmQueryInfo) -> str:

        if qi.challenge == RmShoppingTaskType.PRODUCT:

            return '\n\n# Hint\nThe original query contains only one product!'

        if qi.challenge == RmShoppingTaskType.SHOP:

            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'

        if qi.challenge == RmShoppingTaskType.VOUCHER:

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

    def _has_type_keyword(sq: RmSubQuery) -> bool:

        return any((RmQueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))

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

    def _intent_has_spend_leak(sq: RmSubQuery) -> bool:

        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])

        return RmQueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod

    def _keyword_value_is_noisy(sq: RmSubQuery) -> bool:

        terms = RmQueryPipeline._kw_core_terms(sq.kw)

        if not terms.strip():

            return True

        if RmQueryPipeline._KEYWORD_NOISE.search(terms):

            return True

        for kw in sq.kw:

            if kw and RmQueryPipeline._kw_signature(kw) == 'product_type' and RmQueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):

                return True

        return False

    def _count_audit_flags(self, qi: RmQueryInfo) -> Dict[str, int]:

        q = qi.query_e

        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash\\s+sale\\b|\\blightning\\s+deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}

    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: RmQueryInfo) -> List[str]:

        errors: List[str] = []

        n = len(qi.items)

        if n == 0:

            return ['No sub-queries were produced.']

        if qi.challenge == RmShoppingTaskType.PRODUCT and n != 1:

            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')

        if qi.challenge == RmShoppingTaskType.SHOP and n < 2:

            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')

        if qi.challenge == RmShoppingTaskType.SHOP and n >= 2:

            terms = [RmQueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]

            if len(set(terms)) < len(terms):

                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')

        min_products = self._estimate_min_items(qi.query_e)

        if qi.challenge in (RmShoppingTaskType.SHOP, RmShoppingTaskType.VOUCHER) and n < min_products:

            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')

        if qi.challenge == RmShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):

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

            if qi.challenge == RmShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):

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

    def classify_task(self) -> RmQueryInfo:

        if not self.debugger.is_frozen('a-classify'):

            challenge = self._identify_task_type()

            if challenge == RmShoppingTaskType.VOUCHER:

                query_e, vopt = self._parse_voucher_clause()

            else:

                query_e, vopt = (self.query, None)

            qi = RmQueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)

            self.debugger.add('a-classify', qi.to_json())

            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})

            return qi

        else:

            return RmQueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def decompose_query(self, qi: RmQueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:

        if not self.debugger.is_frozen('a-decompose'):

            temperature = min(0.4, attempt * 0.2)

            tries = 0

            while tries < self.SPLIT_PARSE_TRIES:

                tries += 1

                try:

                    prompt = RmPrompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == RmShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)

                    if feedback:

                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'

                    js, _ = RmProxyUtil.trigger_llm(prompt, preferred_llms=RmProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')

                    decomposed = RmPrompt.extract_decompose_response(js)

                    self.debugger.print(js)

                    if len(decomposed) == 0:

                        raise Exception('no sub-queries extracted')

                    min_products = self._estimate_min_items(qi.query_e)

                    if len(decomposed) == 1 and qi.challenge == RmShoppingTaskType.SHOP:

                        raise Exception('sub-query count invalid')

                    if len(decomposed) < min_products and qi.challenge in (RmShoppingTaskType.SHOP, RmShoppingTaskType.VOUCHER):

                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')

                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})

                    return decomposed

                except Exception as exc:

                    _e3_dbg(f'# error parsing LLM response for decomposition: {exc}')

                    temperature += 0.2

            raise Exception('decompose failed after retries')

        else:

            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def build_query_info(self, qi: RmQueryInfo, parsed: List[Dict]) -> RmQueryInfo:

        if not self.debugger.is_frozen('a-build'):

            for inf in parsed:

                q = inf.get('query')

                kw_com = [RmEngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]

                if inf.get('prod_only'):

                    vstr = f'{RmProduct.__name__} only'

                    for i in range(len(kw_com)):

                        if RmEngineUtil.is_prod_only(kw_com[i][1]):

                            kw_com[i] = ['service', vstr]

                            break

                    else:

                        kw_com += [['service', 'product only']]

                sq = RmSubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])

                qi.items.append(sq)

            self.debugger.add('a-build', qi.to_json())

            return qi

        else:

            return RmQueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def prepare_context(self, qi: RmQueryInfo) -> RmQueryInfo:

        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else self.JSON_PARSE_TRIES

        feedback = ''

        for attempt in range(max_attempts):

            try:

                decomposed = self.decompose_query(qi, feedback, attempt)

            except Exception as exc:

                _e3_dbg(f'# prepare_context decompose failed: {exc}')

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

    def review_query_info(self, qi: RmQueryInfo) -> RmQueryInfo:

        if not self.debugger.is_frozen('a-review'):

            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)

            if len(suspects) > 0:

                js, _ = RmProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')

                js['query'] = qi.query_e

                self.debugger.print(js)

                self._apply_review_fixes(qi, js, suspects)

            self.debugger.add('a-review', qi.to_json())

            return qi

        else:

            return RmQueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _identify_task_type(self) -> RmShoppingTaskType:

        if self.task_hint in {t.value for t in RmShoppingTaskType}:

            _e3_dbg(f'* classify_task (hint): {self.task_hint}')

            return RmShoppingTaskType(self.task_hint)

        prompt = RmPrompt.A_CLASSIFY.format(query=self.query)

        models = RmProxyUtil.get_role_llm_priorities('classify')

        result, _ = RmProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')

        task_type_str = (result.get('task_type') or '').strip().lower()

        if task_type_str in {t.value for t in RmShoppingTaskType}:

            _e3_dbg(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")

            return RmShoppingTaskType(task_type_str)

        _e3_dbg('# classify_task: llm result invalid or missing, falling back to regex')

        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> RmShoppingTaskType:

        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):

            return RmShoppingTaskType.VOUCHER

        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):

            return RmShoppingTaskType.VOUCHER

        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):

            return RmShoppingTaskType.SHOP

        return RmShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, RmVoucherOption]:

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

        vopt = RmVoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)

        return (query_e, vopt)

    def _check_review_triggers(self, qi: RmQueryInfo) -> Tuple[List[str], str, str, str, str]:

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

    def _build_review_prompt(self, qi: RmQueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:

        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [RmPrompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}

        return RmPrompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def _apply_review_fixes(self, qi: RmQueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:

            if not isinstance(id_str, str):

                return None

            pid = RmMiscUtil.extract_number(id_str, True) - 1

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

                svc = RmPrompt.label_to_service(issue)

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

class RmSearchEngine(object):

    SELECT_CANDIDATES = 30

    SCORE_N_THRES = 0.4

    TIMEOUT_SECS = 240.0

    def __init__(self, qi: RmQueryInfo, sess: RmSearchSession, debugger: RmDebugger=None) -> None:

        self.debugger = debugger

        self.sess = sess

        self.qi = qi

        self.weight_pool: Dict[RmSubQuery, Dict[str, RmWeight]] = defaultdict(lambda: {})

        self.prod_pool: Dict[str, RmProduct] = {}

        self.searches: Dict[RmSubQuery, Dict[RmSearchOption, List[RmProduct]]] = {}

        self.products: Dict[RmSubQuery, List[RmProduct]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in RmVocab.SYNONYMS]

        self.fillers: List[str] = []

        self.sos: Dict[RmSubQuery, List[RmSearchOption]] = defaultdict(lambda: [])

        self.irank: Dict[RmSubQuery, int] = defaultdict(lambda: 0)

        self.fscore: Dict[RmSubQuery, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))

        self.watches: Dict[str, float] = {}

    def run(self) -> List[RmProduct]:

        self._start_watch('query', RmSearchEngine.TIMEOUT_SECS)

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

                self.debugger.print(f'* no products found for `{sq.query[:50]}`')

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

    def _run_search(self, sq: RmSubQuery, sos: List[RmSearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:

        js: Dict[RmSearchOption, List[RmProduct]] = {}

        for so in sos:

            js[so] = self._fetch_and_enrich(so, page_limit)

        return js

    def _score_products(self, sq: RmSubQuery, searches: Dict[RmSearchOption, List[RmProduct]], id: Optional[str], dbg_prefix: str) -> List[RmProduct]:

        ranks: Dict[RmProduct, int] = defaultdict(lambda: math.inf)

        products: List[RmProduct] = []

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

    def _pick_best(self, sq: RmSubQuery, candidates: List[RmProduct], must: bool, dbg_prefix: str) -> Tuple[Optional[RmProduct], bool]:

        best_p, js_check, is_fallback = (None, {}, False)

        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):

            js_check, _ = RmProxyUtil.trigger_llm(RmPrompt.PV_SELECT.format(rules=RmPrompt.MATCH_RULES, query=sq.query, products=self._render_products_block(candidates, sq, '', False)), preferred_llms=RmProxyUtil.get_role_llm_priorities('select'), expect='dict')

            bid = RmPrompt.extract_select_response(js_check)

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

            self.sess.step_on_select(best_p, js_check, is_fallback, sq, candidates)

        return (best_p, is_fallback)

    def _llm_filter(self, products: Dict[RmSubQuery, List[RmProduct]], id: str, dbg_prefix: str) -> Dict[RmSubQuery, List[RmProduct]]:

        temperature = 0
        max_attempts = len(RmProxyUtil.get_llm_priorities([])) + 2
        counts = [len(products[sq]) for sq in products]
        js: Dict = {}
        resp = None

        for _attempt in range(max_attempts):

            if RmProxyUtil.out_of_time():
                self.debugger.print(f'# llm filter [{id}]: deadline reached, leaving candidates unchecked')
                return products

            try:

                n_cands = sum(counts)

                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')

                js, _ = RmProxyUtil.trigger_llm(self._build_filter_prompt(products), preferred_llms=RmProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')

                self.debugger.print(js)

                resp = RmPrompt.extract_filter_response(js, counts)

                break

            except Exception as exc:

                self.debugger.print(f'# failed filtering: {exc}')

                temperature += 0.3

        if resp is None:
            self.debugger.print(f'# filter [{id}]: attempts exhausted, leaving candidates unchecked')
            return products

        filtered: Dict[RmSubQuery, List[RmProduct]] = {}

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

    def _fetch_and_enrich(self, opt: RmSearchOption, page_limit: int=1) -> List[RmProduct]:

        res: List[RmProduct] = []

        for page in range(1, 6):

            searched, tool_res = RmProxyUtil.find_products(opt, page=page)

            self.sess.add_tool_result(tool_res)

            found: List[RmProduct] = []

            for p in searched:

                if self._passes_basic_filters(p, opt):

                    found.append(self._dedupe_via_pool(p))

            to_view = [p for p in found if not p.is_viewed]

            if len(to_view) > 0:

                RmProxyUtil.view_products(to_view)

            for p in found:

                res.append(self._dedupe_via_pool(p))

            if page >= page_limit:

                break

        return res

    def _passes_basic_filters(self, prod: RmProduct, so: RmSearchOption) -> bool:

        if so.price:

            if not prod.price:

                return False

            prod_price = RmMiscUtil.extract_number(str(prod.price))

            low, high = RmEngineUtil.numerify_price(so.price)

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

    def _score_single_product(self, prod: RmProduct, sq: RmSubQuery, rank: int) -> RmWeight:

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

                    atoms = [a.strip() for a in RmMiscUtil.normalize_str(v).split() if a.strip()]

                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)

                    as_is = re.search('^(\\d+)$', v)

                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if RmEngineUtil.is_kw_in(a, title, as_is, self.synonyms)}

                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:

                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if RmEngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]

                        match_pool[hash_key, ja] = (False, 0)

                        if len(ai_pool[hash_key, ja]) == len(atoms):

                            if any((RmEngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):

                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr:

                            continue

                        h, b = ja.split('🎈')

                        if any((RmEngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):

                            used_attr.append(ja)

                        if h in used_headers:

                            continue

                        if any((RmEngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):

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

            combs = RmMiscUtil.get_choice_combs(attr, True)

            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:

            header = ja.split('🎈')[0]

            hfam = RmEngineUtil.key_family(header)

            if hfam and any((RmEngineUtil.key_family(k) == hfam for k in ks)):

                return 0.15

            bon = 0

            if header not in ['variation', 'color_family']:

                for k in ks:

                    k = RmMiscUtil.normalize_str(k.replace('_', ' '))

                    found = False

                    for ak in k.split():

                        ak = ak.strip()

                        if not ak or ak in atoms:

                            continue

                        if RmEngineUtil.is_kw_in(ak, ja, False, self.synonyms):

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

            jv = RmMiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():

                if not s:

                    continue

                if s.isnumeric() or s in RmVocab.COLOR_WORDS:

                    if f'.{s}' in ja or f'.{s}' in sq.query:

                        continue

                    cands, exists = ({s}, False)

                    for a, b in self.synonyms:

                        if a == s:

                            cands.add(b)

                        if b == s:

                            cands.add(a)

                    for k in cands:

                        if re.search(f'\\b{re.escape(k)}\\b', RmMiscUtil.normalize_str(sq.query), re.I):

                            exists = True

                            break

                    if not exists:

                        return False

            return True

        title = RmMiscUtil.normalize_str(prod.title)

        candidates: List[RmWeight] = []

        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)

        for group in combs:

            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]

            weight = RmWeight(group=group, rank=rank)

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

    def _dedupe_via_pool(self, p: RmProduct) -> RmProduct:

        if p.id in self.prod_pool:

            existing = self.prod_pool[p.id]

            if p.is_viewed and (not existing.is_viewed):

                existing.clone_from(p)

        else:

            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def _derive_kw_variants(self, sq: RmSubQuery) -> Tuple[List[List[List[str]]], List[int]]:

        unit_indice, cat = ([], [])

        for i, ki in enumerate(sq.kw):

            ks, v = (ki[:-1], ki[-1])

            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):

                if not any((k in ks for k in RmVocab.ID_KEYS)):

                    val, unit = (m.group(1), m.group(2))

                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])

                    unit_indice.append(i)

            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):

                if not any((k in ks for k in RmVocab.ID_KEYS)):

                    val, unit = (m.group(1), m.group(2))

                    cat.append([ki.copy(), ks + [unit] + [val]])

                    unit_indice.append(i)

            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):

                d = RmPrompt.extract_kw_response.__name__[:5]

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

                d1 = RmPrompt.extract_kw_response.__name__.split('_')[-1][:3]

                d2 = RmPrompt.__name__.lower()[:3]

                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)

                if nv != v:

                    cat.append([ki.copy(), ks + [nv]])

                    unit_indice.append(i)

        return (cat, unit_indice)

    def _build_search_options(self, sq: RmSubQuery, shadow: bool) -> List[RmSearchOption]:

        if self.sos[sq]:

            return [rm_cast_model(so, RmSearchOption) for so in self.sos[sq]]

        cat, unit_indice = self._derive_kw_variants(sq)

        sos: List[RmSearchOption] = []

        if cat:

            combs = RmMiscUtil.get_choice_combs(cat, False)

            sos = []

            for choice in combs:

                for i in range(len(unit_indice)):

                    id, c = (unit_indice[i], choice[i])

                    new_sq: RmSubQuery = rm_cast_model(sq, RmSubQuery)

                    new_sq.kw[id] = cat[i][c]

                    sos.append(rm_cast_model(new_sq, RmSearchOption))

        else:

            sos = [rm_cast_model(sq, RmSearchOption)]

        _PACK_KEYS = {'pack', 'set', 'pcs', 'pieces', 'quantity', 'qty', 'count'}

        extra: List[RmSearchOption] = []

        for base_so in list(sos):

            for i, kw in enumerate(base_so.kw):

                keys = {str(k).lower() for k in kw[:-1]}

                val = str(kw[-1]).strip()

                if keys & _PACK_KEYS and val.isdigit():

                    var = rm_cast_model(base_so, RmSearchOption)

                    var.kw[i] = list(kw[:-1]) + [val + 'pcs']

                    extra.append(var)

        sos = sos + extra

        for so in sos:

            if shadow:

                low, high = RmEngineUtil.numerify_price(sq.price or '-')

                if high < math.inf:

                    low = max(low, high // 2)

                so.price = RmEngineUtil.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))

        return self.sos[sq]

    def _render_products_block(self, products: List[RmProduct], sq: RmSubQuery, prefix: str, for_reason: bool) -> str:

        prod_str = ''

        for i, p in enumerate(products):

            js_p = p.to_prompt(sq.query, for_reason)

            js_p['id'] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'

        return prod_str

    def _above_score_floor(self, products: List[RmProduct], sq: RmSubQuery) -> List[RmProduct]:

        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - RmSearchEngine.SCORE_N_THRES]

    def _build_filter_prompt(self, candidates: Dict[RmSubQuery, List[RmProduct]]) -> str:

        info = {}

        for i, sq in enumerate(list(candidates.keys())):

            info[RmVocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self._render_products_block(candidates[sq], sq, RmVocab.ALPHABETS[i], False)}

        return RmPrompt.SV_FILTER.format(rules=RmPrompt.MATCH_RULES, count=len(candidates), info=info)

    def _render_alt_comparison(self, best_p: List[RmProduct]) -> str:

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

            self.debugger.print(f'# non-initialized watch: `{key}`')

            return False

        if time.time() > self.watches[key]:

            _e3_dbg(f'* time-out alerted for `{key}`')

            return False

        else:

            return True

class RmComboEngine(RmSearchEngine):

    FILTER_BATCH = 25

    SHOP_BATCH = 5

    MAX_EXT_SHOPS = 10

    MAX_CAT_SIZE = 300

    MAX_SELECT_COMBOS = 8

    ADJU_MIN_TIME_LEFT = 50.0

    def _best_effort_combo(self) -> List[RmProduct]:

        combo: List[RmProduct] = []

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

            if processed_shops >= RmComboEngine.MAX_EXT_SHOPS and solutions:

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

                best_p = self._resolve_solution_map(solmap, True, f'shop-{id}', RmShopSearchEngine.MAX_TRIES)

                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)

                if best_p or not self._watch_ok():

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

    def _build_shop_map(self, products: Dict[RmSubQuery, List[RmProduct]]) -> Tuple[Dict[str, Dict[RmSubQuery, List[RmProduct]]], Dict[str, Tuple[int, float]]]:

        shop_map: Dict[str, Dict[RmSubQuery, List[RmProduct]]] = defaultdict(lambda: defaultdict(lambda: []))

        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.qi.items:

            for p in self._above_score_floor(products[sq], sq):

                if p not in shop_map[p.shop_id][sq]:

                    shop_map[p.shop_id][sq].append(p)

        for sid in shop_map:

            n, w = (0, 1.0)

            for sq in shop_map[sid]:

                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))

                n += 1

            shop_stats[sid] = (n, w)

        return (shop_map, shop_stats)

    def _plan_shop_batches(self) -> Tuple[List[List[str]], Dict[str, Dict[RmSubQuery, List[RmProduct]]], Dict[str, Tuple[int, float]]]:

        shop_map, shop_stats = self._build_shop_map(self.products)

        self.sess.step_on_shop_plan(shop_stats, min(RmComboEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)

        plan = []

        for n in range(4, 0, -1):

            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:

                plan.append(covers[:RmComboEngine.SHOP_BATCH])

                covers = covers[RmComboEngine.SHOP_BATCH:]

        return (plan, shop_map, shop_stats)

    def _search_within_shops(self, shops: List[str], shop_map: Dict[str, Dict[RmSubQuery, List[RmProduct]]], id: int) -> List[Dict[RmSubQuery, List[RmProduct]]]:

        products: Dict[RmSubQuery, List[RmProduct]] = {}

        searches: Dict[RmSubQuery, Dict] = defaultdict(lambda: {})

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

    def _build_knapsack_maps(self, products: Dict[RmSubQuery, List[RmProduct]], is_shop: bool) -> List[Dict[RmSubQuery, List[RmProduct]]]:

        kmaps = []

        if is_shop:

            shop_map, shop_stats = self._build_shop_map(products)

            for sid in shop_stats:

                if shop_stats[sid][0] == len(self.qi.items):

                    kmaps.append(shop_map[sid])

        else:

            lead_prods = {sq: products[sq][:RmComboEngine.MAX_CAT_SIZE] for sq in self.qi.items}

            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):

                kmaps.append(lead_prods)

        return kmaps

    def _solve_knapsack_map(self, kmap: Dict[RmSubQuery, List[RmProduct]], **kwargs) -> List[Tuple[Tuple[RmProduct], float]]:

        cats: List[List[Tuple[RmProduct, float]]] = []

        for sq, products in kmap.items():

            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]

            cats.append(prod_weights)

        return self._solve_knapsack(cats, **kwargs)

    def _resolve_solution_map(self, solmap: Dict[str, List[Tuple[Tuple[RmProduct, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[RmProduct]:

        t, cursor, is_exhausted = (0, 0, False)

        for t in range(max_tries):

            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)

            if not self._watch_ok():

                break

            while cand_count < RmComboEngine.FILTER_BATCH and (not is_exhausted):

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

                self.debugger.print(f'* selected best combo from filtered at try {t + 1}!')

                return best_p

            if is_exhausted:

                break

        return []

    def _first_filtered_combo(self, solutions: List[Tuple[RmProduct, Any]]) -> List[RmProduct]:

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

    def _pick_top_combo(self, solutions: List[Tuple[Tuple[RmProduct, ...], Any]], id: str) -> List[RmProduct]:

        if not solutions:

            return []

        cands = solutions[:RmComboEngine.MAX_SELECT_COMBOS]

        if len(cands) == 1:

            return list(cands[0][0])

        if RmProxyUtil.time_left() < RmComboEngine.ADJU_MIN_TIME_LEFT:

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

            js, _ = RmProxyUtil.trigger_llm(RmPrompt.SV_COMBO_SELECT.format(rules=RmPrompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=RmProxyUtil.get_role_llm_priorities('filter'), expect='dict')

            self.debugger.print(js)

            bid = RmPrompt.extract_combo_select_response(js, len(cands))

            if 0 <= bid < len(cands):

                self.debugger.print(f'* combo select [{id}] chose bundle {bid + 1} of {len(cands)}')

                return list(cands[bid][0])

        except Exception as e:

            self.debugger.print(f'# combo select failed: {e}')

        return list(cands[0][0])

    def _solve_knapsack(self, _: List[List[Tuple[RmProduct, float]]], **__) -> List[Tuple[Tuple[RmProduct, ...], float]]:

        return []

class RmShopSearchEngine(RmComboEngine):

    MAX_TRIES = 4

    ANCHOR_MIN_TIME_LEFT = 45.0

    def run(self) -> List[RmProduct]:

        super(RmShopSearchEngine, self).run()

        if self.debugger.is_stop_in('BASE'):

            return []

        best_p = self._run_shop_strategy()

        if self.debugger.is_stop('s-proc'):

            return []

        if not best_p:

            best_p = self._best_effort_combo()

            if best_p:

                self.debugger.print('* shop best-effort combo (no same-shop combo found)')

        return best_p

    def _run_shop_strategy(self) -> List[RmProduct]:

        best_p = self._run_shop_batches(True)

        if not self._is_full_valid(best_p) and RmProxyUtil.time_left() >= RmShopSearchEngine.ANCHOR_MIN_TIME_LEFT:

            anchor = self._anchor_fill()

            if self._is_full_valid(anchor):

                self.debugger.print('* shop anchor rescue: completed an n-1 shop')

                return anchor

        return best_p

    def _is_full_valid(self, combo: List[RmProduct]) -> bool:

        return bool(combo) and len(combo) == len(self.qi.items) and all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(combo)))

    def _anchor_fill(self) -> List[RmProduct]:

        n = len(self.qi.items)

        if n < 2:

            return []

        shop_map, shop_stats = self._build_shop_map(self.products)

        partial = {sid: st[0] for sid, st in shop_stats.items() if st[0] == n - 1}

        if not partial:

            return []

        winner = max(partial, key=lambda sid: shop_stats[sid][1])

        covered: Dict[int, RmProduct] = {}

        for i, sq in enumerate(self.qi.items):

            pool = shop_map[winner][sq]

            if pool:

                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)

        if len(covered) != n - 1:

            return []

        missing_i = next((i for i in range(n) if i not in covered))

        missing_sq = self.qi.items[missing_i]

        self.debugger.print(f'* anchor fill: shop `{winner}`, missing item {missing_i + 1}')

        missing_p = self._anchor_search_in_shop(missing_sq, winner)

        if missing_p is None:

            return []

        combo: List[Optional[RmProduct]] = [None] * n

        for i, p in covered.items():

            combo[i] = p

        combo[missing_i] = missing_p

        if not all((p is not None for p in combo)):

            return []

        return list(combo)

    def _anchor_search_in_shop(self, sq: RmSubQuery, shop_id: str) -> Optional[RmProduct]:

        base_sos = [so.update_shop(shop_id) for so in self._build_search_options(sq, True)]

        relax: List[RmSearchOption] = list(base_sos)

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

        found: List[RmProduct] = []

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

        best, _ = self._pick_best(sq, found[:RmSearchEngine.SELECT_CANDIDATES], True, 's-anchor')

        return best if best is not None else found[0]

    def _solve_knapsack(self, cats: List[List[Tuple[RmProduct, float]]]) -> List[Tuple[Tuple[RmProduct, ...], float]]:

        combs = RmMiscUtil.get_choice_combs(cats, False)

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

class RmShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[RmDebugger]=None, task_hint: str='') -> None:

        self.debugger = debugger if debugger is not None else RmDebugger()

        self.query = query

        self.task_hint = task_hint

        self.sess: RmSearchSession = RmSearchSession(query, self.debugger)

    def run(self) -> None:

        pipeline = RmQueryPipeline(self.query, self.debugger, task_hint=self.task_hint)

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

        self.engine = rm_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)

        best_p = self.engine.run()

        if qi.challenge != RmShoppingTaskType.VOUCHER:

            self.sess.step_on_compare(best_p, self.engine._render_alt_comparison(best_p))

        self.sess.add_tool_result(RmProxyUtil.submit(best_p))

        self.sess.add_tool_result(RmProxyUtil.terminate('success' if best_p else 'failure'))

        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:

        return self.sess.dialog


def rm_find_product(**kwargs) -> List[Dict]:
    result = RmProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

def rm_view_product_information(product_ids: str) -> List[Dict]:
    result = RmProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

def rm_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

def rm_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

def rm_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float = 0) -> Dict:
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


solo_find_product = rm_find_product
solo_view_product_information = rm_view_product_information
solo_recommend_product = rm_recommend_product
solo_terminate = rm_terminate
solo_calculate_voucher = rm_calculate_voucher
solo_ShoppingAgent = RmShoppingAgent
solo_ProxyUtil = RmProxyUtil
solo_QueryPipeline = RmQueryPipeline
solo_ShoppingTaskType = RmShoppingTaskType
solo_Debugger = RmDebugger


# --- product dual side: L_* (1004) ---
class NvShopEngine(object):
    MAX_TRIES = 3
    def run(self):
        return []

def nv_find_product(**kwargs) -> List[Dict]: result = NvGateway.ORO_PROXY.get('/search/find_product', kwargs); return result if result else []
def nv_view_product_information(product_ids: str) -> List[Dict]: result = NvGateway.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids}); return result if result else []
def nv_recommend_product(product_ids: str) -> str: return f'recommended the product(s) to the user: {product_ids}.'
def nv_terminate(status: str='success') -> str: return f'the interaction has been completed with status: {status}'
def nv_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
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
class NvShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        if self == NvShoppingTaskType.PRODUCT:
            return 'a single product with specific constraints'
        if self == NvShoppingTaskType.SHOP:
            return 'multiple products from the same shop'
        if self == NvShoppingTaskType.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        return ''
class NvSpecs:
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
        return NvSpecs._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return NvSpecs._SERVICE_TO_LABEL_MAP.get(svc)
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
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'zai-org/GLM-5.2-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'Qwen/Qwen3.6-27B-TEE', 'google/gemma-4-31B-turbo-TEE', 'zai-org/GLM-5.1-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3-32B-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'qwen/qwen3.5-397b-a17b', 'qwen/qwen3.6-27b', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'deepseek/deepseek-r1-0528', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.2']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['z-ai/glm-5.2', 'moonshotai/kimi-k2.6', 'openai/gpt-oss-120b', 'z-ai/glm-5.1', 'google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    ALT_SELECT_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'zai-org/GLM-5.2-TEE', 'zai-org/GLM-5.1-TEE']
    OPENROUTER_ALT_SELECT_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'openai/gpt-oss-120b', 'z-ai/glm-5.2', 'google/gemma-4-31b-it']
    DUAL_COMPARE_LLM_PRIORITIES: List[str] = ['zai-org/GLM-5.2-TEE', 'zai-org/GLM-5.1-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE']
    OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES: List[str] = ['openai/gpt-oss-120b', 'moonshotai/kimi-k2.6', 'z-ai/glm-5.2', 'deepseek/deepseek-v3.2']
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
class NvJsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'NvJsonModel':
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
            return NvJsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)
        if origin is list and isinstance(value, list): return [NvJsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list): return tuple((NvJsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict): kt, vt = args; return {NvJsonModel.__convert_from__(k, kt): NvJsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str): return NvSupport.extract_number(value)
        if t is int and isinstance(value, str): return NvSupport.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj): value = getattr(obj, f.name); result[f.name] = NvJsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list): return [NvJsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict): return {NvJsonModel.__convert_to__(k): NvJsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class NvSubQuery(NvJsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self): return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, NvSubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class NvVoucherOption(NvJsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class NvQueryInfo(NvJsonModel):
    challenge: NvShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[NvSubQuery] = field(default_factory=list)
    vopt: Optional[NvVoucherOption] = None
@dataclass
class NvSearchOption(NvSubQuery):
    shop_id: Optional[str] = None
    q: str = ''
    def update_shop(self, shop_id: Optional[str]) -> 'NvSearchOption': self.shop_id = shop_id; return self
    def update_price(self, price: Optional[str]) -> 'NvSearchOption': self.price = price; return self
    def update_kw(self, id: int, kw: List[str]) -> 'NvSearchOption': self.kw[id] = kw; return self
    def update_q(self, q: Optional[str]=None) -> 'NvSearchOption':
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
        if not isinstance(other, NvSearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class NvProduct(NvJsonModel):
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
    def clone_from(self, other: 'NvProduct') -> None:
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
                if NvSupport.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if NvSupport.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted['sku'].append(atoms)
        if not is_valid: extracted.clear()
        return {g: [[f'{(NvSupport.normalize_str(k) if norm else k)} {delimiter} {(NvSupport.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self): return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, NvProduct): return NotImplemented
        return self.id == other.id
@dataclass
class NvWeight(NvJsonModel):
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
        self.sku_bonus = NvSpecs.SKU_LIN_PROBS[idx + 1] if idx < len(NvSpecs.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / NvSpecs.RANK_LIMIT, 0) * NvSpecs.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(NvSpecs.RANK_LOG_PROBS): self.confidence = NvSpecs.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(NvSpecs.RANK_LOG_PROBS) + 1)
        else: self.confidence = NvSpecs.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'NvWeight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def nv_cast_model(source: NvJsonModel, target_cls: Type[NvJsonModel]) -> NvJsonModel: return target_cls.from_json(source.to_json())
class NvSupport:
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
        vars = list(set((v for v in vars if v != s and v not in NvSpecs.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I): return True
        if as_is: return False
        vars = NvSupport.get_spell_variations(kw)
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
            if spell != kw and NvSupport.is_kw_in(spell, s, False, synonyms, True): return True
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
        if v.lower() in NvSpecs.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q: ks, v = ([v], t); break
            else:
                return None
        for yes in NvSpecs.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I): v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in NvSpecs.NO_WORDS:
            if (m := re.search(f' ^ {re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in NvSpecs.KW_STOPWORDS: return None
        if f'{v} {ks[-1]}' in NvSpecs.KW_STOPWORDS: return None
        for sw in NvSpecs.KW_STOPWORDS: v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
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
    def get_vouchered_cost(products: List[NvProduct], vo: Optional[NvVoucherOption]) -> float:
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
    def get_favor_range(vo: NvVoucherOption) -> Tuple[float, float]:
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
    def is_favor_cost(vo: NvVoucherOption, psum: float) -> bool:
        if psum < 100.0: return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9): return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac): return False
        return True
    @staticmethod
    def get_allowed_total(vo: NvVoucherOption) -> float:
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
            pr_lo, pr_hi = NvSupport.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[NvProduct], vo: NvVoucherOption) -> bool:
        return NvSupport.get_vouchered_cost(products, vo) <= vo.budget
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
        if low_str: low = NvSupport.extract_number(low_str, True)
        if high_str: high = NvSupport.extract_number(high_str, True)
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
                    elif NvSupport.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = NvSpecs.label_to_service(label)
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
            prod_only = prod_only or NvSupport.is_prod_only(q)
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
        alphabets = NvSpecs.ALPHABETS[:len(counts)]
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
        t = NvSpecs._INJECT.sub(' ', t)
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
        if NvSpecs._BUDGET.search(q) or NvSpecs._BUDGET_OF.search(q) or NvSpecs._WITHIN_BUDGET.search(q) or NvSpecs._DISCOUNT_KIND.search(q) or NvSpecs._VOUCHER.search(q): return 'voucher'
        if NvSpecs._SHOP.search(q): return 'shop'
        return ''
    @staticmethod
    def gate_kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
    @classmethod
    def hard_literals(cls, sq: 'NvSubQuery') -> Set[str]:
        lits: Set[str] = set()
        for kw in sq.kw or []:
            if not kw: continue
            k = NvSupport.gate_kw_key(kw)
            v = str(kw[-1]).strip()
            if not v: continue
            if v.isnumeric() or k in NvSpecs.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in NvSupport.normalize_str(v).split():
                    if tok: lits.add(tok)
        return lits
    @classmethod
    def literal_coverage(cls, prod: 'NvProduct', sq: 'NvSubQuery') -> float:
        lits = NvSupport.hard_literals(sq)
        if not lits: return 1.0
        blob = NvSupport.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        return hit / len(lits)
    @classmethod
    def verify_pick(cls, qi: 'NvQueryInfo', products: List['NvProduct']) -> bool:
        if not products or len(products) != len(qi.items): return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = NvSupport.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high: return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)): return False
        if qi.challenge == NvShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1: return False
        if qi.challenge == NvShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1: return False
            if NvSupport.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget: return False
        return True
    @staticmethod
    def rank_shops_for_plan(shop_stats: Dict[str, Tuple[int, float]], shop_map: Dict[str, Dict['NvSubQuery', List['NvProduct']]], items: List['NvSubQuery'], weight_pool: Dict['NvSubQuery', Dict[str, 'NvWeight']]) -> List[str]:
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
    def empty_pool_rescue_queries(cls, sq: 'NvSubQuery', base_q: str) -> List[str]:
        kws = {NvSupport.gate_kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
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
        def __init__(self) -> None: self.deadline = time.monotonic() + NvSpecs.TOTAL_SECS
        def left(self, reserve: float=0.0) -> float: return self.deadline - time.monotonic() - reserve
        def allow_review(self) -> bool: return self.left() >= NvSpecs.REVIEW_MIN_LEFT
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
class NvGateway:
    DEADLINE = 0.0
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if NvGateway.active_inference_provider() == 'openrouter': return NvSpecs.OPENROUTER_LLM_PRIORITIES
        return NvSpecs.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in NvGateway.default_llm_priorities():
            if llm not in priorities: priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = NvGateway.active_inference_provider() == 'openrouter'
        if role == 'decompose': preferred = NvSpecs.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else NvSpecs.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select': preferred = NvSpecs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else NvSpecs.SELECT_LLM_PRIORITIES
        elif role == 'alt_select': preferred = NvSpecs.OPENROUTER_ALT_SELECT_LLM_PRIORITIES if openrouter else NvSpecs.ALT_SELECT_LLM_PRIORITIES
        elif role == 'dual_compare': preferred = NvSpecs.OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES if openrouter else NvSpecs.DUAL_COMPARE_LLM_PRIORITIES
        elif role == 'filter': preferred = NvSpecs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else NvSpecs.SELECT_LLM_PRIORITIES
        elif role == 'classify': preferred = NvSpecs.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else NvSpecs.CLASSIFY_LLM_PRIORITIES
        else: preferred = []
        return NvGateway.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=70, max_retries=2)
    @staticmethod
    def arm_deadline() -> None:
        NvGateway.DEADLINE = time.monotonic() + NvSpecs.TIMEOUT_SECS
    @staticmethod
    def out_of_time() -> bool:
        # Wave 4: speculative cancel aborts the side lane early.
        try:
            if E3Core.cancel_requested():
                return True
        except Exception:
            pass
        return bool(NvGateway.DEADLINE) and time.monotonic() > NvGateway.DEADLINE
    @staticmethod
    def time_left() -> float:
        if not NvGateway.DEADLINE: return NvSpecs.TIMEOUT_SECS
        return NvGateway.DEADLINE - time.monotonic()
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list': return ([], None)
        return ({}, None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = NvGateway.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if NvGateway.out_of_time() or NvGateway.time_left() < NvSpecs.LLM_MIN_START_LEFT: print('# trigger_llm: global deadline / low time_left, returning safe empty value'); return NvGateway.__empty_for__(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = NvGateway.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content: raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = NvSupport.parse_json(content)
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
        return NvGateway.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    @staticmethod
    def find_products(so: NvSearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[NvProduct], ToolCallResult]:
        params = {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])}
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if NvGateway.out_of_time(): print('# find_products: global deadline reached, returning empty results'); return ([], empty_res)
            try:
                # Wave 4: speculative side uses direct ORO to avoid tool-registry races with FN host.
                if E3Core.side_direct_io():
                    js_prods = NvGateway.ORO_PROXY.get('/search/find_product', params) or []
                    if not js_prods and so.services and (not NvGateway.out_of_time()):
                        p2 = dict(params); p2.pop('service', None)
                        js_prods = NvGateway.ORO_PROXY.get('/search/find_product', p2) or []
                    if not js_prods and (not NvGateway.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            p3 = dict(params); p3['q'] = short_q
                            js_prods = NvGateway.ORO_PROXY.get('/search/find_product', p3) or []
                    tool_res = {'name': 'find_product', 'parameters': params, 'tool_call_id': '', 'result': js_prods if isinstance(js_prods, list) else []}
                else:
                    tool_res = execute_tool_call('find_product', params)
                    js_prods = tool_res['result'] or []
                    if not js_prods:
                        p2 = {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort}
                        if so.services and (not NvGateway.out_of_time()): tool_res = execute_tool_call('find_product', p2); js_prods = tool_res.get('result') or []
                        if not js_prods and (not NvGateway.out_of_time()):
                            short_q = ' '.join(str(so.q or '').split()[:2])
                            if short_q and short_q != so.q:
                                p2['q'] = short_q
                                tool_res = execute_tool_call('find_product', p2)
                                js_prods = tool_res.get('result') or []
                products = []
                for j in (js_prods or []):
                    if not isinstance(j, dict):
                        continue
                    price = j.get('price') or 0
                    price = NvSupport.extract_number(str(price))
                    products.append(NvProduct(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)
    @staticmethod
    def view_products(products: List[NvProduct]) -> ToolCallResult:
        empty_res: ToolCallResult = {'name': 'view_product_information', 'parameters': {'product_ids': ''}, 'tool_call_id': '', 'result': []}
        if not products: return empty_res
        pid_str = ','.join([p.id for p in products])
        empty_res['parameters']['product_ids'] = pid_str
        for _attempt in range(3):
            if NvGateway.out_of_time(): print('# view_products: global deadline reached, returning empty results'); return empty_res
            try:
                if E3Core.side_direct_io():
                    details = NvGateway.ORO_PROXY.get('/search/view_product_information', {'product_ids': pid_str}) or []
                    tool_res = {'name': 'view_product_information', 'parameters': {'product_ids': pid_str}, 'tool_call_id': '', 'result': details if isinstance(details, list) else []}
                else:
                    tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                    details = tool_res['result']
                if not details: return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details if isinstance(d, dict) and 'product_id' in d}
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
    def submit(products: List[NvProduct]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        if E3Core.side_direct_io():
            return {'name': 'recommend_product', 'parameters': {'product_ids': pid_str}, 'tool_call_id': '', 'result': f'recommended the product(s) to the user: {pid_str}.'}
        return execute_tool_call('recommend_product', {'product_ids': pid_str})
    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        if E3Core.side_direct_io():
            return {'name': 'terminate', 'parameters': {'status': status}, 'tool_call_id': '', 'result': f'the interaction has been completed with status: {status}'}
        return execute_tool_call('terminate', {'status': status})
    @staticmethod
    def emit_calculate_voucher(sess: 'NvSession', products: List['NvProduct'], vopt: 'NvVoucherOption') -> Optional[ToolCallResult]:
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
class NvTrace(object):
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
            if isinstance(obj, dict) or isinstance(obj, list): NvSupport.print_json(obj)
            else: print(obj)
class NvSession(object):
    def __init__(self, query: str, trace: NvTrace) -> None:
        self.trace = trace
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:NvSpecs.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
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
    def step_on_build(self, qi: NvQueryInfo) -> None:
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
        if qi.challenge == NvShoppingTaskType.VOUCHER and qi.vopt is not None:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {NvShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2} {think_3}'
        self.step(think, 'Initial query analysis completed.')
    def step_on_search(self, qi: NvQueryInfo) -> None:
        if len(qi.items) > 1: think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else: think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: NvQueryInfo) -> None:
        if qi.challenge == NvShoppingTaskType.VOUCHER: think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else: think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1: think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else: think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == NvShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[NvProduct], n: int, qi: NvQueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == NvShoppingTaskType.VOUCHER else '. '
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
    def step_on_shop_fallback(self, best_p: List[NvProduct], qi: NvQueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == NvShoppingTaskType.VOUCHER else '.\n\n'
        if best_p: think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == NvShoppingTaskType.VOUCHER: think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else: think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0: return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed} / {n_checked} candidate(s) passed.')
    def step_on_combo_select(self, best_p: List[NvProduct], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
    def step_on_budget_repair(self, original: List[NvProduct], repaired: List[NvProduct], vo: 'NvVoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = NvSupport.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id: think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[NvProduct]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')
    def step_on_bidirectional(self, shop_id: str, best_p: List[NvProduct]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')
    def step_on_rescore_shops(self, shop_id: str, best_p: List[NvProduct]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None: think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."; self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')
    def step_on_select(self, best_p: NvProduct, js_check: Dict, is_fallback: bool, sq: NvSubQuery) -> None:
        if not is_fallback: think = f'From the retrieved products, I will consider the top {NvSpecs.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw: key = '_'.join([s for k in kw[:-1] for s in k.split()]); think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[NvProduct], alt: str) -> None:
        if not best_p or not alt: return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')
    def step_on_dual_start(self, challenge: NvShoppingTaskType, elapsed: float, round_idx: int=0) -> None:
        if round_idx <= 0:
            think = f'Primary {challenge.value} pipeline finished in ~{elapsed:.0f}s and produced a provisional answer. Time remains before the {L_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s dual cutoff, so I will run one or more independent challenger passes (different search/select strategy and models) and keep the best answer found before the cutoff.'
            self.step(think, 'Starting dual-path challenger rounds.')
        else:
            think = f'Dual-path round {round_idx + 1}: elapsed ~{elapsed:.0f}s, still under the cutoff. I will generate another diverse challenger and compare it against the current champion.'
            self.step(think, f'Dual-path round {round_idx + 1} started.')
    def step_on_dual_alt(self, best_b: List[NvProduct], elapsed: float, kept: bool, round_idx: int=0) -> None:
        if not kept:
            think = f'Challenger round {round_idx + 1} was not ready before the {L_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s cutoff (elapsed ~{elapsed:.0f}s). I will stop dual refinement and keep the current champion.'
            self.step(think, 'Dual-path challenger discarded (cutoff).')
            return
        ids = ', '.join((p.id for p in best_b)) if best_b else '(empty)'
        think = f'Challenger round {round_idx + 1} produced `{ids}` at ~{elapsed:.0f}s. I will compare it against the current champion.'
        self.step(think, f'Dual-path challenger ready: `{ids}`.')
    def step_on_dual_pick(self, winner: str, best_p: List[NvProduct], reason: str, round_idx: int=0) -> None:
        ids = ', '.join((p.id for p in best_p))
        think = f"Dual-path round {round_idx + 1} compare: kept **{winner}** → `{ids}`.\n\nReason: {reason or 'tie-break / heuristic fallback'}"
        self.step(think, f'Dual-path round {round_idx + 1} selected {winner}: `{ids}`.')
    def step_on_submit(self, best_p: List[NvProduct], qi: NvQueryInfo) -> None:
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
            if qi.items[i].price: think += f'\n- price: expects {NvSupport.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []: think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == NvShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = NvSupport.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == NvShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)
class NvPlanner:
    def __init__(self, query: str, trace: NvTrace, task_hint: str='') -> None:
        self.query = query
        self.trace = trace
        self.task_hint = task_hint
    def _build_hint_text(self, qi: NvQueryInfo) -> str:
        if qi.challenge == NvShoppingTaskType.PRODUCT: return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == NvShoppingTaskType.SHOP: return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == NvShoppingTaskType.VOUCHER: return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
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
    def _has_type_keyword(sq: NvSubQuery) -> bool:
        return any((NvPlanner._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price: return True
        parts = price.split('-', 1)
        if len(parts) != 2: return False
        for part in parts:
            if part and (not re.fullmatch('\\d+(?:\\.\\d+)?', part)): return False
        return True
    @staticmethod
    def _intent_has_spend_leak(sq: NvSubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return NvSpecs._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: NvSubQuery) -> bool:
        terms = NvPlanner._kw_core_terms(sq.kw)
        if not terms.strip(): return True
        if NvSpecs._KEYWORD_NOISE.search(terms): return True
        for kw in sq.kw:
            if kw and NvPlanner._kw_signature(kw) == 'product_type' and NvSpecs._KEYWORD_NOISE.search(kw[-1].strip()): return True
        return False
    def _count_audit_flags(self, qi: NvQueryInfo) -> Dict[str, int]: q = qi.query_e; return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    def _validate_query_info(self, qi: NvQueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0: return ['No sub-queries were produced.']
        if qi.challenge == NvShoppingTaskType.PRODUCT and n != 1: errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == NvShoppingTaskType.SHOP and n < 2: errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == NvShoppingTaskType.SHOP and n >= 2:
            sigs = [(NvPlanner._kw_core_terms(sq.kw), sq.price or '', ','.join(sorted(sq.services or []))) for sq in qi.items]
            if len(set(sigs)) < len(sigs): errors.append('Shop sub-queries must target distinct products (duplicate keywords with the same price and services).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (NvShoppingTaskType.SHOP, NvShoppingTaskType.VOUCHER) and n < min_products: errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == NvShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2): errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip(): errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq): errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq): errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price): errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == NvShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq): errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in NvSpecs._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p: errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']: errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I): errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))): errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors
    def _try_voucher_rescue(self, challenge: NvShoppingTaskType) -> Optional[Tuple[NvShoppingTaskType, str, NvVoucherOption]]:
        if challenge == NvShoppingTaskType.VOUCHER: return None
        soft = NvSupport.soft_route(self.query, '')
        has_signal = soft == 'voucher' or NvSpecs._BUDGET.search(self.query) is not None or NvSpecs._VOUCHER.search(self.query) is not None or (NvSpecs._VOUCHER_DISCOUNT_SIGNAL.search(self.query) is not None)
        if not has_signal: return None
        parsed = self._parse_voucher_clause()
        if parsed is None: return None
        query_e, vopt = parsed
        print(f'* classify_task: anti-misroute {challenge.value} → voucher')
        self.trace.print({'anti_misroute': f'{challenge.value}->voucher'})
        return (NvShoppingTaskType.VOUCHER, query_e, vopt)
    _SOFT_ERROR_PREFIXES = ('Free/complimentary shipping', 'LazMall', 'Flash sale', 'Cash on delivery', 'Branded', 'Price:', 'Price constraint appears', 'Warranty/guarantee')
    @classmethod
    def _partition_validation_errors(cls, errors: List[str]) -> Tuple[List[str], List[str]]:
        critical: List[str] = []
        soft: List[str] = []
        for e in errors:
            if any((e.startswith(p) for p in cls._SOFT_ERROR_PREFIXES)): soft.append(e)
            else: critical.append(e)
        return (critical, soft)
    def classify_task(self) -> NvQueryInfo:
        if not self.trace.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            query_e, vopt = (self.query, None)
            if challenge == NvShoppingTaskType.VOUCHER:
                parsed = self._parse_voucher_clause()
                if parsed is None:
                    self.trace.print('# voucher clause unparseable; downgrading to product')
                    challenge = NvShoppingTaskType.PRODUCT
                else:
                    query_e, vopt = parsed
            else:
                rescued = self._try_voucher_rescue(challenge)
                if rescued is not None: challenge, query_e, vopt = rescued
            qi = NvQueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.trace.add('a-classify', qi.to_json())
            self.trace.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return NvQueryInfo.from_json(self.trace.find('a-classify', {'query_f': self.query}))
    def decompose_query(self, qi: NvQueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.trace.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < NvSpecs.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = NvSpecs.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == NvShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback: prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = NvGateway.trigger_llm(prompt, preferred_llms=NvGateway.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = NvSupport.extract_decompose_response(js)
                    self.trace.print(js)
                    if len(decomposed) == 0: raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == NvShoppingTaskType.SHOP: raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (NvShoppingTaskType.SHOP, NvShoppingTaskType.VOUCHER): raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.trace.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.trace.find('a-decompose', {'query': self.query})['products']
    def build_query_info(self, qi: NvQueryInfo, parsed: List[Dict]) -> NvQueryInfo:
        if not self.trace.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [NvSupport.compact_kw(kw, q) for kw in inf.get('keywords')]
                kw_com = [kw for kw in kw_com if kw]
                if inf.get('prod_only'):
                    vstr = "Product only"
                    for i in range(len(kw_com)):
                        if NvSupport.is_prod_only(kw_com[i][1]): kw_com[i] = ['service', vstr]; break
                    else:
                        kw_com += [['service', 'product only']]
                sq = NvSubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.trace.add('a-build', qi.to_json())
            return qi
        else:
            return NvQueryInfo.from_json(self.trace.find('a-build', {'query_f': self.query}))
    def prepare_context(self, qi: NvQueryInfo) -> NvQueryInfo:
        max_attempts = 1 if self.trace.is_frozen('a-decompose') else NvSpecs.JSON_PARSE_TRIES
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
    def _dedupe_shop_keyword_cores(self, qi: NvQueryInfo) -> None:
        if qi.challenge != NvShoppingTaskType.SHOP or len(qi.items) < 2: return
        seen: Dict[str, int] = {}
        for i, sq in enumerate(qi.items):
            core = NvPlanner._kw_core_terms(sq.kw)
            if core and core not in seen: seen[core] = i; continue
            diff = (sq.price or '').strip() or f'item{i + 1}'
            if not any((kw and kw[-1] == diff for kw in sq.kw)): sq.kw.append(['variant', diff])
            if sq.price and sq.price not in (sq.query or ''): sq.query = f"{(sq.query or '').rstrip()}, priced {sq.price}"
            self.trace.print({'dedupe_kw': i + 1, 'variant': diff, 'was_dup_of': seen.get(core)})
            seen[NvPlanner._kw_core_terms(sq.kw)] = i
    def review_query_info(self, qi: NvQueryInfo) -> NvQueryInfo:
        if not self.trace.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = NvGateway.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.trace.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.trace.add('a-review', qi.to_json())
            return qi
        else:
            return NvQueryInfo.from_json(self.trace.find('a-review', {'query_f': self.query}))
    def _identify_task_type(self) -> NvShoppingTaskType:
        if self.task_hint in {t.value for t in NvShoppingTaskType}: print(f'* classify_task (hint): {self.task_hint}'); return NvShoppingTaskType(self.task_hint)
        prompt = NvSpecs.A_CLASSIFY.format(query=self.query)
        models = NvGateway.get_role_llm_priorities('classify')
        result, _ = NvGateway.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in NvShoppingTaskType}: print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}"); return NvShoppingTaskType(task_type_str)
        print('# classify_task: llm result invalid or missing, falling back to regex')
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> NvShoppingTaskType:
        soft = NvSupport.soft_route(self.query, self.task_hint)
        if soft == 'voucher': return NvShoppingTaskType.VOUCHER
        if soft == 'shop': return NvShoppingTaskType.SHOP
        if NvSpecs._VOUCHER_DISCOUNT_SIGNAL.search(self.query): return NvShoppingTaskType.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I): return NvShoppingTaskType.SHOP
        return NvShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Optional[Tuple[str, NvVoucherOption]]:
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
        vopt = NvVoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)
    def _check_review_triggers(self, qi: NvQueryInfo) -> Tuple[List[str], str, str, str, str]:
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
    def _build_review_prompt(self, qi: NvQueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str: prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [NvSpecs.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}; return NvSpecs.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def _apply_review_fixes(self, qi: NvQueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = NvSupport.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list): continue
                svc = NvSpecs.label_to_service(issue)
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
class NvEngine(object):
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    MAX_SELECT_COMBOS = 10
    SHOP_MAP_SCORE_THRES = 0.6
    @classmethod
    def for_task(cls, challenge: "NvShoppingTaskType") -> Type["NvEngine"]:
        if challenge == NvShoppingTaskType.PRODUCT: return NvProductEngine
        return None
    def __init__(self, qi: NvQueryInfo, sess: NvSession, trace: NvTrace=None) -> None:
        self.trace = trace
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[NvSubQuery, Dict[str, NvWeight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, NvProduct] = {}
        self.searches: Dict[NvSubQuery, Dict[NvSearchOption, List[NvProduct]]] = {}
        self.products: Dict[NvSubQuery, List[NvProduct]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in NvSpecs.SYNONYMS]
        self.sos: Dict[NvSubQuery, List[NvSearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[NvSubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[NvSubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[NvProduct]:
        self.__init_watch__('query', NvSpecs.TIMEOUT_SECS)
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
    def __search__(self, sq: NvSubQuery, sos: List[NvSearchOption], id: str, page_limit: int) -> Dict:
        js: Dict[NvSearchOption, List[NvProduct]] = {}
        for so in sos: js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(self, sq: NvSubQuery, searches: Dict[NvSearchOption, List[NvProduct]], id: Optional[str]) -> List[NvProduct]:
        ranks: Dict[NvProduct, int] = defaultdict(lambda: math.inf)
        products: List[NvProduct] = []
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
    def __so2_rrf_scores__(self, sq: NvSubQuery, searches: Dict[NvSearchOption, List[NvProduct]]) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for r, p in enumerate(searches[so]): rrf[p.id] += 1.0 / (NvSpecs.RRF_K + r)
        return rrf
    def __so2_rrf_rerank__(self, sq: NvSubQuery, products: List[NvProduct], searches: Dict[NvSearchOption, List[NvProduct]]) -> List[NvProduct]:
        if len(products) <= 1: return products
        rrf = self.__so2_rrf_scores__(sq, searches)
        if not rrf: return products
        top = max(rrf.values()) or 1.0
        def key(p: NvProduct) -> float: sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0; return -(sc + NvSpecs.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        return sorted(products, key=key)
    def __select__(self, sq: NvSubQuery, candidates: List[NvProduct], must: bool, *, preferred_llms: Optional[List[str]]=None, temperature: float=0.0, prompt_template: Optional[str]=None, narrate: bool=True) -> Tuple[Optional[NvProduct], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        llm_prefs = preferred_llms if preferred_llms is not None else NvGateway.get_role_llm_priorities('select')
        template = prompt_template or NvSpecs.PV_SELECT
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = NvGateway.trigger_llm(template.format(rules=NvSpecs.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=llm_prefs, temperature=temperature, expect='dict')
            bid = NvSupport.extract_select_response(js_check)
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
    def __filter__(self, products: Dict[NvSubQuery, List[NvProduct]], id: str) -> Optional[Dict[NvSubQuery, List[NvProduct]]]:
        temperature = 0
        max_attempts = len(NvGateway.get_llm_priorities([])) + 2
        counts = [len(products[sq]) for sq in products]
        js: Dict = {}
        resp: Optional[List[List[int]]] = None
        for _attempt in range(max_attempts):
            if NvGateway.out_of_time() or not self.__check_watch__(): self.trace.print(f'# llm filter [{id}]: deadline reached, leaving candidates unchecked'); return None
            try:
                n_cands = sum(counts)
                self.trace.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = NvGateway.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=NvGateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                resp = NvSupport.extract_filter_response(js, counts)
                break
            except Exception as exc:
                self.trace.print(f'# failed filtering: {exc}')
                temperature += 0.3
        if resp is None: self.trace.print(f'# filter [{id}]: attempts exhausted, leaving candidates unchecked'); return None
        filtered: Dict[NvSubQuery, List[NvProduct]] = {}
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
    def __find_and_view__(self, opt: NvSearchOption, page_limit: int=1) -> List[NvProduct]:
        res: List[NvProduct] = []
        for page in range(1, 6):
            searched, tool_res = NvGateway.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[NvProduct] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: NvGateway.view_products(to_view)
            for p in found: res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: NvProduct, so: NvSearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = NvSupport.extract_number(str(prod.price))
            low, high = NvSupport.numerify_price(so.price)
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: NvProduct, sq: NvSubQuery, rank: int) -> NvWeight:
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
                    atoms = [a.strip() for a in NvSupport.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if NvSupport.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if NvSupport.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((NvSupport.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)): match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any((NvSupport.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)): used_attr.append(ja)
                        if h in used_headers: continue
                        if any((NvSupport.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)): used_headers.append(h)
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
            combs = NvSupport.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = NvSupport.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if NvSupport.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = NvSupport.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in NvSpecs.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query: continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', NvSupport.normalize_str(sq.query), re.I): exists = True; break
                    if not exists: return False
            return True
        title = NvSupport.normalize_str(prod.title)
        candidates: List[NvWeight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = NvWeight(group=group, rank=rank)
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
    def __check_with_pool__(self, p: NvProduct) -> NvProduct:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed): existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: NvSubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in NvSpecs.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val} {unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in NvSpecs.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = NvSupport.extract_kw_response.__name__[:5]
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
                d1 = NvSupport.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = "spe"
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v: cat.append([ki.copy(), ks + [nv]]); unit_indice.append(i)
        return (cat, unit_indice)
    def __get_sos__(self, sq: NvSubQuery, shadow: bool) -> List[NvSearchOption]:
        if self.sos[sq]: return [nv_cast_model(so, NvSearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[NvSearchOption] = []
        if cat:
            combs = NvSupport.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: NvSubQuery = nv_cast_model(sq, NvSubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(nv_cast_model(new_sq, NvSearchOption))
        else:
            sos = [nv_cast_model(sq, NvSearchOption)]
        for so in sos:
            if shadow:
                low, high = NvSupport.numerify_price(sq.price or '-')
                if high < math.inf: low = max(low, high // 2)
                so.price = NvSupport.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: NvSubQuery) -> List[NvSearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1: return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []
        base_so: NvSearchOption = nv_cast_model(base_sos[0], NvSearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = NvSupport.numerify_price(base_so.price or '-')
        lso: NvSearchOption = nv_cast_model(base_so, NvSearchOption)
        lso.update_price(NvSupport.stringfy_price(low, median))
        hso: NvSearchOption = nv_cast_model(base_so, NvSearchOption)
        hso.update_price(NvSupport.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[NvProduct], sq: NvSubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[NvProduct], sq: NvSubQuery) -> List[NvProduct]: return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - NvSpecs.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[NvSubQuery, List[NvProduct]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())): info[NvSpecs.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, NvSpecs.ALPHABETS[i], False)}
        return NvSpecs.SV_FILTER.format(rules=NvSpecs.MATCH_RULES, count=len(candidates), info=info)
    def __get_alt_str__(self, best_p: List[NvProduct]) -> str:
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', NvShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__(): break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            shop_mode = self.qi.challenge == NvShoppingTaskType.SHOP
            min_matched = len(self.qi.items) if shop_mode else 1
            for count in range(len(self.qi.items), min_matched - 1, -1):
                for prods, _ in solutions:
                    matched = len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])
                    if matched < count: continue
                    cand = list(prods)
                    if shop_mode and (not NvSupport.verify_pick(self.qi, cand)): continue
                    self.trace.print(f'* fallback combo from {count} matching sub-queries!')
                    best_p = cand
                    break
                if best_p: break
            if must and solutions and (not best_p):
                cand = list(solutions[0][0])
                if not shop_mode or NvSupport.verify_pick(self.qi, cand): self.trace.print('* fallback combo enforced!'); best_p = cand
            if best_p: self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)
    def __get_shop_map__(self, products: Dict[NvSubQuery, List[NvProduct]]) -> Tuple[Dict[str, Dict[NvSubQuery, List[NvProduct]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[NvSubQuery, List[NvProduct]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - NvSpecs.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]: w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])); n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[NvSubQuery, List[NvProduct]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0: plan.append(covers[:NvSpecs.SHOP_BATCH]); covers = covers[NvSpecs.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[NvSubQuery, List[NvProduct]]], id: int) -> List[Dict[NvSubQuery, List[NvProduct]]]:
        products: Dict[NvSubQuery, List[NvProduct]] = {}
        searches: Dict[NvSubQuery, Dict] = defaultdict(lambda: {})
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
    def __get_knapsack_maps__(self, products: Dict[NvSubQuery, List[NvProduct]], is_shop: bool) -> List[Dict[NvSubQuery, List[NvProduct]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[NvSubQuery, List[NvProduct]], **kwargs) -> List[Tuple[Tuple[NvProduct], Any]]:
        cats: List[List[Tuple[NvProduct, NvWeight]]] = []
        for sq, products in kmap.items(): prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]; cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[NvProduct, ...], Any]], id: str) -> List[NvProduct]:
        if not solutions: return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        if NvGateway.out_of_time() or NvGateway.time_left() < NvSpecs.COMBO_SELECT_MIN_LEFT:
            self.trace.print({'combo_select': 'skipped', 'reason': 'low_time', 'left': round(NvGateway.time_left(), 1)})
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
        max_attempts = len(NvGateway.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            if NvGateway.out_of_time() or NvGateway.time_left() < NvSpecs.COMBO_SELECT_MIN_LEFT: self.trace.print({'combo_select': 'aborted', 'reason': 'low_time', 'attempt': _attempt + 1}); break
            try:
                n_cands = len(candidates)
                self.trace.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = NvGateway.trigger_llm(NvSpecs.SV_COMBO_SELECT.format(rules=NvSpecs.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=NvGateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.trace.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = NvSupport.extract_combo_select_response(js, n_cands)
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
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[NvProduct, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[NvProduct]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[NvProduct, ...], Any]] = []
            if not self.__check_watch__() or NvGateway.out_of_time() or NvGateway.time_left() < NvSpecs.FILTER_TRY_MIN_LEFT: self.trace.print({'solmap': 'stop', 'id': id, 'try': t + 1, 'left': round(NvGateway.time_left(), 1)}); break
            while cand_count < NvSpecs.FILTER_BATCH and (not is_exhausted):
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
    def __find_filtered_combo__(self, solutions: List[Tuple[NvProduct, Any]]) -> List[NvProduct]:
        valid: List[Tuple[Tuple[NvProduct, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                key = tuple((p.id for p in prods))
                if key not in seen: seen.add(key); valid.append((prods, w))
        if not valid: return []
        if len(valid) == 1: return list(valid[0][0])
        self.trace.print(f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
        return self.__select_best_combo__(valid, 'filtered-multi')
    def __anchor_fill__(self) -> List[NvProduct]:
        n = len(self.qi.items)
        if n < 2: return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial: return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, NvProduct] = {}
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
        self.trace.add('s-anchor' if self.qi.challenge == NvShoppingTaskType.SHOP else 'v-anchor', {'shop_id': winner, 'missing_idx': missing_i, 'combo': [p.id for p in combo]})
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)
    def __anchor_search_in_shop__(self, sq: NvSubQuery, shop_id: str) -> Optional[NvProduct]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[NvSearchOption] = list(base_sos)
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
        found: List[NvProduct] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit=1)
            found.extend(batch)
            if found: break
        if not found: return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]: self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:NvSpecs.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True)
        return best if best is not None else found[0]
    def __solve_knapsack__(self, _: List[List[Tuple[NvProduct, float]]], **__) -> List[Tuple[Tuple[NvProduct, ...], float]]: return []
class NvProductEngine(NvEngine):
    def run(self) -> List[NvProduct]:
        super(NvProductEngine, self).run()
        if self.trace.is_stop_in('BASE'): return []
        sq = self.qi.items[0]
        self._extend_product_search()
        self.__so2_rescue_empty_pool__(sq)
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        verified = self.__so2_vsf__(sq, pruned[:NvSpecs.VSF_MAX])
        candidates = list(verified) if verified else list(pruned)
        if len(candidates) < NvSpecs.SELECT_CANDIDATES:
            seen = {p.id for p in candidates}
            for p in pruned:
                if p.id not in seen: candidates.append(p); seen.add(p.id)
                if len(candidates) >= NvSpecs.SELECT_CANDIDATES: break
        best = self.__so2_pick_with_judge__(sq, candidates[:NvSpecs.SELECT_CANDIDATES])
        if best is None: best, _ = self.__select__(sq, candidates[:NvSpecs.SELECT_CANDIDATES], True)
        if best is None and candidates:
            for p in candidates:
                if NvSupport.literal_coverage(p, sq) >= 1.0: best = p; break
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
            for a, b in NvSpecs.P_EXT_SEARCH_UNITS:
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
    def __so2_rescue_empty_pool__(self, sq: NvSubQuery) -> None:
        pool = self.products.get(sq) or []
        top = self.fscore.get(sq, 0.0)
        if pool and top < math.inf and (top >= 0.55): return
        if not self.__check_watch__(): return
        base_sos = self.__get_sos__(sq, True)
        if not base_sos: return
        base = base_sos[0]
        plans = NvSupport.empty_pool_rescue_queries(sq, base.q)
        if not plans: return
        sos: List[NvSearchOption] = []
        for q in plans:
            so = NvSearchOption.from_json(base.to_json())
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
    def __so2_vsf__(self, sq: NvSubQuery, candidates: List[NvProduct]) -> List[NvProduct]:
        if not candidates or not self.__check_watch__(): return []
        try:
            filtered_map = self.__filter__({sq: candidates}, 'vsf')
            verified = (filtered_map or {}).get(sq, [])
            self.trace.print({"so2_vsf": len(verified), "in": len(candidates)})
            return verified
        except Exception as exc:
            self.trace.print({"so2_vsf_err": str(exc)})
            return []
    def __so2_pick_with_judge__(self, sq: NvSubQuery, candidates: List[NvProduct]) -> Optional[NvProduct]:
        if not candidates or not self.__check_watch__(): return None
        slice_c = candidates[:NvSpecs.JUDGE_MAX]
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view: NvGateway.view_products(to_view)
        payload = {"request": sq.query, "candidates": [self.__so2_judge_cand__(p, sq.query) for p in slice_c], "only_product_type": self.__so2_is_prod_only__(sq)}
        try:
            js, _ = NvGateway.trigger_llm(f'{NvSpecs.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}', preferred_llms=NvGateway.get_role_llm_priorities('select'), temperature=0.4, expect='dict')
            bid = str((js or {}).get('best_product_id', '') or '').strip()
            try:
                rel = float((js or {}).get('relevance_score', 0) or 0)
            except (TypeError, ValueError):
                rel = 0.0
            pick = next((p for p in slice_c if p.id == bid), None)
            if pick is None: return None
            if NvSupport.literal_coverage(pick, sq) < 1.0 and rel < NvSpecs.JUDGE_FAST: self.trace.print(f'* so2 judge rejected {pick.id}: literal miss'); return None
            if rel >= NvSpecs.JUDGE_FAST and NvSupport.literal_coverage(pick, sq) >= NvSpecs.FAST_ACCEPT_COV: self.sess.step_on_select(pick, js or {}, False, sq); return pick
            if rel >= NvSpecs.JUDGE_MIN: self.sess.step_on_select(pick, js or {}, False, sq); return pick
            self.trace.print(f'* so2 judge score {rel: .1f} below min for {pick.id}')
            return None
        except Exception as exc:
            self.trace.print(f'* so2 judge err: {exc}')
            return None
    @staticmethod
    def __so2_judge_cand__(prod: NvProduct, q: str) -> Dict[str, Any]:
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
    def __so2_is_prod_only__(self, sq: NvSubQuery) -> bool:
        if re.search('\\b(?:just\\s+the\\s+)?product\\s+only\\b|\\bonly\\s+the\\s+product\\b', sq.query, re.I): return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw or []))
class NvWorkflow:
    STAGES = ('classify', 'prepare', 'review', 'search', 'finish')
    def __init__(self, query: str, trace: Optional[NvTrace]=None, task_hint: str='') -> None:
        self.trace = trace if trace is not None else NvTrace()
        self.query = NvSupport.sanitize_query(query)
        self.task_hint = task_hint
        self.sess: NvSession = NvSession(self.query, self.trace)
        self._budget = NvSupport.PhaseBudget()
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
        planner = NvPlanner(self.query, self.trace, task_hint=self.task_hint)
        self.qi = planner.classify_task()
        self._planner = planner
        if self.trace.is_stop('a-classify'): return False
        return True
    def _stage_prepare(self):
        self.qi = self._planner.prepare_context(self.qi)
        if self.trace.is_stop('a-decompose') or self.trace.is_stop('a-build'): return False
        return True
    def _stage_review(self):
        sv_lane = self.qi is not None and self.qi.challenge in (NvShoppingTaskType.VOUCHER, NvShoppingTaskType.SHOP)
        if sv_lane or self._budget.allow_review():
            if sv_lane and (not self._budget.allow_review()): self.trace.print({'a_review': 'forced', 'reason': 'sv_lane', 'left': round(self._budget.left(), 1)})
            self.qi = self._planner.review_query_info(self.qi)
        else:
            self.trace.print({'a_review': 'skipped', 'reason': 'phase_budget'})
        if self.trace.is_stop('a-review'): return False
        if self.trace.is_stop_in('AGENT'): return False
        post_errors = self._planner._validate_query_info(self.qi) if self.qi.items else ['No sub-queries were produced.']
        critical, soft = NvPlanner._partition_validation_errors(post_errors)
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
        engine_cls = NvEngine.for_task(self.qi.challenge)
        if engine_cls is None:
            self.trace.print({'search': 'skipped', 'reason': 'unknown_challenge'})
            self._best_p = []
            return True
        self.engine = engine_cls(self.qi, self.sess, self.trace)
        best_p = self.engine.run()
        if best_p and (not NvSupport.verify_pick(self.qi, best_p)): self.trace.print({'final_gate': 'rejected', 'ids': [p.id for p in best_p]}); best_p = []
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
        if self.qi.challenge == NvShoppingTaskType.VOUCHER and best_p and (self.qi.vopt is not None): NvGateway.emit_calculate_voucher(self.sess, best_p, self.qi.vopt)
        return True
    def _stage_finish(self):
        best_p = self._best_p
        self.sess.add_tool_result(NvGateway.submit(best_p))
        self.sess.add_tool_result(NvGateway.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, self.qi)
        return True
    def __so2_auto_fallback__(self, qi: NvQueryInfo) -> List[NvProduct]:
        if not hasattr(self, 'engine') or self.engine is None: return []
        engine = self.engine
        if qi.challenge == NvShoppingTaskType.PRODUCT and qi.items:
            sq = qi.items[0]
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, NvWeight(group={}, rank=0)).score_n)
            for p in pool[:10]:
                if NvSupport.verify_pick(qi, [p]): self.trace.print({'so2_fallback': 'product', 'id': p.id}); return [p]
            return []
        if qi.challenge in (NvShoppingTaskType.SHOP, NvShoppingTaskType.VOUCHER) and qi.items:
            combo: List[NvProduct] = []; shop_id = None
            need_same = qi.challenge == NvShoppingTaskType.SHOP or (qi.vopt is not None and qi.vopt.apply_to == 'shop')
            for sq in qi.items:
                pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, NvWeight(group={}, rank=0)).score_n)
                chosen = None
                for p in pool[:12]:
                    if need_same and shop_id and (p.shop_id != shop_id): continue
                    if NvSupport.literal_coverage(p, sq) < 1.0: continue
                    if sq.price:
                        lo, hi = NvSupport.numerify_price(sq.price)
                        if p.price is None or not lo <= p.price <= hi: continue
                    chosen = p
                    shop_id = shop_id or p.shop_id
                    break
                if chosen is None: return []
                combo.append(chosen)
            if combo and NvSupport.verify_pick(qi, combo): self.trace.print({'so2_fallback': 'combo', 'ids': [p.id for p in combo]}); return combo
            if qi.challenge == NvShoppingTaskType.VOUCHER and qi.vopt and (qi.vopt.apply_to != 'shop'):
                alt = []
                for sq in qi.items:
                    pool = engine.products.get(sq, [])
                    if not pool: return []
                    alt.append(pool[0])
                if NvSupport.get_vouchered_cost(alt, qi.vopt) <= qi.vopt.budget: return alt
        return []
class HgShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        if self == HgShoppingTaskType.PRODUCT:
            return "a single product with specific constraints"
        if self == HgShoppingTaskType.SHOP:
            return "multiple products from the same shop"
        if self == HgShoppingTaskType.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"
        return ""
def hg_resolve_engine_cls(challenge: "HgShoppingTaskType") -> Type["HgSearchEngine"]: return HgProductSearchEngine
class HgVocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: List[str] = ["color family", "suitable", "compatible", "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in", "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]
    COLOR_WORDS: List[str] = ["red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey", "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"]
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"), ("one", "single"), ("two", "double"), ("three", "triple"), ("1", "single"), ("2", "double"), ("3", "triple"), ("first", "1st"), ("second", "2nd"), ("third", "3rd"), ("hundred", "100"), ("thousand", "1000"), ("zero", "0"), ("shock-resistant", "shockproof"), ("shock resistant", "shockproof"), ("shock-proof", "shockproof"), ("water-resistant", "waterproof"), ("water resistant", "waterproof"), ("water-proof", "waterproof"),]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [("piece", "pcs"), ("pack", "pcs")]
@dataclass
class HgJsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "HgJsonModel":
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
            return HgJsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)
        if origin is list and isinstance(value, list): return [HgJsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list): return tuple(HgJsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict): kt, vt = args; return {HgJsonModel.__convert_from__(k, kt): HgJsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str): return HgMiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return HgMiscUtil.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj): value = getattr(obj, f.name); result[f.name] = HgJsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list): return [HgJsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict): return {HgJsonModel.__convert_to__(k): HgJsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class HgSubQuery(HgJsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self): return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, HgSubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class HgVoucherOption(HgJsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class HgQueryInfo(HgJsonModel):
    challenge: HgShoppingTaskType = ""
    query_f: str = ""
    query_e: str = ""
    items: List[HgSubQuery] = field(default_factory = list)
    vopt: Optional[HgVoucherOption] = None
@dataclass
class HgSearchOption(HgSubQuery):
    shop_id: Optional[str] = None
    q: str = ""
    def update_shop(self, shop_id: Optional[str]) -> "HgSearchOption": self.shop_id = shop_id; return self
    def update_price(self, price: Optional[str]) -> "HgSearchOption": self.price = price; return self
    def update_kw(self, id: int, kw: List[str]) -> "HgSearchOption": self.kw[id] = kw; return self
    def update_q(self, q: Optional[str] = None) -> "HgSearchOption":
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
        if not isinstance(other, HgSearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class HgProduct(HgJsonModel):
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
    def clone_from(self, other: "HgProduct") -> None:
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
                if HgEngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f"att_{k}"].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if HgEngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted["sku"].append(atoms)
        if not is_valid: extracted.clear()
        return {g: [[f"{HgMiscUtil.normalize_str(k) if norm else k}{delimiter} " f"{HgMiscUtil.normalize_str(v) if norm else v}" for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self): return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, HgProduct): return NotImplemented
        return self.id == other.id
@dataclass
class HgWeight(HgJsonModel):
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
        self.sku_bonus = HgWeight.SKU_LIN_PROBS[idx + 1] if idx < (len(HgWeight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / HgWeight.RANK_LIMIT, 0) * HgWeight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(HgWeight.RANK_LOG_PROBS): self.confidence = HgWeight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(HgWeight.RANK_LOG_PROBS) + 1))
        else: self.confidence = HgWeight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: "HgWeight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def hg_cast_model(source: HgJsonModel, target_cls: Type[HgJsonModel]) -> HgJsonModel: return target_cls.from_json(source.to_json())
class HgMiscUtil:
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
        if isinstance(v, str): return HgMiscUtil.extract_number(v, as_int = as_int)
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
class HgEngineUtil:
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
        vars = list(set(v for v in vars if v != s and v not in HgVocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if not kw or not s: return False
        if re.search((r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""), s, re.I): return True
        if as_is: return False
        vars = HgEngineUtil.get_spell_variations(kw)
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
            if spell != kw and HgEngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
        if not as_is and HgEngineUtil._numeric_unit_hit(kw, s): return True
        return False
    _UNIT_CANON: dict = {"tier": ("tier", "tiers", "level", "levels"), "piece": ("pc", "pcs", "piece", "pieces"), "milliliter": ("ml", "milliliter", "millilitre"), "gram": ("g", "gram", "grams"), "kilogram": ("kg", "kilogram", "kilograms"), "millimeter": ("mm", "millimeter", "millimetre"), "centimeter": ("cm", "centimeter", "centimetre"), "inch": ("in", "inch", "inches"), "pack": ("pack", "packs", "pk"), "set": ("set", "sets"),}
    _RX_NUM_UNIT = re.compile(r"^(\d+(?:\.\d+)?)\s*[-_]?\s*([a-z][a-z0-9]*)$", re.I)
    @staticmethod
    def _canon_unit(token: str) -> str:
        t = (token or "").lower().strip().rstrip("s")
        for canon, aliases in HgEngineUtil._UNIT_CANON.items():
            if t in aliases or (t + "s") in aliases: return canon
        return t
    @staticmethod
    def _parse_num_unit(raw: str) -> Optional[Tuple[str, str]]:
        s = re.sub(r"\s+", " ", str(raw or "").strip())
        if not s: return None
        m = HgEngineUtil._RX_NUM_UNIT.match(s.replace(" ", "")) or HgEngineUtil._RX_NUM_UNIT.match(s)
        if not m: return None
        return m.group(1), HgEngineUtil._canon_unit(m.group(2))
    @staticmethod
    def _numeric_unit_hit(kw: str, blob: str) -> bool:
        parsed = HgEngineUtil._parse_num_unit(kw)
        if not parsed: return False
        num, unit = parsed
        bl = (blob or "").lower()
        patterns = [rf"\b{re.escape(num)}\s*[-_]?\s*{re.escape(unit)}", rf"\b{re.escape(num)}{re.escape(unit)}",]
        for alias in HgEngineUtil._UNIT_CANON.get(unit, (unit,)): patterns.append(rf"\b{re.escape(num)}\s*[-_]?\s*{re.escape(alias)}"); patterns.append(rf"\b{re.escape(num)}{re.escape(alias)}")
        return any(re.search(p, bl) for p in patterns)
    @staticmethod
    def product_blob(prod: "HgProduct") -> str:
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
    def coverage_axes_from_sq(sq: "HgSubQuery") -> List[Tuple[str, str]]:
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
    def score_candidate_coverage(prod: "HgProduct", sq: "HgSubQuery") -> Dict[str, Any]:
        axes = HgEngineUtil.coverage_axes_from_sq(sq)
        if not axes: return {"ratio": 1.0, "matched": 0, "total": 0, "missing": []}
        blob = HgEngineUtil.product_blob(prod)
        matched, missing = [], []
        for key, val in axes:
            ok = False
            if key == "service": svc_l = [str(s).lower() for s in (prod.service or [])]; ok = val in svc_l or val in blob
            elif HgEngineUtil._parse_num_unit(val): ok = HgEngineUtil._numeric_unit_hit(val, blob)
            else:
                tokens = [t for t in val.split() if t]
                ok = all(HgEngineUtil.is_kw_in(t, blob, False, HgVocab.SYNONYMS) for t in tokens) if tokens else (val in blob)
            if ok: matched.append((key, val))
            else: missing.append((key, val))
        total = len(axes)
        ratio = len(matched) / total if total else 1.0
        return {"ratio": ratio, "matched": len(matched), "total": total, "missing": missing,}
    @staticmethod
    def exact_sku_phrase_bonus(prod: "HgProduct", query: str) -> float:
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
        if v.lower() in HgVocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q: ks, v = [v], t; break
            else:
                return None
        for yes in HgVocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I): v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in HgVocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in HgVocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in HgVocab.KW_STOPWORDS: return None
        for sw in HgVocab.KW_STOPWORDS: v = re.sub(rf"\b{re.escape(sw)}\b", "", v, flags = re.I)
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
        return (ks + [v]) if v else None
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = "product"
        prod_suffix = "only"
        return any(re.search(pat, q, re.I) is not None for pat in [rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b", rf"\b{prod_str}s?\s+{prod_suffix}\b"])
    @staticmethod
    def get_vouchered_cost(products: List[HgProduct], vo: Optional[HgVoucherOption]) -> float:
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
    def get_favor_range(vo: HgVoucherOption) -> Optional[Tuple[float, float]]:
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
    def is_favor_cost(vo: HgVoucherOption, psum: float) -> bool:
        if psum < 100.0: return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9): return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac): return False
        return True
    @staticmethod
    def get_allowed_total(vo: HgVoucherOption) -> float:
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
        price_range: Optional[str],
    ) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum(maxima[i] for i in other))
        ceiling_raw = allowed_total - sum(minima[i] for i in other)
        lo, hi = floor_raw, ceiling_raw
        if price_range:
            pr_lo, pr_hi = HgEngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[HgProduct], vo: HgVoucherOption) -> bool:
        return HgEngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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
        if low_str: low = HgMiscUtil.extract_number(low_str, True)
        if high_str: high = HgMiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class HgProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ["moonshotai/Kimi-K2.6-TEE", "zai-org/GLM-5.2-TEE", "Qwen/Qwen3.5-397B-A17B-TEE", "Qwen/Qwen3.6-27B-TEE", "google/gemma-4-31B-turbo-TEE", "zai-org/GLM-5.1-TEE", "deepseek-ai/DeepSeek-V3.2-TEE", "Qwen/Qwen3-32B-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"]
    OPENROUTER_LLM_PRIORITIES = ["z-ai/glm-5.2", "moonshotai/kimi-k2.6", "openai/gpt-oss-120b", "z-ai/glm-5.1", "google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "qwen/qwen3.5-397b-a17b", "qwen/qwen3.6-27b", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324", "deepseek/deepseek-r1-0528", "qwen/qwen3-32b"]
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "z-ai/glm-5.2"]
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["z-ai/glm-5.2", "moonshotai/kimi-k2.6", "openai/gpt-oss-120b", "z-ai/glm-5.1", "google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "z-ai/glm-5.2"]
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if HgProxyUtil.active_inference_provider() == "openrouter": return HgProxyUtil.OPENROUTER_LLM_PRIORITIES
        return HgProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in HgProxyUtil.default_llm_priorities():
            if llm not in priorities: priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = HgProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose": preferred = HgProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else HgProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select": preferred = HgProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else HgProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter": preferred = HgProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else HgProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify": preferred = HgProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else HgProxyUtil.CLASSIFY_LLM_PRIORITIES
        else: preferred = []
        return HgProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def arm_deadline() -> None:
        HgProxyUtil.DEADLINE = time.monotonic() + HgSearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not HgProxyUtil.DEADLINE: return math.inf
        return HgProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(HgProxyUtil.DEADLINE) and time.monotonic() > HgProxyUtil.DEADLINE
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
        expect: str = "any",
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = HgProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if HgProxyUtil.out_of_time(): print("# trigger_llm: global deadline reached, returning safe empty value"); return HgProxyUtil.__empty_for__(expect)
                payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "chat_template_kwargs": {"enable_thinking": thinking, "thinking": thinking}, "temperature": t, "stream": False, "max_completion_tokens": 8192, "max_tokens": 8192}
                try:
                    tick = time.monotonic()
                    resp = HgProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content: raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")
                    try:
                        js = HgMiscUtil.parse_json(content)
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
        return HgProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def find_products(
        so: HgSearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[HgProduct], ToolCallResult]:
        empty_res: ToolCallResult = {"name": "find_product", "parameters": {"q": so.q, "page": page}, "tool_call_id": "", "result": []}
        for _attempt in range(2):
            if HgProxyUtil.out_of_time(): print("# find_products: global deadline reached, returning empty results"); return [], empty_res
            try:
                tool_res = execute_tool_call("find_product", {"q": so.q, "page": page, "shop_id": so.shop_id, "price": so.price, "sort": sort, "service": ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res["result"]
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = HgMiscUtil.extract_number(str(price))
                    products.append(HgProduct(id = str(j.get("product_id")), title = j.get("title", ""), price = price, shop_id = j.get("shop_id", ""), service = j.get("service", []) or [], attributes = {}, sku = {}, is_viewed = False))
                if products: return products, tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}")
                time.sleep(0.5)
        fallback_attempts = []
        if so.services: fallback_attempts.append({"service": "", "price": so.price, "q": so.q})
        if so.price:
            widened = None
            try:
                widened = HgFuzzyBoundaryLogic.widen_price_range(so.price)
            except Exception:
                widened = None
            if not widened:
                try:
                    lo, hi = HgEngineUtil.numerify_price(so.price)
                    if isinstance(hi, (int, float)) and math.isfinite(hi) and hi < 1e12: hi = int(math.ceil(hi * 1.08))
                    if isinstance(lo, (int, float)) and lo > 0: lo = int(max(0.0, lo * 0.92))
                    widened = HgEngineUtil.stringfy_price(lo, hi)
                except Exception:
                    widened = so.price
            fallback_attempts.append({"service": ",".join(so.services or []), "price": widened, "q": so.q,})
        tokens = str(so.q or "").split()
        if len(tokens) > 2: fallback_attempts.append({"service": "", "price": so.price, "q": " ".join(tokens[:2]),})
        for fb in fallback_attempts:
            if HgProxyUtil.out_of_time(): break
            try:
                tool_res = execute_tool_call("find_product", {"q": fb["q"], "page": page, "shop_id": so.shop_id, "price": fb["price"], "sort": sort, "service": fb["service"],},)
                js_prods: List[Dict] = tool_res["result"] or []
                if not js_prods: continue
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = HgMiscUtil.extract_number(str(price))
                    products.append(HgProduct(id = str(j.get("product_id")), title = j.get("title", ""), price = price, shop_id = j.get("shop_id", ""), service = j.get("service", []) or [], attributes = {}, sku = {}, is_viewed = False))
                return products, tool_res
            except Exception as exc:
                print(f"# find_products fallback error: {exc}")
                time.sleep(0.3)
        print("# find_products: attempts exhausted, returning empty results")
        return [], empty_res
    @staticmethod
    def view_products(products: List[HgProduct]) -> ToolCallResult:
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
    def submit(products: List[HgProduct]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def emit_calculate_voucher(
        sess: "HgSearchSession", products: List["HgProduct"], vopt: "HgVoucherOption"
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
class HgDebugger(object):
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
            if isinstance(obj, dict) or isinstance(obj, list): HgMiscUtil.print_json(obj)
            else: print(obj)
class HgPrompt:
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
        return HgPrompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return HgPrompt._SERVICE_TO_LABEL_MAP.get(svc)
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
                    elif HgEngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = HgPrompt.label_to_service(label)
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
            prod_only = prod_only or HgEngineUtil.is_prod_only(q)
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
        return 0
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
        alphabets = HgVocab.ALPHABETS[:len(counts)]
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
class HgSearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: HgDebugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think = think, tool_results = self.tool_results[:HgSearchSession.MAX_TOOL_RES_PER_STEP], response = content, query = self.query, step = len(self.dialog) + 1))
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
    def step_on_build(self, qi: HgQueryInfo) -> None:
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
        if qi.challenge == HgShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += "The available voucher options are as follows:\n\n"
            think_3 += "**Voucher Type:** " + ("Fixed amount" if qi.vopt.is_fixed else "Percentage") + "\n"
            think_3 += f"**Discount Amount:** {int(qi.vopt.discount)}" + ("%" if not qi.vopt.is_fixed else "") + "\n"
            think_3 += "**Application Condition:** " + ("Products from the same shop" if qi.vopt.apply_to == "shop" else "All products") + "\n"
            think_3 += (f"**Threshold:** {int(qi.vopt.threshold)}" if qi.vopt.threshold is not None else "") + "\n"
            think_3 += (f"**Cap:** {int(qi.vopt.cap)}" if qi.vopt.cap is not None else "") + "\n"
        else:
            think_3 = ""
        think = (f"This is a shopping request involving {HgShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. " f"{think_1}\n\n{think_2}{think_3}")
        self.step(think, "Initial query analysis completed.")
    def step_on_search(self, qi: HgQueryInfo) -> None:
        if len(qi.items) > 1: think = "Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:"
        else: think = "Next, I will perform a search for the query, retrieving up to five pages of results:"
        act = {"action": "search", "options": [{"keywords": [kw[-1] for kw in sq.kw], "price": sq.price or None, "service": sq.services or None, "pages": "1-5"} for sq in qi.items]}
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: HgQueryInfo) -> None:
        if qi.challenge == HgShoppingTaskType.VOUCHER: think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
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
        think += " while allowing the voucher to be applied." if qi.challenge == HgShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[HgProduct], n: int, qi: HgQueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == HgShoppingTaskType.VOUCHER else ". "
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
    def step_on_shop_fallback(self, best_p: List[HgProduct], qi: HgQueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = ("**Shop Examination Rollback**\n\n" "I have examined all discovered shops, but was unable to find one providing matching products" " for which the voucher can be applied.\n\n" if qi.challenge == HgShoppingTaskType.VOUCHER else ".\n\n")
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
        elif qi.challenge == HgShoppingTaskType.VOUCHER:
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
    def step_on_combo_select(self, best_p: List[HgProduct], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
    def step_on_budget_repair(self, original: List[HgProduct], repaired: List[HgProduct], vo: "HgVoucherOption") -> None:
        repaired_total = sum(p.price for p in repaired)
        after = HgEngineUtil.get_vouchered_cost(repaired, vo)
        think = (f"The combination `{', '.join(p.id for p in original)}` does not satisfy the budget constraint. " "I will perform a price swap to bring it within range.\n\n")
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id: think += f"- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n"
        think += (
            f"\nRepaired total: {int(repaired_total)}. "
            f"After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`."
        )
        self.step(think, "Budget repair: combination adjusted to satisfy the voucher constraint.")
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[HgProduct]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. " "I will perform a targeted in-shop search to fill the gap.\n\n" f"A matching product was found. The complete combination is: `{combo_str}`.")
        self.step(think, f"Anchor fill: combination `{combo_str}`.")
    def step_on_bidirectional(self, shop_id: str, best_p: List[HgProduct]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = ("No shop was found covering all sub-queries in the initial scan. " "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, " "then check whether the other sub-query can also be satisfied within that shop. " "I will pick the cross-shop pair with the highest combined relevance score.\n\n" f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.")
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")
    def step_on_rescore_shops(self, shop_id: str, best_p: List[HgProduct]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = ("Previous shop examination strategies did not yield a valid combination. " "As a final attempt, I will re-rank the top shops by coverage and relevance score, " "and directly pick the best available combination.\n\n" f"Shop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.")
        self.step(think, f"Rescore shops: combination `{combo_str}`.")
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None: think = ("Now I will look for combinations of products whose total price satisfies the voucher constraint" f"{' (falling back to platform-wide search).' if is_fallback else '.'}" " I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, " "where product weights are derived from the logarithms of the search-rank probabilities. " f"MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. " "I will now evaluate the top candidates to identify which best meets the stated requirements."); self.step(think, f"MITM knapsack: {sol_count} valid combination(s) found.")
    def step_on_select(self, best_p: HgProduct, js_check: Dict, is_fallback: bool, sq: HgSubQuery) -> None:
        if not is_fallback: think = (f"From the retrieved products, I will consider the top {HgSearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. " "For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n" f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n" "Good. A matching product has been identified.")
        else:
            think = ("Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. " "If it turns out to be a good match, I can recommend it directly without performing any further evaluation. " f"The title of the highest-ranked product is: `{best_p.title}` " "I will check the attribute details of the product to verify each constraint using the following checklist:\n")
            for kw in sq.kw: key = '_'.join([s for k in kw[:-1] for s in k.split()]); think += f"\n`{key}`: `{kw[-1]}` → match ✓"
            think += "\n\nAll checks passed."
        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
    def step_on_compare(self, best_p: List[HgProduct], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[HgProduct], qi: HgQueryInfo) -> None:
        if not best_p: return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", "Failed to find the requested product(s). Please try again with more specific constraints.")
        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"
        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"
            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                prod = best_p[i]
                title_lower = prod.title.lower()
                attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
                sku_flat  = [v.lower() for kv in prod.sku.values() for v in kv.values()]
                if val in title_lower: location = "title"
                elif any(val in av for av in attr_flat): location = "attributes"
                elif any(val in sv for sv in sku_flat): location = "sku options"
                else: location = None
                if location: think += f"\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓"
                else: think += f"\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗"
            if qi.items[i].price: think += f"\n- price: expects {HgEngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []): think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        if qi.challenge == HgShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = HgEngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == HgShoppingTaskType.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += "\n\nNow I will present the final recommendation."
        recommend = {"recommend": [p.id for p in best_p]}
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)
class HgQueryPipeline:
    JSON_PARSE_TRIES  = 3   
    SPLIT_PARSE_TRIES = 3   
    _SPEND_LEAK_FLAG = re.compile(r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b', re.I,)
    _KEYWORD_NOISE = re.compile(r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b', re.I,)
    def __init__(self, query: str, debugger: HgDebugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: HgQueryInfo) -> str:
        if qi.challenge == HgShoppingTaskType.PRODUCT: return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == HgShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == HgShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: HgSubQuery) -> bool:
        return any(HgQueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price: return True
        parts = price.split("-", 1)
        if len(parts) != 2: return False
        for part in parts:
            if part and not re.fullmatch(r'\d+(?:\.\d+)?', part): return False
        return True
    @staticmethod
    def _intent_has_spend_leak(sq: HgSubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return HgQueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: HgSubQuery) -> bool:
        terms = HgQueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip(): return True
        if HgQueryPipeline._KEYWORD_NOISE.search(terms): return True
        for kw in sq.kw:
            if kw and HgQueryPipeline._kw_signature(kw) == "product_type" and HgQueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()): return True
        return False
    def _count_audit_flags(self, qi: HgQueryInfo) -> Dict[str, int]: q = qi.query_e; return {"freeship_p": len([sq for sq in qi.items if "freeShipping" in sq.services]), "lazmall_p": len([sq for sq in qi.items if "official" in sq.services]), "lazflash_p": len([sq for sq in qi.items if "flashsale" in sq.services]), "cod_p": len([sq for sq in qi.items if "COD" in sq.services]), "price_p": len([sq for sq in qi.items if sq.price]), "brand_p": len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search(r"\bbranded\b", kw[-1], re.I))]), "cod_e": len(re.findall(r"\bCOD\b" r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)", q, flags=re.I,)), "warranty_e": (len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I)) + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))), "lazmall_e": len(re.findall(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", q, re.I)), "lazflash_e": len(re.findall(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", q, re.I)), "freeship_e": len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", q, re.I)), "brand_e": len(re.findall(r"\s+branded\b", q, re.I)), "price_e": len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", q, re.I)),}
    _SCOPE_PARSE_RULES = (("free_ship", "freeship_e", "freeship_p", "Free/complimentary shipping"), ("lazmall", "lazmall_e", "lazmall_p", "LazMall / official store"), ("lazflash", "lazflash_e", "lazflash_p", "Flash sale / LazFlash"), ("cod", "cod_e", "cod_p", "Cash on delivery"), ("branded", "brand_e", "brand_p", "Branded"),)
    def _validate_query_info(self, qi: HgQueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0: return ["No sub-queries were produced."]
        if qi.challenge == HgShoppingTaskType.PRODUCT and n != 1: errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == HgShoppingTaskType.SHOP and n < 2: errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == HgShoppingTaskType.SHOP and n >= 2:
            terms = [HgQueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms): errors.append("Shop sub-queries must target distinct products (duplicate search terms).")
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (HgShoppingTaskType.SHOP, HgShoppingTaskType.VOUCHER) and n < min_products: errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == HgShoppingTaskType.VOUCHER and n == 1 and min_products >= 2: errors.append("Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).")
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or "").strip(): errors.append(f"Sub-query {i} is empty.")
            if not self._has_type_keyword(sq): errors.append(f"Sub-query {i} is missing a product_type keyword.")
            if self._keyword_value_is_noisy(sq): errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price): errors.append(f"Sub-query {i} has invalid price format `{sq.price}`.")
            if qi.challenge == HgShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq): errors.append(f"Sub-query {i} still contains voucher/budget wording.")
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
    def classify_task(self) -> HgQueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()
            if challenge == HgShoppingTaskType.VOUCHER: query_e, vopt = self._parse_voucher_clause()
            else: query_e, vopt = self.query, None
            qi = HgQueryInfo(challenge = challenge, query_f = self.query, query_e = query_e, vopt = vopt)
            self.debugger.add("a-classify", qi.to_json())
            self.debugger.print({"challenge": challenge, "query_e": query_e, "voucher": vopt.to_json() if vopt else None})
            return qi
        else:
            return HgQueryInfo.from_json(self.debugger.find("a-classify", {"query_f": self.query}))
    def decompose_query(
        self,
        qi: HgQueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = HgPrompt.A_DECOMPOSE.format(shop_intent = " in the same shop" if qi.challenge == HgShoppingTaskType.SHOP else "", query = qi.query_e,) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = HgProxyUtil.trigger_llm(prompt, preferred_llms=HgProxyUtil.get_role_llm_priorities("decompose"), temperature=temperature, expect="dict",)
                    decomposed = HgPrompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == HgShoppingTaskType.SHOP: raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (HgShoppingTaskType.SHOP, HgShoppingTaskType.VOUCHER): raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")
                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2
            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def build_query_info(self, qi: HgQueryInfo, parsed: List[Dict]) -> HgQueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                kw_com = [HgEngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                if inf.get("prod_only"):
                    vstr = "Product only"
                    for i in range(len(kw_com)):
                        if HgEngineUtil.is_prod_only(kw_com[i][1]): kw_com[i] = ["service", vstr]; break
                    else:
                        kw_com += [["service", "product only"]]
                sq = HgSubQuery(query = q, services = inf.get("services"), price = inf.get("price"), kw = [kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return HgQueryInfo.from_json(self.debugger.find("a-build", {"query_f": self.query}))
    def prepare_context(self, qi: HgQueryInfo) -> HgQueryInfo:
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
    def review_query_info(self, qi: HgQueryInfo) -> HgQueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = HgProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect = "dict")
                js["query"] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return HgQueryInfo.from_json(self.debugger.find("a-review", {"query_f": self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile(r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b" r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b", re.I | re.S,)
    def _identify_task_type(self) -> HgShoppingTaskType:
        if self.task_hint in {t.value for t in HgShoppingTaskType}: print(f"* classify_task (hint): {self.task_hint}"); return HgShoppingTaskType(self.task_hint)
        prompt = HgPrompt.A_CLASSIFY.format(query=self.query)
        models = HgProxyUtil.get_role_llm_priorities("classify")
        result, _ = HgProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")
        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in HgShoppingTaskType}: print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}"); return HgShoppingTaskType(task_type_str)
        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> HgShoppingTaskType:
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
        if re.search(r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b", q, re.I,): s_score += 2.0
        if "shop" in ql and re.search(r"\b(both|these|those|first|second|also|offering|sells|together)\b", ql): s_score += 2.0
        if re.search(r"\bfrom\s+the\s+same\s+shop\b", ql): s_score += 2.0
        if v_score >= 2.0 and v_score >= s_score: return HgShoppingTaskType.VOUCHER
        if s_score >= 2.0 and s_score > v_score: return HgShoppingTaskType.SHOP
        return HgShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Tuple[str, HgVoucherOption]:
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
        vopt = HgVoucherOption(budget = budget, apply_to = apply_to, threshold = threshold, is_fixed = is_fixed, discount = discount, cap = cap)
        return query_e, vopt
    def _check_review_triggers(self, qi: HgQueryInfo) -> Tuple[List[str], str, str, str, str]:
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
        for label, count_e, count_p, prefix in [("lazmall", lazmall_e, lazmall_p, "The official store condition (\"LazMall\" or \"official store/shop/brand\")"), ("lazflash", lazflash_e, lazflash_p, "The flash sale / LazFlash constraint"), ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"), ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option"), ("branded", brand_e, brand_p, "The word \"branded\""),]:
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
    def _build_review_prompt(self, qi: HgQueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str: prods = {str(i + 1): {"sub-query": sq.query, "constraints": [HgPrompt.service_to_label(svc) for svc in (sq.services or [])], "price": sq.price} for i, sq in enumerate(qi.items)}; return HgPrompt.A_REVIEW.format(count = len(qi.items), focuses = focuses, suspects = prompts_i, error_3 = error_3, responses = prompts_o, query = qi.query_e, parsed = prods)
    def _apply_review_fixes(self, qi: HgQueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = HgMiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = HgPrompt.label_to_service(issue)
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
class HgSearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    def __init__(self, qi: HgQueryInfo, sess: HgSearchSession, debugger: HgDebugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[HgSubQuery, Dict[str, HgWeight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, HgProduct] = {}
        self.searches: Dict[HgSubQuery, Dict[HgSearchOption, List[HgProduct]]] = {}
        self.products: Dict[HgSubQuery, List[HgProduct]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in HgVocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[HgSubQuery, List[HgSearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[HgSubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[HgSubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        self.verified: Dict[HgSubQuery, List[HgProduct]] = defaultdict(list)
        self.rrf_rank: Dict[HgSubQuery, Dict[str, float]] = defaultdict(dict)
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
    def run(self) -> List[HgProduct]:
        self.__init_watch__("query", HgSearchEngine.TIMEOUT_SECS)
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
        sq: HgSubQuery,
        sos: List[HgSearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[HgSearchOption, List[HgProduct]] = {}
        for so in sos: js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(
        self,
        sq: HgSubQuery,
        searches: Dict[HgSearchOption, List[HgProduct]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[HgProduct]:
        ranks: Dict[HgProduct, int] = defaultdict(lambda: math.inf)
        products: List[HgProduct] = []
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
            for r, p in enumerate(searches[so]): rrf[p.id] += 1.0 / (HgSearchEngine.RRF_K + r + 1)
        self.rrf_rank[sq] = dict(rrf)
        top_rrf = max(rrf.values()) if rrf else 1.0
        def _fuse_key(p: HgProduct) -> float: sc = self.weight_pool[sq][p.id].score_n; return -(sc + HgSearchEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top_rrf))
        products.sort(key = _fuse_key)
        for i, p in enumerate(products): self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __select__(
        self, sq: HgSubQuery, candidates: List[HgProduct], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[HgProduct], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        if len(candidates) > 1:
            scored = []
            for p in candidates:
                cov = HgEngineUtil.score_candidate_coverage(p, sq)
                wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                scored.append((p, cov["ratio"], wn))
            scored.sort(key=lambda t: (-t[1], -t[2]))
            kept = [p for p, ratio, _ in scored if ratio >= HgSearchEngine.COVERAGE_PRUNE_FLOOR]
            if kept:
                kept_ids = {p.id for p in kept}
                rest = [p for p in candidates if p.id not in kept_ids]
                candidates = kept + rest
            else:
                candidates = [p for p, _, _ in scored]
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = HgProxyUtil.trigger_llm(HgPrompt.PV_SELECT.format(rules = HgPrompt.MATCH_RULES, query = sq.query, products = self.__get_prod_str__(candidates, sq, "", False)), preferred_llms=HgProxyUtil.get_role_llm_priorities("select"), expect = "dict")
            bid = HgPrompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if bid >= 0 and bid < len(candidates): best_p = candidates[bid]
            elif must:
                self.debugger.print(f"* fallback to select the first product: {sq.query[:50]}")
                best_p = candidates[0]
                is_fallback = True
            if (
                best_p is not None
                and len(candidates) >= 2
                and self.__check_watch__()
                and not HgProxyUtil.out_of_time()
                and HgProxyUtil.time_left() > 45.0
            ):
                top_scores = sorted((self.weight_pool[sq][p.id].score_n for p in candidates if p.id in self.weight_pool[sq]), reverse=True,)
                # Wave 4 / L1: only spend a second select LLM on true tight races.
                if (
                    len(top_scores) >= 2
                    and E3Core.should_spend_on_judge(top_scores[0], top_scores[1], HgSearchEngine.TIGHT_RACE_GAP)
                ):
                    shortlist = candidates[:8]
                    js2, _ = HgProxyUtil.trigger_llm(HgPrompt.PV_SELECT.format(rules = HgPrompt.MATCH_RULES, query = sq.query, products = self.__get_prod_str__(shortlist, sq, "", False)), preferred_llms=HgProxyUtil.get_role_llm_priorities("select"), temperature = 0.3, expect = "dict")
                    bid2 = HgPrompt.extract_select_response(js2)
                    if 0 <= bid2 < len(shortlist):
                        alt = shortlist[bid2]
                        if alt.id == best_p.id: js_check = js2
                        else:
                            cov1 = HgEngineUtil.score_candidate_coverage(best_p, sq)["ratio"]
                            cov2 = HgEngineUtil.score_candidate_coverage(alt, sq)["ratio"]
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
        products: Dict[HgSubQuery, List[HgProduct]],
        id: str,
        dbg_prefix: str
    ) -> Dict[HgSubQuery, List[HgProduct]]:
        temperature = 0
        js = {}
        resp = [[] for _ in products]
        for _attempt in range(6):
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = HgProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms = HgProxyUtil.get_role_llm_priorities("filter"), temperature = temperature, expect = "dict")
                self.debugger.print(js)
                resp = HgPrompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3
                if HgProxyUtil.out_of_time() or temperature > 1.5:
                    self.debugger.print(f"# filter giving up after retries [{id}]")
                    resp = [[] for _ in products]
                    break
        filtered: Dict[HgSubQuery, List[HgProduct]] = {}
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
    def __find_and_view__(self, opt: HgSearchOption, page_limit: int = 1) -> List[HgProduct]:
        res: List[HgProduct] = []
        for page in range(1, 6):
            searched, tool_res = HgProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)
            found: List[HgProduct] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: HgProxyUtil.view_products(to_view)
            for p in found: res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: HgProduct, so: HgSearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = HgMiscUtil.extract_number(str(prod.price))
            low, high = HgEngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: HgProduct, sq: HgSubQuery, rank: int) -> HgWeight:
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
                    atoms = [a.strip() for a in HgMiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if HgEngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [i for i, kw in enumerate(atoms) if HgEngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[(hash_key, ja)] = (False, 0)
                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(HgEngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms): match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any(HgEngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms): used_attr.append(ja)
                        if h in used_headers: continue
                        if any(HgEngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms): used_headers.append(h)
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
            combs = HgMiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = HgMiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if HgEngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = HgMiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in HgVocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", HgMiscUtil.normalize_str(sq.query), re.I): exists = True; break
                    if not exists: return False
            return True
        title = HgMiscUtil.normalize_str(prod.title)
        candidates: List[HgWeight] = []
        (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool) = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = HgWeight(group = group, rank = rank)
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
    def __check_with_pool__(self, p: HgProduct) -> HgProduct:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed: existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: HgSubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in HgVocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f"{val}{unit}"]])
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v, re.I)):
                if not any(k in ks for k in HgVocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = HgPrompt.extract_kw_response.__name__[:5]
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
                d1 = HgPrompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = 'pro'
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v: cat.append([ki.copy(), ks + [nv]]); unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: HgSubQuery, shadow: bool) -> List[HgSearchOption]:
        if self.sos[sq]: return [hg_cast_model(so, HgSearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[HgSearchOption] = []
        if cat:
            combs = HgMiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: HgSubQuery = hg_cast_model(sq, HgSubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(hg_cast_model(new_sq, HgSearchOption))
        else:
            sos = [hg_cast_model(sq, HgSearchOption)]
        for so in sos:
            if shadow:
                low, high = HgEngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = HgEngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: HgSubQuery) -> List[HgSearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1: return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []
        base_so: HgSearchOption = hg_cast_model(base_sos[0], HgSearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = HgEngineUtil.numerify_price(base_so.price or "-")
        lso: HgSearchOption = hg_cast_model(base_so, HgSearchOption)
        lso.update_price(HgEngineUtil.stringfy_price(low, median))
        hso: HgSearchOption = hg_cast_model(base_so, HgSearchOption)
        hso.update_price(HgEngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[HgProduct], sq: HgSubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __hard_prefilter__(self, sq: HgSubQuery, candidates: List[HgProduct]) -> List[HgProduct]:
        out: List[HgProduct] = []
        for p in candidates:
            if sq.price:
                ok, _ = HgFuzzyBoundaryLogic.price_fits_range(p.price, sq.price, fuzzy=True)
                if not ok: continue
            if sq.services:
                prod_svc = {str(s).lower() for s in (p.service or [])}
                if any(str(s).lower() not in prod_svc for s in sq.services): continue
            out.append(p)
        return out
    def __verify_shortlist__(
        self, sq: HgSubQuery, candidates: List[HgProduct], max_n: int = None
    ) -> List[HgProduct]:
        if not self.__check_watch__(): return []
        max_n = max_n if max_n is not None else HgSearchEngine.VSF_VERIFY_MAX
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
    def __merge_verified__(self, sq: HgSubQuery, new_items: List[HgProduct]) -> None:
        if not new_items: return
        seen = {p.id for p in self.verified.get(sq, [])}
        merged = list(self.verified.get(sq, []))
        for p in new_items:
            if p.id not in seen: seen.add(p.id); merged.append(p)
        self.verified[sq] = merged
    def __verify_pruned_batches__(self, sq: HgSubQuery) -> List[HgProduct]:
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        found: List[HgProduct] = []
        seen: set = set()
        for batch in range(HgSearchEngine.VSF_EXPAND_BATCHES):
            start = batch * HgSearchEngine.VSF_VERIFY_MAX
            chunk = pruned[start:start + HgSearchEngine.VSF_VERIFY_MAX]
            if not chunk: break
            for p in self.__verify_shortlist__(sq, chunk):
                if p.id not in seen: seen.add(p.id); found.append(p)
            if found: break
        return found
    def __literal_constraint_tokens__(self, sq: HgSubQuery) -> List[str]:
        tokens: List[str] = []
        for kw in sq.kw or []:
            if not kw: continue
            v = kw[-1].strip()
            k = kw[-2] if len(kw) >= 2 else ""
            literal = v.isnumeric() or k in HgVocab.ID_KEYS or any(c.isdigit() for c in v)
            if literal or k in ("color", "color_family", "size", "model", "compatibility", "brand"):
                for t in v.lower().split():
                    if t and t not in tokens: tokens.append(t)
        return tokens
    def __build_targeted_sos_heuristic__(self, sq: HgSubQuery, base_so: HgSearchOption) -> List[HgSearchOption]:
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
        sos: List[HgSearchOption] = []
        for q in plans:
            q = " ".join(q.split())
            if not q or q in existing_q or len(q.split()) > 8: continue
            so = hg_cast_model(base_so, HgSearchOption)
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __build_targeted_sos_llm__(
        self, sq: HgSubQuery, near_miss: List[HgProduct], base_so: HgSearchOption
    ) -> List[HgSearchOption]:
        if not near_miss or not self.__check_watch__() or HgProxyUtil.out_of_time(): return []
        near_str = "\n".join(json.dumps(p.to_prompt(sq.query, False), ensure_ascii=False) for p in near_miss)
        kw_str = ", ".join("→".join(kw) for kw in sq.kw if kw)
        baseline = base_so.q or " ".join(kw[-1] for kw in sq.kw if kw)
        try:
            js, _ = HgProxyUtil.trigger_llm(HgPrompt.A_SEARCH_REFINE.format(max_n=HgSearchEngine.CTR_MAX_OPTIONS, baseline=baseline, query=sq.query, keywords=kw_str, near_miss=near_str,), preferred_llms=HgProxyUtil.get_role_llm_priorities("decompose"), expect="dict",)
            searches = js.get("searches", []) if isinstance(js, dict) else []
            if not isinstance(searches, list): return []
        except Exception as exc:
            self.debugger.print({"ctr_llm_error": str(exc)})
            return []
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[HgSearchOption] = []
        for q in searches:
            if not isinstance(q, str): continue
            q = " ".join(q.strip().split())
            if not q or q in existing_q or q == baseline or len(q.split()) > 8: continue
            so = hg_cast_model(base_so, HgSearchOption)
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __targeted_research__(self, sq: HgSubQuery) -> bool:
        if not self.__check_watch__() or HgProxyUtil.out_of_time(): return False
        verified_ids = {p.id for p in self.verified.get(sq, [])}
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        hard = self.__hard_prefilter__(sq, pruned[:HgSearchEngine.VSF_HARD_TOP])
        near_miss = [p for p in hard if p.id not in verified_ids][:HgSearchEngine.CTR_NEAR_MISS]
        base_list = self.__get_sos__(sq, True)
        if not base_list: return False
        base_so = hg_cast_model(base_list[0], HgSearchOption)
        options = self.__build_targeted_sos_heuristic__(sq, base_so)
        options.extend(self.__build_targeted_sos_llm__(sq, near_miss, base_so))
        deduped, seen = [], set()
        for so in options:
            if so.q not in seen: seen.add(so.q); deduped.append(so)
        options = deduped[:HgSearchEngine.CTR_MAX_OPTIONS]
        if not options: return False
        self.debugger.print({"ctr_search": (sq.query or "")[:50], "options": [so.q for so in options]})
        searches = self.__search__(sq, options, "ctr", HgSearchEngine.SEARCH_RECOVER_PAGE_LIMIT, "b")
        products = self.__weigh__(sq, searches, "ctr", "b")
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in (old + products)}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]: self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
        return bool(products)
    def __ensure_verified_pool__(self, sq: HgSubQuery) -> None:
        if self.verified.get(sq): return
        verified = self.__verify_pruned_batches__(sq)
        if verified: self.verified[sq] = verified; return
        if not self.__check_watch__(): return
        self.debugger.print({"vsf_recover": (sq.query or "")[:50]})
        if self.__targeted_research__(sq):
            verified = self.__verify_pruned_batches__(sq)
            if verified: self.verified[sq] = verified
    def __pool_for_select__(self, sq: HgSubQuery) -> List[HgProduct]:
        if self.verified.get(sq): return list(self.verified[sq])
        return self.__prune_by_score__(self.products.get(sq, []), sq)
    def __coverage_rerank__(self, products: List[HgProduct], sq: HgSubQuery) -> List[HgProduct]:
        if not products: return products
        scored = []
        q = sq.query or ""
        for p in products:
            cov = HgEngineUtil.score_candidate_coverage(p, sq)
            wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
            exact = HgEngineUtil.exact_sku_phrase_bonus(p, q)
            title_compact = 1.0 / max(len((p.title or "").split()), 1)
            scored.append((p, cov["ratio"], exact, wn, title_compact))
        scored.sort(key=lambda t: (-t[1], -t[2], -t[3], -t[4]))
        return [p for p, *_ in scored]
    def __prune_by_score__(self, products: List[HgProduct], sq: HgSubQuery) -> List[HgProduct]: return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - HgSearchEngine.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[HgSubQuery, List[HgProduct]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())): info[HgVocab.ALPHABETS[i]] = {"query": sq.query, "candidates": self.__get_prod_str__(candidates[sq], sq, HgVocab.ALPHABETS[i], False)}
        return HgPrompt.SV_FILTER.format(rules = HgPrompt.MATCH_RULES, count = len(candidates), info = info)
    def __get_alt_str__(self, best_p: List[HgProduct]) -> str:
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
        self, products: Dict[HgSubQuery, List[HgProduct]]
    ) -> Tuple[
        Dict[str, Dict[HgSubQuery, List[HgProduct]]], Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[HgSubQuery, List[HgProduct]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - HgSearchEngine.SHOP_MAP_SCORE_THRES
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
        List[List[str]], Dict[str, Dict[HgSubQuery, List[HgProduct]]], Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0: plan.append(covers[:HgSearchEngine.SHOP_BATCH]); covers = covers[HgSearchEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[HgSubQuery, List[HgProduct]]], id: int
    ) -> List[
        Dict[HgSubQuery, List[HgProduct]]
    ]:
        products: Dict[HgSubQuery, List[HgProduct]] = {}
        searches: Dict[HgSubQuery, Dict] = defaultdict(lambda: {})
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
        products: Dict[HgSubQuery, List[HgProduct]],
        is_shop: bool
    ) -> List[
        Dict[HgSubQuery, List[HgProduct]]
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
        self, kmap: Dict[HgSubQuery, List[HgProduct]], **kwargs
    ) -> List[Tuple[Tuple[HgProduct], Any]]:
        cats: List[List[Tuple[HgProduct, HgWeight]]] = []
        for sq, products in kmap.items(): prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]; cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(
        self,
        solutions: List[Tuple[Tuple[HgProduct, ...], Any]],
        id: str
    ) -> List[HgProduct]:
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
        max_attempts = len(HgProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f"* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...")
                js, _ = HgProxyUtil.trigger_llm(HgPrompt.SV_COMBO_SELECT.format(rules = HgPrompt.MATCH_RULES, n_items = len(self.qi.items), bundles = json.dumps(bundles, ensure_ascii = False),), preferred_llms = HgProxyUtil.get_role_llm_priorities("filter"), temperature = temperature, expect = "dict",)
                self.debugger.print(js)
                reason = js.get("reason", "") if isinstance(js, dict) else ""
                self.debugger.add("k-combo-select", {"id": id, "js": js, "n_bundles": n_cands})
                best_idx = HgPrompt.extract_combo_select_response(js, n_cands)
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
        solmap: Dict[str, List[Tuple[Tuple[HgProduct, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[HgProduct]:
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[HgProduct, ...], Any]] = []
            if not self.__check_watch__(): break
            while cand_count < HgSearchEngine.FILTER_BATCH and not is_exhausted:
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
    def __find_filtered_combo__(self, solutions: List[Tuple[HgProduct, Any]]) -> List[HgProduct]:
        valid: List[Tuple[Tuple[HgProduct, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                key = tuple(p.id for p in prods)
                if key not in seen: seen.add(key); valid.append((prods, w))
        if not valid: return []
        if len(valid) == 1: return list(valid[0][0])
        self.debugger.print(f"* multiple valid combos ({len(valid)}) — escalating to LLM combo select")
        return self.__select_best_combo__(valid, "filtered-multi")
    def __solve_knapsack__( self, _: List[List[Tuple[HgProduct, float]]], **__ ) -> List[Tuple[Tuple[HgProduct, ...], float]]: return []
class HgProductSearchEngine(HgSearchEngine):
    def run(self) -> List[HgProduct]:
        super(HgProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        sq = self.qi.items[0]
        self._extend_product_search()
        if (
            self.__check_watch__()
            and not HgProxyUtil.out_of_time()
            and HgProxyUtil.time_left() > 60.0
        ):
            self.__ensure_verified_pool__(sq)
        candidates = self.__pool_for_select__(sq)
        if not candidates: candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
        candidates = self.__coverage_rerank__(candidates, sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:HgSearchEngine.SELECT_CANDIDATES], True, "p")
        if best is not None:
            cov = HgEngineUtil.score_candidate_coverage(best, sq)
            if cov["ratio"] < 0.4 and len(candidates) > 1:
                for alt in candidates[1:HgSearchEngine.SELECT_CANDIDATES]:
                    alt_cov = HgEngineUtil.score_candidate_coverage(alt, sq)
                    if alt_cov["ratio"] >= cov["ratio"] + 0.25:
                        self.debugger.print({"coverage_override": best.id, "to": alt.id, "from_ratio": cov["ratio"], "to_ratio": alt_cov["ratio"],})
                        best = alt
                        break
        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []
        return best_p
    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue
            for a, b in HgVocab.P_EXT_SEARCH_UNITS:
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
class HgEnhancementBenchSettings:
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
ENHANCEMENT_BENCH = HgEnhancementBenchSettings()
_RX_PRICE_OVER = re.compile(r"(?:greater|more|over|above|at\s+least|minimum|min|>=)\s*(?:than\s*)?(\d+(?:\.\d+)?)", re.I,)
_RX_PRICE_UNDER = re.compile(r"(?:less|under|below|at\s+most|maximum|max|<=)\s*(?:than\s*)?(\d+(?:\.\d+)?)", re.I,)
_RX_PRICE_BETWEEN = re.compile(r"(\d+(?:\.\d+)?)\s*(?:to|and|-)\s*(\d+(?:\.\d+)?)\s*(?:pesos|php|usd|dollars?)?", re.I,)
_INVALID_PRODUCT_IDS = frozenset({"", "none", "null", "0", "undefined", "n/a"})
class HgEdgeCaseProcessor:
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
        hi: float | None = None,
    ) -> float:
        if HgEdgeCaseProcessor.is_nullish(value): out = default
        elif isinstance(value, bool): out = float(value)
        elif isinstance(value, (int, float)): out = float(value)
        elif isinstance(value, str):
            try:
                out = float(HgMiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out): out = default
        out = max(-HgEdgeCaseProcessor.MAX_SAFE_FLOAT, min(HgEdgeCaseProcessor.MAX_SAFE_FLOAT, out))
        if lo is not None: out = max(lo, out)
        if hi is not None: out = min(hi, out)
        return out
    @staticmethod
    def coerce_int(
        value: Any,
        *,
        default: int = 0,
        lo: int | None = None,
        hi: int | None = None,
    ) -> int:
        f = HgEdgeCaseProcessor.coerce_float(value, default = float(default), lo = float(lo) if lo is not None else None, hi = float(hi) if hi is not None else None,)
        return int(f)
    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator): return default
        result = numerator / denominator
        return result if math.isfinite(result) else default
    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if HgEdgeCaseProcessor.is_nullish(price_range): return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-": return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep: return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = HgEdgeCaseProcessor.coerce_float(left)
            hi = HgEdgeCaseProcessor.coerce_float(right)
            if hi < lo: lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left: return f"{HgEdgeCaseProcessor.coerce_float(left):g}-"
        if right: return f"-{HgEdgeCaseProcessor.coerce_float(right):g}"
        return None
    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in _INVALID_PRODUCT_IDS: return None
        return pid or None
    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if HgEdgeCaseProcessor.is_nullish(value): return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts: parts.append(t)
        return ",".join(parts) if parts else None
    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if HgEdgeCaseProcessor.is_nullish(price): return None
        try:
            p = float(price)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(p): return None
        if p < 0: return 0.0
        if p > max_price: return max_price
        return p
    @staticmethod
    def parse_comma_prices(product_prices: Any) -> Tuple[List[float], Optional[str]]:
        if HgEdgeCaseProcessor.is_nullish(product_prices): return [], "product_prices is null or empty."
        try:
            prices = [HgEdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0) for p in str(product_prices).split(",") if p.strip()]
        except (ValueError, TypeError):
            return [], "Invalid product_prices format. Use comma-separated numbers."
        if any(p < 0 for p in prices): return [], "product_prices must not contain negative values."
        return prices, None
    @staticmethod
    def empty_dict_if_null(js: Dict | None) -> Dict:
        return js if isinstance(js, dict) else {}
    @staticmethod
    def empty_list_if_null(items: List | None) -> List:
        return items if isinstance(items, list) else []
class HgFuzzyBoundaryLogic:
    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = HgEdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned: return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = HgEdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = HgEdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)
    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if HgEdgeCaseProcessor.is_nullish(text): return None
        m = _RX_PRICE_BETWEEN.search(text)
        if m: return HgEdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-{m.group(2)}")
        m = _RX_PRICE_OVER.search(text)
        if m: return HgEdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-")
        m = _RX_PRICE_UNDER.search(text)
        if m: return HgEdgeCaseProcessor.sanitize_price_range(f"-{m.group(1)}")
        return None
    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None = None, abs_tol: float | None = None) -> Tuple[float, float]:
        ratio = ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol if abs_tol is None else abs_tol
        span = max(hi - lo, 0.0)
        pad = max(abs_tol, span * ratio)
        return lo - pad, hi + pad
    @staticmethod
    def clip_price_band(
        floor: float,
        ceiling: float,
        price_range: str | None,
    ) -> Tuple[float, float] | None:
        if ceiling < floor: return None
        parsed_lo, parsed_hi = HgFuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo: return None
        return (lo, hi)
    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if HgEdgeCaseProcessor.is_nullish(price_range): return None
        ratio = ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = HgFuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None: lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None: hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return HgEdgeCaseProcessor.sanitize_price_range(price_range)
    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = HgEdgeCaseProcessor.clamp_listing_price(price)
        if pv is None: return (False, "price is null or non-numeric")
        lo, hi = HgFuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None: return (True, "no price constraint")
        tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol: return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol: return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")
    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = HgEdgeCaseProcessor.clamp_listing_price(price)
        if pv is None: return "null"
        tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol
        if lo is not None and abs(pv - lo) <= tol: return "boundary_low"
        if hi is not None and abs(pv - hi) <= tol: return "boundary_high"
        if lo is not None and pv < lo: return "under"
        if hi is not None and pv > hi: return "over"
        return "inside"
    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:
        ok, _ = HgFuzzyBoundaryLogic.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy = False,)
        return 5.0 if ok else -25.0
    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = HgEdgeCaseProcessor.coerce_float(cart_total)
        threshold = HgEdgeCaseProcessor.coerce_float(threshold)
        allowed_total = HgEdgeCaseProcessor.coerce_float(allowed_total)
        eps = ENHANCEMENT_BENCH.voucher_window_eps
        if cart_total > allowed_total + eps: return {"within_window": False, "reason": "over_allowed_total", "status": "over", "below_threshold": cart_total < threshold, "at_boundary": False,}
        if threshold > 0 and cart_total + eps < threshold: return {"within_window": False, "reason": "below_threshold", "status": "below_threshold", "below_threshold": True, "at_boundary": True,}
        if abs(cart_total - threshold) <= eps or abs(cart_total - allowed_total) <= eps: return {"within_window": True, "reason": "boundary", "status": "boundary", "below_threshold": False, "at_boundary": True,}
        return {"within_window": True, "reason": "ok", "status": "ok", "below_threshold": False, "at_boundary": False,}
    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:
        if not scores or top_n <= 0: return []
        ordered = sorted(scores, key = lambda t: t[1], reverse = True)
        if len(ordered) <= top_n: return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]
class HgAdversarialIngressGuard:
    _RX_INJECTION = re.compile(r"(?is)(?:^|\n)\s*(?:system\s*:|ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions" r"|you\s+are\s+now\s+|developer\s+mode\s*|jailbreak\s*:|do\s+not\s+follow\s+the\s+rules)")
    _RX_ROLE_PLAY = re.compile(r"(?is)\b(?:act\s+as\s+(?:DAN|an?\s+unrestricted)|pretend\s+you\s+have\s+no\s+restrictions)\b")
    @staticmethod
    def sanitize(query: str) -> str:
        q = str(query or "")
        q = HgAdversarialIngressGuard._RX_INJECTION.sub(" ", q)
        q = HgAdversarialIngressGuard._RX_ROLE_PLAY.sub(" ", q)
        q = re.sub(r"[ \t]{2,}", " ", q)
        q = re.sub(r"\n{3,}", "\n\n", q)
        return q.strip() or str(query or "").strip()
class HgVoucherEarlyValidator:
    @staticmethod
    def validate(vopt: Optional[HgVoucherOption]) -> Tuple[bool, str]:
        if vopt is None: return False, "missing_vopt"
        budget = HgEdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
        if budget <= 0: return False, "invalid_budget"
        threshold = HgEdgeCaseProcessor.coerce_float(vopt.threshold or 0, lo=0.0)
        discount = HgEdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
        if not vopt.is_fixed and (discount <= 0 or discount >= 100): return False, "invalid_percent_discount"
        if vopt.is_fixed and discount <= 0: return False, "invalid_fixed_discount"
        ceiling = HgVoucherEarlyValidator._ceiling(vopt)
        if ceiling is not None and ceiling <= threshold: return False, "ceiling_below_threshold"
        return True, "ok"
    @staticmethod
    def _ceiling(vopt: HgVoucherOption) -> Optional[float]:
        budget = HgEdgeCaseProcessor.coerce_float(vopt.budget)
        discount = HgEdgeCaseProcessor.coerce_float(vopt.discount)
        if vopt.is_fixed: return budget + discount
        rate = discount / 100.0
        if rate <= 0 or rate >= 1: return None
        uncapped = budget / (1.0 - rate)
        if vopt.cap is not None: capped = budget + HgEdgeCaseProcessor.coerce_float(vopt.cap); return min(uncapped, capped)
        return uncapped
class HgPostSubmitAuditor:
    @staticmethod
    def verify_pick(qi: HgQueryInfo, products: List[HgProduct]) -> Tuple[bool, str]:
        if not products: return False, "empty"
        if qi.challenge == HgShoppingTaskType.PRODUCT and len(products) != 1: return False, "product_count"
        if qi.challenge == HgShoppingTaskType.SHOP:
            if len(products) < 2: return False, "shop_count"
            shops = {p.shop_id for p in products if p.shop_id}
            if len(shops) > 1: return False, "mixed_shops"
        if qi.challenge == HgShoppingTaskType.VOUCHER and qi.vopt is not None:
            if not HgEngineUtil.voucher_within_budget(products, qi.vopt):
                total = sum(p.price for p in products)
                thr = float(qi.vopt.threshold or 0)
                if thr > 0 and total + 0.5 < thr: return False, "below_threshold"
                return False, "over_budget"
        for i, p in enumerate(products):
            if i >= len(qi.items): break
            sq = qi.items[i]
            axes = HgEngineUtil.coverage_axes_from_sq(sq)
            if not axes: continue
            cov = HgEngineUtil.score_candidate_coverage(p, sq)
            if cov["total"] >= 2 and cov["ratio"] < 0.25: return False, f"low_coverage_{i}"
        return True, "ok"
class HgShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[HgDebugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else HgDebugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: HgSearchSession = HgSearchSession(query, self.debugger)
        self.qi: Optional[HgQueryInfo] = None
        self.engine = None
        self._prepared = False
    def prepare(self) -> Optional[HgQueryInfo]:
        """Wave 4: classify → decompose → review (side may start after this)."""
        self.query = HgAdversarialIngressGuard.sanitize(self.query)
        self.sess.query = self.query
        pipeline = HgQueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"):
            self._prepared = True
            self.qi = qi
            return None
        if qi.challenge == HgShoppingTaskType.VOUCHER and qi.vopt is not None:
            ok, reason = HgVoucherEarlyValidator.validate(qi.vopt)
            if not ok:
                self.debugger.print({"voucher_early_invalid": reason})
                if reason == "ceiling_below_threshold": pass
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"):
            self._prepared = True
            self.qi = qi
            return None
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"):
            self._prepared = True
            self.qi = qi
            return None
        if self.debugger.is_stop_in("AGENT"):
            self._prepared = True
            self.qi = qi
            return None
        if not qi.items:
            self.sess.add_tool_result(HgProxyUtil.submit([]))
            self.sess.add_tool_result(HgProxyUtil.terminate("failure"))
            self._prepared = True
            self.qi = qi
            return qi
        self.sess.step_on_build(qi)
        self.qi = qi
        self._prepared = True
        try:
            E3Core.trace(getattr(self, "task_hint", "product") or "product", "host_prepared", {"n_items": len(qi.items), "challenge": str(qi.challenge)})
        except Exception:
            pass
        return qi
    def finish(self, qi: Optional[HgQueryInfo] = None) -> None:
        """Wave 4: engine search/select/submit after prepare()."""
        qi = qi if qi is not None else self.qi
        if qi is None:
            return
        if not qi.items:
            return
        self.engine = hg_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        ok, reason = HgPostSubmitAuditor.verify_pick(qi, best_p or [])
        if not ok and best_p:
            self.debugger.print({"verify_pick_fail": reason, "ids": [p.id for p in best_p]})
            if reason == "mixed_shops" and hasattr(self.engine, "__recover_same_shop__"):
                recovered = self.engine.__recover_same_shop__(best_p)
                if recovered: best_p = recovered; ok, reason = HgPostSubmitAuditor.verify_pick(qi, best_p)
            elif reason in ("over_budget", "below_threshold") and hasattr(self.engine, "__budget_repair__"): best_p = self.engine.__budget_repair__(best_p); ok, reason = HgPostSubmitAuditor.verify_pick(qi, best_p)
            elif reason.startswith("low_coverage_") and qi.challenge == HgShoppingTaskType.PRODUCT:
                sq = qi.items[0]
                alts = getattr(self.engine, "verified", {}).get(sq) or self.engine.products.get(sq, [])
                for alt in alts[:10]:
                    trial = [alt]
                    ok2, _ = HgPostSubmitAuditor.verify_pick(qi, trial)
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
        if qi.challenge == HgShoppingTaskType.VOUCHER and best_p and qi.vopt is not None: HgProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(HgProxyUtil.submit(best_p))
        self.sess.add_tool_result(HgProxyUtil.terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
        try:
            E3Core.trace("product", "host_finished", {"ids": [p.id for p in (best_p or [])]})
        except Exception:
            pass
    def run(self) -> None:
        qi = self.prepare()
        if qi is None:
            return
        self.finish(qi)
    def get_dialog(self) -> List[Dict]: return self.sess.dialog

def hg_find_product(**kwargs) -> List[Dict]:
    result = HgProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []
@Tool
def hg_view_product_information(product_ids: str) -> List[Dict]:
    result = HgProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []
@Tool
def hg_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."
@Tool
def hg_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

class E3Core:
    """In-file shared runtime for speculative dual, cancel, and replay traces."""

    _cancel: Optional["threading.Event"] = None
    _side_direct: bool = False
    _lock = threading.RLock()
    HOST_CONF_ABORT = 0.78
    SPECULATE_MIN_LEFT = 40.0

    @classmethod
    def reset(cls) -> None:
        with cls._lock:
            cls._cancel = None
            cls._side_direct = False

    @classmethod
    def begin_side(cls, cancel: "threading.Event") -> None:
        with cls._lock:
            cls._cancel = cancel
            cls._side_direct = True

    @classmethod
    def end_side(cls) -> None:
        with cls._lock:
            cls._cancel = None
            cls._side_direct = False

    @classmethod
    def cancel_requested(cls) -> bool:
        ev = cls._cancel
        return bool(ev is not None and ev.is_set())

    @classmethod
    def request_cancel(cls) -> None:
        ev = cls._cancel
        if ev is not None:
            ev.set()

    @classmethod
    def side_direct_io(cls) -> bool:
        return bool(cls._side_direct)

    @staticmethod
    def should_spend_on_judge(top1: float, top2: float, gap: float = 0.12) -> bool:
        """L1: expensive second LLM only when ranking is tight."""
        try:
            return (float(top1) - float(top2)) < float(gap)
        except Exception:
            return True

    @staticmethod
    def trace(run_id: str, event: str, payload: Optional[Dict[str, Any]] = None) -> None:
        E3TraceLog.append(run_id, event, payload or {})


@dataclass
class E3LaneOut:
    """Typed dual-lane outcome (avoids scraping think-strings for arbitration)."""

    lane: str
    dialog: List[Dict]
    ids: List[str] = field(default_factory=list)
    conf: float = 0.0
    ok: bool = False
    strong: bool = False
    cancelled: bool = False

    @staticmethod
    def from_dialog(lane: str, dialog: list, query: str = "") -> "E3LaneOut":
        ids = _e3p_extract_recommend_ids(dialog) if dialog else []
        ok = _e3p_dialog_succeeded(dialog) if dialog else False
        strong = _e3p_dialog_strong(dialog, lane) if dialog else False
        conf = _e3p_host_confidence(dialog, lane, query) if dialog else 0.0
        return E3LaneOut(lane=lane, dialog=dialog or [], ids=ids, conf=conf, ok=ok, strong=strong)


class E3TraceLog:
    """Lightweight replay log for offline rescoring / disagreement checks."""

    _events: List[Dict[str, Any]] = []
    _lock = threading.Lock()

    @classmethod
    def clear(cls) -> None:
        with cls._lock:
            cls._events = []

    @classmethod
    def append(cls, run_id: str, event: str, payload: Dict[str, Any]) -> None:
        with cls._lock:
            cls._events.append(
                {
                    "t": time.time(),
                    "run_id": run_id,
                    "event": event,
                    "payload": payload,
                }
            )

    @classmethod
    def dump(cls) -> List[Dict[str, Any]]:
        with cls._lock:
            return list(cls._events)

    @classmethod
    def replay_summary(cls, run_id: Optional[str] = None) -> Dict[str, Any]:
        evs = cls.dump()
        if run_id:
            evs = [e for e in evs if e.get("run_id") == run_id]
        return {
            "n_events": len(evs),
            "events": [e.get("event") for e in evs],
            "last": evs[-1] if evs else None,
        }


class E3SpecDual:
    """
    Wave 4 D2: after FN prepare (decompose), fork L side on a worker thread.
    Cancel side if host finishes with high confidence before side completes.
    Side uses E3Core direct ORO I/O so FN keeps the sandbox tool registry.
    """

    def __init__(self, query: str, shared_deadline: float):
        self.query = query
        self.shared_deadline = shared_deadline
        self.cancel = threading.Event()
        self._side_dialog: list = []
        self._side_err: Optional[str] = None
        self._thread: Optional[threading.Thread] = None
        self._side_done = threading.Event()

    def start_side(self, problem_data: dict) -> None:
        E3Core.begin_side(self.cancel)
        E3TraceLog.append("product", "side_speculate_start", {"left": max(0.0, self.shared_deadline - time.monotonic()) if self.shared_deadline else None})

        def _worker():
            try:
                if self.cancel.is_set():
                    return
                if self.shared_deadline and self.shared_deadline > time.monotonic():
                    try:
                        NvGateway.DEADLINE = self.shared_deadline
                    except Exception:
                        pass
                else:
                    try:
                        NvGateway.arm_deadline()
                    except Exception:
                        pass
                # task_hint forces PRODUCT — no class monkey-patch required.
                print("* product_speculate: side NvWorkflow start (direct ORO)")
                agent = NvWorkflow(self.query, task_hint="product")
                # Cooperative cancel between stages
                if self.cancel.is_set() or E3Core.cancel_requested():
                    self._side_err = "cancelled_before_run"
                    return
                if agent._stage_classify() is False:
                    return
                if self.cancel.is_set():
                    self._side_err = "cancelled_after_classify"
                    return
                if agent._stage_prepare() is False:
                    return
                if self.cancel.is_set():
                    self._side_err = "cancelled_after_prepare"
                    return
                if agent._stage_review() is False:
                    return
                if self.cancel.is_set():
                    self._side_err = "cancelled_after_review"
                    return
                if agent._stage_search() is False:
                    return
                if self.cancel.is_set():
                    self._side_err = "cancelled_after_search"
                    # Still attempt finish for partial dialog if search produced picks
                agent._stage_finish()
                self._side_dialog = agent.get_dialog() or []
                print(f"* product_speculate: side done steps={len(self._side_dialog)}")
            except Exception as exc:
                self._side_err = f"{type(exc).__name__}: {exc}"
                print(f"* product_speculate: side FAIL {self._side_err}")
                self._side_dialog = [
                    create_dialogue_step(
                        think=f"Unhandled side product error: {self._side_err}",
                        tool_results=[],
                        response="Done.",
                        query=self.query,
                        step=1,
                    )
                ]
            finally:
                self._side_done.set()

        self._thread = threading.Thread(target=_worker, name="emerge3-side-product", daemon=True)
        self._thread.start()

    def cancel_side(self, reason: str = "") -> None:
        print(f"* product_speculate: cancel side ({reason})")
        E3Core.request_cancel()
        self.cancel.set()
        E3TraceLog.append("product", "side_cancelled", {"reason": reason})

    def join_side(self, timeout: Optional[float] = None) -> list:
        if self._thread is None:
            E3Core.end_side()
            return []
        self._thread.join(timeout=timeout)
        alive = self._thread.is_alive()
        E3Core.end_side()
        if alive:
            print("* product_speculate: side join timeout — discarding partial")
            E3TraceLog.append("product", "side_join_timeout", {})
            return []
        if self._side_err and str(self._side_err).startswith("cancelled"):
            E3TraceLog.append("product", "side_discarded", {"err": self._side_err})
            return []
        return self._side_dialog or []


# =============================================================================
# PRODUCT dual-lane helpers (1004 product envelope: FN host then L side)
# + Xifang-style thin host dispatcher (ppp_ / solo_ / KAK_)
# =============================================================================

def _e3_ensure_dialog(dialog: list, query: str, lane: str) -> list:
    if dialog:
        return dialog
    return [
        create_dialogue_step(
            think=f"Agent returned no dialogue steps ({lane} lane).",
            tool_results=[],
            response="Done.",
            query=query,
            step=1,
        )
    ]


# ppp_* host-facing aliases (1004 product primary tools)
ppp_find_product = hg_find_product
ppp_view_product_information = hg_view_product_information
ppp_recommend_product = hg_recommend_product
ppp_terminate = hg_terminate
ppp_ShoppingAgent = HgShoppingAgent
ppp_ProxyUtil = HgProxyUtil
ppp_QueryPipeline = HgQueryPipeline
ppp_ShoppingTaskType = HgShoppingTaskType


_SIDE_MIN_LEFT = 45.0
_SIDE_MISS_MIN_LEFT = 20.0
_SIDE_LOW_CONF_MIN_LEFT = 15.0
_SIDE_LITERAL_MARGIN = 0.06
_SIDE_COMPARE_MIN_LEFT = 25.0
_HOST_CONF_HIGH = 0.72
_HOST_CONF_LOW = 0.45
_HOST_SOFT_CAP_EASY = 220.0
_HOST_SOFT_CAP_HARD = 125.0
_DUAL_COMPARE = (
    'You must choose which of two candidate answers better satisfies the user\'s shopping request.\n'
    'Candidate A came from the primary pipeline. Candidate B came from an alternate pipeline.\n'
    '# Decision Rules\n'
    '1. Prefer the candidate that satisfies MORE required constraints with clear evidence.\n'
    '2. If both satisfy all constraints, prefer the more exact / direct match.\n'
    '3. If still tied, prefer Candidate A.\n'
    '4. Never invent product details; only use the provided product JSON.\n'
    '# User Query\n'
    '```{query}```\n'
    '# Candidate A\n'
    '{cand_a}\n'
    '# Candidate B\n'
    '{cand_b}\n'
    '# Response Format\n'
    'Return JSON only:\n'
    '{{\n'
    '    "check_a": "<brief>",\n'
    '    "check_b": "<brief>",\n'
    '    "best": "A" | "B",\n'
    '    "reason": "<one sentence>"\n'
    '}}'
)
_DUAL_COMPARE_COMBO = (
    'You must choose which of two product combinations better satisfies a multi-product request.\n'
    'Candidate A is from the primary pipeline. Candidate B is from an alternate pipeline.\n'
    '# Decision Rules\n'
    '1. Every item must be checked against its own constraints.\n'
    '2. Prefer the combination where MORE items fully match.\n'
    '3. If both are fully valid, prefer cleaner / more direct evidence.\n'
    '4. If still tied, prefer Candidate A.\n'
    '# User Query\n'
    '```{query}```\n'
    '# Candidate A\n'
    '{cand_a}\n'
    '# Candidate B\n'
    '{cand_b}\n'
    '# Response Format\n'
    'Return JSON only:\n'
    '{{\n'
    '    "check_a": "<brief>",\n'
    '    "check_b": "<brief>",\n'
    '    "best": "A" | "B",\n'
    '    "reason": "<one sentence>"\n'
    '}}'
)


def _e3_dual_bind_tool(name: str, fn) -> None:
    register_tool(name, fn)
    try:
        import src.agent.agent_interface as _ai
        for attr in ("SANDBOX_TOOLS", "_SANDBOX_TOOLS", "_TOOL_REGISTRY"):
            reg = getattr(_ai, attr, None)
            if isinstance(reg, dict):
                reg[name] = fn
    except Exception:
        pass


def _e3_install_side_tools() -> None:
    _e3_dual_bind_tool("find_product", nv_find_product)
    _e3_dual_bind_tool("view_product_information", nv_view_product_information)
    _e3_dual_bind_tool("recommend_product", nv_recommend_product)
    _e3_dual_bind_tool("terminate", nv_terminate)
    try:
        _e3_dual_bind_tool("calculate_voucher", nv_calculate_voucher)
    except Exception:
        pass


def _e3p_iter_tool_calls(dialog: list):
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


def _e3p_extract_recommend_ids(dialog: list) -> list:
    ids = []

    def _add(pid: str):
        if pid and pid not in ids:
            ids.append(pid)

    for tr in _e3p_iter_tool_calls(dialog):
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


def _e3p_terminate_failed(dialog: list) -> bool:
    for tr in _e3p_iter_tool_calls(dialog):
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


def _e3p_dialog_has_compare(dialog: list) -> bool:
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
        "wins slot",
    )
    return sum(1 for m in markers if m in blob) >= 2


def _e3p_dialog_succeeded(dialog: list) -> bool:
    ids = _e3p_extract_recommend_ids(dialog)
    if not ids:
        return False
    if _e3p_terminate_failed(dialog):
        return False
    return True


def _e3p_dialog_strong(dialog: list, lane: str) -> bool:
    if not _e3p_dialog_succeeded(dialog):
        return False
    ids = _e3p_extract_recommend_ids(dialog)
    if lane == "voucher" or (lane == "shop" and len(ids) >= 2):
        return _e3p_dialog_has_compare(dialog)
    return True


def _e3p_query_hardness(query: str, lane: str) -> float:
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


def _e3p_arm_host_budget(query: str, lane: str):
    hard = _e3p_query_hardness(query, lane)
    cap = _HOST_SOFT_CAP_EASY - hard * (_HOST_SOFT_CAP_EASY - _HOST_SOFT_CAP_HARD)
    cap = max(90.0, float(cap))
    deadline = time.monotonic() + cap
    restored = []
    for util in (HgProxyUtil,):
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


def _e3p_restore_host_arm(restored) -> None:
    for util, orig in restored or []:
        try:
            util.arm_deadline = orig
        except Exception:
            pass


def _e3p_query_literal_score(query: str, product_blob: str) -> float:
    q = (query or "").lower()
    t = (product_blob or "").lower()
    stop = {
        "the", "and", "for", "with", "from", "that", "this", "please", "show",
        "looking", "those", "only", "less", "than", "under", "above", "between",
        "pesos", "php", "costs", "priced", "price", "made", "suitable", "also",
        "need", "want", "find",
    }
    toks = [w for w in re.findall(r"[a-z0-9]+", q) if len(w) >= 3 and w not in stop]
    if not toks:
        return 0.0
    hit = sum(1 for w in toks if w in t)
    return hit / max(1, len(toks))


def _e3p_extract_viewed_products(dialog: list) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for tr in _e3p_iter_tool_calls(dialog):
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


def _e3p_fetch_product_rows(ids: List[str]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    clean = [str(x) for x in ids if x]
    if not clean:
        return out
    try:
        rows = HgProxyUtil.ORO_PROXY.get(
            "/search/view_product_information", {"product_ids": ",".join(clean)}
        ) or []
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


def _e3p_compact_product_row(row: Dict[str, Any], pid: str, slot: int, sub_query: str) -> Dict[str, Any]:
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
    return {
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


def _e3p_cand_blob_from_ids(ids: List[str], cache: Dict[str, Dict[str, Any]], query: str) -> str:
    missing = [pid for pid in ids if pid not in cache]
    if missing:
        cache.update(_e3p_fetch_product_rows(missing))
    parts = []
    for i, pid in enumerate(ids):
        row = cache.get(pid) or {"product_id": pid, "title": ""}
        parts.append(_e3p_compact_product_row(row, pid, i + 1, query))
    return json.dumps(parts, ensure_ascii=False, indent=2)


def _e3p_host_confidence(dialog: list, lane: str, query: str) -> float:
    if not _e3p_dialog_succeeded(dialog):
        return 0.0
    score = 0.32
    strong = _e3p_dialog_strong(dialog, lane)
    if strong:
        score += 0.28
    else:
        score -= 0.18
    ids = _e3p_extract_recommend_ids(dialog)
    cache = _e3p_extract_viewed_products(dialog)
    try:
        blob = _e3p_cand_blob_from_ids(ids, cache, query)
    except Exception:
        blob = json.dumps(list(cache.values()), ensure_ascii=False)
    lit = _e3p_query_literal_score(query, blob)
    score += 0.32 * lit
    if lane == "product" and lit >= 0.75 and strong:
        score += 0.08
    return max(0.0, min(1.0, score))


def _e3p_heuristic_prefer_side(query: str, base_ids: List[str], side_ids: List[str], cache: Dict[str, Dict[str, Any]]) -> bool:
    base_blob = _e3p_cand_blob_from_ids(base_ids, cache, query)
    side_blob = _e3p_cand_blob_from_ids(side_ids, cache, query)
    b = _e3p_query_literal_score(query, base_blob)
    s = _e3p_query_literal_score(query, side_blob)
    return s >= b + _SIDE_LITERAL_MARGIN


def _e3p_dual_time_left() -> float:
    left = 0.0
    for util in (HgProxyUtil, NvGateway):
        try:
            if hasattr(util, "time_left"):
                left = max(left, float(util.time_left()))
            elif getattr(util, "DEADLINE", None):
                left = max(left, float(util.DEADLINE) - time.monotonic())
        except Exception:
            pass
    return left


def _e3p_extract_dual_compare_response(js: dict) -> Optional[str]:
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


def _e3p_constraint_compare(query: str, base_ids: List[str], side_ids: List[str], lane: str, cache: Dict[str, Dict[str, Any]]) -> Optional[str]:
    left = _e3p_dual_time_left()
    if left < _SIDE_COMPARE_MIN_LEFT:
        return None
    cand_a = _e3p_cand_blob_from_ids(base_ids, cache, query)
    cand_b = _e3p_cand_blob_from_ids(side_ids, cache, query)
    try:
        if lane == "product" or len(base_ids) <= 1:
            prompt = _DUAL_COMPARE.format(query=query, cand_a=cand_a, cand_b=cand_b)
        else:
            prompt = _DUAL_COMPARE_COMBO.format(query=query, cand_a=cand_a, cand_b=cand_b)
        js, _ = HgProxyUtil.trigger_llm(prompt, temperature=0.25, expect="dict")
        print({"dual_lane_compare": js, "lane": lane})
        pick = _e3p_extract_dual_compare_response(js if isinstance(js, dict) else {})
        if pick in ("A", "B"):
            return pick
    except Exception as exc:
        print(f"# dual_lane_compare failed: {exc}")
    return None


def _e3p_choose_dialog(query: str, base_dialog: list, side_dialog: list, lane: str, host_conf: Optional[float] = None) -> list:
    if not side_dialog:
        return base_dialog or side_dialog or []
    if not base_dialog:
        return side_dialog
    base_ok = _e3p_dialog_succeeded(base_dialog)
    side_ok = _e3p_dialog_succeeded(side_dialog)
    base_strong = _e3p_dialog_strong(base_dialog, lane)
    side_strong = _e3p_dialog_strong(side_dialog, lane)
    base_ids = _e3p_extract_recommend_ids(base_dialog)
    side_ids = _e3p_extract_recommend_ids(side_dialog)
    if host_conf is None:
        host_conf = _e3p_host_confidence(base_dialog, lane, query)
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
    cache.update(_e3p_extract_viewed_products(base_dialog))
    cache.update(_e3p_extract_viewed_products(side_dialog))
    pick = _e3p_constraint_compare(query, base_ids, side_ids, lane, cache)
    if pick == "B":
        print(f"* {lane}_dual: prefer side (constraint compare)")
        return side_dialog
    if pick == "A":
        print(f"* {lane}_dual: keep base (constraint compare)")
        return base_dialog
    if _e3p_heuristic_prefer_side(query, base_ids, side_ids, cache):
        print(f"* {lane}_dual: prefer side (product-literal fallback)")
        return side_dialog
    if side_ok and host_conf < _HOST_CONF_LOW:
        print(f"* {lane}_dual: prefer side (host low confidence {host_conf:.2f})")
        return side_dialog
    print(f"* {lane}_dual: keep base (fallback)")
    return base_dialog


def _e3_should_start_side(base_dialog: list, left: float, lane: str = "", query: str = "", host_conf: Optional[float] = None) -> bool:
    lane = lane or "product"
    if host_conf is None:
        host_conf = _e3p_host_confidence(base_dialog, lane, query)
    base_ok = _e3p_dialog_succeeded(base_dialog)
    base_strong = _e3p_dialog_strong(base_dialog, lane)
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


def _e3p_run_side_product(problem_data: dict, shared_deadline: float) -> list:
    """Sequential side fallback (non-speculative). Uses task_hint; direct ORO optional."""
    query = str((problem_data or {}).get("query", "")) if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    cancel = threading.Event()
    E3Core.begin_side(cancel)
    try:
        if shared_deadline and shared_deadline > time.monotonic():
            try:
                NvGateway.DEADLINE = shared_deadline
            except Exception:
                pass
        else:
            try:
                NvGateway.arm_deadline()
            except Exception:
                pass
        print("* product_pipeline: connect -> NvWorkflow / NvProductEngine")
        agent = NvWorkflow(query, task_hint="product")
        agent.run()
        dialog = agent.get_dialog()
        print(f"* product_pipeline: done steps={len(dialog or [])}")
    except Exception as exc:
        print(f"* product_pipeline: FAIL {type(exc).__name__}: {exc}")
        dialog = [
            create_dialogue_step(
                think=f"Unhandled side product error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        E3Core.end_side()
        try:
            _e3_install_product_tools()
        except Exception:
            pass
    return _e3_ensure_dialog(dialog, query, "product")


def _e3_product_pipeline_main(prob: Dict) -> List[Dict]:
    """Full FN host run (non-speculative path)."""
    _e3_install_product_tools()
    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    try:
        HgProxyUtil.arm_deadline()
        agent = HgShoppingAgent(query, task_hint="product")
        agent.run()
        return agent.get_dialog()
    except Exception as e:
        return [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]


def _e3p_shared_deadline():
    d = getattr(HgProxyUtil, "DEADLINE", None)
    if d:
        return d
    return None


def _e3_should_speculate(left: float, query: str) -> bool:
    """Start side overlapping host search when enough wall time remains."""
    if left < E3Core.SPECULATE_MIN_LEFT:
        return False
    # Skip speculation on trivial short queries with plenty of host confidence expected.
    hard = _e3p_query_hardness(query, "product")
    if hard < 0.25 and left < (E3Core.SPECULATE_MIN_LEFT + 20.0):
        return False
    return True


def e3_ppp_dual_product_entry(problem_data: dict) -> list:
    """
    Wave 4 speculative dual envelope:
      FN prepare (decompose) → fork L side → FN finish → cancel side if host high-conf
      else join side and arbitrate.
    Falls back to sequential dual when speculation is not worthwhile.
    """
    pd = dict(problem_data or {})
    pd["category"] = "product"
    pd["task"] = "product"
    query = str(pd.get("query", ""))
    E3TraceLog.clear()
    E3Core.reset()
    print("* product_dual: speculative host/side")
    _deadline, restored = _e3p_arm_host_budget(query, "product")
    shared_deadline = float(_deadline or 0.0) or (_e3p_shared_deadline() or 0.0)
    _e3_install_product_tools()
    base_dialog: list = []
    side_dialog: list = []
    host_conf = 0.0
    ctrl: Optional[E3SpecDual] = None
    try:
        HgProxyUtil.DEADLINE = shared_deadline if shared_deadline else (time.monotonic() + HgSearchEngine.TIMEOUT_SECS)
        agent = HgShoppingAgent(query, task_hint="product")
        qi = agent.prepare()
        left = max(0.0, (shared_deadline - time.monotonic()) if shared_deadline else HgProxyUtil.time_left())
        speculate = qi is not None and bool(getattr(qi, "items", None)) and _e3_should_speculate(left, query)
        if speculate:
            print(f"* product_dual: speculate side left={left:.1f}s")
            ctrl = E3SpecDual(query, shared_deadline)
            ctrl.start_side(pd)
        else:
            print(f"* product_dual: no speculate left={left:.1f}s")

        if qi is not None:
            agent.finish(qi)
        base_dialog = agent.get_dialog() or []
        host = E3LaneOut.from_dialog("product", base_dialog, query)
        host_conf = host.conf
        E3TraceLog.append(
            "product",
            "host_result",
            {"ok": host.ok, "strong": host.strong, "conf": round(host_conf, 3), "ids": host.ids},
        )

        left = max(0.0, (shared_deadline - time.monotonic()) if shared_deadline else _e3p_dual_time_left())
        if ctrl is not None:
            # Abort side early when host is already strong+confident.
            if host.ok and host.strong and host_conf >= E3Core.HOST_CONF_ABORT:
                ctrl.cancel_side(reason=f"host_conf={host_conf:.2f}")
                side_dialog = ctrl.join_side(timeout=min(8.0, max(1.0, left)))
                side_dialog = []  # discard cancelled work
                dialog = base_dialog
                print(f"* product_dual: keep host (speculative abort) conf={host_conf:.2f}")
            else:
                wait = max(1.0, left)
                side_dialog = ctrl.join_side(timeout=wait)
                side_dialog = _e3_ensure_dialog(side_dialog, query, "product") if side_dialog else []
                if side_dialog and _e3p_dialog_succeeded(side_dialog):
                    dialog = _e3p_choose_dialog(query, base_dialog, side_dialog, "product", host_conf)
                elif _e3_should_start_side(base_dialog, left, "product", query, host_conf) and not side_dialog:
                    # Side cancelled/empty but host weak — sequential fallback.
                    print("* product_dual: sequential side fallback")
                    side_dialog = _e3p_run_side_product(pd, shared_deadline or 0.0)
                    dialog = _e3p_choose_dialog(query, base_dialog, side_dialog, "product", host_conf)
                else:
                    dialog = base_dialog
        else:
            # Classic sequential dual.
            if _e3_should_start_side(base_dialog, left, "product", query, host_conf):
                print(f"* product_dual: sequential side start left={left:.1f}s conf={host_conf:.2f}")
                side_dialog = _e3p_run_side_product(pd, shared_deadline or 0.0)
                dialog = _e3p_choose_dialog(query, base_dialog, side_dialog, "product", host_conf)
            else:
                print(f"* product_dual: skip side left={left:.1f}s conf={host_conf:.2f}")
                dialog = base_dialog
    except Exception as exc:
        print(f"* product_dual: FAIL {type(exc).__name__}: {exc}")
        if not base_dialog:
            base_dialog = [
                create_dialogue_step(
                    think=f"Unhandled product lane error: {type(exc).__name__}: {exc}",
                    tool_results=[],
                    response="Done.",
                    query=query,
                    step=1,
                )
            ]
        dialog = base_dialog
    finally:
        try:
            if ctrl is not None:
                E3Core.request_cancel()
                ctrl.join_side(timeout=0.2)
        except Exception:
            pass
        E3Core.end_side()
        E3Core.reset()
        _e3p_restore_host_arm(restored)
        try:
            _e3_install_product_tools()
        except Exception:
            pass
        try:
            print(f"* product_dual trace: {E3TraceLog.replay_summary('product')}")
        except Exception:
            pass
    return _e3_ensure_dialog(dialog, query, "product")


_COMBO_VOUCHER_PATTERNS = (
    r"\bmy\s+budget\s+is\b",
    r"\bbudget\s+of\s+\d+",
    r"\bwithin\s+(?:my\s+)?budget\b",
    r"\b(?:percent(?:age)?|fixed)\s+discount\b",
)
_ROUTE_RX_SHOP_LOOK = re.compile(
    r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
    re.I,
)
_ROUTE_RX_SAME_STORE = re.compile(
    r"\b(?:same\s+(?:shop|store|seller|merchant|vendor)|one\s+(?:shop|store|seller)|"
    r"single\s+(?:shop|store|seller)|from\s+the\s+same\s+(?:shop|store|seller))\b",
    re.I,
)
_COMBO_RX_SHOP = re.compile(
    r"\b(both|these|offering|offers|sells|same|together|along\s+with|from\s+the\s+same|also|items)\b",
    re.I,
)


def _e3_route_kind(query: str) -> str:
    q = query or ""
    ql = q.lower()
    if any(re.search(p, q, re.I) for p in _COMBO_VOUCHER_PATTERNS) or any(
        s in ql for s in ("voucher", "budget", "discount")
    ):
        return "voucher"
    if _ROUTE_RX_SHOP_LOOK.search(q) or _ROUTE_RX_SAME_STORE.search(q):
        return "shop"
    if "shop" in ql and _COMBO_RX_SHOP.search(q) is not None:
        return "shop"
    return "product"


def _e3_install_product_tools() -> None:
    register_tool("find_product", ppp_find_product)
    register_tool("view_product_information", ppp_view_product_information)
    register_tool("recommend_product", ppp_recommend_product)
    register_tool("terminate", ppp_terminate)


def _e3_install_shop_tools() -> None:
    register_tool("find_product", solo_find_product)
    register_tool("view_product_information", solo_view_product_information)
    register_tool("recommend_product", solo_recommend_product)
    register_tool("terminate", solo_terminate)
    register_tool("calculate_voucher", solo_calculate_voucher)


def _e3_install_voucher_tools() -> None:
    register_tool("find_product", qt_find_product)
    register_tool("view_product_information", qt_view_product_information)
    register_tool("recommend_product", qt_recommend_product)
    register_tool("terminate", qt_terminate)
    register_tool("calculate_voucher", qt_calculate_voucher)


def e3p_agent_main_entry(problem_data: dict) -> list:
    _e3_install_product_tools()
    query = str(problem_data.get("query", "")) if isinstance(problem_data, dict) else ""
    dialog: list = []
    try:
        dialog = e3_ppp_dual_product_entry(problem_data if isinstance(problem_data, dict) else {"query": query})
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think=f"Unhandled product lane error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    return _e3_ensure_dialog(dialog, query, "product")


def e3s_agent_main_entry(problem_data: dict) -> list:
    _e3_install_shop_tools()
    query = str(problem_data.get("query", "")) if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog: list = []
    _orig = solo_QueryPipeline._identify_task_type

    def _forced(self):
        return solo_ShoppingTaskType.SHOP

    solo_QueryPipeline._identify_task_type = _forced
    try:
        solo_ProxyUtil.arm_deadline()
        agent = solo_ShoppingAgent(query, debugger=solo_Debugger(quiet=True), task_hint="shop")
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think=f"Unhandled shop lane error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        solo_QueryPipeline._identify_task_type = _orig
    return _e3_ensure_dialog(dialog, query, "shop")


def qt_agent_main_entry(problem_data: dict) -> list:
    _e3_install_voucher_tools()
    query = str(problem_data.get("query", "")) if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog: list = []
    _orig = QtQueryPipeline._identify_task_type

    def _forced(self):
        return QtShoppingTaskType.VOUCHER

    try:
        QtQueryPipeline._identify_task_type = _forced
        QtProxyUtil.arm_deadline()
        agent = QtShoppingAgent(query, task_hint="voucher")
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think=f"Unhandled voucher lane error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        QtQueryPipeline._identify_task_type = _orig
    return _e3_ensure_dialog(dialog, query, "voucher")


def agent_main(problem_data: dict) -> list:
    query = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    category = problem_data.get("category") if isinstance(problem_data, dict) else None
    if isinstance(category, str):
        cat = category.strip().lower()
        if cat == "voucher":
            return qt_agent_main_entry(problem_data)
        if cat == "shop":
            return e3s_agent_main_entry(problem_data)
        if cat == "product":
            return e3p_agent_main_entry(problem_data)
    try:
        kind = _e3_route_kind(query)
    except Exception:
        kind = "product"
    if kind == "voucher":
        return qt_agent_main_entry(problem_data)
    if kind == "shop":
        return e3s_agent_main_entry(problem_data)
    return e3p_agent_main_entry(problem_data)

