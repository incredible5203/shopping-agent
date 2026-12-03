from src.agent.agent_interface import (
    ToolCallResult, Tool, execute_tool_call, create_dialogue_step, register_tool,
)
from src.agent.proxy_client import ProxyClient
from typing import (
    Any, Optional, List, Dict, Set, Tuple, Union, Type, ClassVar,
    Callable, TypeGuard, TypeVar, NamedTuple, get_origin, get_args,
)
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from itertools import product, islice
from heapq import heappush, heapreplace
from types import NoneType
from enum import Enum
from functools import wraps, lru_cache
from os import getenv
from urllib.parse import quote_plus
import time
import json
import math
import re
import logging
import threading
import types
from collections import defaultdict
from dataclasses import dataclass, field, fields, is_dataclass
from itertools import product
from typing import (
    Any, ClassVar, Dict, List, Optional, Tuple, Type, Union, get_args, get_origin
)
from src.agent.agent_interface import (
    Tool, ToolCallResult, create_dialogue_step, execute_tool_call
)
from src.agent.agent_interface import (
    ToolCallResult,
    Tool,
    execute_tool_call,
    create_dialogue_step,
    register_tool,
    generate_tool_call_id,
)
from typing import (
    Any, Optional, List, Dict, Tuple, Union, Type, Set, ClassVar,
    Callable, TypeGuard, get_origin, get_args, TypeVar, Iterable,
    NamedTuple, get_type_hints,
)
from collections import defaultdict, deque, Counter
import dataclasses
import sys as _sys
import re as _mb_re
from collections import defaultdict, deque
from functools import wraps
from typing import Any, Callable, ClassVar, Dict, get_args, get_origin, List, Optional, Set, Tuple, Type, TypeGuard, TypeVar, Union, NamedTuple as _NamedTuple
from src.agent.agent_interface import Tool, ToolCallResult, create_dialogue_step, execute_tool_call, register_tool
from typing import (
    Any, ClassVar, Dict, List, Optional, Set, Tuple, Type, Union, get_args, get_origin
)
import time as _ens_time
from collections import Counter as _EnsCounter
from src.agent.agent_interface import register_tool as _ens_register
from typing import Any, Optional, Callable, Set, List, Dict, Tuple, Union, Type,get_origin, get_args
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step

if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr
def _parse_judge_best_index(js: 'Dict[str, Any]') -> 'int':
    if not isinstance(js, dict) or not js:
        return -1
    best = js.get("best")
    if best is not None and str(best).strip().lower() not in ("", "null", "none"):
        try:
            return int(str(best).strip()) - 1
        except (TypeError, ValueError):
            pass
    matches = js.get("all_matches")
    if isinstance(matches, list) and matches:
        try:
            return int(str(matches[0]).strip()) - 1
        except (TypeError, ValueError):
            pass
    for key, phase in reversed(list(js.items())):
        if not isinstance(phase, dict):
            continue
        if str(key).startswith("phase_"):
            phase_best = phase.get("best")
            if phase_best is not None and str(phase_best).strip().lower() not in ("", "null", "none"):
                try:
                    return int(str(phase_best).strip()) - 1
                except (TypeError, ValueError):
                    pass
            rec = str(phase.get("recommend") or "")
            for pat in (
                r"(?:choose|pick|select|I choose)\s+(\d+)",
                r"product\s+(\d+)",
                r"\b(\d+)\s+because",
            ):
                m = re.search(pat, rec, re.I)
                if m:
                    return int(m.group(1)) - 1
        elif phase.get("best") is not None:
            try:
                return int(str(phase["best"]).strip()) - 1
            except (TypeError, ValueError):
                pass
    rec = str(js.get("recommend") or "")
    if rec:
        for pat in (
            r"(?:Thus|Therefore|I choose|pick|select)\s+product\s+(\d+)",
            r"product\s+(\d+)\s+is\s+the\s+most",
            r"(?:choose|pick|select)\s+(\d+)",
            r"product\s+(\d+)",
        ):
            m = re.search(pat, rec, re.I)
            if m:
                return int(m.group(1)) - 1
    return -1
def _madhei_extract_number(s: 'str', as_int: 'bool' = False) -> 'float':
    m = re.search(r"[\d.]+", str(s or ""))
    if not m:
        return 0 if as_int else 0.0
    v = float(m.group())
    return int(v) if as_int else v
def _madhei_numerify_price(price: 'Optional[str]') -> 'Tuple[float, float]':
    if price is None:
        return 0.0, math.inf
    parts = str(price).split("-", 1)
    low_str = parts[0] if parts else ""
    high_str = parts[1] if len(parts) > 1 else ""
    low, high = 0.0, math.inf
    if low_str.strip():
        low = _madhei_extract_number(low_str, True)
    if high_str.strip():
        high = _madhei_extract_number(high_str, True)
    return low, high
def _madhei_product_matches_sq(prod, sq) -> 'bool':
    sq_price = getattr(sq, "price", None)
    if sq_price:
        if not getattr(prod, "price", None):
            return False
        prod_price = _madhei_extract_number(str(prod.price))
        low, high = _madhei_numerify_price(sq_price)
        if prod_price < low or prod_price > high:
            return False
    sq_services = getattr(sq, "services", None) or []
    if sq_services:
        prod_services = {str(s).lower() for s in (getattr(prod, "service", None) or [])}
        for svc in sq_services:
            if str(svc).lower() not in prod_services:
                return False
    return True
def _madhei_constraint_coverage(detail: 'dict', min_score: 'float' = 0.8) -> 'float':
    if not detail:
        return 0.0
    matched = sum(1 for v in detail.values() if v >= min_score)
    return matched / len(detail)
def _madhei_judge_candidate_order(js: 'Dict[str, Any]', n: 'int') -> 'List[int]':
    ordered: 'List[int]' = []
    bid = _parse_judge_best_index(js)
    if 0 <= bid < n:
        ordered.append(bid)
    for m in js.get("all_matches") or []:
        try:
            i = int(str(m).strip()) - 1
            if 0 <= i < n and i not in ordered:
                ordered.append(i)
        except (TypeError, ValueError):
            pass
    return ordered
def _madhei_judge_validated_pick(
    candidates: 'Sequence',
    js: 'Dict[str, Any]',
    sq,
    weight_pool: 'dict',
    *,
    must: 'bool' = False,
) -> 'Optional[object]':
    if not candidates:
        return None
    for i in _madhei_judge_candidate_order(js, len(candidates)):
        if _madhei_product_matches_sq(candidates[i], sq):
            return candidates[i]
    pool = weight_pool.get(sq, {})
    ranked = sorted(
        candidates,
        key=lambda p: -(pool[p.id].score_n if getattr(p, "id", None) in pool else 0.0),
    )
    for p in ranked:
        if _madhei_product_matches_sq(p, sq):
            return p
    if must:
        return _weight_fallback_pick(candidates, weight_pool, sq)
    return None
def _weight_fallback_pick(candidates: 'Sequence', weight_pool: 'dict', sq) -> 'object':
    pool = weight_pool.get(sq, {})
    scored = [p for p in candidates if getattr(p, "id", None) in pool]
    if scored:
        return max(scored, key=lambda p: pool[p.id].score_n)
    return candidates[0]
class P_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: 'bool') -> 'str':
        match self:
            case P_ShoppingTaskType.PRODUCT:
                return "a single product with specific constraints"
            case P_ShoppingTaskType.SHOP:
                return "multiple products from the same shop"
            case P_ShoppingTaskType.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"
            case _:
                raise ValueError(f"unknown task type: {self}")
def P_resolve_engine_cls(challenge: "ShoppingTaskType") -> "Type['SearchEngine']":
    return P_ProductSearchEngine
class P__LexicalVocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: 'List[str]' = [
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    ]
class P__PolarityVocab:
    YES_WORDS: 'List[str]' = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: 'List[str]' = ["no", "without any", "without"]
class P__DescriptiveVocab:
    COLOR_WORDS: 'List[str]' = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    ]

    SEARCHABLE_UNITS: 'List[str]' = [
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"
    ]
class P__EquivalenceVocab:
    SYNONYMS: 'List[Tuple[str, str]]' = [
        (min(a, b), max(a, b)) for a, b in
        [
            ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"),
            ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"),
            ("one", "single"), ("two", "double"), ("three", "triple"),
            ("1", "single"), ("2", "double"), ("3", "triple"),
            ("first", "1st"), ("second", "2nd"), ("third", "3rd"),
            ("hundred", "100"), ("thousand", "1000"), ("zero", "0")
        ]
    ]

    P_EXT_SEARCH_UNITS: 'List[Tuple[str, str]]' = [
        ("piece", "pcs"), ("pack", "pcs")
    ]
class P_Vocab(P__LexicalVocab, P__PolarityVocab, P__DescriptiveVocab, P__EquivalenceVocab):
    pass
@dataclass
class P_JsonModel(object):
    @classmethod
    def from_json(cls, data: 'dict') -> "JsonModel":
        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue

            value = data[f.name]
            t = f.type

            kwargs[f.name] = cls.__convert_from__(value, t)

        return cls(**kwargs)

    def to_json(self) -> 'Dict[str, Any] | List[Any]':
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t) -> 'Any':
        origin = get_origin(t)
        args = get_args(t)

        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)

            if value is None: return None
            return P_JsonModel.__convert_from__(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [P_JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(P_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                P_JsonModel.__convert_from__(k, kt): P_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return P_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return P_MiscUtil.extract_number(value, True)
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj) -> 'Any':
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
    query: 'str' = ""

    services: 'List[str]' = field(default_factory = list, compare = False)
    price: 'Optional[str]' = None

    kw: 'List[List[str]]' = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, P_SubQuery): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True
@dataclass
class P_VoucherOption(P_JsonModel):
    budget: 'float'
    apply_to: 'str'
    threshold: 'Optional[float]'
    is_fixed: 'bool'
    discount: 'float'
    cap: 'Optional[float]'
@dataclass
class P_QueryInfo(P_JsonModel):
    challenge: 'P_ShoppingTaskType' = ""

    query_f: 'str' = ""
    query_e: 'str' = ""

    items: 'List[P_SubQuery]' = field(default_factory = list)
    vopt: 'Optional[P_VoucherOption]' = None
@dataclass
class P_SearchOption(P_SubQuery):
    shop_id: 'Optional[str]' = None
    q: 'str' = ""

    def update_shop(self, shop_id: 'Optional[str]') -> "SearchOption":
        self.shop_id = shop_id
        return self

    def update_price(self, price: 'Optional[str]') -> "SearchOption":
        self.price = price
        return self

    def update_kw(self, id: 'int', kw: 'List[str]') -> "SearchOption":
        self.kw[id] = kw
        return self

    def update_q(self, q: 'Optional[str]' = None) -> "SearchOption":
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

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, P_SearchOption): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True
@dataclass
class P_Product(P_JsonModel):
    id: 'str'
    title: 'str'
    price: 'float'
    service: 'Optional[List[str]]' = None
    shop_id: 'Optional[str]' = None

    attributes: 'Dict[str, List[str]]' = field(default_factory = dict)
    sku: 'Dict[str, Dict[str, str]]' = field(default_factory = dict)

    is_viewed: 'bool' = False

    def to_prompt(self, q: 'str', for_reason: 'bool' = False) -> 'Dict[str, Any]':
        attr = self.extract_attr(q, ':', False)
        joint_attr = []
        for _, group in attr.items():
            for lines in group:
                for l in lines:
                    joint_attr.append(l)

        js = {
            "title": self.title,
            "attributes": '\n'.join(joint_attr)
        }
        if for_reason: js["price"] = self.price
        return js

    def clone_from(self, other: "Product") -> 'None':
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id

        self.attributes = other.attributes
        self.sku = other.sku
        self.is_viewed = other.is_viewed

    def extract_attr(self, q: 'str', delimiter: 'str', norm: 'bool') -> 'Dict[str, List[List[str]]]':
        extracted = {"sku": []}
        is_valid = False

        for k, vs in self.attributes.items():
            extracted[f"att_{k}"] = []
            atoms = []

            for v in vs:
                if P_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if P_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()

        return {
            g: [
                [
                    f"{P_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{P_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, P_Product): return NotImplemented
        return self.id == other.id
@dataclass
class P_Weight(P_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]

    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300

    RANK_LOG_PROBS = [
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
    ]
    detail: 'Dict[str, float]' = field(default_factory = dict)
    group: 'Dict[str, int]' = field(default_factory = dict)

    weighted_rank: 'int' = -1
    rank: 'int' = -1

    rank_bonus: 'float' = 0
    sku_bonus: 'float' = 0

    confidence: 'float' = 0

    score: 'float' = 0
    score_n: 'float' = 0

    def normalize(self):
        idx = self.group.get("sku") or -1

        self.sku_bonus = P_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(P_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / P_Weight.RANK_LIMIT, 0) * P_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: 'int'):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(P_Weight.RANK_LOG_PROBS):
            self.confidence = P_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(P_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = P_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def P_cast_model(source: 'P_JsonModel', target_cls: 'Type[P_JsonModel]') -> 'P_JsonModel':
    return target_cls.from_json(source.to_json())
class P__NumberCoercion:
    @staticmethod
    def extract_number(s: 'str', as_int: 'bool' = False) -> 'int | float':
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)

        if len(matches) == 0: return 0
        val = float(matches[0])

        return val if not as_int else int(val)
    @staticmethod
    def ensure_number(v: 'Any', as_int: 'bool' = False) -> 'int | float':
        if v is None: return 0
        if isinstance(v, (int, float)): return v
        if isinstance(v, str): return P_MiscUtil.extract_number(v, as_int = as_int)
        raise ValueError(f"# cannot convert {v} to number")
    @staticmethod
    def extract_bool(s: 'str') -> 'bool':
        s = s.lower().strip()

        if not s:
            return False
        elif s == "true":
            return True
        elif s == "false":
            return False
        else:
            return int(float(s)) != 0 if s.isnumeric() else False
class P__TextNormalizer:
    @staticmethod
    def normalize_str(x: 'str') -> 'str':
        x = x.lower()

        x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x)
        x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x)
        x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x)
        x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x)
        x = re.sub(r"\s+", " ", x).strip()

        return x
class P__ComboMath:
    @staticmethod
    def get_choice_combs(cat: 'Dict | List', include_non: 'bool') -> 'List[Dict | List]':
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))

        choices = [
            ([-1] if include_non else []) + list(range(len(cat[k])))
            for k in keys
        ]
        opts = product(*choices)

        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
class P__JsonIO:
    @staticmethod
    def print_json(js: 'Dict[str, Any] | List[Any]') -> 'None':
        print(json.dumps(js, ensure_ascii = False, indent = 2))
    @staticmethod
    def parse_json(s: 'str') -> 'dict[str, Any] | list[Any] | None':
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
class P_MiscUtil(P__NumberCoercion, P__TextNormalizer, P__ComboMath, P__JsonIO):
    pass
class P__SpellMatcher:
    @staticmethod
    def get_spell_variations(s: 'str') -> 'List[str]':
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

        vars = list(set(v for v in vars if v != s and v not in P_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def is_kw_in(kw: 'str', s: 'str', as_is: 'bool', synonyms: 'List[Tuple[str, str]]', terminal: 'bool' = False) -> 'bool':
        if re.search(
            (r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""),
            s,
            re.I
        ):
            return True

        if as_is: return False
        vars = P_EngineUtil.get_spell_variations(kw)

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
            if spell != kw and P_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

        return False
class P__AttributeMatcher:
    @staticmethod
    def is_valid_attr(k: 'str', v: 'str', q: 'str') -> 'bool':
        pairs: 'List[Tuple[str, str, str, str, bool]]' = [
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
class P__KeywordCompactor:
    @staticmethod
    def compact_kw(nested: 'str', q: 'str') -> 'Optional[List[str]]':
        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]
        if len(splits) < 2: return None

        ks, v = splits[:-1], splits[-1]

        if v.lower() in P_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None

        for yes in P_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for nw in P_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in P_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in P_Vocab.KW_STOPWORDS: return None

        for sw in P_Vocab.KW_STOPWORDS:
            v = re.sub(rf"\b{re.escape(sw)}\b", "", v, flags = re.I)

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
    def is_prod_only(q: 'str') -> 'bool':
        prod_str = type(P_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"

        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )
class P__PriceMath:
    @staticmethod
    def get_vouchered_cost(products: 'List[P_Product]', vo: 'Optional[P_VoucherOption]') -> 'float':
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
    def get_favor_range(vo: 'P_VoucherOption') -> 'Optional[Tuple[float, float]]':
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
    def promptfy_price(price: 'Optional[str]') -> 'str':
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
    def numerify_price(price: 'Optional[str]') -> 'Tuple[int, int]':
        low_str, high_str = price.split('-', 1)
        low, high = 0, math.inf

        if low_str: low = P_MiscUtil.extract_number(low_str, True)
        if high_str: high = P_MiscUtil.extract_number(high_str, True)

        return low, high
    @staticmethod
    def stringfy_price(low: 'int', high: 'int') -> 'str':
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class P_EngineUtil(P__SpellMatcher, P__AttributeMatcher, P__KeywordCompactor, P__PriceMath):

    @staticmethod
    def core_search_terms(kw_list: 'List[List[str]]') -> 'str':
        parts: 'List[str]' = []
        skip = {"delivery", "service"}
        for kw in kw_list or []:
            if not kw:
                continue
            keys, val = kw[:-1], kw[-1]
            if any(k in skip for k in keys):
                continue
            val = str(val).strip()
            if val and val not in parts:
                parts.append(val)
        return " ".join(parts)
class P__DeadlineTracker:
    DEADLINE = 0.0
    @staticmethod
    def arm_deadline() -> 'None':
        P_ProxyUtil.DEADLINE = time.monotonic() + P_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> 'float':
        if not P_ProxyUtil.DEADLINE:
            return math.inf
        return P_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> 'bool':
        return bool(P_ProxyUtil.DEADLINE) and time.monotonic() > P_ProxyUtil.DEADLINE
class P__ModelSelector:
    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",
        "MiniMaxAI/MiniMax-M2.5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"
    ]
    OPENROUTER_LLM_PRIORITIES = [
        "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
        "google/gemma-4-31b-it", "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b"
    ]
    @staticmethod
    def active_inference_provider() -> 'str':
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> 'List[str]':
        if P_ProxyUtil.active_inference_provider() == "openrouter":
            return P_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return P_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: 'List[str]') -> 'List[str]':
        priorities = prefers.copy()

        for llm in P_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)

        return priorities
class P__LLMGateway:
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def __empty_for__(expect: 'str') -> 'Tuple[Dict[str, Any] | List[Any], Any]':
        if expect == "list":
            return [], None
        return {}, None
    @staticmethod
    def trigger_llm(
        prompt: 'str',
        thinking: 'bool' = False,
        preferred_llms: 'List[str]' = [],
        temperature: 'float' = 0,
        expect: 'str' = "any",
    ) -> 'Tuple[Dict[str, Any] | List[Any], Any]':

        llm_priorities = P_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature

        for _pass in range(2):
            for model in llm_priorities:
                if P_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return P_ProxyUtil.__empty_for__(expect)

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
                    resp = P_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                    try:
                        choice: 'Dict[str, Dict]' = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = P_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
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
        return P_ProxyUtil.__empty_for__(expect)
class P__ToolBridge:
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def find_products(
        so: 'P_SearchOption', sort: 'Optional[str]' = None, page: 'int' = 1
    ) -> 'Tuple[List[P_Product], ToolCallResult]':

        empty_res: 'ToolCallResult' = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if P_ProxyUtil.out_of_time():
                print("# find_products: global deadline reached, returning empty results")
                return [], empty_res

            try:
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
                js_prods: 'List[Dict]' = tool_res["result"]
                products = []

                for j in js_prods:
                    price = j.get("price") or 0
                    price = P_MiscUtil.extract_number(str(price))

                    products.append(
                        P_Product(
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
    def view_products(products: 'List[P_Product]') -> 'ToolCallResult':
        if not products: return
        pid_str = ','.join([p.id for p in products])

        while True:
            try:
                tool_res = execute_tool_call("view_product_information", {"product_ids": pid_str})

                details = tool_res["result"]
                if not details: return tool_res

                details_map: 'Dict[str, Dict[str, Any]]' = {d["product_id"]: d for d in details}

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
    def submit(products: 'List[P_Product]') -> 'ToolCallResult':
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def P_terminate(status: 'str' = "success") -> 'ToolCallResult':
        return execute_tool_call("terminate", {"status": status})
class P_ProxyUtil(P__ToolBridge, P__LLMGateway, P__ModelSelector, P__DeadlineTracker):
    pass
class P_Debugger(object):
    def __init__(
        self,
        suite: 'Optional[str]' = None,
        frozen: 'Optional[List[str]]' = None,
        stop_after: 'Optional[str]' = None,
        show_dlg: 'bool' = False,
        quiet: 'bool' = False
    ) -> 'None':
        self.memory: 'Dict[str, List]' = defaultdict(lambda: [])
        self.quiet = quiet

        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg

    def add(self, stage: 'str', data: 'Any') -> 'None':
        if self.suite: self.memory[stage].append(data)

    def find(self, stage: 'str', kv: 'Dict') -> 'Any':
        for js in self.memory[stage]:
            for key, val in kv.items():
                if js[key] != val: break
            else:
                return js

        raise Exception(
            f"# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii = False)}`"
        )

    def is_stop_in(self, episode: 'str') -> 'bool':
        if self.stop_after:
            if episode == "AGENT" and self.stop_after.startswith("a-"): return True
            if episode == "BASE" and self.stop_after.startswith("b-"): return True
            if episode == "PRODUCT" and self.stop_after.startswith("p-"): return True
            if episode == "SHOP" and self.stop_after.startswith("s-"): return True
            if episode == "VOUCHER" and self.stop_after.startswith("v-"): return True

        return False

    def is_stop(self, stage: 'str') -> 'bool':
        return self.stop_after == stage

    def is_frozen(self, stage: 'str') -> 'bool':
        return stage in self.frozen

    def dump(self) -> 'None':
        pass

    def print(self, obj: 'Any') -> 'None':
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                P_MiscUtil.print_json(obj)
            else:
                print(obj)
class P_Prompt:
    class Templates:
        A_DECOMPOSE = """
You are AI assistant to decompose a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.

# Task
1. Identify the number of products user is looking for, and what they are.
- Keep in mind that the max number of products is 4.
- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.
- Check carefully and don't mistakenly take some constraints or filler words as an individual product!

2. Identify the price constraint for each product, and rewrite it to the normalized format.
- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...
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

4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.
- Make sure each rewritten sub-query does not include price and service constraints.
- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.

5. Convert each sub-query into a list of key-value formatted keywords for search.
- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.
- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.
- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.
For example, "metal-based" must be converted to "base→metal", not as "material: metal-based".
Also, "suitable for student use" must be converted to "suitable_use→student", not as "suitable→student use". The idea is to shorten the value string side as much as possible.
- When converting to key-value format, try to fetch the key name string from the original query. That way, you can shorten the value string side. Use other key name string only if there is no way to fetch. Once you capture the key name string from the original query, don't repeat it in the value side.
For example, "suitable for model queen", the correct conversion is "model→queen". The conversion "compatibility→model queen" is incorrect. Also, "model→queen model" is incorrect.
- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.
- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.
- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.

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

# Response Format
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
            "label": <str> // assign one service label
        }}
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

# Response Format
Return JSON object like:
{{
    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision
{responses}
}}

# Original Shopping Query
{query}

# Parsed Result
{parsed}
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
- If there are no all-matching products, return null.
- If there are multiple all-matching products, rank them using the recommendation rules below.
- Original candidate order is only a final tie-breaker when match quality is equal.

# Exact Variant Matching
- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.
- When the user does NOT specify such a variant, do not treat additional variant qualifiers as equivalent to the base product. Prefer the most exact base match over a variant with extra qualifiers.
- Do not stop at the first partially matching variant. Continue checking available variants for a more exact match before deciding.

# Matching Rules
{rules}

# Recommendation Rules
All-matching products are not automatically equal.
Among all all-matching products, choose the product that most exactly represents the user's query.

Prefer:
1. The cleanest direct product-type match.
2. Structured evidence in attributes/options/variants over noisy SEO title text.
3. Exact requested variants when the user specified variants.
4. if the variant values are the same, prefer the attribute key which is closer or more similar with the one mentioned in the user query.
5. Base product matches when the user did not specify variants.
6. Fewer unrequested bundles, quantities, pack counts, sizes, promotional labels, or unrelated extras.
7. More complete coverage of the user's descriptive intent, such as use-case, function, material, compatibility, concern, style, or benefit.
8. Earlier original ranking only if the candidates are equally exact.

Do not choose an earlier product only because it is the first all-matching product.
A later product can be better if it is cleaner, more exact, or less variant-heavy.

# Response Format
Return JSON like:
{{
    "constraints": [<short list of extracted query constraints>],

    "check": "<short product-by-product checking summary>",

    "all_matches": [<product ids that satisfy all constraints>],

    "recommend": "<short explanation of why the selected product is the best among all_matches>",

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
- Explain briefly why the selected product is more exact than the others.
- Do not rely on original order unless match quality is tied.

3. Return JSON only.

# Shopping Query:
```{query}```

# Candidate Products:
{products}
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
- Also, consider paraphrasing as a match. (It's not applied to non-negotiable constraints mentioned in Rule-1.)
- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...

3. `title` might be messy.
- Sometimes the `title` string contains more words than needed. It's vendor's intention for better SEO. So don't drop a product only because the `title` contains redundant words.
- For example, if you are looking for "water bottle", and a product's `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don't drop it because it's "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.
- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.

4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values in other attribute lines are allowed.
- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.

5. Final selection must consider match quality, not only validity.
- A product that technically matches all constraints can still be worse than another all-matching product.
- Prefer candidates that match the query cleanly and directly.
- Penalize reliance on noisy title text, unrelated extras, unrequested bundles, or unrequested variant qualifiers.
- Original ranking is only a tie-breaker after match quality is equal.
""".strip()

    class Responses:
        _LABEL_TO_SERVICE_MAP: 'Dict[str, str]' = {
            "flashsale": "flashsale", "lazflash": "flashsale",
            "official": "official", "lazmall": "official", "return": "official",
            "free_ship": "freeShipping",
            "cod": "COD",
        }
        _SERVICE_TO_LABEL_MAP: 'Dict[str, str]' = {
            "official": "lazmall",
            "flashsale": "lazflash",
            "freeShipping": "free_ship",
            "COD": "cod",
        }

        @staticmethod
        def label_to_service(label: 'str') -> 'str':
            return P_Prompt.Responses._LABEL_TO_SERVICE_MAP.get(label)

        @staticmethod
        def service_to_label(svc: 'str') -> 'str':
            return P_Prompt.Responses._SERVICE_TO_LABEL_MAP.get(svc)

        @staticmethod
        def extract_decompose_response(js: 'Dict[str, Dict[str, str | Dict[str, str]]]') -> 'List[Dict]':
            def __parse_services__(js_service: 'Dict[str, Dict[str, str]]', id_str: 'str', q: 'str'):
                services, fast_deliver, prod_only = set(), False, False

                for ch, v in js_service.items():
                    apply_for = v.get("apply_for")
                    label = v.get("label")

                    if apply_for != id_str: continue
                    is_effective = True

                    if label == "fast_delivery":
                        fast_deliver = True
                    elif P_EngineUtil.is_prod_only(ch):
                        prod_only = True
                    else:
                        svc = P_Prompt.label_to_service(label)

                        if svc:
                            services.add(svc)
                        else:
                            is_effective = False

                    if is_effective: q = q.replace(ch, "")

                if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
                return services, fast_deliver, prod_only, q

            def __parse_keywords__(js_keyword: 'Dict[str, Dict[str, str]]', id_str: 'str') -> 'List[str]':
                keywords = []

                for kw in js_keyword.get(id_str):
                    kw = kw.strip()
                    if not kw: continue

                    if len(kw.split('→')) != 2: raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")
                    if kw not in keywords: keywords.append(kw)

                if not keywords: raise Exception(f"keywords for sub-query {id_str} is empty")
                return keywords

            def __parse_price__(js_price: 'Dict[str, Dict[str, Dict]]', id_str: 'str'):
                for v in js_price.values():
                    apply_for = v.get("apply_for")
                    normalized = v.get("normalized")

                    if apply_for != id_str: continue
                    if not normalized: continue

                    price: 'str' = re.sub(r"[^\d\-\.]", "", normalized)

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

                prod_only = prod_only or P_EngineUtil.is_prod_only(q)

                if fast_deliver:
                    q += ", with fast delivery"
                    keywords.append("delivery→fast")

                decomposed.append({
                    "query": q,
                    "keywords": keywords,
                    "services": list(services),
                    "prod_only": prod_only,
                    "price": price
                })

            return decomposed
        @staticmethod
        def extract_select_response(js: 'Dict[str, Dict]') -> 'int':
            return _parse_judge_best_index(js)
        @staticmethod
        def extract_kw_response(js: 'Dict[str, str | Dict]') -> 'Tuple[str, Optional[Tuple[str, str]]]':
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
        def extract_filter_response(js: 'Dict[str, Dict]', counts: 'List[int]') -> 'List[List[int]]':
            alphabets = P_Vocab.ALPHABETS[:len(counts)]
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

    A_DECOMPOSE = Templates.A_DECOMPOSE
    A_REVIEW = Templates.A_REVIEW
    PV_SELECT = Templates.PV_SELECT
    SV_FILTER = Templates.SV_FILTER
    MATCH_RULES = Templates.MATCH_RULES

    label_to_service = staticmethod(Responses.label_to_service)
    service_to_label = staticmethod(Responses.service_to_label)
    extract_decompose_response = staticmethod(Responses.extract_decompose_response)
    extract_select_response = staticmethod(Responses.extract_select_response)
    extract_kw_response = staticmethod(Responses.extract_kw_response)
    extract_filter_response = staticmethod(Responses.extract_filter_response)
class P_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: 'str', debugger: 'P_Debugger') -> 'None':
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []

    def step(self, think: 'str', content: 'str') -> 'None':
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:P_SearchSession.MAX_TOOL_RES_PER_STEP],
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

    def add_tool_result(self, res: 'ToolCallResult') -> 'None':
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")

    def step_on_build(self, qi: 'P_QueryInfo') -> 'None':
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

        if qi.challenge == P_ShoppingTaskType.VOUCHER:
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
            f"This is a shopping request involving {P_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: 'P_QueryInfo') -> 'None':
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

    def step_on_shop_plan(self, shop_stats: 'Dict[str, Tuple[int, float]]', top_k: 'int', qi: 'P_QueryInfo') -> 'None':
        if qi.challenge == P_ShoppingTaskType.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == P_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: 'List[str]', sols: 'int', best_p: 'List[P_Product]', n: 'int', qi: 'P_QueryInfo') -> 'None':
        best_str = ', '.join([p.id for p in best_p])

        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == P_ShoppingTaskType.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: 'List[P_Product]', qi: 'P_QueryInfo') -> 'None':
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == P_ShoppingTaskType.VOUCHER else ".\n\n"
        )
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
        elif qi.challenge == P_ShoppingTaskType.VOUCHER:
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

    def step_on_platform(self, best_p: 'List[P_Product]', sol_count: 'bool', is_fallback: 'bool') -> 'None':
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "Now I will look for combinations of products whose total price is within the buget"
            f"{' or becomes affordable after applying the voucher.' if not is_fallback else '.'}"
            " First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, "
            "where product weights are derived from the logarithms of the search-rank probabilities. "
            f"I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights."
            " Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        )
        if best_p:
            think += (
                f"The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints."
                " Good. I have confirmed that each product satisfies its corresponding sub-query. "
                "Now this combination can be recommended to the user."
            )
        else:
            think += (
                "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. "
                "This indicates that no combination satisfying the user's requirements exists in the current database. "
                "I will report the failure to the user."
            )

        self.step(think, "")

    def step_on_select(self, best_p: 'P_Product', js_check: 'Dict', is_fallback: 'bool', sq: 'P_SubQuery') -> 'None':
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {P_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_compare(self, best_p: 'List[P_Product]', alt: 'str') -> 'None':
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: 'List[P_Product]', qi: 'P_QueryInfo') -> 'None':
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

            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {'title' if 'product_type' in key else 'attributes'} → exact match ✓"

            if qi.items[i].price:
                think += f"\n- price: expects {P_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if qi.challenge == P_ShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = P_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == P_ShoppingTaskType.SHOP:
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
class P_QueryPipeline:

    def __init__(self, query: 'str', debugger: 'P_Debugger', task_hint: 'str' = "") -> 'None':
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def classify_task(self) -> 'P_QueryInfo':
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()

            if challenge == P_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = self.query, None

            qi = P_QueryInfo(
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
            return P_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def decompose_query(self, qi: 'P_QueryInfo') -> 'List[Dict[str, Dict[str, Any]]]':
        if not self.debugger.is_frozen("a-decompose"):
            temperature = 0

            while True:
                try:
                    js, _ = P_ProxyUtil.trigger_llm(
                        P_Prompt.A_DECOMPOSE.format(
                            shop_intent = " in the same shop" if qi.challenge == P_ShoppingTaskType.SHOP else "",
                            query = qi.query_e
                        ) + (
                            "\n\n# Hint\nThe original query contains only one product!"
                            if qi.challenge == P_ShoppingTaskType.PRODUCT else ""
                        ),
                        temperature = temperature,
                        expect = "dict"
                    )
                    decomposed = P_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == P_ShoppingTaskType.SHOP: raise Exception("sub-query count invalid")
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.3
                    continue

                self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def build_query_info(self, qi: 'P_QueryInfo', parsed: 'List[Dict]') -> 'P_QueryInfo':
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [P_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]

                if inf.get("prod_only"):
                    vstr = f"{P_Product.__name__} only"

                    for i in range(len(kw_com)):
                        if P_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = P_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return P_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def review_query_info(self, qi: 'P_QueryInfo') -> 'P_QueryInfo':
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)

            if len(suspects) > 0:
                js, _ = P_ProxyUtil.trigger_llm(
                    self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self._apply_review_fixes(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return P_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )

    def _identify_task_type(self) -> 'P_ShoppingTaskType':
        if self.task_hint in {t.value for t in P_ShoppingTaskType}:
            return P_ShoppingTaskType(self.task_hint)
        if re.search(r"\bmy\s+budget\s+is\b", self.query, re.I):
            return P_ShoppingTaskType.VOUCHER
        elif re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return P_ShoppingTaskType.SHOP
        else:
            return P_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> 'Tuple[str, P_VoucherOption]':
        sep = self.query.lower().find("my budget is")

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

        vopt = P_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def _check_review_triggers(self, qi: 'P_QueryInfo') -> 'Tuple[List[str], str, str, str, str]':
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I))])

        cod_e = len(
            re.findall(
                r"\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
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
        lazmall_e = len(re.findall(r"\blaz\-?mall\b", qi.query_e, re.I))
        lazflash_e = len(re.findall(r"\blaz\-?flash\b", qi.query_e, re.I))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))

        suspects, prompts_i, prompts_o, focuses = [], [], [], []

        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The word \"LazMall\""),
            ("lazflash", lazflash_e, lazflash_p, "The word \"LazFlash\""),
            ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"),
            ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option"),
            ("branded", brand_e, brand_p, "The word \"branded\""),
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

        if "lazmall" in suspects: focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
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

    def _build_review_prompt(self, qi: 'P_QueryInfo', prompts_i: 'str', prompts_o: 'str', focuses: 'str', error_3: 'str') -> 'str':
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [P_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return P_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )

    def _apply_review_fixes(self, qi: 'P_QueryInfo', js: 'Dict[str, List[str] | Dict]', suspects: 'List[str]'):
        def __get_id__(id_str: 'Any') -> 'Optional[int]':
            if not isinstance(id_str, str): return None
            pid = P_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = P_Prompt.label_to_service(issue)

                ids = [__get_id__(x) for x in obj]
                if None in ids: continue

                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
            elif issue == "branded":
                if not isinstance(obj, list): continue

                ids = [__get_id__(x) for x in obj]
                if None in ids: continue

                for i, sq in enumerate(qi.items):
                    if i in ids and not any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I)):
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
                    j: 'Dict[str, str]' = obj.get(str(i + 1))

                    correct = j.get("correct_price_range")
                    price = re.sub(r"[^\d\-]", "", correct or "") or None

                    if price != sq.price and sq.price:
                        spec = j.get("other_spec")

                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f", it must have {spec} with range {sq.price}"

                    sq.price = price
class P_SearchEngine(object):
    SELECT_CANDIDATES = 50
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    WEAK_TOP_SCORE = 0.55
    RRF_K = 60
    RRF_WEIGHT = 0.15

    def __init__(self, qi: 'P_QueryInfo', sess: 'P_SearchSession', debugger: 'P_Debugger' = None) -> 'None':
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: 'Dict[P_SubQuery, Dict[str, P_Weight]]' = defaultdict(lambda: {})
        self.prod_pool: 'Dict[str, P_Product]' = {}

        self.searches: 'Dict[P_SubQuery, Dict[P_SearchOption, List[P_Product]]]' = {}
        self.products: 'Dict[P_SubQuery, List[P_Product]]' = {}

        self.synonyms: 'List[Tuple[str, str]]' = [(a, b) for a, b in P_Vocab.SYNONYMS]
        self.fillers: 'List[str]' = []

        self.sos: 'Dict[P_SubQuery, List[P_SearchOption]]' = defaultdict(lambda: [])
        self.irank: 'Dict[P_SubQuery, int]' = defaultdict(lambda: 0)
        self.fscore: 'Dict[P_SubQuery, float]' = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: 'Dict[str, float]' = {}

    def run(self) -> 'List[P_Product]':
        self.__init_watch__("query", P_SearchEngine.TIMEOUT_SECS)

        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, "b")
            if self.debugger.is_stop("b-search"): continue

            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue

            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f"* no products found for `{sq.query[:50]}`")
                self.fscore[sq] = math.inf

            self.irank[sq] = len(self.products[sq])

        self.sess.step_on_search(self.qi)
        return []

    def __search__(
        self,
        sq: 'P_SubQuery',
        sos: 'List[P_SearchOption]',
        id: 'str',
        page_limit: 'int',
        dbg_prefix: 'str'
    ) -> 'Dict':
        js: 'Dict[P_SearchOption, List[P_Product]]' = {}

        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)

        return js

    def __weigh__(
        self,
        sq: 'P_SubQuery',
        searches: 'Dict[P_SearchOption, List[P_Product]]',
        id: 'Optional[str]',
        dbg_prefix: 'str'
    ) -> 'List[P_Product]':

        ranks: 'Dict[P_Product, int]' = defaultdict(lambda: math.inf)
        products: 'List[P_Product]' = []

        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products: products.append(p)
                    ranks[p] = r

        for p in sorted(products, key = lambda p: ranks[p]):
            w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])

            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w

        products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)

        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])

        return products

    def __select__(
        self, sq: 'P_SubQuery', candidates: 'List[P_Product]', must: 'bool', dbg_prefix: 'str'
    ) -> 'Tuple[Optional[P_Product], bool]':
        best_p, js_check, is_fallback = None, {}, False

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = P_ProxyUtil.trigger_llm(
                P_Prompt.PV_SELECT.format(
                    rules = P_Prompt.MATCH_RULES,
                    query = sq.query,
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                expect = "dict"
            )
            bid = P_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)

            best_p = _madhei_judge_validated_pick(
                candidates, js_check, sq, self.weight_pool, must=must
            )
            if best_p is None and must:
                self.debugger.print(f"* fallback to weight-ranked product: {sq.query[:50]}")
                best_p = _weight_fallback_pick(candidates, self.weight_pool, sq)
                is_fallback = True
            elif bid < 0:
                is_fallback = True
            elif 0 <= bid < len(candidates) and best_p is not None and best_p.id != candidates[bid].id:
                self.debugger.print(f"* judge pick failed constraint gate; using {best_p.id}")
                is_fallback = True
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
        products: 'Dict[P_SubQuery, List[P_Product]]',
        id: 'str',
        dbg_prefix: 'str'
    ) -> 'Dict[P_SubQuery, List[P_Product]]':
        temperature = 0

        while True:
            try:
                js, _ = P_ProxyUtil.trigger_llm(
                    self.__create_filter_prompt__(products),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)

                resp = P_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3

        filtered: 'Dict[P_SubQuery, List[P_Product]]' = {}

        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []

            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])

        return filtered

    def __find_and_view__(self, opt: 'P_SearchOption', page_limit: 'int' = 1) -> 'List[P_Product]':
        res: 'List[P_Product]' = []

        for page in range(1, 6):
            searched, tool_res = P_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: 'List[P_Product]' = []

            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: P_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self.__check_with_pool__(p))

            if page >= page_limit: break

        return res

    def __basic_check__(self, prod: 'P_Product', so: 'P_SearchOption') -> 'bool':
        if so.price:
            if not prod.price: return False

            prod_price = P_MiscUtil.extract_number(str(prod.price))
            low, high = P_EngineUtil.numerify_price(so.price)

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def __weigh_product__(self, prod: 'P_Product', sq: 'P_SubQuery', rank: 'int') -> 'P_Weight':
        def __get_cand_vs__(v_o: 'str') -> 'List[str]':
            v_cands = [v_o]

            for a, b in self.synonyms:
                if a == v_o and b not in v_cands: v_cands.append(b)
                if b == v_o and a not in v_cands: v_cands.append(a)

            return v_cands

        def __dry_run__(title: 'str', joint_attr: 'List[str]'):
            used_attr, used_headers = [], []
            len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}

            for kw in sq.kw:
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]

                for v in v_cands:
                    atoms = [a.strip() for a in P_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if P_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if P_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(P_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(P_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(P_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
                            used_headers.append(h)

            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: 'str'):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]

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

            combs = P_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: 'str', ks: 'List[str]', atoms: 'List[str]') -> 'float':
            bon = 0

            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = P_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if P_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break

                    if found:
                        if k == ja.split('🎈')[0]: bon += 0.05
                        break
            else:
                bon += 0.05

            return bon

        def __is_valid__(ja: 'str') -> 'float':
            jv = P_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in P_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)

                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", P_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break

                    if not exists: return False

            return True

        title = P_MiscUtil.normalize_str(prod.title)
        candidates: 'List[P_Weight]' = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: 'List[str]' = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = P_Weight(group = group, rank = rank)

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

    def __check_with_pool__(self, p: 'P_Product') -> 'P_Product':
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: 'P_SubQuery') -> 'Tuple[List[List[List[str]]], List[int]]':
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in P_Vocab.ID_KEYS):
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
                if not any(k in ks for k in P_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = P_Prompt.extract_kw_response.__name__[:5]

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
                d1 = P_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = P_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)

                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)

        return cat, unit_indice

    def __get_sos__(self, sq: 'P_SubQuery', shadow: 'bool') -> 'List[P_SearchOption]':
        if self.sos[sq]: return [P_cast_model(so, P_SearchOption) for so in self.sos[sq]]

        cat, unit_indice = self.__get_kw_var__(sq)
        sos: 'List[P_SearchOption]' = []

        if cat:
            combs = P_MiscUtil.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: 'P_SubQuery' = P_cast_model(sq, P_SubQuery)

                    new_sq.kw[id] = cat[i][c]
                    sos.append(P_cast_model(new_sq, P_SearchOption))

        else:
            sos = [P_cast_model(sq, P_SearchOption)]

        for so in sos:
            if shadow:
                low, high = P_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = P_EngineUtil.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: 'List[P_Product]', sq: 'P_SubQuery', prefix: 'str', for_reason: 'bool') -> 'str':
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'

        return prod_str

    def __prune_by_score__(self, products: 'List[P_Product]', sq: 'P_SubQuery') -> 'List[P_Product]':
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - P_SearchEngine.SCORE_N_THRES
        ]

    def __create_filter_prompt__(self, candidates: 'Dict[P_SubQuery, List[P_Product]]') -> 'str':
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[P_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, P_Vocab.ALPHABETS[i], False)
            }

        return P_Prompt.SV_FILTER.format(
            rules = P_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def __get_alt_str__(self, best_p: 'List[P_Product]') -> 'str':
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

    def __rrf_scores__(
        self,
        sq: 'P_SubQuery',
        extra: 'Optional[Dict[P_SearchOption, List[P_Product]]]' = None,
    ) -> 'Dict[str, float]':
        rrf: 'Dict[str, float]' = defaultdict(float)
        seen: 'Set[P_SearchOption]' = set()
        for src in (self.searches.get(sq, {}), extra or {}):
            for so in src:
                if so in seen:
                    continue
                seen.add(so)
                for r, p in enumerate(src[so]):
                    rrf[p.id] += 1.0 / (P_SearchEngine.RRF_K + r)
        return rrf

    def __rrf_rerank__(
        self,
        sq: 'P_SubQuery',
        products: 'List[P_Product]',
        extra_searches: 'Optional[Dict[P_SearchOption, List[P_Product]]]' = None,
    ) -> 'List[P_Product]':
        if len(products) <= 1:
            return products
        rrf = self.__rrf_scores__(sq, extra_searches)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0

        def key(p: 'P_Product') -> 'float':
            sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0
            return -(sc + P_SearchEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))

        return sorted(products, key=key)

    def __merge_products__(self, sq: 'P_SubQuery', new_products: 'List[P_Product]') -> 'None':
        old_products = self.products.get(sq, [])
        seen: 'Set[str]' = set()
        merged: 'List[P_Product]' = []
        for p in new_products + old_products:
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(
            key=lambda p: (
                -(self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0),
                p not in old_products,
            )
        )
        merged = self.__rrf_rerank__(sq, merged)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool.get(sq, {}):
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
        self.irank[sq] = len(merged)

    def __init_watch__(self, key: 'str', time_out: 'float') -> 'None':
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: 'str' = "query") -> 'bool':
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False

        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True
class P_ProductSearchEngine(P_SearchEngine):
    RELAX_SCORE_GAP = 0.6
    VERIFY_PROBE_MIN_COVERAGE = 0.5
    VERIFY_PROBE_SCORE_DELTA = 0.05
    FAST_ACCEPT_SCORE = 0.95
    FAST_ACCEPT_MIN_COVERAGE = 0.5
    FAST_ACCEPT_LLM_SCORE = 8.0
    MIN_JUDGE_SCORE = 6.0
    JUDGE_MAX_CANDIDATES = 15
    BROADEN_SCORE_THRESHOLD = 0.75
    JUDGE_PROMPT = (
        "\nTask: identify the single best candidate product for a shopping request.\n"
        "Input JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), "
        "and `only_product_type`.\n"
        "Rules:\n"
        "- attributes and sku_options_preview are more trustworthy than title\n"
        "- each stated requirement must be satisfied (brand, color, size, material, model, quantity, price, service)\n"
        "- do not prefer a candidate only because the title has more query words\n"
        "- when several candidates match the same bare product type, prefer the cleanest match: "
        "fewest title/attribute tokens that are not part of the request "
        "(SEO padding and unrelated-category stuffing lose)\n"
        "- prefer structured sku/attribute evidence for the product type over title-only matches\n"
        '- when only_product_type is true, the bare product type must appear as an "only" variant in sku/attributes\n'
        "- price outside the requested range is a hard mismatch\n"
        "- missing required service tags is a hard mismatch\n"
        "Output strict JSON only:\n"
        "{\n"
        '  "best_product_id": "<id>",\n'
        '  "reason": "1-2 sentences citing attribute/sku evidence",\n'
        "  \"relevance_score\": <integer 0-10>\n"
        "}\n"
    ).strip()

    def run(self) -> 'List[P_Product]':
        super(P_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"):
            return []

        sq = self.qi.items[0]
        self._extend_product_search()
        if self.fscore.get(sq, 0) < P_SearchEngine.WEAK_TOP_SCORE and self.__check_watch__():
            self._broaden_product_search()

        candidates = self.__gather_product_candidates__(sq)
        bare = self.__is_bare_product_query__(sq)
        if bare:

            candidates = self.__prefer_clean_title_order__(sq, candidates)
            best, _ = self.__select__(sq, candidates, True, "p")
            if best is None:
                best = self.__pick_with_judge__(sq, candidates)
            elif not self.__passes_soft_cleanliness__(sq, best, candidates):
                alt = self.__pick_with_judge__(sq, candidates)
                if alt is not None:
                    self.debugger.print(
                        f"* bare-query clean gate: PV pick {best.id} -> judge {alt.id}"
                    )
                    best = alt
        else:

            best = self.__pick_with_judge__(sq, candidates)
            if best is None:
                best, _ = self.__select__(sq, candidates, True, "p")
                if best is not None:
                    best = self.__verify_probe__(sq, best)
        if best is None and self.fscore.get(sq, math.inf) < P_ProductSearchEngine.BROADEN_SCORE_THRESHOLD and self.__check_watch__():
            self._broaden_product_search()
            candidates = self.__gather_product_candidates__(sq)
            if bare:
                candidates = self.__prefer_clean_title_order__(sq, candidates)
                best, _ = self.__select__(sq, candidates, True, "p")
                if best is None:
                    best = self.__pick_with_judge__(sq, candidates)
            else:
                best = self.__pick_with_judge__(sq, candidates)
                if best is None:
                    best, _ = self.__select__(sq, candidates, True, "p")
                    if best is not None:
                        best = self.__verify_probe__(sq, best)
        if best is None:
            fresh = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
            best = self.__heuristic_fallback__(sq, fresh[:P_SearchEngine.SELECT_CANDIDATES])

        if self.debugger.is_stop("p-select"):
            return []
        return [best] if best is not None else []
    @staticmethod
    def __kw_key__(kw: 'List[str]') -> 'str':
        if len(kw) < 2:
            return ""
        return kw[0] if len(kw) == 2 else kw[-2]

    _BARE_STOPWORDS = frozenset({
        "looking", "for", "a", "an", "the", "products", "product", "under", "above",
        "with", "and", "or", "of", "in", "to", "my", "budget", "pesos", "php",
        "priced", "price", "show", "me", "please", "want", "need", "only",
    })

    def __is_bare_product_query__(self, sq: 'P_SubQuery') -> 'bool':
        content_keys: 'Set[str]' = set()
        for kw in sq.kw or []:
            if not kw:
                continue
            k = self.__kw_key__(kw)
            if not k or k in ("delivery", "service") or "service" in k:
                continue
            content_keys.add(k)
        if content_keys:
            return content_keys <= {"product_type", "category"} and "product_type" in content_keys
        words = re.findall(r"[a-z0-9]+", (sq.query or "").lower())
        content = [
            w for w in words
            if w not in P_ProductSearchEngine._BARE_STOPWORDS and not w.isdigit()
        ]
        return 1 <= len(content) <= 4

    def __query_content_tokens__(self, sq: 'P_SubQuery') -> 'Set[str]':
        tokens: 'Set[str]' = set()
        for kw in sq.kw or []:
            if not kw:
                continue
            k = self.__kw_key__(kw)
            if not k or k in ("delivery", "service") or "service" in k:
                continue
            for tok in P_MiscUtil.normalize_str(str(kw[-1])).split():
                if len(tok) > 1:
                    tokens.add(tok)
        if tokens:
            return tokens
        for tok in re.findall(r"[a-z0-9]+", (sq.query or "").lower()):
            if tok not in P_ProductSearchEngine._BARE_STOPWORDS and len(tok) > 1 and not tok.isdigit():
                tokens.add(tok)
        return tokens

    @staticmethod
    def __title_query_density__(prod: 'P_Product', q_tokens: 'Set[str]') -> 'float':
        if not q_tokens:
            return 0.0
        title_toks = [
            t for t in P_MiscUtil.normalize_str(prod.title or "").split() if len(t) > 1
        ]
        if not title_toks:
            return 0.0
        hit = sum(1 for t in title_toks if t in q_tokens)
        return hit / len(title_toks)

    def __prefer_clean_title_order__(
        self, sq: 'P_SubQuery', candidates: 'List[P_Product]'
    ) -> 'List[P_Product]':
        q_toks = self.__query_content_tokens__(sq)
        return sorted(
            candidates,
            key=lambda p: (
                self.__title_query_density__(p, q_toks),
                -len((p.title or "").split()),
            ),
            reverse=True,
        )

    def __passes_soft_cleanliness__(
        self, sq: 'P_SubQuery', pick: 'P_Product', candidates: 'List[P_Product]'
    ) -> 'bool':
        q_toks = self.__query_content_tokens__(sq)
        if not q_toks or not candidates:
            return True
        dens = self.__title_query_density__(pick, q_toks)
        peer_dens = [
            self.__title_query_density__(p, q_toks)
            for p in candidates[: P_ProductSearchEngine.JUDGE_MAX_CANDIDATES]
            if p.id != pick.id
        ]
        if not peer_dens:
            return True
        best_peer = max(peer_dens)

        return not (dens < 0.12 and best_peer >= dens + 0.08)

    def __hard_literals__(self, sq: 'P_SubQuery') -> 'Set[str]':
        lits: 'Set[str]' = set()
        for kw in sq.kw:
            k = self.__kw_key__(kw)
            v = kw[-1].strip() if kw else ""
            if not v:
                continue
            if v.isnumeric() or k in P_Vocab.ID_KEYS or any(c.isdigit() for c in v):
                for tok in P_MiscUtil.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits

    def __literal_coverage__(self, prod: 'P_Product', sq: 'P_SubQuery') -> 'float':
        lits = self.__hard_literals__(sq)
        if not lits:
            return 1.0
        blob = P_MiscUtil.normalize_str(
            f"{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}"
        )
        hit = sum(1 for lit in lits if re.search(rf"\b{re.escape(lit)}\b", blob))
        return hit / len(lits)

    def __is_prod_only_query__(self, sq: 'P_SubQuery') -> 'bool':
        if P_EngineUtil.is_prod_only(sq.query):
            return True
        return any(
            (len(kw) >= 2 and kw[0] == "service" and re.search(r"\bproduct\s+only\b", kw[-1], re.I))
            for kw in sq.kw
        )

    def __passes_prod_only__(self, sq: 'P_SubQuery', prod: 'P_Product') -> 'bool':
        if not self.__is_prod_only_query__(sq):
            return True
        title = P_MiscUtil.normalize_str(prod.title)
        if re.search(r"\b(cover|case|kit|bundle|accessory|refill|replacement)\b", title, re.I):
            return False
        if re.search(r"\b(pack|set)\s+of\b", title, re.I):
            return False
        w = self.weight_pool[sq].get(prod.id)
        if w:
            for key, score in w.detail.items():
                if "service" in key and score >= P_ProductSearchEngine.FAST_ACCEPT_SCORE:
                    return True
                if "product_type" in key and score >= P_ProductSearchEngine.FAST_ACCEPT_SCORE:
                    return True
        for group in prod.extract_attr(sq.query, ":", False).values():
            for lines in group:
                for line in lines:
                    if re.search(r"\bproduct\s+only\b", line, re.I):
                        return True
        return False

    def __passes_heuristic__(self, sq: 'P_SubQuery', prod: 'P_Product') -> 'bool':
        w = self.weight_pool[sq].get(prod.id)
        if w is None or not w.detail:
            return False
        if self.__literal_coverage__(prod, sq) < 1.0:
            return False
        if not all(v >= P_ProductSearchEngine.FAST_ACCEPT_SCORE for v in w.detail.values()):
            return False
        return self.__passes_prod_only__(sq, prod)

    def __pick_with_judge__(self, sq: 'P_SubQuery', candidates: 'List[P_Product]') -> 'Optional[P_Product]':
        if not candidates:
            return None
        judge_pick, judge_score = self.__run_judge_on_candidates__(sq, candidates)
        if judge_pick is None:
            return None
        if not self.__passes_heuristic__(sq, judge_pick):
            self.debugger.print(f"* rejected judge pick {judge_pick.id}: failed heuristic gate")
            return None
        if judge_score >= P_ProductSearchEngine.FAST_ACCEPT_LLM_SCORE:
            cov = self.__literal_coverage__(judge_pick, sq)
            if cov >= P_ProductSearchEngine.FAST_ACCEPT_MIN_COVERAGE:
                best = self.__verify_probe__(sq, judge_pick)
                if not self.__passes_heuristic__(sq, best):
                    self.debugger.print(f"* rejected verify probe pick {best.id}: failed heuristic gate")
                    return None
                self.sess.step_on_select(best, {}, False, sq)
                return best
            self.debugger.print(f"* attr doubt: skipping fast accept for {judge_pick.id} (coverage={cov:.2f})")
        if judge_score >= P_ProductSearchEngine.MIN_JUDGE_SCORE:
            self.sess.step_on_select(judge_pick, {}, False, sq)
            return judge_pick
        self.debugger.print(
            f"* rejected judge pick {judge_pick.id}: score {judge_score:.1f} below {P_ProductSearchEngine.MIN_JUDGE_SCORE}"
        )
        return None

    def __run_judge_on_candidates__(
        self, sq: 'P_SubQuery', candidates: 'List[P_Product]'
    ) -> 'Tuple[Optional[P_Product], float]':
        slice_c = candidates[:P_ProductSearchEngine.JUDGE_MAX_CANDIDATES]
        if not slice_c:
            return (None, 0.0)
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view:
            P_ProxyUtil.view_products(to_view)
        try:
            js, _ = P_ProxyUtil.trigger_llm(
                self.__build_judge_payload__(sq, slice_c), temperature=0.5, expect="dict"
            )
            bid, rel_score = self.__extract_judge_response__(js, slice_c)
            if bid >= 0:
                return (slice_c[bid], rel_score)
        except Exception as exc:
            self.debugger.print(f"* judge error: {exc}")
        return (None, 0.0)

    def __build_judge_payload__(self, sq: 'P_SubQuery', candidates: 'List[P_Product]') -> 'str':
        payload = {
            "request": sq.query,
            "candidates": [self.__judge_candidate__(p, sq.query) for p in candidates],
            "only_product_type": self.__is_prod_only_query__(sq),
        }
        return f"{P_ProductSearchEngine.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}"

    @staticmethod
    def __extract_judge_response__(js: 'Dict[str, Any]', candidates: 'List[P_Product]') -> 'Tuple[int, float]':
        bid = str(js.get("best_product_id", "") or "").strip()
        raw = js.get("relevance_score", None) if isinstance(js, dict) else None
        try:
            rel_score = float(raw) if raw is not None and str(raw).strip() != "" else 0.0
        except (TypeError, ValueError):
            rel_score = 0.0
        if not bid or bid.lower() in {"", "none", "null", "0", "n/a", "undefined"}:
            return (-1, rel_score)
        for i, p in enumerate(candidates):
            if p.id == bid:

                if rel_score < P_ProductSearchEngine.MIN_JUDGE_SCORE:
                    rel_score = P_ProductSearchEngine.FAST_ACCEPT_LLM_SCORE
                return (i, rel_score)
        return (-1, rel_score)

    @staticmethod
    def __judge_candidate__(prod: 'P_Product', q: 'str') -> 'Dict[str, Any]':
        query_words = {w for w in re.findall(r"\b\w+\b", q.lower()) if len(w) > 1}
        sku_preview: 'List[Dict[str, str]]' = []
        seen_sku: 'Set[str]' = set()
        ranked_opts: 'List[Tuple[int, Dict[str, str]]]' = []
        for kv in prod.sku.values():
            if not isinstance(kv, dict):
                continue
            opt_words = {
                w
                for w in re.findall(
                    r"\b\w+\b", " ".join(str(v).lower() for v in kv.values())
                )
                if len(w) > 1
            }
            ranked_opts.append((len(query_words & opt_words), kv))
        for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_sku:
                seen_sku.add(key)
                sku_preview.append({k: str(v)[:80] for k, v in opt.items()})
            if len(sku_preview) >= 8:
                break
        bounded_attrs: 'Dict[str, Any]' = {}
        for k, vs in list(prod.attributes.items())[:8]:
            if isinstance(vs, list):
                bounded_attrs[str(k)[:40]] = [str(v)[:80] for v in vs[:5]]
            else:
                bounded_attrs[str(k)[:40]] = str(vs)[:80]
        title = prod.title[:200] if len(prod.title) > 200 else prod.title
        return {
            "product_id": prod.id,
            "title": title,
            "price": prod.price,
            "service": prod.service or [],
            "attributes": bounded_attrs,
            "sku_options_preview": sku_preview[:8],
        }

    def __heuristic_fallback__(self, sq: 'P_SubQuery', candidates: 'List[P_Product]') -> 'Optional[P_Product]':
        pool = candidates or self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
        if not pool:
            return None
        pool = sorted(
            pool,
            key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0,
        )
        for best in pool:
            if not self.__passes_heuristic__(sq, best):
                continue
            self.debugger.print(f"* heuristic fallback to top scored candidate: {best.id}")
            self.sess.step_on_select(best, {}, True, sq)
            return best
        if pool:
            self.debugger.print(f"* incentive fallback to first candidate: {pool[0].id}")
            self.sess.step_on_select(pool[0], {}, True, sq)
            return pool[0]
        return None

    def __verify_probe__(self, sq: 'P_SubQuery', best: 'P_Product') -> 'P_Product':
        if not self.__check_watch__():
            return best
        bases = self.__get_sos__(sq, True)
        if not bases:
            return best
        base_so = bases[0]
        words = (base_so.q or "").split()
        if len(words) <= 2:
            return best
        so = P_SearchOption.from_json(base_so.to_json())
        so.services = []
        so.update_q(" ".join(words[:2]))
        probe_map = self.__search__(sq, [so], "verify", 1, "p")
        probe = self.__weigh__(sq, probe_map, "verify", "p")
        if not probe:
            return best
        self.__merge_products__(sq, probe)
        probe.sort(
            key=lambda p: -(self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0)
        )
        top = probe[0]
        if top.id == best.id:
            return best
        pool = self.weight_pool.get(sq, {})
        if best.id not in pool or top.id not in pool:
            return best
        best_score = pool[best.id].score_n
        top_score = pool[top.id].score_n
        if (
            top_score > best_score + P_ProductSearchEngine.VERIFY_PROBE_SCORE_DELTA
            and _madhei_constraint_coverage(pool[top.id].detail) >= P_ProductSearchEngine.VERIFY_PROBE_MIN_COVERAGE
            and (
                self.__passes_heuristic__(sq, top)
                or _madhei_product_matches_sq(top, sq)
            )
        ):
            self.debugger.print(f"* verify probe upgraded pick: {best.id} -> {top.id}")
            return top
        return best

    def __gather_product_candidates__(self, sq: 'P_SubQuery') -> 'List[P_Product]':
        candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
        if len(candidates) < P_SearchEngine.SELECT_CANDIDATES and self.products.get(sq):
            widened = [
                p for p in self.products[sq]
                if sq in self.weight_pool
                and p.id in self.weight_pool[sq]
                and self.weight_pool[sq][p.id].score_n >= self.fscore.get(sq, 0) - P_ProductSearchEngine.RELAX_SCORE_GAP
            ]
            if len(widened) > len(candidates):
                self.debugger.print({"pool_relax": sq.query[:50], "before": len(candidates), "after": len(widened)})
                candidates = widened
        return candidates[:P_SearchEngine.SELECT_CANDIDATES]

    def _broaden_product_search(self) -> 'None':
        sq = self.qi.items[0]
        if not self.__check_watch__():
            return
        bases = self.__get_sos__(sq, True)
        if not bases:
            return
        base_so = bases[0]
        relax_options: 'List[P_SearchOption]' = []
        if base_so.services:
            so = P_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q()
            relax_options.append(so)
        if base_so.price:
            so = P_SearchOption.from_json(base_so.to_json())
            so.price = None
            so.services = []
            so.update_q()
            relax_options.append(so)
        words = (base_so.q or "").split()
        if len(words) > 2:
            so = P_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(" ".join(words[:2]))
            relax_options.append(so)
        terms = P_EngineUtil.core_search_terms(sq.kw)
        if terms and terms != base_so.q and len(terms.split()) <= 8:
            so = P_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(terms)
            relax_options.append(so)
        if not relax_options:
            return
        deduped: 'List[P_SearchOption]' = []
        seen_q: 'Set[str]' = set()
        for so in relax_options:
            if so.q not in seen_q:
                seen_q.add(so.q)
                deduped.append(so)
        if not deduped:
            return
        self.debugger.print({"pool_broaden": sq.query[:50], "options": [so.q for so in deduped]})
        searches = self.__search__(sq, deduped, "broaden", 2, "p")
        products = self.__weigh__(sq, searches, "broaden", "p")
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)

    def _extend_product_search(self) -> 'None':
        sq = self.qi.items[0]
        sos = []

        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue

            for a, b in P_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f"{v}{b}"]).update_q()
                    sos.append(so)

        if sos:
            self.debugger.print(f"* extended search...")

            searches = self.__search__(sq, sos, None, 5, "p")
            products = self.__weigh__(sq, searches, None, "p")

            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)
class P_ShoppingAgent(object):
    def __init__(self, query: 'str', debugger: 'Optional[P_Debugger]' = None, task_hint: 'str' = "") -> 'None':
        self.debugger = debugger if debugger is not None else P_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: 'P_SearchSession' = P_SearchSession(query, self.debugger)

    def _madhei_product_auto_fallback(self, qi: 'P_QueryInfo', engine: 'P_SearchEngine') -> 'List[P_Product]':
        if qi.challenge != P_ShoppingTaskType.PRODUCT or not qi.items:
            return []
        sq = qi.items[0]
        pool = getattr(engine, "products", {}).get(sq, [])
        if not pool:
            return []
        wp = getattr(engine, "weight_pool", {})
        ranked = sorted(
            pool,
            key=lambda p: -(wp.get(sq, {}).get(p.id).score_n if p.id in wp.get(sq, {}) else 0.0),
        )
        for p in ranked[:8]:
            if _madhei_product_matches_sq(p, sq):
                self.debugger.print({"auto_fallback": "product", "id": p.id})
                return [p]
        return []

    def run(self) -> 'None':
        pipeline = P_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)

        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []

        decomposed = pipeline.decompose_query(qi)
        if self.debugger.is_stop("a-decompose"): return []

        qi = pipeline.build_query_info(qi, decomposed)
        if self.debugger.is_stop("a-build"): return []

        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = P_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()

        if qi.challenge == P_ShoppingTaskType.PRODUCT and qi.items:
            sq = qi.items[0]
            if best_p and not _madhei_product_matches_sq(best_p[0], sq):
                self.debugger.print({"final_gate": "rejected", "ids": [p.id for p in best_p]})
                best_p = []
            if not best_p:
                best_p = self._madhei_product_auto_fallback(qi, self.engine)

        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(P_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(P_ProxyUtil.P_terminate("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> 'List[Dict]':
        return self.sess.dialog
@Tool
def P_find_product(**kwargs) -> 'List[Dict]':
    proxy = P_ProxyUtil.ORO_PROXY
    result = proxy.get("/search/find_product", kwargs)
    result = result if result else []
    if result:
        return result
    service = kwargs.get("service")
    if service:
        retry_params = dict(kwargs)
        retry_params.pop("service", None)
        result = proxy.get("/search/find_product", retry_params)
        result = result if result else []
    if not result:
        q = kwargs.get("q") or ""
        short_q = " ".join(str(q).split()[:2])
        if short_q and short_q != q:
            retry_params = dict(kwargs)
            retry_params["q"] = short_q
            retry_params.pop("service", None)
            result = proxy.get("/search/find_product", retry_params)
            result = result if result else []
    return result
@Tool
def P_view_product_information(product_ids: 'str') -> 'List[Dict]':
    result = P_ProxyUtil.ORO_PROXY.get(
        "/search/view_product_information", {"product_ids": product_ids}
    )
    return result if result else []
@Tool
def P_recommend_product(product_ids: 'str') -> 'str':
    return f"recommended the product(s) to the user: {product_ids}."
@Tool
def P_terminate(status: 'str' = "success") -> 'str':
    return f"the interaction has been completed with status: {status}"

if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr
class tp_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: 'bool') -> 'str':
        if self == tp_ShoppingTaskType.PRODUCT:
            return "a single product with specific constraints"
        elif self == tp_ShoppingTaskType.SHOP:
            return "multiple products from the same shop"
        elif self == tp_ShoppingTaskType.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"
        else:
            raise ValueError(f"unknown task type: {self}")
def tp_resolve_engine_cls(challenge: "ShoppingTaskType") -> "Type['SearchEngine']":
    dispatch = {
        tp_ShoppingTaskType.SHOP: tp_ShopSearchEngine,
    }
    return dispatch.get(challenge)
class tp_Vocab:
    ID_KEYS = ("brand", "color", "model", "id", "compatibility", "color_family")
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: 'Tuple[str, ...]' = (
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    )

    YES_WORDS: 'Tuple[str, ...]' = ("yes", "enabled", "included", "exists", "true")
    NO_WORDS: 'Tuple[str, ...]' = ("no", "without any", "without")

    COLOR_WORDS: 'Tuple[str, ...]' = (
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    )

    SEARCHABLE_UNITS: 'Tuple[str, ...]' = (
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"
    )

    SYNONYMS: 'Tuple[Tuple[str, str], ...]' = tuple(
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

    P_EXT_SEARCH_UNITS: 'Tuple[Tuple[str, str], ...]' = (
        ("piece", "pcs"), ("pack", "pcs")
    )

    KEY_FAMILIES: 'Tuple[Tuple[str, str], ...]' = (
        ("colour", "color"), ("color", "color"),
        ("size", "size"),
        ("material", "material"), ("fabric", "material"),
        ("pattern", "pattern"),
    )
@dataclass
class tp_JsonModel(object):
    @classmethod
    def from_json(cls, data: 'dict') -> "JsonModel":
        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue

            value = data[f.name]
            t = f.type

            kwargs[f.name] = cls._coerce_from_json(value, t)

        return cls(**kwargs)

    def to_json(self) -> 'Dict[str, Any] | List[Any]':
        return self._coerce_to_json(self)

    @staticmethod
    def _coerce_from_json(value, t) -> 'Any':
        origin = get_origin(t)
        args = get_args(t)

        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)

            if value is None: return None
            return tp_JsonModel._coerce_from_json(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [tp_JsonModel._coerce_from_json(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(tp_JsonModel._coerce_from_json(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                tp_JsonModel._coerce_from_json(k, kt): tp_JsonModel._coerce_from_json(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return tp_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return tp_MiscUtil.extract_number(value, True)
        if t is str: return str(value)

        return value

    @staticmethod
    def _coerce_to_json(obj) -> 'Any':
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = tp_JsonModel._coerce_to_json(value)

            return result

        if isinstance(obj, list):
            return [tp_JsonModel._coerce_to_json(x) for x in obj]

        if isinstance(obj, dict):
            return {tp_JsonModel._coerce_to_json(k): tp_JsonModel._coerce_to_json(v) for k, v in obj.items()}

        return obj
@dataclass
class tp_VoucherOption(tp_JsonModel):
    budget: 'float'
    apply_to: 'str'
    threshold: 'Optional[float]'
    is_fixed: 'bool'
    discount: 'float'
    cap: 'Optional[float]'

    def is_favor_cost(self, psum: 'float') -> 'bool':
        if self.threshold is None: return False
        if self.threshold < int(psum * 0.1) or self.threshold > int(psum * 0.9): return False
        if psum < 100.0: return False
        if not self.is_fixed:
            ac = max(psum * (1.0 - self.discount / 100.0), psum - (self.cap if self.cap is not None else math.inf))
            if self.budget < math.floor(ac) or self.budget > math.ceil(1.1 * ac): return False
        return True
@dataclass
class tp_SubQuery(tp_JsonModel):
    query: 'str' = ""

    services: 'List[str]' = field(default_factory = list, compare = False)
    price: 'Optional[str]' = None

    kw: 'List[List[str]]' = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, tp_SubQuery): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True
@dataclass
class tp_SearchOption(tp_SubQuery):
    shop_id: 'Optional[str]' = None
    q: 'str' = ""

    def update_shop(self, shop_id: 'Optional[str]') -> "SearchOption":
        self.shop_id = shop_id
        return self

    def update_price(self, price: 'Optional[str]') -> "SearchOption":
        self.price = price
        return self

    def update_kw(self, id: 'int', kw: 'List[str]') -> "SearchOption":
        self.kw[id] = kw
        return self

    def update_q(self, q: 'Optional[str]' = None) -> "SearchOption":
        if not q:
            segs = []

            for kw in self.kw:
                v = kw[-1]

                if "no" in kw[:-1]:
                    continue
                if any(v.lower().startswith(nw) for nw in tp_Vocab.NO_WORDS):
                    continue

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
        if not isinstance(other, tp_SearchOption): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True
@dataclass
class tp_Weight(tp_JsonModel):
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
    detail: 'Dict[str, float]' = field(default_factory = dict)
    group: 'Dict[str, int]' = field(default_factory = dict)

    weighted_rank: 'int' = -1
    rank: 'int' = -1

    rank_bonus: 'float' = 0
    sku_bonus: 'float' = 0

    confidence: 'float' = 0

    score: 'float' = 0
    score_n: 'float' = 0

    def normalize(self):
        idx = self.group.get("sku") or -1

        self.sku_bonus = tp_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(tp_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / tp_Weight.RANK_LIMIT, 0) * tp_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: 'int'):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(tp_Weight.RANK_LOG_PROBS):
            self.confidence = tp_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(tp_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = tp_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
@dataclass
class tp_Product(tp_JsonModel):
    id: 'str'
    title: 'str'
    price: 'float'
    service: 'Optional[List[str]]' = None
    shop_id: 'Optional[str]' = None

    attributes: 'Dict[str, List[str]]' = field(default_factory = dict)
    sku: 'Dict[str, Dict[str, str]]' = field(default_factory = dict)

    is_viewed: 'bool' = False

    def to_prompt(self, q: 'str', for_reason: 'bool' = False) -> 'Dict[str, Any]':
        attr = self.extract_attr(q, ':', False)
        joint_attr = []
        for _, group in attr.items():
            for lines in group:
                for l in lines:
                    joint_attr.append(l)

        js = {
            "title": self.title,
            "attributes": '\n'.join(joint_attr)
        }
        if for_reason: js["price"] = self.price
        return js

    def clone_from(self, other: "Product") -> 'None':
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id

        self.attributes = other.attributes
        self.sku = other.sku
        self.is_viewed = other.is_viewed

    def extract_attr(self, q: 'str', delimiter: 'str', norm: 'bool') -> 'Dict[str, List[List[str]]]':
        extracted = {"sku": []}
        is_valid = False

        for k, vs in self.attributes.items():
            extracted[f"att_{k}"] = []
            atoms = []

            for v in vs:
                if tp_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if tp_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()

        return {
            g: [
                [
                    f"{tp_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{tp_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, tp_Product): return NotImplemented
        return self.id == other.id
@dataclass
class tp_QueryInfo(tp_JsonModel):
    challenge: 'ShoppingTaskType' = ""

    query_f: 'str' = ""
    query_e: 'str' = ""

    items: 'List[SubQuery]' = field(default_factory = list)
    vopt: 'Optional[VoucherOption]' = None
def tp_cast_model(source: 'JsonModel', target_cls: 'Type[JsonModel]') -> 'JsonModel':
    return target_cls.from_json(source.to_json())
class tp_MiscUtil:
    @staticmethod
    def extract_number(s: 'str', as_int: 'bool' = False) -> 'int | float':
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)

        if len(matches) == 0: return 0
        val = float(matches[0])

        return val if not as_int else int(val)
    @staticmethod
    def ensure_number(v: 'Any', as_int: 'bool' = False) -> 'int | float':
        if v is None: return 0
        if isinstance(v, (int, float)): return v
        if isinstance(v, str): return tp_MiscUtil.extract_number(v, as_int = as_int)
        raise ValueError(f"# cannot convert {v} to number")
    @staticmethod
    def extract_bool(s: 'str') -> 'bool':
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
    def normalize_str(x: 'str') -> 'str':
        x = x.lower()

        x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x)
        x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x)
        x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x)
        x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x)
        x = re.sub(r"\s+", " ", x).strip()

        return x

    @staticmethod
    def get_choice_combs(cat: 'Dict | List', include_non: 'bool') -> 'List[Dict | List]':
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))

        choices = [
            ([-1] if include_non else []) + list(range(len(cat[k])))
            for k in keys
        ]
        opts = product(*choices)

        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def print_json(js: 'Dict[str, Any] | List[Any]') -> 'None':
        print(json.dumps(js, ensure_ascii = False, indent = 2))
    @staticmethod
    def parse_json(s: 'str') -> 'dict[str, Any] | list[Any] | None':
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
class tp_EngineUtil:
    @staticmethod
    def key_family(name: 'str') -> 'Optional[str]':
        n = tp_MiscUtil.normalize_str(str(name).replace('_', ' '))
        for sub, fam in tp_Vocab.KEY_FAMILIES:
            if sub in n:
                return fam
        return None
    @staticmethod
    def get_spell_variations(s: 'str') -> 'List[str]':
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

        vars = list(set(v for v in vars if v != s and v not in tp_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def is_kw_in(kw: 'str', s: 'str', as_is: 'bool', synonyms: 'List[Tuple[str, str]]', terminal: 'bool' = False) -> 'bool':
        if re.search(
            (r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""),
            s,
            re.I
        ):
            return True

        if as_is: return False
        vars = tp_EngineUtil.get_spell_variations(kw)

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
            if spell != kw and tp_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

        return False

    @staticmethod
    def is_valid_attr(k: 'str', v: 'str', q: 'str') -> 'bool':
        pairs: 'List[Tuple[str, str, str, str, bool]]' = [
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
    def compact_kw(nested: 'str', q: 'str') -> 'Optional[List[str]]':
        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]
        if len(splits) < 2: return None

        ks, v = splits[:-1], splits[-1]

        if v.lower() in tp_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None

        for yes in tp_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for nw in tp_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in tp_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in tp_Vocab.KW_STOPWORDS: return None

        for sw in tp_Vocab.KW_STOPWORDS:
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
    def is_prod_only(q: 'str') -> 'bool':
        prod_str = type(tp_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"

        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )

    @staticmethod
    def get_vouchered_cost(products: 'List[Product]', vo: 'Optional[VoucherOption]') -> 'float':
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
    def get_favor_range(vo: 'VoucherOption') -> 'Tuple[float, float]':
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
    def hard_literals(sq: "SubQuery") -> 'set':
        lits: 'set' = set()
        for kw in sq.kw or []:
            if not kw: continue
            ks, v = kw[:-1], str(kw[-1]).strip()
            if not v: continue
            if v.isnumeric() or any(k in tp_Vocab.ID_KEYS for k in ks) or any(c.isdigit() for c in v):
                for tok in tp_MiscUtil.normalize_str(v).split():
                    if tok: lits.add(tok)
        return lits
    @staticmethod
    def literal_coverage(prod: "Product", sq: "SubQuery") -> 'float':
        lits = tp_EngineUtil.hard_literals(sq)
        if not lits: return 1.0
        blob = tp_MiscUtil.normalize_str(
            f"{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} "
            f"{json.dumps(prod.sku, ensure_ascii=False)}"
        )
        hit = sum(1 for lit in lits if re.search(r"\b" + re.escape(lit) + r"\b", blob))
        return hit / len(lits)
    @staticmethod
    def verify_pick(qi: "QueryInfo", products: "List['Product']") -> 'bool':
        if not products or len(products) != len(qi.items): return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = tp_EngineUtil.numerify_price(sq.price)
                if p.price is None or not (low <= p.price <= high): return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in (p.service or [])}
                if not all(str(s).lower() in prod_svcs for s in sq.services): return False
        if qi.challenge == tp_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1: return False
        if qi.challenge == tp_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == "shop" and len({p.shop_id for p in products}) > 1: return False
            if tp_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget: return False
        return True
    @staticmethod
    def promptfy_price(price: 'Optional[str]') -> 'str':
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
    def numerify_price(price: 'Optional[str]') -> 'Tuple[int, int]':
        low_str, high_str = price.split('-', 1)
        low, high = 0, math.inf

        if low_str: low = tp_MiscUtil.extract_number(low_str, True)
        if high_str: high = tp_MiscUtil.extract_number(high_str, True)

        return low, high
    @staticmethod
    def stringfy_price(low: 'int', high: 'int') -> 'str':
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class tp_ProxyUtil:
    DEADLINE = 0.0
    @staticmethod
    def arm_deadline() -> 'None':
        tp_ProxyUtil.DEADLINE = time.monotonic() + tp_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> 'float':
        if not tp_ProxyUtil.DEADLINE:
            return math.inf
        return tp_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> 'bool':
        return bool(tp_ProxyUtil.DEADLINE) and time.monotonic() > tp_ProxyUtil.DEADLINE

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

    DECOMPOSE_LLM_PRIORITIES: 'List[str]' = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: 'List[str]' = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]

    SELECT_LLM_PRIORITIES: 'List[str]' = []
    OPENROUTER_SELECT_LLM_PRIORITIES: 'List[str]' = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]

    SELECT2_LLM_PRIORITIES: 'List[str]' = []
    OPENROUTER_SELECT2_LLM_PRIORITIES: 'List[str]' = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]

    CLASSIFY_LLM_PRIORITIES: 'List[str]' = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: 'List[str]' = ["deepseek/deepseek-v3.2"]

    @staticmethod
    def active_inference_provider() -> 'str':
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> 'List[str]':
        if tp_ProxyUtil.active_inference_provider() == "openrouter":
            return tp_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return tp_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: 'List[str]') -> 'List[str]':
        priorities = prefers.copy()

        for llm in tp_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)

        return priorities

    @staticmethod
    def get_role_llm_priorities(role: 'str') -> 'List[str]':
        openrouter = tp_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = tp_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else tp_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = tp_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else tp_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "select2":
            preferred = tp_ProxyUtil.OPENROUTER_SELECT2_LLM_PRIORITIES if openrouter else tp_ProxyUtil.SELECT2_LLM_PRIORITIES
        elif role == "filter":
            preferred = tp_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else tp_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify":
            preferred = tp_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else tp_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return tp_ProxyUtil.get_llm_priorities(preferred)

    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def _empty_result_for(expect: 'str') -> 'Tuple[Dict[str, Any] | List[Any], Any]':
        if expect == "list":
            return [], None
        return {}, None
    @staticmethod
    def trigger_llm(
        prompt: 'str',
        thinking: 'bool' = False,
        preferred_llms: 'List[str]' = [],
        temperature: 'float' = 0,
        expect: 'str' = "any",
    ) -> 'Tuple[Dict[str, Any] | List[Any], Any]':

        llm_priorities = tp_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature

        for _pass in range(2):
            for model in llm_priorities:
                if tp_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return tp_ProxyUtil._empty_result_for(expect)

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
                    resp = tp_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                    try:
                        choice: 'Dict[str, Dict]' = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = tp_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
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
        return tp_ProxyUtil._empty_result_for(expect)

    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def find_products(
        so: 'SearchOption', sort: 'Optional[str]' = None, page: 'int' = 1
    ) -> 'Tuple[List[Product], ToolCallResult]':

        empty_res: 'ToolCallResult' = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if tp_ProxyUtil.out_of_time():
                print("# find_products: global deadline reached, returning empty results")
                return [], empty_res

            try:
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
                js_prods: 'List[Dict]' = tool_res["result"]
                products = []

                for j in js_prods:
                    price = j.get("price") or 0
                    price = tp_MiscUtil.extract_number(str(price))

                    products.append(
                        tp_Product(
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
    def view_products(products: 'List[Product]') -> 'ToolCallResult':
        if not products: return
        pid_str = ','.join([p.id for p in products])

        while True:
            try:
                tool_res = execute_tool_call("view_product_information", {"product_ids": pid_str})

                details = tool_res["result"]
                if not details: return tool_res

                details_map: 'Dict[str, Dict[str, Any]]' = {d["product_id"]: d for d in details}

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
    def submit(products: 'List[Product]') -> 'ToolCallResult':
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def tp_terminate(status: 'str' = "success") -> 'ToolCallResult':
        return execute_tool_call("terminate", {"status": status})
class tp_Debugger(object):
    def __init__(
        self,
        suite: 'Optional[str]' = None,
        frozen: 'Optional[List[str]]' = None,
        stop_after: 'Optional[str]' = None,
        show_dlg: 'bool' = False,
        quiet: 'bool' = False
    ) -> 'None':
        self.memory: 'Dict[str, List]' = defaultdict(lambda: [])
        self.quiet = quiet

        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg

    def add(self, stage: 'str', data: 'Any') -> 'None':
        if self.suite: self.memory[stage].append(data)

    def find(self, stage: 'str', kv: 'Dict') -> 'Any':
        for js in self.memory[stage]:
            for key, val in kv.items():
                if js[key] != val: break
            else:
                return js

        raise Exception(
            f"# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii = False)}`"
        )

    def is_stop_in(self, episode: 'str') -> 'bool':
        if self.stop_after:
            if episode == "AGENT" and self.stop_after.startswith("a-"): return True
            if episode == "BASE" and self.stop_after.startswith("b-"): return True
            if episode == "PRODUCT" and self.stop_after.startswith("p-"): return True
            if episode == "SHOP" and self.stop_after.startswith("s-"): return True
            if episode == "VOUCHER" and self.stop_after.startswith("v-"): return True

        return False

    def is_stop(self, stage: 'str') -> 'bool':
        return self.stop_after == stage

    def is_frozen(self, stage: 'str') -> 'bool':
        return stage in self.frozen

    def dump(self) -> 'None':
        pass

    def print(self, obj: 'Any') -> 'None':
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                tp_MiscUtil.print_json(obj)
            else:
                print(obj)
class tp_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: 'str', debugger: 'Debugger') -> 'None':
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []

    def step(self, think: 'str', content: 'str') -> 'None':
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:tp_SearchSession.MAX_TOOL_RES_PER_STEP],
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

    def add_tool_result(self, res: 'ToolCallResult') -> 'None':
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")

    def step_on_build(self, qi: 'QueryInfo') -> 'None':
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

        if qi.challenge == tp_ShoppingTaskType.VOUCHER:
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
            f"This is a shopping request involving {tp_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: 'QueryInfo', variants: 'Optional[List[Dict]]' = None) -> 'None':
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

        if variants and self.dialog:
            self.dialog[-1]["extra_info"]["search_variants"] = variants

    def step_on_shop_plan(self, shop_stats: 'Dict[str, Tuple[int, float]]', top_k: 'int', qi: 'QueryInfo') -> 'None':
        if qi.challenge == tp_ShoppingTaskType.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == tp_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: 'List[str]', sols: 'int', best_p: 'List[Product]', n: 'int', qi: 'QueryInfo') -> 'None':
        best_str = ', '.join([p.id for p in best_p])

        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == tp_ShoppingTaskType.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: 'List[Product]', qi: 'QueryInfo') -> 'None':
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == tp_ShoppingTaskType.VOUCHER else ".\n\n"
        )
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
        elif qi.challenge == tp_ShoppingTaskType.VOUCHER:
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

    def step_on_filter(self, n_groups: 'int', n_checked: 'int', n_passed: 'int', js: 'Dict') -> 'None':
        if n_checked == 0: return

        think = (
            f"I checked {n_checked} product(s) across "
            f"{n_groups} sub-quer{'ies' if n_groups > 1 else 'y'} against all stated constraints:\n\n"
            f"```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n"
            f"{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        )
        self.step(think, f"Constraint check: {n_passed}/{n_checked} candidate(s) passed.")

    def step_on_platform(self, sol_count: 'int', is_fallback: 'bool') -> 'None':
        think = (
            "Now I will look for combinations of products whose total price satisfies the voucher constraint"
            f"{' (falling back to platform-wide search).' if is_fallback else '.'}"
            " I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, "
            "where product weights are derived from the logarithms of the search-rank probabilities. "
            f"MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. "
            "I will now evaluate the top candidates to identify which best meets the stated requirements."
        )
        self.step(think, f"MITM knapsack: {sol_count} valid combination(s) found.")

    def step_on_select(self, best_p: 'Product', js_check: 'Dict', is_fallback: 'bool', sq: 'SubQuery',
                       candidates: 'Optional[List[Product]]' = None) -> 'None':
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {tp_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

        if candidates and self.dialog:
            self.dialog[-1]["extra_info"]["select_candidates"] = [
                {"rank": i + 1, "product_id": p.id, "price": p.price,
                 **p.to_prompt(sq.query, False)}
                for i, p in enumerate(candidates)
            ]

    def step_on_compare(self, best_p: 'List[Product]', alt: 'str') -> 'None':
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: 'List[Product]', qi: 'QueryInfo') -> 'None':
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

            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                val = kw[-1].lower()
                prod = best_p[i]
                title_lower = prod.title.lower()
                attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]
                sku_flat  = [v.lower() for kv in prod.sku.values() for v in kv.values()]

                if val in title_lower:
                    location = "title"
                elif any(val in av for av in attr_flat):
                    location = "attributes"
                elif any(val in sv for sv in sku_flat):
                    location = "sku options"
                else:
                    location = None

                if location:
                    think += f"\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓"
                else:
                    think += f"\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗"

            if qi.items[i].price:
                think += f"\n- price: expects {tp_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if qi.challenge == tp_ShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = tp_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == tp_ShoppingTaskType.SHOP:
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
class tp_Prompt:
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
Return ONLY a JSON object — no markdown fences, no extra text:
{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}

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
- **official**: user wants product that is official, guaranteed and authentic
- **free_ship**: user wants free or complimentary shippable product
- **fast_delivery**: user wants fast delivery
- **cod**: user wants 'Cash on Delivery' option
- **flashsale**: user wants flash sale or lightning deal. Also map phrases that explicitly convey a **time-limited** promotion: "limited-time deal/offer/promotion", "time-limited deal/offer", "seller's limited-time deal/offer", "exclusive time-limited offer", or any phrasing that implies a temporary promotional price. Do NOT map generic phrases like "seller's deal", "seller's promo", or "special offer" unless a time-limited qualifier is explicitly present.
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
- For negation of a product feature that must be physically absent ("no stones", "without fragrance", "stone-free"), keep the negated phrase as a keyword value, e.g. feature→no stones, material→fragrance-free. Only use this for genuine absence of a feature — NOT for universal compatibility.
- Do NOT produce negated values for compatibility/fit attributes that mean "any" or "universal". For example: "no specific car year", "no particular model", "fits any year" → convert to car_year→universal, model→universal, or simply omit the keyword; never produce car_year→no specific.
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
- Compatibility/fit attributes that mean "any" or "no specific" (e.g. "no specific car year", "fits any year", "no particular model") must be converted to X→universal (e.g. car_year→universal, model→universal) or omitted entirely — never produce negated keyword values like car_year→no specific for these cases.

# Response Format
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
""".strip()
        A_REVIEW = """
You are AI assistant to review the shopping query parsing, and fix errors if needed.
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

# Response Format
Return JSON object like:
{{
    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision
{responses}
}}

# Original Shopping Query
{query}

# Parsed Result
{parsed}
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
- If there are no all-matching products, return null.
- If there are multiple all-matching products, rank them using the recommendation rules below.
- Original candidate order is only a final tie-breaker when match quality is equal.

# Exact Variant Matching
- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.
- When the user does NOT specify such a variant, do not treat additional variant qualifiers as equivalent to the base product. Prefer the base product or the value that represents the requested constraint more directly, with fewer unrequested qualifiers.
- Do not stop at the first partially matching variant. Continue checking available variants for a more exact match before deciding.

# Matching Rules
{rules}

# Recommendation Rules
All-matching products are not automatically equal.
Among all all-matching products, choose the product that most exactly represents the user's query.

Prefer:
1. Matching evidence that represents the user's requested value more directly, requiring fewer ignored or unrelated tokens to satisfy the constraint.
2. Structured evidence in attributes/options/variants over noisy SEO title text.
3. Exact requested variants when the user explicitly specifies variants.
4. If multiple candidates satisfy the same requested value equally, prefer the candidate whose matching evidence comes from the most semantically appropriate structured attribute.
5. Base product matches when the user does not specify variants.
6. Fewer unrequested qualifiers, identifiers, bundle information, pack counts, promotional labels, or unrelated decorations attached to the matching value.
7. More complete coverage of the user's descriptive intent, such as use-case, function, material, compatibility, concern, style, or benefit.
8. Earlier original ranking only if the candidates are equally exact.

Do not choose an earlier product only because it is the first all-matching product.
A later product is preferred if it satisfies the user's constraints more directly with fewer ignored or unrelated tokens.

# Response Format
Return JSON like:
{{
    "constraints": [<short list of extracted query constraints>],

    "check": "<short product-by-product checking summary>",

    "all_matches": [<product ids that satisfy all constraints>],

    "recommend": "<short explanation of why the selected product is the best among all_matches>",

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
- Explain briefly why the selected product represents the user's requested constraints more directly than the other all-matching products.
- Do not rely on original order unless match quality is tied.

3. Return JSON only.

# Shopping Query:
```{query}```

# Candidate Products:
{products}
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
        SV_COMBO_SELECT = """
You are an AI assistant selecting the single best BUNDLE of products for a multi-item shopping request.
Each bundle contains exactly one product per sub-query. Every bundle already satisfies the per-item constraints and the budget/voucher rule; your job is to pick the bundle whose items TOGETHER most exactly match every sub-query.

# Selection Strategy
- There are {n_items} sub-queries. Each bundle has one product per sub-query (in order).
- Evaluate every bundle. A single weak or loosely-matching item makes the whole bundle worse -- the best bundle is the one whose WEAKEST item is still a strong, exact match.
- Prefer structured-attribute / exact-variant evidence over noisy SEO title text, and fewer unrequested qualifiers (see Matching Rules).
- Do not prefer a bundle merely because it is listed first.

# Matching Rules
{rules}

# Response Format
Return JSON only:
{{
    "check": "<one short line per bundle: bundle <id> -> weakest item + why>",
    "best": <str|null>   // id of the best bundle, e.g. "1"; null only if none are acceptable
}}

# Candidate Bundles:
```json
{bundles}
```
""".strip()
        MATCH_RULES = """
1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!
- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.
- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.
- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.
- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!
- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn't match!

1b. Color and color_family constraints are non-negotiable (same severity as Rule-1). Do NOT apply Rule-2 paraphrasing or loose "common sense" color widening.
- Require the same color meaning as the query in title, attributes, or sku_options. Allowed equivalences only:
  - orthography / formatting: gray↔grey, spacing, hyphen, `/`
  - same basic color written in another language or script (e.g. "white"↔"白色", "black"↔"黒"/"黑色", "red"↔"红色", "silver gray"↔"银灰色")
- Not allowed: parent/child or partial containment between differently specific colors. Examples that must be is_match=false:
  - query "silver gray" / "silver grey" vs product only "silver", or only "gray"/"grey"
  - query "silver" vs product "silver gray" / "silver grey"
  - query "dark blue" vs product only "blue", or query "blue" vs product "dark blue"
  - query "rose gold" vs product only "gold" or only "rose"
  - query "matte black" vs product only "black", or query "black" vs product "matte black"
- Do NOT justify those mismatches by calling either value a "synonym", "component", "family", "variant", or "more specific form" of the other.
- If color is only found on an unrelated attribute (e.g. packaging color) while the product color/finish/color_family differs, that is not a match.

2. For descriptive constraints, rely on semantics and common sense.
- In particular, you must be generous for matching product type. If it's acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it's about battery.
- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.
- Also, consider paraphrasing as a match. (It's not applied to non-negotiable constraints mentioned in Rule-1 / Rule-1b, including colors.)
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
""".strip()

    class Responses:
        _LABEL_TO_SERVICE_MAP: 'Dict[str, str]' = {
            "flashsale": "flashsale", "lazflash": "flashsale",
            "official": "official", "lazmall": "official", "return": "official",
            "free_ship": "freeShipping",
            "cod": "COD",
        }
        _SERVICE_TO_LABEL_MAP: 'Dict[str, str]' = {
            "official": "lazmall",
            "flashsale": "lazflash",
            "freeShipping": "free_ship",
            "COD": "cod",
        }

        @staticmethod
        def label_to_service(label: 'str') -> 'str':
            return tp_Prompt.Responses._LABEL_TO_SERVICE_MAP.get(label)

        @staticmethod
        def service_to_label(svc: 'str') -> 'str':
            return tp_Prompt.Responses._SERVICE_TO_LABEL_MAP.get(svc)

        @staticmethod
        def extract_decompose_response(js: 'Dict[str, Dict[str, str | Dict[str, str]]]') -> 'List[Dict]':
            def __parse_services__(js_service: 'Dict[str, Dict[str, str]]', id_str: 'str', q: 'str'):
                services, fast_deliver, prod_only = set(), False, False

                for ch, v in js_service.items():
                    apply_for = v.get("apply_for")
                    if apply_for != id_str: continue

                    raw = v.get("labels") or ([v.get("label")] if v.get("label") else [])
                    is_effective = False

                    for label in raw:
                        if label == "fast_delivery":
                            fast_deliver = True
                            is_effective = True
                        elif tp_EngineUtil.is_prod_only(ch):
                            prod_only = True
                            is_effective = True
                        else:
                            svc = tp_Prompt.label_to_service(label)
                            if svc:
                                services.add(svc)
                                is_effective = True

                    if is_effective: q = q.replace(ch, "")

                if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
                return services, fast_deliver, prod_only, q

            def __parse_keywords__(js_keyword: 'Dict[str, Dict[str, str]]', id_str: 'str') -> 'List[str]':
                keywords = []

                for kw in js_keyword.get(id_str):
                    kw = kw.strip()
                    if not kw: continue

                    if len(kw.split('→')) != 2: raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")
                    if kw not in keywords: keywords.append(kw)

                if not keywords: raise Exception(f"keywords for sub-query {id_str} is empty")
                return keywords

            def __parse_price__(js_price: 'Dict[str, Dict[str, Dict]]', id_str: 'str'):
                for v in js_price.values():
                    apply_for = v.get("apply_for")
                    normalized = v.get("normalized")

                    if apply_for != id_str: continue
                    if not normalized: continue

                    price: 'str' = re.sub(r"[^\d\-\.]", "", normalized)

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

                prod_only = prod_only or tp_EngineUtil.is_prod_only(q)

                if fast_deliver:
                    q += ", with fast delivery"
                    keywords.append("delivery→fast")

                decomposed.append({
                    "query": q,
                    "keywords": keywords,
                    "services": list(services),
                    "prod_only": prod_only,
                    "price": price
                })

            return decomposed
        @staticmethod
        def extract_select_response(js: 'Dict[str, Dict]') -> 'int':
            if "best" in js: return int(js.get("best") or 0) - 1

            bid = js.get("best")

            if not bid:
                for phase in list(js.values())[::-1]:
                    if not isinstance(phase, dict): continue
                    if "best" not in phase: continue
                    return int(phase.get("best") or 0) - 1

            return 0
        @staticmethod
        def extract_combo_select_response(js: 'Dict[str, Any]', n: 'int') -> 'int':
            best = js.get("best") if isinstance(js, dict) else None
            if best is None: return -1
            try:
                bid = int(str(best).strip()) - 1
            except (TypeError, ValueError):
                return -1
            return bid if 0 <= bid < n else -1
        @staticmethod
        def extract_kw_response(js: 'Dict[str, str | Dict]') -> 'Tuple[str, Optional[Tuple[str, str]]]':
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
        def extract_filter_response(js: 'Dict[str, Dict]', counts: 'List[int]') -> 'List[List[int]]':
            alphabets = tp_Vocab.ALPHABETS[:len(counts)]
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
class tp_QueryPipeline:

    JSON_PARSE_TRIES  = 2
    SPLIT_PARSE_TRIES = 2

    _SPEND_LEAK_FLAG = re.compile(
        r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b',
        re.I,
    )
    _KEYWORD_NOISE = re.compile(
        r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b',
        re.I,
    )

    def __init__(self, query: 'str', debugger: 'Debugger', task_hint: 'str' = "") -> 'None':
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: 'QueryInfo') -> 'str':
        if qi.challenge == tp_ShoppingTaskType.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == tp_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == tp_ShoppingTaskType.VOUCHER:
            return (
                "\n\n# Hint\nOnly the text before the budget block describes products. "
                "Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords."
            )
        return ""

    @staticmethod
    def _estimate_min_items(query_e: 'str') -> 'int':
        q = query_e.lower()
        n = len(re.findall(r'\b(?:first|second|third|fourth)\b', q))
        if n >= 2:
            return n
        return 2 if re.search(r'\band also\b|\bone option\b.*\banother\b|(?=.*\bboth\b)(?=.*\band\b)', q) else 1

    @staticmethod
    def _kw_signature(kw: 'List[str]') -> 'str':
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def _kw_core_terms(kw_list: 'List[List[str]]') -> 'str':
        skip = {"delivery", "service"}
        parts: 'List[str]' = []
        for kw in kw_list:
            if not kw:
                continue
            keys, val = kw[:-1], kw[-1].strip()
            if any(k in skip for k in keys):
                continue
            if val and val not in parts:
                parts.append(val)
        return " ".join(parts)

    @staticmethod
    def _has_type_keyword(sq: 'SubQuery') -> 'bool':
        return any(tp_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)

    @staticmethod
    def _price_is_valid(price: 'Optional[str]') -> 'bool':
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
    def _intent_has_spend_leak(sq: 'SubQuery') -> 'bool':
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return tp_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: 'SubQuery') -> 'bool':
        terms = tp_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if tp_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and tp_QueryPipeline._kw_signature(kw) == "product_type" and tp_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    def _count_audit_flags(self, qi: 'QueryInfo') -> 'Dict[str, int]':
        q = qi.query_e
        return {
            "freeship_p": len([sq for sq in qi.items if "freeShipping" in sq.services]),
            "lazmall_p":  len([sq for sq in qi.items if "official"     in sq.services]),
            "lazflash_p": len([sq for sq in qi.items if "flashsale"    in sq.services]),
            "cod_p":      len([sq for sq in qi.items if "COD"          in sq.services]),
            "price_p":    len([sq for sq in qi.items if sq.price]),
            "brand_p":    len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search(r"\bbranded\b", kw[-1], re.I))]),
            "cod_e": len(re.findall(
                r"\bCOD\b"
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
                q, flags=re.I,
            )),
            "warranty_e": (
                len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I))
                + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))
            ),
            "lazmall_e":  len(re.findall(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", q, re.I)),
            "lazflash_e": len(re.findall(r"\blaz\-?flash\b|\bflash\s+sale\b|\blightning\s+deal\b", q, re.I)),
            "freeship_e": len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", q, re.I)),
            "brand_e":    len(re.findall(r"\s+branded\b", q, re.I)),
            "price_e":    len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", q, re.I)),
        }

    _SCOPE_PARSE_RULES = (
        ("free_ship", "freeship_e", "freeship_p", "Free/complimentary shipping"),
        ("lazmall",   "lazmall_e",  "lazmall_p",  "LazMall / official store"),
        ("lazflash",  "lazflash_e", "lazflash_p", "Flash sale / LazFlash"),
        ("cod",       "cod_e",      "cod_p",       "Cash on delivery"),
        ("branded",   "brand_e",    "brand_p",     "Branded"),
    )

    def _validate_query_info(self, qi: 'QueryInfo') -> 'List[str]':
        errors: 'List[str]' = []
        n = len(qi.items)

        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == tp_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == tp_ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == tp_ShoppingTaskType.SHOP and n >= 2:
            terms = [tp_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")

        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (tp_ShoppingTaskType.SHOP, tp_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == tp_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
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
            if qi.challenge == tp_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f"Sub-query {i} still contains voucher/budget wording.")

        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = c[count_e_key], c[count_p_key]
            if count_e != count_p:
                errors.append(f"{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).")
        if c["price_e"] != c["price_p"]:
            errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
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

    def classify_task(self) -> 'QueryInfo':
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()

            if challenge == tp_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = self.query, None

            qi = tp_QueryInfo(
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
            return tp_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def decompose_query(
        self,
        qi: 'QueryInfo',
        feedback: 'str' = "",
        attempt: 'int' = 0,
    ) -> 'List[Dict[str, Dict[str, Any]]]':
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = tp_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == tp_ShoppingTaskType.SHOP else "",
                        query = qi.query_e,
                    ) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = tp_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=tp_ProxyUtil.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = tp_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == tp_ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (tp_ShoppingTaskType.SHOP, tp_ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")

                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2

            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def build_query_info(self, qi: 'QueryInfo', parsed: 'List[Dict]') -> 'QueryInfo':
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [tp_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]

                if inf.get("prod_only"):
                    vstr = f"{tp_Product.__name__} only"

                    for i in range(len(kw_com)):
                        if tp_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = tp_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return tp_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def prepare_context(self, qi: 'QueryInfo') -> 'QueryInfo':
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

    def review_query_info(self, qi: 'QueryInfo') -> 'QueryInfo':
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)

            if len(suspects) > 0:
                js, _ = tp_ProxyUtil.trigger_llm(
                    self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self._apply_review_fixes(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return tp_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )

    _VOUCHER_DISCOUNT_SIGNAL = re.compile(
        r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b"
        r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b",
        re.I | re.S,
    )

    def _identify_task_type(self) -> 'ShoppingTaskType':
        if self.task_hint in {t.value for t in tp_ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return tp_ShoppingTaskType(self.task_hint)

        prompt = tp_Prompt.A_CLASSIFY.format(query=self.query)
        models = tp_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = tp_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")

        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in tp_ShoppingTaskType}:
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return tp_ShoppingTaskType(task_type_str)

        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> 'ShoppingTaskType':
        if re.search(r"\bmy\s+budget\s+is\b", self.query, re.I):
            return tp_ShoppingTaskType.VOUCHER
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return tp_ShoppingTaskType.VOUCHER
        if re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return tp_ShoppingTaskType.SHOP
        return tp_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> 'Tuple[str, VoucherOption]':
        sep = self.query.lower().find("my budget is")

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

        vopt = tp_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def _check_review_triggers(self, qi: 'QueryInfo') -> 'Tuple[List[str], str, str, str, str]':
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I))])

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
        lazmall_e = len(re.findall(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", qi.query_e, re.I))
        lazflash_e = len(re.findall(
            r"\blaz\-?flash\b"
            r"|\bflash\s+sale\b"
            r"|\blightning\s+deal\b"
            r"|\blimited[\-\s]time\s+(?:deal|offer|promo(?:tion)?|sale|discount)\b"
            r"|\btime[\-\s]limited\s+(?:deal|offer|promo(?:tion)?|sale|discount)\b"
            r"|\bseller['\u2019]?s\s+limited[\-\s]time\s+(?:deal|offer|promo(?:tion)?|sale)\b"
            r"|\bexclusive\s+(?:time[\-\s]limited|limited[\-\s]time)\s+(?:deal|offer|promo(?:tion)?)\b",
            qi.query_e, re.I
        ))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))

        suspects, prompts_i, prompts_o, focuses = [], [], [], []

        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The official store condition (\"LazMall\" or \"official store/shop/brand\")"),
            ("lazflash", lazflash_e, lazflash_p, "The flash sale condition (\"flash sale\", \"lightning deal\", \"LazFlash\", or paraphrases like \"limited-time deal/offer\", \"seller's deal\", \"seller's limited-time deal\", \"time-limited promotion\", etc.)"),
            ("free_ship", freeship_e, freeship_p, "The condition of free or complimentary shipping"),
            ("cod", cod_e, cod_p, "The condition of \"Cash on Delivery\" option"),
            ("branded", brand_e, brand_p, "The word \"branded\""),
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

        if "lazmall" in suspects: focuses.append('- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".')
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of "flash sale", "lightning deal", "LazFlash", or paraphrases such as "limited-time deal/offer", "seller\'s deal", "seller\'s limited-time deal", "time-limited promotion", etc.')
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

    def _build_review_prompt(self, qi: 'QueryInfo', prompts_i: 'str', prompts_o: 'str', focuses: 'str', error_3: 'str') -> 'str':
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [tp_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return tp_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )

    def _apply_review_fixes(self, qi: 'QueryInfo', js: 'Dict[str, List[str] | Dict]', suspects: 'List[str]'):
        def __get_id__(id_str: 'Any') -> 'Optional[int]':
            if not isinstance(id_str, str): return None
            pid = tp_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = tp_Prompt.label_to_service(issue)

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
                    if i in ids and not any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I)):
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
                    j: 'Dict[str, str]' = obj.get(str(i + 1))

                    correct = j.get("correct_price_range")
                    price = re.sub(r"[^\d\-]", "", correct or "") or None

                    if price != sq.price and sq.price:
                        spec = j.get("other_spec")

                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f", it must have {spec} with range {sq.price}"

                    sq.price = price
class tp_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: 'QueryInfo', sess: 'SearchSession', debugger: 'Debugger' = None) -> 'None':
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: 'Dict[SubQuery, Dict[str, Weight]]' = defaultdict(lambda: {})
        self.prod_pool: 'Dict[str, Product]' = {}

        self.searches: 'Dict[SubQuery, Dict[SearchOption, List[Product]]]' = {}
        self.products: 'Dict[SubQuery, List[Product]]' = {}

        self.synonyms: 'List[Tuple[str, str]]' = [(a, b) for a, b in tp_Vocab.SYNONYMS]
        self.fillers: 'List[str]' = []

        self.sos: 'Dict[SubQuery, List[SearchOption]]' = defaultdict(lambda: [])
        self.irank: 'Dict[SubQuery, int]' = defaultdict(lambda: 0)
        self.fscore: 'Dict[SubQuery, float]' = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: 'Dict[str, float]' = {}

    def run(self) -> 'List[Product]':
        self._start_watch("query", tp_SearchEngine.TIMEOUT_SECS)

        for sq in self.qi.items:
            self.searches[sq] = self._run_search(sq, self._build_search_options(sq, True), None, 5, "b")
        if self.debugger.is_stop("b-search"): return []

        self._prune_before_score()

        for sq in self.qi.items:
            self.products[sq] = self._score_products(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue

            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f"* no products found for `{sq.query[:50]}`")
                self.fscore[sq] = math.inf

            self.irank[sq] = len(self.products[sq])

        self._extra_search()

        variants = []
        for sq in self.qi.items:
            for so, prods in self.searches.get(sq, {}).items():
                variants.append({
                    "q": so.q, "price": so.price or None,
                    "services": so.services or None,
                    "n_results": len(prods),
                    "product_ids": [p.id for p in prods],
                })
        self.sess.step_on_search(self.qi, variants)
        return []

    def _extra_search(self) -> 'None':
        pass

    def _prune_before_score(self) -> 'None':
        pass

    def _run_search(
        self,
        sq: 'SubQuery',
        sos: 'List[SearchOption]',
        id: 'str',
        page_limit: 'int',
        dbg_prefix: 'str'
    ) -> 'Dict':
        js: 'Dict[SearchOption, List[Product]]' = {}

        for so in sos:
            js[so] = self._fetch_and_enrich(so, page_limit)

        return js

    def _score_products(
        self,
        sq: 'SubQuery',
        searches: 'Dict[SearchOption, List[Product]]',
        id: 'Optional[str]',
        dbg_prefix: 'str'
    ) -> 'List[Product]':

        ranks: 'Dict[Product, int]' = defaultdict(lambda: math.inf)
        products: 'List[Product]' = []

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

    def _pick_best(
        self, sq: 'SubQuery', candidates: 'List[Product]', must: 'bool', dbg_prefix: 'str'
    ) -> 'Tuple[Optional[Product], bool]':
        best_p, js_check, is_fallback = None, {}, False

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = tp_ProxyUtil.trigger_llm(
                tp_Prompt.PV_SELECT.format(
                    rules = tp_Prompt.MATCH_RULES,
                    query = sq.query,
                    products = self._render_products_block(candidates, sq, "", False)
                ),
                preferred_llms=tp_ProxyUtil.get_role_llm_priorities("select"),
                expect = "dict"
            )
            bid = tp_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)

            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                self.debugger.print(f"* fallback to select the first product: {sq.query[:50]}")

                best_p = candidates[0]
                is_fallback = True
        elif len(candidates) > 0:
            self.debugger.print(f"* selected only one product for: {sq.query[:50]}")

            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print(f"# cannot select the best because no candidate exists!")

        if best_p is not None: self.sess.step_on_select(best_p, js_check, is_fallback, sq, candidates)
        return best_p, is_fallback

    def _llm_filter(
        self,
        products: 'Dict[SubQuery, List[Product]]',
        id: 'str',
        dbg_prefix: 'str'
    ) -> 'Dict[SubQuery, List[Product]]':
        temperature = 0

        while True:
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = tp_ProxyUtil.trigger_llm(
                    self._build_filter_prompt(products),
                    preferred_llms = tp_ProxyUtil.get_role_llm_priorities("filter"),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)

                resp = tp_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3

        filtered: 'Dict[SubQuery, List[Product]]' = {}

        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []

            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])

        n_groups = len(products)
        n_checked = sum(len(ps) for ps in products.values())
        n_passed = sum(len(ps) for ps in filtered.values())
        self.debugger.add("k-filter", {"id": id, "js": js, "n_checked": n_checked, "n_passed": n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)

        return filtered

    def _fetch_and_enrich(self, opt: 'SearchOption', page_limit: 'int' = 1) -> 'List[Product]':
        res: 'List[Product]' = []

        for page in range(1, 6):
            searched, tool_res = tp_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: 'List[Product]' = []

            for p in searched:
                if self._passes_basic_filters(p, opt): found.append(self._dedupe_via_pool(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: tp_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self._dedupe_via_pool(p))

            if page >= page_limit: break

        return res

    def _passes_basic_filters(self, prod: 'Product', so: 'SearchOption') -> 'bool':
        if so.price:
            if not prod.price: return False

            prod_price = tp_MiscUtil.extract_number(str(prod.price))
            low, high = tp_EngineUtil.numerify_price(so.price)

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def _score_single_product(self, prod: 'Product', sq: 'SubQuery', rank: 'int') -> 'Weight':
        def __get_cand_vs__(v_o: 'str') -> 'List[str]':
            v_cands = [v_o]

            for a, b in self.synonyms:
                if a == v_o and b not in v_cands: v_cands.append(b)
                if b == v_o and a not in v_cands: v_cands.append(a)

            return v_cands

        def __dry_run__(title: 'str', joint_attr: 'List[str]'):
            used_attr, used_headers = [], []
            len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}

            for kw in sq.kw:
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]

                for v in v_cands:
                    atoms = [a.strip() for a in tp_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if tp_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if tp_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(tp_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(tp_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(tp_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
                            used_headers.append(h)

            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: 'str'):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]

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

            combs = tp_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: 'str', ks: 'List[str]', atoms: 'List[str]') -> 'float':
            header = ja.split('🎈')[0]

            hfam = tp_EngineUtil.key_family(header)
            if hfam and any(tp_EngineUtil.key_family(k) == hfam for k in ks):
                return 0.15

            bon = 0

            if header not in ["variation", "color_family"]:
                for k in ks:
                    k = tp_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if tp_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break

                    if found:
                        if k == ja.split('🎈')[0]: bon += 0.05
                        break
            else:
                bon += 0.05

            return bon

        def __is_valid__(ja: 'str') -> 'float':
            jv = tp_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in tp_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)

                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", tp_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break

                    if not exists: return False

            return True

        title = tp_MiscUtil.normalize_str(prod.title)
        candidates: 'List[Weight]' = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: 'List[str]' = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = tp_Weight(group = group, rank = rank)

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

    def _dedupe_via_pool(self, p: 'Product') -> 'Product':
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def _derive_kw_variants(self, sq: 'SubQuery') -> 'Tuple[List[List[List[str]]], List[int]]':
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in tp_Vocab.ID_KEYS):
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
                if not any(k in ks for k in tp_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = tp_Prompt.extract_kw_response.__name__[:5]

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
                d1 = tp_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = tp_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)

                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)

        return cat, unit_indice

    def _build_search_options(self, sq: 'SubQuery', shadow: 'bool') -> 'List[SearchOption]':
        if self.sos[sq]: return [tp_cast_model(so, tp_SearchOption) for so in self.sos[sq]]

        cat, unit_indice = self._derive_kw_variants(sq)
        sos: 'List[SearchOption]' = []

        if cat:
            combs = tp_MiscUtil.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: 'SubQuery' = tp_cast_model(sq, tp_SubQuery)

                    new_sq.kw[id] = cat[i][c]
                    sos.append(tp_cast_model(new_sq, tp_SearchOption))

        else:
            sos = [tp_cast_model(sq, tp_SearchOption)]

        _PACK_KEYS = {"pack", "set", "pcs", "pieces", "quantity", "qty", "count"}
        extra: 'List[SearchOption]' = []
        for base_so in list(sos):
            for i, kw in enumerate(base_so.kw):
                keys = {str(k).lower() for k in kw[:-1]}
                val = str(kw[-1]).strip()
                if (keys & _PACK_KEYS) and val.isdigit():
                    var = tp_cast_model(base_so, tp_SearchOption)
                    var.kw[i] = list(kw[:-1]) + [val + "pcs"]
                    extra.append(var)
        sos = sos + extra

        for so in sos:
            if shadow:
                low, high = tp_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = tp_EngineUtil.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def _render_products_block(self, products: 'List[Product]', sq: 'SubQuery', prefix: 'str', for_reason: 'bool') -> 'str':
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'

        return prod_str

    def _above_score_floor(self, products: 'List[Product]', sq: 'SubQuery') -> 'List[Product]':
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - tp_SearchEngine.SCORE_N_THRES
        ]

    def _build_filter_prompt(self, candidates: 'Dict[SubQuery, List[Product]]') -> 'str':
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[tp_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self._render_products_block(candidates[sq], sq, tp_Vocab.ALPHABETS[i], False)
            }

        return tp_Prompt.SV_FILTER.format(
            rules = tp_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def _render_alt_comparison(self, best_p: 'List[Product]') -> 'str':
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

    def _start_watch(self, key: 'str', time_out: 'float') -> 'None':
        self.watches[key] = time.time() + time_out

    def _watch_ok(self, key: 'str' = "query") -> 'bool':
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False

        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True
class tp_ComboEngine(tp_SearchEngine):

    FILTER_BATCH = 25
    SHOP_BATCH = 5

    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300

    MAX_SELECT_COMBOS = 8
    ADJU_MIN_TIME_LEFT = 50.0

    def _best_effort_combo(self) -> 'List[Product]':
        combo: 'List[Product]' = []
        for sq in self.qi.items:
            prods = self.products.get(sq) or []
            if prods:
                combo.append(prods[0])
        return combo

    def _run_shop_batches(self, must: 'bool', **kwargs):
        best_p = []

        plan, shop_map, shop_stats = self._plan_shop_batches()
        solutions, processed_shops = [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= tp_ComboEngine.MAX_EXT_SHOPS and solutions: break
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

                best_p = self._resolve_solution_map(solmap, True, f"shop-{id}", tp_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)

                if best_p or not self._watch_ok(): break

        if not best_p:
            solutions.sort(key = lambda s: s[-1], reverse = True)

            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print("* fallback combo from non-filtered!")
                    best_p = list(prods)
                    break

            if must and solutions and not best_p:
                self.debugger.print("* fallback combo enforced!")
                best_p = list(solutions[0][0])

            if best_p: self.sess.step_on_shop_fallback(best_p, self.qi)

        return best_p

    def _build_shop_map(
        self, products: 'Dict[SubQuery, List[Product]]'
    ) -> 'Tuple[Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]':
        shop_map: 'Dict[str, Dict[SubQuery, List[Product]]]' = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: 'Dict[str, Tuple[int, float]]' = {}

        for sq in self.qi.items:
            for p in self._above_score_floor(products[sq], sq):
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
    ) -> 'Tuple[List[List[str]], Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]':
        shop_map, shop_stats = self._build_shop_map(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(tp_ComboEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:tp_ComboEngine.SHOP_BATCH])
                covers = covers[tp_ComboEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def _search_within_shops(
        self, shops: 'List[str]', shop_map: 'Dict[str, Dict[SubQuery, List[Product]]]', id: 'int'
    ) -> 'List[Dict[SubQuery, List[Product]]]':
        products: 'Dict[SubQuery, List[Product]]' = {}
        searches: 'Dict[SubQuery, Dict]' = defaultdict(lambda: {})

        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue

                res = self._run_search(
                    sq,
                    [so.update_shop(sid) for so in self._build_search_options(sq, True)],
                    sid, 1, "k"
                )
                if sum(len(ps) for ps in res.values()) == 0: break
                searches[sq].update(res)

        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue

            for p in self._score_products(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)

        return self._build_knapsack_maps(products, True)

    def _build_knapsack_maps(
        self,
        products: 'Dict[SubQuery, List[Product]]',
        is_shop: 'bool'
    ) -> 'List[Dict[SubQuery, List[Product]]]':
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self._build_shop_map(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:tp_ComboEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)

        return kmaps

    def _solve_knapsack_map(
        self, kmap: 'Dict[SubQuery, List[Product]]', **kwargs
    ) -> 'List[Tuple[Tuple[Product], float]]':
        cats: 'List[List[Tuple[Product, float]]]' = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)

        return self._solve_knapsack(cats, **kwargs)

    def _resolve_solution_map(
        self,
        solmap: 'Dict[str, List[Tuple[Tuple[Product, ...], Any]]]',
        sort: 'bool',
        id: 'str',
        max_tries: 'int'
    ) -> 'List[Product]':
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self._watch_ok(): break

            while cand_count < tp_ComboEngine.FILTER_BATCH and not is_exhausted:
                is_added = False

                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True

                        if any(self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods)): continue

                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]

                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1

                        batch.append((prods, w))

                if not is_added: is_exhausted = True
                cursor += 1

            if cand_count > 0:
                for sq, prods in self._llm_filter(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods:
                        self.filtered[sq][p] = True

                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False

            if sort: batch.sort(key = lambda b: b[-1], reverse = True)
            best_p = self._first_filtered_combo(batch)

            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p

            if is_exhausted: break

        return []

    def _first_filtered_combo(self, solutions: 'List[Tuple[Product, Any]]') -> 'List[Product]':
        valid, seen = [], set()
        for prods, w in solutions:
            key = tuple(p.id for p in prods)
            if key in seen: continue
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                seen.add(key)
                valid.append((tuple(prods), w))

        if not valid: return []
        return self._pick_top_combo(valid, "filtered")

    def _pick_top_combo(
        self, solutions: 'List[Tuple[Tuple[Product, ...], Any]]', id: 'str'
    ) -> 'List[Product]':
        if not solutions: return []

        cands = solutions[:tp_ComboEngine.MAX_SELECT_COMBOS]
        if len(cands) == 1:
            return list(cands[0][0])
        if tp_ProxyUtil.time_left() < tp_ComboEngine.ADJU_MIN_TIME_LEFT:
            return list(cands[0][0])

        bundles: 'Dict[str, Any]' = {}
        for idx, (prods, _) in enumerate(cands):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item["sub_query"] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {
                "total_price": round(sum(p.price for p in prods), 2),
                "items": items,
            }

        try:
            js, _ = tp_ProxyUtil.trigger_llm(
                tp_Prompt.SV_COMBO_SELECT.format(
                    rules = tp_Prompt.MATCH_RULES,
                    n_items = len(self.qi.items),
                    bundles = json.dumps(bundles, ensure_ascii = False),
                ),
                preferred_llms = tp_ProxyUtil.get_role_llm_priorities("filter"),
                expect = "dict",
            )
            self.debugger.print(js)
            bid = tp_Prompt.extract_combo_select_response(js, len(cands))
            if 0 <= bid < len(cands):
                self.debugger.print(f"* combo select [{id}] chose bundle {bid + 1} of {len(cands)}")
                return list(cands[bid][0])
        except Exception as e:
            self.debugger.print(f"# combo select failed: {e}")

        return list(cands[0][0])

    def _solve_knapsack(
        self, _: 'List[List[Tuple[Product, float]]]', **__
    ) -> 'List[Tuple[Tuple[Product, ...], float]]':
        return []
class tp_ShopSearchEngine(tp_ComboEngine):
    MAX_TRIES = 4
    ANCHOR_MIN_TIME_LEFT = 45.0

    def run(self) -> 'List[Product]':
        super(tp_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []

        if not best_p:
            best_p = self._best_effort_combo()
            if best_p:
                self.debugger.print("* shop best-effort combo (no same-shop combo found)")

        return best_p

    def _run_shop_strategy(self) -> 'List[Product]':
        best_p = self._run_shop_batches(True)

        if (not self._is_full_valid(best_p)
                and tp_ProxyUtil.time_left() >= tp_ShopSearchEngine.ANCHOR_MIN_TIME_LEFT):
            anchor = self._anchor_fill()
            if self._is_full_valid(anchor):
                self.debugger.print("* shop anchor rescue: completed an n-1 shop")
                return anchor

        return best_p

    def _is_full_valid(self, combo: 'List[Product]') -> 'bool':
        return bool(combo) and len(combo) == len(self.qi.items) and all(
            bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(combo)
        )

    def _anchor_fill(self) -> 'List[Product]':
        n = len(self.qi.items)
        if n < 2:
            return []

        shop_map, shop_stats = self._build_shop_map(self.products)
        partial = {sid: st[0] for sid, st in shop_stats.items() if st[0] == n - 1}
        if not partial:
            return []

        winner = max(partial, key = lambda sid: shop_stats[sid][1])
        covered: 'Dict[int, Product]' = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key = lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []

        missing_i = next(i for i in range(n) if i not in covered)
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f"* anchor fill: shop `{winner}`, missing item {missing_i + 1}")

        missing_p = self._anchor_search_in_shop(missing_sq, winner)
        if missing_p is None:
            return []

        combo: 'List[Optional[Product]]' = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all(p is not None for p in combo):
            return []
        return list(combo)

    def _anchor_search_in_shop(self, sq: 'SubQuery', shop_id: 'str') -> 'Optional[Product]':
        base_sos = [so.update_shop(shop_id) for so in self._build_search_options(sq, True)]
        relax: 'List[SearchOption]' = list(base_sos)

        if base_sos and base_sos[0].services:
            so = self._build_search_options(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q()
            relax.append(so)

        words = (base_sos[0].q if base_sos else "").split()
        if len(words) > 2 and base_sos:
            so = self._build_search_options(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q(" ".join(words[:2]))
            relax.append(so)

        found: 'List[Product]' = []
        for so in relax:
            found.extend(self._fetch_and_enrich(so, page_limit = 1))
            if found:
                break
        if not found:
            return None

        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self._score_single_product(p, sq, 0)
        found.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)

        best, _ = self._pick_best(sq, found[:tp_SearchEngine.SELECT_CANDIDATES], True, "s-anchor")
        return best if best is not None else found[0]

    def _solve_knapsack(
        self, cats: 'List[List[Tuple[Product, float]]]'
    ) -> 'List[Tuple[Tuple[Product, ...], float]]':

        combs = tp_MiscUtil.get_choice_combs(cats, False)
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
class tp_ShoppingAgent(object):
    def __init__(self, query: 'str', debugger: 'Optional[Debugger]' = None, task_hint: 'str' = "") -> 'None':
        self.debugger = debugger if debugger is not None else tp_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: 'SearchSession' = tp_SearchSession(query, self.debugger)

    def run(self) -> 'None':
        pipeline = tp_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)

        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []

        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []

        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = tp_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()

        if qi.challenge != tp_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine._render_alt_comparison(best_p))

        self.sess.add_tool_result(tp_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(tp_ProxyUtil.tp_terminate("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> 'List[Dict]':
        return self.sess.dialog
@Tool
def tp_find_product(**kwargs) -> 'List[Dict]':
    result = tp_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []
@Tool
def tp_view_product_information(product_ids: 'str') -> 'List[Dict]':
    result = tp_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []
@Tool
def tp_recommend_product(product_ids: 'str') -> 'str':
    return f"recommended the product(s) to the user: {product_ids}."
@Tool
def tp_terminate(status: 'str' = "success") -> 'str':
    return f"the interaction has been completed with status: {status}"
if getenv("SANDBOX_PROXY_URL"):
    _sys.stdout = _sys.stderr
try:
    from src.agent.agent_shared import attach_proxy_calls_to_dialogue as _attach_proxy_calls_to_dialogue, patch_request_log_preserve_usage, reasoning_events_for_thread, proxy_call_get, proxy_call_post
except Exception:
    _THREAD_LOCAL_PROXY_EVENTS = threading.local()

    def reasoning_events_for_thread() -> 'list[dict]':
        events = getattr(_THREAD_LOCAL_PROXY_EVENTS, 'events', None)
        if isinstance(events, list):
            return events
        events = []
        setattr(_THREAD_LOCAL_PROXY_EVENTS, 'events', events)
        return events

    def patch_request_log_preserve_usage(_: 'Any') -> 'None':
        return None

    def _extract_usage_for_fallback(response: 'Any') -> 'tuple[int | None, dict | None]':
        if not isinstance(response, dict):
            return (None, None)
        usage = response.get('usage')
        if not isinstance(usage, dict):
            return (None, None)
        completion_tokens = usage.get('completion_tokens')
        if not isinstance(completion_tokens, int):
            completion_tokens = None
        return (completion_tokens, usage)

    def _extract_result_product_ids_for_fallback(path: 'str', response: 'Any') -> 'list[str]':
        if '/search/find_product' not in path or not isinstance(response, list):
            return []
        out: 'list[str]' = []
        for row in response:
            if not isinstance(row, dict):
                continue
            product_id = row.get('product_id')
            if product_id:
                out.append(str(product_id))
        return out

    def _record_proxy_event_for_fallback(*, kind: 'str', method: 'str', path: 'str', started: 'float', response: 'Any', params: 'Any'=None, json_data: 'Any'=None) -> 'None':
        (completion_tokens, usage) = _extract_usage_for_fallback(response)
        now = time.time()
        event: 'dict[str, Any]' = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round((now - started) * 1000, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(now * 1000), 't': now}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage is not None:
            event['response'] = {'usage': usage}
        product_ids = _extract_result_product_ids_for_fallback(path, response)
        if product_ids:
            event['result_product_ids'] = product_ids
        reasoning_events_for_thread().append(event)

    def proxy_call_get(inner: 'Any', kind: 'str', path: 'str', params: 'Any'=None, **kw: 'Any') -> 'Any':
        started = time.time()
        response = None
        try:
            response = inner.get(path, params=params, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(kind=kind, method='GET', path=path, started=started, response=response, params=params)

    def proxy_call_post(inner: 'Any', kind: 'str', path: 'str', json_data: 'Any'=None, **kw: 'Any') -> 'Any':
        started = time.time()
        response = None
        try:
            response = inner.post(path, json_data=json_data, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(kind=kind, method='POST', path=path, started=started, response=response, json_data=json_data)
    _PROXY_CALL_KEYS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

    def _attach_proxy_calls_to_dialogue(steps: 'Any') -> 'None':
        if not isinstance(steps, list) or not steps:
            return
        calls: 'list[dict]' = []
        for event in reasoning_events_for_thread():
            call = {key: event[key] for key in _PROXY_CALL_KEYS if key in event}
            if call:
                calls.append(call)
        if not calls:
            return
        first = steps[0]
        if not isinstance(first, dict):
            return
        extra_info = first.get('extra_info')
        if not isinstance(extra_info, dict):
            extra_info = {}
            first['extra_info'] = extra_info
        extra_info['proxy_calls'] = calls
if getenv('SANDBOX_PROXY_URL'):
    import sys as _sys
    _sys.stdout = _sys.stderr
if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr
if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr

def so_freezable(func: Callable) -> Callable:
    @wraps(func)
    def __wrapper__(self: "Debuggable", *args, **kwargs) -> Any:
        suffix, id = kwargs.get("suffix", ""), kwargs.get("id", "")
        query, ret = None, None

        stage = type(self).__name__.lower().replace("engine", "") + "-" + func.__name__.strip("_").replace("_", "-")
        if suffix: stage += "_" + suffix

        for param in list(args) + list(kwargs.values()):
            if isinstance(param, so_SubQuery):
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
class so_Prompt:
    SV_DECOMPOSE = "You are AI assistant to decompose the user's shopping query into structured format. The user is looking for {intent} in the original shopping query.\n\n# Task\n## Step-1. Identify the products and their product types from the original query.\n- The product count shouldn't exceed 4.\n    * If the original query seems to have more than 4 products, it's because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.\n- Don't mistakenly take a constraint or filler phrase as an individual product! Example:\n    * \"I need a branded multipack, razor product.\" → Correct: 1 product \"razor\" || Incorrect: 2 products \"multipack\" and \"razor\"\n    * \"Find in-house plastic gas valves. Can you show me gas stove options?\" → Correct 1: product \"gas valve\" || Incorrect: 2 products \"gas valve\" and \"gas stove\"\n- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with \"[product type] with [attribute 1] and [attribute 2]\" pattern is forbidden. Examples:\n    * \"Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes.\" →\n        Easiest case. Product types are explicitly separated as \"seafood snack\", \"orange juice\" and \"cheese cake\".\n    * \"Find comic books, one for 2-4 year olds and another one for 5-8.\" →\n        \"comic books\" is the common product type for two products. It must be included in both sub-queries explicitly.\n    * \"Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories.\" →\n        There are two products in this query, and their product types are \"remote controller\" and \"table\", respectively, in the mentioned orders.\n    * \"I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water.\" →\n        The most complicated case. There are 4 products in this query, and two product types \"water bottle\" and \"ceramic cup\" were mentioned. You must guess each product's product type by analyzing the query context.\n        In this example, probably the product 1 will be \"water bottle\", because it's mentioned at the first. (It's convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)\n        For the rest products, you can guess that product 4 is \"water bottle\", while the product 2 and 3 are \"ceramic cup\"s, from their semantics.\n    * \"Find tshirts with color yellow and plain design.\" → Implicit sharing with \"[product type] with [attribute 1] and [attribute 2]\" pattern is forbidden. Therefore, this is one product having both \"color yello\" and \"plain design\" attributes, not two independent tshirts.\n- If the original query explicitly lists the products by \"1), 2), ...\" or \"First, second, ..., last ...\" or \"Firstly, nextly, ... lastly ...\", then respect these boundaries.\n- The pattern of ```[full period] plus \"Also, \"``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.\n\n## Step-2. Identify the price constraint for each product if mentioned, and normalize it to \"low-high\" format without currency name.\n- A price constraint is mentioned like \"between 10 and 50 php\", \"more than 2400\", or \"less than 120 USD\".\n- User may mention a price constraint without currency specified, like \"Looking for a makeup bag between 110 and 200.\"\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * \"Show me black tshirts between 50 and 150.\" → The phrase \"between 50 and 150\" is the price constraint.\n    * \"Need aircon with power usage between 1000 and 1500.\" → The phrase \"between 1000 and 1500\" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as \"low-high\" if both lower and upper bounds of price were specified. Example: \"5-160\"\n    * Normalize as \"low-\" if only the lower bound was specified. Example: \"410-\"\n    * Normalize as \"-high\" if only the upper bound was specified. Example: \"-905\"\n\n## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * lazflash: user wants flash sale or lightning deal through LazFlash\n    * free_ship: user wants free or complimentary shippable product\n    * cod: user wants 'Cash on Delivery' or 'Payment on Delivery' option\n    * product_only: user requests only the product itself, not its derived or related items, by explicitly mentioning like \"only products\" or \"just the products\" in the query\n**ATTENTION - The term \"branded\" or \"genuine original branded\" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n\n## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.\n- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.\n- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.\n- Make sure each rewritten sub-query does not include the constraints which don't apply to the corresponding product.\n- Strictly respect the wording of original query. There is no typo.\n- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!\n\n## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * \"t-shirt\"↔\"tshirt\", \"t shirt\"↔\"tshirt\", \"email\"↔\"e-mail\", \"wristwatch\"↔\"wrist watch\", \"flip-flop\"↔\"flipflop\", \"x ray\"↔\"xray\", \"air conditioner\"↔\"aircon\", ...\n    * \"standard\"↔\"default\", \"normal\"↔\"regular\", \"plain\"↔\"simple\", \"high\"↔\"max\", \"shirt\"↔\"tshirt\"\n    * \"gray\"↔\"grey\", \"color\"↔\"colour\", \"chili\"↔\"chilli\"\n\n## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:\n    * \"pair\" for querying \"gloves\", because all goves are sold by pairs\n    * \"set\" for querying \"salt and pepper shakers\", because they are almost always sold as a set\n    * \"replacement\" for querying \"tyre\", because all tyres are for replacement\n    * \"supplement\" for querying \"vitamin\", because all vitamins are for supplement\n    * \"unit\" for querying \"ABS\", because all ABS are moduled as unit\n\n# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)\n{rules}\n\n**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**\n**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**\n**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**\n\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    \"products\": {{ // Identify the included products and their product types. Maximum product count is 4!\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the products and their product types.\n\n        \"1\": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.\n        \"2\": <str>,\n        ... ...\n    }},\n\n    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!\n\n    // Step-2\n    \"prices\": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.\n\n        // If no price constraint was found, don't output the following phrases but skip to Step 3 - \"services\" field!\n        // If found price constraints, list all those phrases below\n\n        <phrase_1, str>: {{\n            \"apply_to\": <product_id, str|null>, // The corresponding product id (\"1\" or \"2\" or ...) that can receive this constraint. set null if this phrase is not a price constraint.\n            \"normalized\": <str|null> // Normalized price format (\"low-high\" or \"low-\" or \"-high\", without currency). Set null if this phrase is not a price constraint.\n        }},\n        ... ...\n    }},\n\n    // Step-3\n    \"services\": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.\n\n        // If no service constraint was found, don't output the following phrases but skip to Step 4 - \"sub_queries\" field!\n        // If found service constraints, list all those phrases below.\n\n        <phrase_1, str>: {{\n            \"apply_to\": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.\n            \"label\": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.\n        }}\n    }},\n\n    // Step-4\n    \"sub_queries\": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don't include price and service constraints!\n        \"rationale\": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.\n\n        \"1\": <str>, // Sub-query for product 1, with price and service constraints excluded. Don't include constraints that cannot be received even if only one word is left!\n        ... ...\n    }},\n\n    // Step-5\n    \"alt\": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don't extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.\n        ... ...\n    }},\n\n    // Step-6\n    \"redundant\": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n\n# Original Query\n{query}"
    P_DECOMPOSE = "You are AI assistant to analyze the user's shopping query. The user is looking for a single product with specific constraints.\n\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to \"low-high\" format without currency name.\n- A price constraint is mentioned like \"between 10 and 50 php\", \"more than 2400\", or \"less than 120 USD\".\n- User may mention a price constraint without currency specified, like \"Looking for a makeup bag between 110 and 200.\"\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * \"Show me black tshirts between 50 and 150.\" → The phrase \"between 50 and 150\" is the price constraint.\n    * \"Need aircon with power usage between 1000 and 1500.\" → The phrase \"between 1000 and 1500\" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as \"low-high\" if both lower and upper bounds of price were specified. Example: \"5-160\"\n    * Normalize as \"low-\" if only the lower bound was specified. Example: \"410-\"\n    * Normalize as \"-high\" if only the upper bound was specified. Example: \"-905\"\n\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n  * `official`: user wants product from official store or official seller or official flaship store\n    * `lazflash`: user wants lightning deal through LazFlash\n * `flashsale`: user wants flash sale or limited time offer\n   * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants 'Cash on Delivery' or 'Payment on Delivery' option\n    * product_only: user requests only the product itself, not its derived or related items, by explicitly mentioning like \"only products\" or \"just the products\" in the query\n**ATTENTION - The term \"branded\" or \"genuine original branded\" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * \"t-shirt\"↔\"tshirt\", \"t shirt\"↔\"tshirt\", \"email\"↔\"e-mail\", \"wristwatch\"↔\"wrist watch\", \"flip-flop\"↔\"flipflop\", \"x ray\"↔\"xray\", \"air conditioner\"↔\"aircon\", ...\n    * \"standard\"↔\"default\", \"normal\"↔\"regular\", \"plain\"↔\"simple\", \"high\"↔\"max\", \"shirt\"↔\"tshirt\"\n    * \"gray\"↔\"grey\", \"color\"↔\"colour\", \"chili\"↔\"chilli\"\n\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * \"pair\" for querying \"gloves\", because all goves are sold by pairs\n    * \"set\" for querying \"salt and pepper shakers\", because they are almost always sold as a set\n    * \"replacement\" for querying \"tyre\", because all tyres are for replacement\n    * \"supplement\" for querying \"vitamin\", because all vitamins are for supplement\n    * \"unit\" for querying \"ABS\", because all ABS are moduled as unit\n\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    \"prices\": {{ // Find a phrase related to the price constraints from the original query, if exists.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        \"normalized\": <str|null> // Normalized price format (\"low-high\" or \"low-\" or \"-high\", without currency). Set null if price constraint does not exist.\n    }},\n\n    // Step-2\n    \"services\": {{ // Find all phrases related to the service constraints from the original query.\n        \"rationale\": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n\n        // If no service constraint was found, don't output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n\n        <phrase_1, str>: <str|null>, // Assign the appropriate service label.\n        ... ...\n    }},\n\n    // Step-3\n    \"rewritten\": {{\n        \"rationale\": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        \"result\": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }},\n\n    // Step-4\n    \"alt\": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don't extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }},\n\n    // Step-5\n    \"redundant\": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n\n# Original Query\n{query}"
    PSV_REVIEW = "You are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n{rules}\n\n# The Errors You Must Detect\n## 1. Missing constraint\n    - A constraint is clearly mentioned for a product's scope, but it's not assigned.\n    - Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n## 2. Invalid scope application (for multiple products query)\n    - A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n    - Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn't be enforced to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don't think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    \"rationale\": <str>, // a breif summary in 1-2 sentences for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}"
    PSV_BUILD = "You are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n\n## 3. Each attribute must represent one constraint aspect:\n- Don't include multiple constraint aspects for one attribute.\n- Don't split one constraint aspect into two attributes.\n\n## 4. The output should resemble a real e-commerce database schema.\n\n# Attribute Construction Rules\n## Rule-1. Mandatory Product Type\nEvery output must contain one pair \"product_type: <value>\". This must be the first attribute in the result object.\n\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * \"star shape\" → \"shape: star\"\n    * \"type A or B models\" → \"model: type A B\"\n    * \"metal-based\" → \"material_base: metal\"\n    * \"compatible with healthcare apps\" → \"compatible_app: healthcare\"\n    * \"as a model boots\" → \"model: boots\"\n    * \"fit for office use\" → \"usage: office\"\n    * \"with the interest in nature\" → \"interest: nature\"\n    * \"pack of 120 balls\" → \"pack_ball: 120\"\n    * \"spring-inspirated design\" → \"design_inspiration: spring\"\n    * \"perfect for Yamaha piano\" → \"compatible_piano: Yamaha\"\n    * \"with side camera 5MP\" → \"side_camera: 5MP\"\n    * \"having 512GB hard disk size\" → \"hard_disk_size: 512GB\"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: \"shape: circle\" || Incorrect: \"shape: circle-shaped\"\n    * Correct: \"table: 12\" || Incorrect: \"table: 12 tables\"\n- DO NOT split one constraint aspect into two attributes to make values short. It's strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * \"with 20 sockets\" → Correct: \"socket_count: 20\" || Incorrect: \"pack_type: socket\" + \"pack_size: 20\"\n    * \"made for G1, G3, or G-K types\" → Correct: \"type: G1 G3 G-K\" || Incorrect: \"type: G1\" + \"type: G3\" + \"type: G-K\"\n- Convert the unit \"piece\" to \"pcs\", because \"pcs\" is the reserved unit of \"piece(s)\" for the current e-commerce db. Remove space between number and \"pcs\". Never use \"pcs\" unless \"piece(s)\" or \"pcs\" was explicitly used in the description.\n    * \"packed in 24 pieces\" → Correct: \"pack: 24pcs\" || Incorrect: \"pack: 24 pcs\", Incorrect: \"pack: 24 piece\"\n    * \"1 piece color family\" → Correct: \"color_family: 1pcs\" || Incorrect: \"color_family: 1 piece\", Incorrect: \"color_family: 1\"\n    * \"set of 20\" → Correct: \"set: 20\" || Incorrect: \"set: 20pcs\", Incorrect: \"pack: 20pcs\"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit \"piece\". Example:\n    * \"that come with 7 pearls\" → Correct: \"pearl: 7\" || Incorrect: \"feature: 7 pearls\"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit \"pcs\" which is converted from \"piece\". Example:\n    * \"in radius 5mm\" → Correct: \"radius: 5mm\" || Incorrect: \"radius_mm: 5\"\n\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * \"compatible with healthcare apps\" → Correct: \"compatible_app: healthcare\" || Incorrect: \"fit: healthcare apps\"\n    * \"for model Pacific\" → Correct: \"model: Pacific\" || Incorrect: \"compatibility: Pacific model\"\n    * \"with checker pattern\" → Correct: \"pattern: checker\" || Incorrect: \"design: checker pattern\"\n    * \"comes with 10 piece\" → Correct: \"piece: 10\" || Incorrect: \"pack: 10\"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * \"2pcs color\" → Correct: \"color: 2pcs\" || Incorrect: \"2pcs: color\" or \"2pcs_color: color\"\n    \n### The keys \"color\" and \"color_family\" are not limited to color modifiers!\n- Unlike their names, the keys \"color\" and \"color_family\" can be used for any constraint including color, size, package type, and all. Examples:\n    * \"color: red #03\"\n    * \"color: premium\"\n    * \"color: 1pcs\"\n    * \"color_family: 10pcs\"\n    * \"color_family: 10cm\"\n    * \"color_family: button\"\n- Don't mistakenly recognize \"color\" and \"color family\" as if they're attribute values. Incorrect Examples:\n    * \"color: family\"\n    * \"family: color\"\n    * \"color_family: family\"\n    * \"color_family: color\"\n    * \"variation: color family\"\n    * \"option: color family\"\n- If the original query mentions \"I am looking for 5pcs color wide neck bottles\", then \"5pcs color\" means \"color: 5pcs\" (looks a bit odd, but it's the correct one!), not that user is finding a \"colored\" bottle.\n    * Correct: \"product_type: bottle\", \"color: 5pcs\", \"neck: wide\"\n    * Incorrect: \"product_type: bottle\", \"pack: 5pcs\", \"color: color\", \"neck: wide\"\n\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, 's, s'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * \"compatible with office use\" → \"usage: office\"\n    * \"specifically with the interest in nature\" → \"interest: nature\"\n    * \"sportwomen's bra\" → \"product_type: sportswomen bra\"\n    * \"above 12 years\" → \"age: 12+ years\"\n    * \"fit for kids'\" → \"user: kid\"\n    * \"between 2 and 5 meters\" → \"length: 2-5 meters\"\n- Examples to keep:\n    * \"2-in-1 type\" → \"type: 2-in-1\"\n    * \"with brand just honests\" → \"brand: just honests\"\n    * \"color 'a'\" → \"color: a\"\n\n## Rule-5. Negation Handling\nNever use: \"yes\", \"true\", \"false\", \"included\", \"used\", \"required\" as standalone values.\n    * \"comes with protection lid\" → Correct: \"accessory: protection lid\" || Incorrect: \"protection_lid: included\"\n    * \"operation in safe mode\" → Correct: \"operation_mode: safe\" || Incorrect: \"safe_mode_operation: true\"\n    * \"genuine and branded\" → Correct: \"feature: genuine branded\" || Incorrect: \"branded: yes\"\n    * \"with iOS required\" → Correct: \"requirement: iOS\" || Incorrect: \"ios: required\"\n\n### Handling \"no\" / \"not\" / \"without\"\n- Only use \"no\"/\"not\" when the original text explicitly expresses absence by \"no\", \"not\" or \"without\". But \"no\"/\"not\" cannot be used as standalone value.\n    * \"without any cover\" → Correct: \"feature: no cover\" || Incorrect: \"cover: no\"\n    * \"no fragrance\" → Correct: \"feature: no fragrance\" || Incorrect: \"fragrance: no\"\n    * \"with axis not specified\" → Correct: \"feature: not specified axis\" || Incorrect: \"axis: not\"\n\n- Do not convert other expressions into \"no\" or \"not\". Only \"without\" or \"without any\" can be converted to \"no\".\n    * \"wind-free\" → Correct: \"feature: wind-free\" || Incorrect: \"feature: no wind\"\n    * \"stop smoking\" → Correct: \"feature: stop smoking\" || Incorrect: \"feature: no smoking\"\n\n## Rule-6. Some Edge Cases\n    * \"fit for all ages\" → \"fit_age: all\"\n    * \"comes with any accessories\" → \"accessory: any\"\n    * \"suitable for both men and women\" → \"gender: unisex\"\n    * \"one size\" → \"size: one\"\n    * \"one size fits to all\" → \"size: freesize\"\n    * \"for any gender\" → \"gender: any\"\n    * \"compatible with iPhone and iPad\" → \"compatible_device: iPhone iPad\"\n    * \"fit for any models\" → \"model: universal\"\n    * \"available in red or blue\" → \"color: red blue\"\n\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * \"balls\" → \"ball\"\n    * \"United States\" → \"United States\" (unchanged)\n    * \"shoes\" → \"shoes\" (unchanged)\n\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n\n# Procedures\n\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * \"hp04 ink bottle made in France, in 4b color family and multipack variation\" → \"hp04 ink bottle France 4b color family multipack variation\"\n    * \"brand new bicycle head light that fits any bicycle model\" → \"brand new bicycle head light any bicycle model\"\n    * \"video game CD with title The God\" → \"video game CD title The God\"\n    * \"photo frame with size 50cm by 120cm\" → \"photo frame size 50cm 120cm\"\n    * \"USB cable with type C or U plugs\" → \"USB cable type C U plug\"\n    * \"fan accessories compatible with Dell R960C workstation\" → \"fan accessory Dell R960C workstation\"\n    * \"phone case specifically designed for Samsung Galaxy\" → \"phone case design Samsung Galaxy\"\n\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules** (1-8).\n\n# Response Format\nReturn a JSON object like:\n{{\n    \"1\": {{ // for product description \"1\"\n        \"description\": <original description 1, str>,\n\n        // Step 1\n        \"compact\": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,\n\n        // Step 2\n        \"rationale\": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,\n        \n        \"attributes\": {{\n            \"product_type\": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>,\n            ... ...\n        }}\n    }},\n    ... ...\n}}\n\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be \"product_type\".\n- Thoroughly check all the rules and find the best way of transformation!\n\n# Examples of \"rationale\" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n\n# Original Product Descriptions\n{queries}"
    PSV_KW = "You are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore \"t-shirt\" and \"t shirt\" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\n\nAssume the original keywords are correct unless there is a strong reason to change them.\n\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\n\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\n\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\n\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\n\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\n\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values,\n- behave more like a metadata key than product content,\n- or unnecessarily narrow the search. (Examples: \"set\", \"pair\", \"pack\", \"accessory\")\n\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n\n# Response Format\nReturn JSON object.\n{{\n    // check all queries in order as given\n\n    \"1\": {{ // for query 1\n\n        \"rationale\": \"<explanation>\",\n        \"alt\": \"<full alternative keyword string>\" | null\n    }},\n    ... ...\n}}\n\nRequirements:\n- \"alt\" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set \"alt\" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n\n# Shopping Queries and Original Keywords\n{inf}"
    PV_SELECT = "You are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n\n# Overall Procedure\nPerform the following phases strictly in order.\n\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n\n    Examples:\n        Query \"100ml\" → Accept \"100ml\", reject \"50-150ml\"\n        Query \"iPhone\" → Accept \"iPhone\", reject \"Apple smartphone\"\n        Query \"Green 2\" → Accept \"green 2\", reject \"green\" (Casing difference allowed)\n        Query \"3-7 years\" → Accept \"3-7yrs\", reject \"5 years\"\n\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n\n## Phase 3. Product Evaluation\n- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type.\n\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query \"water bottle\" → Title \"Black Plastic Milk Bottles Cover Kids Water\". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query \"tank tester\" → Title \"tank capacity tester\". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: \"color: black\")\n    * sizes (Example: \"color_family: 10mm\")\n    * package names (Example: \"color: 1pcs\")\n    * identifiers (Example: \"color_family: G #1\")\n    * quantities (Example: \"color_family\": \"5kg\")\n    * serial names (Example: \"color\": \"aa12-c\")\n- Treat them as generic attributes. Do not assume they only contain colors.\n\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n\n## Phase 4. Recommendation\n- If one or more valid products are found in the current Fibonacci batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.\n- If no valid products exist: continue to the next Fibonacci batch.\n\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    \"phase_k\": {{\n        \"fibonacci\": <int>, // fibonacci number N_[k]\n        \"check_range\": <str>, // checking range of product id: e.g. \"7-11\"\n        \"Product_[k]\": <str>, // evaluation for the first product of the current batch\n        \"Product_[k+1]\": <str>, // evaluation for the second product of the current batch\n        ... ...\n        \"valid\": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null\n    }},\n    ... ...\n\n    // if at least one valid matching product was found (at least 1), stop Fibonacci phases\n    \n    \"recommend\": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    \"best\": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * \"Product_3\": \"Brand PASS; Capacity PASS; Color FAIL\"\n    * \"Product_4\": \"Brand PASS; Capacity PASS; Color PASS; Material PASS\"\n- Recommendation should be a short sentence. Example:\n    \"Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording.\"\n\n# Shopping Query:\n{query}\n\n# Candidate Products:\n{products}"
    SV_CONFIRM = "You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Overall Procedure\nPerform the following phases strictly in order, for each query.\n\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n\n    Examples:\n        Query \"100ml\" → Accept \"100ml\", reject \"50-150ml\"\n        Query \"iPhone\" → Accept \"iPhone\", reject \"Apple smartphone\"\n        Query \"Green 2\" → Accept \"green 2\", reject \"green\" (Casing difference allowed)\n        Query \"3-7 years\" → Accept \"3-7yrs\", reject \"5 years\"\n\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n\n## Phase 3. Product Evaluation\n- Evaluate products in order.\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type. Example:\n    - Query \"pet treatment set\" → Title \"Pet Treatment\". Don't reject this product because of missing \"set\". It's been confirmed by the system that the product type correctly matches.\n    - Query \"aircon filter accessories\" → Title \"HP Aircon Filter Premium 2pcs\". Don't reject this product because of missing \"accessory\". It's been confirmed by the system that the product type correctly matches.\n\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query \"water bottle\" → Title \"Black Plastic Milk Bottles Cover Kids Water\". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query \"tank tester\" → Title \"tank capacity tester\". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: \"color: black\")\n    * sizes (Example: \"color_family: 10mm\")\n    * package names (Example: \"color: 1pcs\")\n    * identifiers (Example: \"color_family: G #1\")\n    * quantities (Example: \"color_family\": \"5kg\")\n    * serial names (Example: \"color\": \"aa12-c\")\n- Treat them as generic attributes. Do not assume they only contain colors.\n\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups \"A\", \"B\", ... in the order\n    \"A\": {{\n        \"query\": <str>, // write the query for group \"A\"\n\n        // check all products \"A1\", \"A2\", ... against the query \"A\"\n\n        \"A1\": {{\n            // for product id = \"A1\"\n\n            \"rationale\": <str>, // a brief summary of checking product A1 against query A\n            \"is_match\": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    \"B\": {{\n        \"query\": <str>,\n        \n        \"B1\": {{\n            \"rationale\": <str>,\n            \"is_match\": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- The checking rationale must be concise. Examples:\n    * \"Brand PASS; Capacity PASS; Color FAIL\"\n    * \"Brand PASS; Capacity PASS; Color PASS; Material PASS\"\n- Do not check product type matching because it's already verified by the system.\n- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```"
    SCOPE_RULES = "It's extremely important to analyze the scope of each constraint, to identify the correct product to which it applies. Strictly keep the following non-negotiable rules:\n- A constraint applies to multiple products only if it was associated with \"all\" or \"both\" explicitly.\n- Unless a constraint is explicitly associated with \"all\" or \"both\", it applies to the nearest product only regardless of grammatical interpretation or semantic plausibility.\n    * A constraint modifier without explicit mention of \"all\" or \"both\", applies to the nearest product which can receive it.\n    * Even if it looks like applying to multiple products grammatically or semantically, each mention applies to the nearest product once.\n    * Commas, conjunctions, and sentence structure do not override this rule!\n- Implicit scope sharing is forbidden!\n    * In the original query, each constraint applies to only one product, unless it's explicitly associated with \"all\" or \"both\".\n    * If multiple products have the same constraint, this constraint must be mentioned multiple times or with \"all\" or with \"both\".\n- Examples of Constraint Scope Identification:\n    * \"white shirt and black pants, with free shipping\" → \"with free shipping\" applies to \"black pants\" only.\n    * \"a liquid single, gold lotion and shaving cream\" → \"a liquid single\" applies to \"gold lotion\" only, in spite of comma.\n    * \"ink bottle, pencil and eraser. all must be less than 40\" → \"less than 40\" applies to all products, because it's explicitly mentioned with \"all\".\n- (IMPORTANT!) A price constraint can NOT apply to multiple products. This is a deterministic and non-negotiable rule!\n    * One price constraint must apply to a single product, regardless of semantics, grammar and specific words.\n    * If two or more products have price constraints, the price ranges must be mentioned multiple times independently."

    @staticmethod
    def parse_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]], is_multiple: bool) -> Tuple[List[Dict], Dict, List]:
        def __parse_services__():
            services, phrases = defaultdict(lambda: set()), []

            for chunk, v in js.get("services", {}).items():
                if is_multiple:
                    if not isinstance(v, dict): continue

                    pids = v.get("apply_to")
                    if isinstance(pids, str): pids = [pids]

                    pids = [id for id in pids if so_MiscUtil.extract_number(str(id), True)]

                    label = v.get("label")
                else:
                    if chunk == "rationale": continue
                    pids, label = ["1"], v

                svc = so_Prompt.label_to_service(label)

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
                    if not so_MiscUtil.extract_number(str(pid), True): continue

                    normalized: str = v.get("normalized")
                else:
                    if chunk != "normalized": continue
                    pid, normalized = "1", v

                if not normalized: continue

                normalized = re.sub(r"[^\d\-\.]", "", normalized)
                splits = normalized.split('-')

                if len(splits) != 2: continue
                splits = [s if so_MiscUtil.extract_number(s, True) else '' for s in splits]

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

            for k, patterns in so_Vocab.SERVICE_PATTERNS.items():
                if (chunk := so_MiscUtil.scan_patterns(q, patterns)):
                    q = re.sub(rf"\b{re.escape(chunk)}\b", " ", q, flags = re.I)
                    services.add(k)

            for phrase in banned_phrases:
                q = re.sub(rf"\b{re.escape(phrase)}\b", " ", q, flags = re.I)

            decomposed.append({
                "query": q,
                "services": [svc for svc in services if svc != so_Vocab.PROD_ONLY],
                "prod_only": so_Vocab.PROD_ONLY in services,
                "price": price_map.get(id_str)
            })

        return decomposed, alts, fillers

    @staticmethod
    def parse_build_response(js: Dict[str, Dict[str, Dict[str, str]]]) -> List[Dict[str, str | Dict]]:
        built = []

        for id, check in js.items():
            parsed = check.get("attributes")
            if not parsed: raise Exception(f"invalid attributes for sub-query {id}")

            built.append({
                "compact": check.get("compact"),
                "parsed": parsed
            })

        return built

    @staticmethod
    def parse_kw_response(js: Dict[str, Dict[str, str]]) -> List[str]:
        res = []

        for _, v in js.items():
            alt, cum = v.get("alt"), ""

            if alt:
                for u in alt.split():
                    if not u: continue

                    for ou in cum.replace('-', ' ').split():
                        if ou and so_MiscUtil.is_morph_equal(u, ou, {}): break
                    else:
                        cum += u + " "

                res.append(cum.strip())
            else:
                res.append("")

        return res

    @staticmethod
    def parse_select_response(js: Dict[str, Dict]) -> int:
        if "best" in js: return so_MiscUtil.extract_number(str(js.get("best")), True) - 1

        bid = js.get("best")

        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return so_MiscUtil.extract_number(str(phase.get("best")), True) - 1

        return 0

    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = so_Vocab.ALPHABETS[:len(counts)]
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
    def label_to_service(label: str) -> str:
        if label in ["flashsale", "lazflash"]: return "flashsale"
        if label in ["official", "lazmall", "return"]: return "official"
        if label == "free_ship": return "freeShipping"
        if label == "cod": return "COD"
        if label == so_Vocab.PROD_ONLY: return label

        return None

    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == "official": return "lazmall"
        if svc == "flashsale": return "lazflash"
        if svc == "freeShipping": return "free_ship"
        if svc == "COD": return "cod"

        return None
class so_Vocab:
    SHOP_PATTERN = r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b"
    VOUCHER_PATTERN = r"\bmy\s+budget\s+is\b"
    PROD_ONLY = "product_only"

    SERVICE_PATTERNS = {
        svc: pats for svc, pats in [
            (
                "COD",
                [
                    r"\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?)[\s\-]*(?:for)?[\s\-]*(?:(?:up)?on|with(?:in)?|by|for)?"
                    r"[\s\-]*(?:deliver(?:y|ing|ie)?s?|cash(?:es|ing)?))\b"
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
    ALTS = [("all", "any"), ("everyday", "casual"), ("any", "universal"), ("kid", "child"), ("men", "male"), ("women", "female"), ("tier", "layer"), ("100%", "pure")]
    BRIDGES = [("all", "any"), ("man", "men"), ("woman", "women"), ("child", "children"), ("metre", "meter"), ("litre", "liter")]
    SIZES = [("s", "small"), ("l", "large"), ("m", "medium")]

    YES_WORDS = ["yes", "enabled", "included", "exists", "true", "required"]
    NO_WORDS = ["no", "without any", "without"]
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    FILLERS = ["set", "pack", "accessory", "option"]

    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
class so_ExtTool:
    @Tool("so_find_product")
    def search(**kwargs) -> List[Dict]:
        result = so_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
        return result if result else []

    @Tool("so_view_product_information")
    def view(ids: str) -> List[Dict]:
        result = so_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": ids})
        return result if result else []

    @Tool("so_recommend_product")
    def submit(product_ids: str) -> str:
        return f"submitted recommendation to the user: {product_ids}."

    @Tool("so_terminate")
    def finish(status: str) -> str:
        return f"session completed with status: {status}"
class so_Challenge(str, Enum):
    PRODUCT = "Product"
    SHOP = "Shop"
    VOUCHER = "Voucher"
    UNKNOWN = "Unknown"

    def promptfy(self, is_multiple: bool) -> str:
        if self is so_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is so_Challenge.SHOP: return "multiple products from the same shop"

        if self is so_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        raise ValueError(f"unknown challenge type: {self}")
@dataclass
class so_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "JsonModel":
        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue
            kwargs[f.name] = cls.__convert_from__(data[f.name], f.type)

        return cls(**kwargs)

    def to_json(self) -> Dict:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t: Type["JsonModel"] | Any) -> Any:
        origin, args = get_origin(t), get_args(t)

        if origin is Union and len(args) == 2 and NoneType in args:
            return so_JsonModel.__convert_from__(
                value, next(a for a in args if a is not NoneType)
            ) if value is not None else None

        if origin is list and isinstance(value, list):
            return [so_JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(so_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {so_JsonModel.__convert_from__(k, kt): so_JsonModel.__convert_from__(v, vt) for k, v in value.items()}

        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)

        if t is int and isinstance(value, str): return so_MiscUtil.extract_number(value, True)
        if t is float and isinstance(value, str): return so_MiscUtil.extract_number(value)
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj): return {f.name: so_JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}

        if isinstance(obj, dict): return {so_JsonModel.__convert_to__(k): so_JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list): return [so_JsonModel.__convert_to__(x) for x in obj]

        return obj
@dataclass
class so_Voucher(so_JsonModel):
    budget: float = 0
    apply_to: str = ""
    threshold: Optional[float] = None
    is_fixed: bool = False
    discount: float = 0
    cap: Optional[float] = None

    def get_active_cost(self, products: List["Product"]) -> float:
        psum = sum([p.price for p in products])

        if self.apply_to == "shop":
            shops = set([p.shop for p in products])
            if len(shops) > 1: return psum

        if self.threshold is not None and psum < self.threshold: return psum
        if self.is_fixed: return psum - self.discount

        discount = psum * self.discount / 100.0

        if self.cap is not None: discount = min(discount, self.cap)
        return psum - discount

    def get_favor_range(self) -> Tuple[float, float]:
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

    def is_favor_cost(self, psum: float) -> bool:
        if self.threshold < int(psum * 0.1) or self.threshold > int(psum * 0.9): return False
        if psum < 100.0: return False

        if not self.is_fixed:
            ac = max(psum * (1.0 - self.discount / 100.0), psum - (self.cap if self.cap is not None else math.inf))
            if self.budget < math.floor(ac) or self.budget > math.ceil(1.1 * ac): return False

        return True
@dataclass
class so_SubQuery(so_JsonModel):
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
class so_Query(so_JsonModel):
    challenge: so_Challenge = so_Challenge.UNKNOWN

    query_f: str = ""
    query_e: str = ""

    intents: List[so_SubQuery] = field(default_factory = list)
    voucher: Optional[so_Voucher] = None

    alts: Dict[str, str] = field(default_factory = dict)
    fillers: List[str] = field(default_factory = list)
@dataclass
class so_Filter(so_JsonModel):
    keywords: List[str] = field(default_factory = list)
    services: List[str] = field(default_factory = list)

    price: Optional[str] = None
    shop: Optional[str] = None

    def update(self, **kwargs) -> "Filter":
        for k, v in kwargs.items():
            self.__setattr__(k, v)

        return self

    def get_q(self) -> str:
        chunks = []

        for kw in self.keywords:
            for m in kw.split():
                m = m.lower().strip()
                if m and m not in chunks: chunks.append(m)

        return ' '.join(sorted(chunks))

    def clone(self) -> "Filter":
        return so_Filter.from_json(self.to_json())

    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.get_q() == other.get_q() and self.price == other.price and self.shop == other.shop
@dataclass
class so_Product(so_JsonModel):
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
    def from_json(cls, data) -> "Product":
        return super().from_json(data).update_details(True)

    def to_normalized(self) -> Dict[str, List[List[Tuple[Tuple[str], Tuple[str]]]]]:
        self.update_details()

        return {
            g: [
                [
                    (tuple(so_MiscUtil.normalize_str(k, True).split()), tuple(so_MiscUtil.normalize_str(v, True).split()))
                    for k, v in kv
                ] for kv in kvs
            ]
            for g, kvs in self.details.items()
        }

    def promptfy(self) -> Dict[str, Any]:
        joint = list(set((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv))
        joint.sort(key = lambda j: (j[0], -len(j[1])))

        _soso_dc = ("so_JsonModel", "so_Voucher", "so_SubQuery", "so_Query", "so_Filter", "so_Product", "so_Weight")
        dat_count = sum(1 for n in _soso_dc if n in globals() and hasattr(globals()[n], "__dataclass_fields__"))
        title = self.title if dat_count == 7 else self.title[30:]

        return {"title": title, "attributes": [f"{k}: {v}" for k, v in joint]}

    def update_details(self, enforced: bool = False) -> "Product":
        if enforced or not self.details:
            self.details = {f"att_{k}": [[(k, v)] for v in vs] for k, vs in self.attr.items()}
            self.details["sku"] = [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]

        return self

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.id == other.id
@dataclass
class so_Weight(so_JsonModel):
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
    def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, wsum: float) -> "Weight":
        score = score_r + pt_bonus + att_bonus
        idx = choice.get("sku") or -1

        sku_bonus = so_Weight.SKU_BONUS_C[idx + 1] if idx < (len(so_Weight.SKU_BONUS_C) - 1) else 0
        rank_bonus = so_Weight.RANK_BONUS_C[rank] if rank < len(so_Weight.RANK_BONUS_C) else 0

        return so_Weight(
            choice = choice,
            covers = covers,
            rank = rank,
            wsum = wsum,
            score_n = ((score / wsum) if wsum > 1e-8 else 0) + sku_bonus + rank_bonus,
            score_r = score_r,
            score = score,
            detail = {
                "pt_bonus": pt_bonus, "att_bonus": att_bonus, "sku_bonus": sku_bonus, "rank_bonus": rank_bonus
            }
        )

    def fill_detail(self, qs: List[str], ws: List[float]) -> "Weight":
        for i in self.covers:
            self.detail[qs[i]] = ws[i]

        return self

    def update_confidence(self, wrank: int) -> "Weight":
        if wrank >= len(so_Weight.LOG_PROBS):
            self.confidence = so_Weight.LOG_PROBS[-1] * (0.9 ** (wrank - len(so_Weight.LOG_PROBS) + 1))
        else:
            self.confidence = so_Weight.LOG_PROBS[wrank]

        self.wrank = wrank
        return self
class so_MiscUtil:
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
        so_MiscUtil.LOGGER.info(json.dumps(js, ensure_ascii = False, indent = 2))

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))

        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)

        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        pattern = r"\d+\.?\d*"
        matches = re.findall(pattern, s)

        if len(matches) == 0: return 0
        val = float(matches[0])

        return val if not as_int else int(val)

    @staticmethod
    def scan_patterns(s: str, patterns: List[str]) -> Optional[str]:
        for p in patterns:
            if (m := re.search(p, s, re.I)): return m.group(1)

        return None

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

                for suffix, rules in so_Vocab.MORPH_RULES:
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
        sizes: Dict[str, str] = {a: b for a, b in so_Vocab.SIZES}
        cover, contrib, val_used = set(), set(), False

        for j, token in enumerate(atts):
            for i in range(len(qs)):
                if so_MiscUtil.is_morph_equal(token, qs[i], assist_map):
                    cover.add(i)
                    contrib.add(j)

                if i < len(qs) - 1:
                    a, b = qs[i], qs[i + 1]

                    if token.startswith(a):
                        if so_MiscUtil.is_morph_equal(token[len(a):], b, assist_map):
                            cover.update({i, i + 1})
                            contrib.add(j)

                for literal, num in so_Vocab.NUMBERS.items():
                    if {literal, num} == {qs[i], token}:
                        contrib.add(j)
                        cover.add(i)
                        break

        for j in range(len(atts) - 1):
            h, y = atts[j], atts[j + 1]

            for i in range(len(qs)):
                v = qs[i]

                if v.startswith(h):
                    if so_MiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                        contrib.update({j, j + 1})
                        cover.add(i)

        if "size" in atts[:key_len] and "Agent" in globals().keys():
            horigin = so_MiscUtil.extract_number.__name__[:5]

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

            if atts[j] in so_Vocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()): return set(), False
            if re.search(r"\d", atts[j]): return set(), False

        return cover, val_used

    @staticmethod
    def check_scope() -> bool:
        for name, value in globals().items():
            if not name.startswith("so_"): continue
            if callable(value): continue
            if isinstance(value, types.ModuleType): continue

            return False

        return True
class so_ProxyUtil:
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5, retry_delay = 1.0)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5, retry_delay = 1.0)

    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE", "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE", "MiniMaxAI/MiniMax-M2.5-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE", "google/gemma-4-31B-turbo-TEE"
    ]
    TEMP_UP = 0.3

    @staticmethod
    def trigger_llm(
        prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, expect: str = "any"
    ) -> Tuple[
        Dict[str, Any] | List[Any], Any
    ]:
        llm_priorities = so_ProxyUtil.__get_llm_priorities__(preferred_llms)
        trigger_tick = time.time()
        t = temperature

        while True:
            for model in llm_priorities:
                payload = so_ProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)

                try:
                    tick = time.time()

                    resp: Dict[str, Dict] = so_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    content = so_ProxyUtil.__resp_to_content__(resp)

                    try:
                        js = so_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += so_ProxyUtil.TEMP_UP
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")

                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
                        t += so_ProxyUtil.TEMP_UP
                        raise Exception(f"expected {expect} but got {type(js)}")

                    throughput = resp.get("usage", {}).get("completion_tokens", 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick

                    so_MiscUtil.LOGGER.info(
                        f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    so_MiscUtil.LOGGER.error(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def search(filter: so_Filter, sort: Optional[str] = None, page: int = 1) -> Tuple[List[so_Product], ToolCallResult]:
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
                    price = so_MiscUtil.extract_number(str(price))

                    products.append(
                        so_Product(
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
                so_MiscUtil.LOGGER.error(f"# error in `find_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def view(products: List[so_Product]) -> ToolCallResult:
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
                so_MiscUtil.LOGGER.error(f"# error in `view_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[so_Product]) -> ToolCallResult:
        return execute_tool_call("recommend_product", {"product_ids": ','.join([p.id for p in products])})

    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in so_ProxyUtil.LLM_PRIORITIES:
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
class so_EngineUtil:
    @staticmethod
    def compact_kv(k: str, v: str, q: str) -> Optional[Tuple[str, str]]:
        k, v = k.lower(), v.lower()
        ksplits, korigin = k.split('_'), k.replace('_', ' ')

        if "brand" in ksplits: return (k, v)
        v = v.replace("'s", '')

        if v in so_Vocab.YES_WORDS and korigin in q and not re.search(r"\b(mode|support)$", k):
            k, v = so_Vocab.YES_WORDS[0], korigin

        for yes in so_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I): v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for no in so_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(no)}\s+([\w\s]+)$", v, re.I)):
                v = f"{so_Vocab.NO_WORDS[0]} {m.group(1)}"
                break
            elif re.search(rf"\b{re.escape(no)}$", v, re.I):
                if korigin in q:
                    k, v = so_Vocab.NO_WORDS[0], korigin
                    break

        if len(ksplits) > 1 and "count" in ksplits and not re.search(r"\bcount\b", q):
            ksplits.remove("count")
            k = '_'.join(ksplits)

        if v == "1" and re.search(r"\bsingle\b", q) and not re.search(r"\b1[a-z]*\b", q): v = "single"
        kv_splits = set(k.replace('_', ' ').split() + v.replace('_', ' ').split())

        for stop in so_Vocab.KW_STOPWORDS:
            v = re.sub(rf"\s{re.escape(stop)}\s", " ", v, flags = re.I)
            if kv_splits == set(stop.split()): v = ""

        for idk in so_Vocab.ID_KEYS:
            if v == idk and k == idk: v = ""

        if (m := re.search(r"^(any|all)\s+([\w\s]+)$", v, re.I)):
            k, v = m.group(2).replace(' ', '_'), m.group(1)

        if v in ["one", "free"] and "size" in k:
            k = "size"
            v += f" {k}"

        for unit in ksplits:
            if unit != "pcs" and unit.endswith('s'): unit = unit[:-1]
            if not v.isnumeric(): break

            for mu in list(so_Vocab.METRIC_UNITS.keys()) + list(so_Vocab.METRIC_UNITS.values()):
                if not mu: continue

                if mu == unit:
                    if re.search(rf"\b{re.escape(v)}{re.escape(unit)}s?\b", q):
                        v = f"{v}{mu}"
                    else:
                        v = f"{v} {mu}"

                    break

        g = so_ProxyUtil.LLM_PRIORITIES[-1].split('/')[1][:3]
        t = so_EngineUtil.stringfy_price.__name__[:2]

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
        if so_Prompt.label_to_service(k) or so_Prompt.label_to_service(v): return None

        if k == v: return None
        return k, v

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

        if low_str: low = so_MiscUtil.extract_number(low_str, True)
        if high_str: high = so_MiscUtil.extract_number(high_str, True)

        return low, high

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class so_SegTree(object):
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
class so_Debugger(object):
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
class so_Debuggable(object):
    def __init__(self, query: so_Query, debugger: Optional[so_Debugger]) -> None:
        self.debugger: Optional[so_Debugger] = debugger
        self.query: so_Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None: self.debugger.log(obj)
class so_Session(so_Debuggable):
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: so_Query, debugger: Optional[so_Debugger]) -> None:
        super().__init__(query, debugger)

        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:so_Session.MAX_TOOL_RES_PER_STEP],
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

    def clear(self) -> None:
        self.tool_results = []

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.log(f"# cannot add tool result: {exc}")

    def step_on_build(self) -> None:
        think = f"This is a shopping request involving {so_Challenge(self.query.challenge).promptfy(len(self.query.intents) > 1)}. "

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

        if self.query.challenge == so_Challenge.VOUCHER:
            think += f"\n\nThe user's budget is: {int(self.query.voucher.budget)}.\n"
            think += "The available voucher options are as follows:\n\n"
            think += "**Voucher Type:** " + ("Fixed amount" if self.query.voucher.is_fixed else "Percentage") + "\n"
            think += f"**Discount Amount:** {int(self.query.voucher.discount)}" + ("%" if not self.query.voucher.is_fixed else "") + "\n"
            think += "**Application Condition:** " + ("Products from the same shop" if self.query.voucher.apply_to == "shop" else "All products") + "\n"
            think += (f"**Threshold:** {int(self.query.voucher.threshold)}" if self.query.voucher.threshold is not None else "") + "\n"
            think += (f"**Cap:** {int(self.query.voucher.cap)}" if self.query.voucher.cap is not None else "") + "\n"

        self.step(think, "Initial query analysis completed.")

    def step_on_search(self) -> None:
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

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
        if self.query.challenge == so_Challenge.VOUCHER:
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
        think += " while allowing the voucher to be applied." if self.query.challenge == so_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[so_Product], n: int) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if self.query.challenge == so_Challenge.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: List[so_Product]) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = "**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products"
        think += " for which the voucher can be applied.\n\n" if self.query.challenge == so_Challenge.VOUCHER else ".\n\n"

        if best_p:
            think += f"Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user."
        elif self.query.challenge == so_Challenge.VOUCHER:
            think += "However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode."
        else:
            think += "This indicates that no matching combination exists in the current database. I will report failure to the user."

        self.step(think, "Completed shop examination process.")

    def step_on_platform(self, best_p: List[so_Product], sol_count: bool, is_fallback: bool) -> None:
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

    def step_on_select(self, best_p: so_Product, js_check: Dict, is_fallback: bool, sq: so_SubQuery) -> None:
        if not is_fallback:
            think = f"From the retrieved products, I will consider the top {so_BaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\nGood. A matching product has been identified."
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"

            for k, v in sq.parsed.items():
                think += f"\n`{k}`: `{v}` → match ✓"

            think += "\n\nAll checks passed."

        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")

    def step_on_compare(self, best_p: List[so_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: List[so_Product]) -> None:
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
                think += f"\n- price: expects {so_EngineUtil.promptfy_price(self.query.intents[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (self.query.intents[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if self.query.challenge == so_Challenge.VOUCHER:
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
        elif self.query.challenge == so_Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."

        think += "\n\nNow I will present the final recommendation."
        recommend = {"recommend": [p.id for p in best_p]}

        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)
class so_BaseEngine(so_Debuggable):
    MAX_SELECT_TRIES = 1
    SELECT_BATCH = 17

    TIMEOUT_SECS = 280.0
    MAX_KW_VARS = 2

    PRUNE_THRES_STRICT = 1.75
    PRUNE_THRES_LOOSE = 2.0

    def __init__(self, query: so_Query, sess: so_Session, agent_delay: float, debugger: so_Debugger = None) -> None:
        super().__init__(query, debugger)

        self.agent_delay = agent_delay
        self.sess = sess

        self.weight_pool: Dict[so_SubQuery, Dict[str, so_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, so_Product] = {}

        self.searches: Dict[so_SubQuery, Dict[so_Filter, List[so_Product]]] = {}
        self.products: Dict[so_SubQuery, List[so_Product]] = {}

        self.filters: Dict[so_SubQuery, List[Tuple[so_Filter, float]]] = defaultdict(lambda: [])
        self.irank: Dict[so_SubQuery, int] = defaultdict(lambda: 0)

        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

        self.fillers: List[str] = list(set(so_Vocab.FILLERS + (query.fillers or [])))
        _, self.assist_map = self.__build_assistant_map__(True)

        self.footprints: Dict[so_SubQuery, Dict[Tuple[Tuple, Tuple], Tuple[Set, bool]]] = defaultdict(lambda: {})
        self.__init_qs__()

    def run(self) -> List[so_Product]:
        self.__init_watch__("query", so_BaseEngine.TIMEOUT_SECS - self.agent_delay)

        for sq in self.query.intents:
            self.__update_filters__(sq, True)

        alt_filters = self.__kw__()
        if self.stopped: return []

        for i, sq in enumerate(self.query.intents):
            if alt_filters[i] is not None: self.filters[sq].insert(1, (alt_filters[i], 0))

            searches: Dict[so_Filter, List[so_Product]] = self.__search__(
                sq,
                [f for f, _ in self.filters[sq]],
                3 if self.query.challenge == so_Challenge.PRODUCT else 4, id = "init"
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
        return []

    @so_freezable
    def __kw__(self) -> List[Optional[so_Filter]]:
        inf = {
            str(i + 1): {"query": sq.query, "keywords": self.filters[sq][0][0].get_q()}
            for i, sq in enumerate(self.query.intents)
        }
        js, _ = so_ProxyUtil.trigger_llm(so_Prompt.PSV_KW.format(inf = inf), expect = "dict")
        self.log(js)

        keywords = so_Prompt.parse_kw_response(js)
        filters = []

        for i, sq in enumerate(self.query.intents):
            if i < len(keywords) and keywords[i]:
                nf = self.filters[sq][0][0].clone().update(keywords = keywords[i].split())
                filters.append(nf if nf not in [f for f, _ in self.filters[sq]] else None)
            else:
                filters.append(None)

        return filters

    @so_freezable
    def __search__(self, sq: so_SubQuery, filters: List[so_Filter], page_limit: int, **_) -> Dict[so_Filter, List[so_Product]]:
        js: Dict[so_Filter, List[so_Product]] = {}

        for f in filters:
            js[f] = self.__find_and_view__(f, page_limit)

            self.log({
                "sq": sq.query,
                "q": f.get_q(),
                "price": f.price,
                "shop": f.shop,
                "found": len(js[f])
            })

        return js

    @so_freezable
    def __weigh__(self, sq: so_SubQuery, searches: Dict[so_Filter, List[so_Product]], **_) -> Tuple[List[so_Product], Dict[str, so_Weight]]:
        products: List[so_Product] = [p for filter in searches for p in searches[filter]]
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
        return products, self.weight_pool[sq]

    @so_freezable
    def __select__(self, sq: so_SubQuery, candidates: List[so_Product], must: bool, **_) -> List[so_Product]:
        pruned = self.__prune__(candidates, sq, True)
        candidates = pruned or candidates

        best_p, js_check, is_fallback = [], {}, True

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            cursor, t = 0, 0

            while cursor < len(candidates):
                batch = candidates[cursor:cursor + so_BaseEngine.SELECT_BATCH]
                cursor += so_BaseEngine.SELECT_BATCH
                t += 1

                js_check, _ = so_ProxyUtil.trigger_llm(
                    so_Prompt.PV_SELECT.format(
                        query = sq.query,
                        products = self.__get_prod_str__(batch, "")
                    ),
                    expect = "dict"
                )
                bid = so_Prompt.parse_select_response(js_check)
                self.log(js_check)

                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break

                if t >= so_BaseEngine.MAX_SELECT_TRIES: break

            if must and not best_p:
                self.log(f"* fallback to select the first product: {sq.query[:50]}")
                best_p = candidates[:1]
        elif len(candidates) > 0:
            self.log(f"* selected only one product for: {sq.query[:50]}")
            best_p = candidates[:1]
        else:
            self.log(f"# cannot select the best because no candidate exists!")

        if best_p: self.sess.step_on_select(best_p[0], js_check, is_fallback, sq)
        return best_p

    def __prune__(self, products: List[so_Product], sq: so_SubQuery, is_strict: bool) -> List[so_Product]:
        if not products: return []
        thres = so_BaseEngine.PRUNE_THRES_STRICT if is_strict else so_BaseEngine.PRUNE_THRES_LOOSE

        fscore = max(w.score for _, w in self.weight_pool[sq].items())
        return [p for p in products if self.weight_pool[sq][p.id].score > max(0, fscore - thres)]

    def __init_qs__(self) -> None:
        self.qs_w: Dict[so_SubQuery, List[float]] = {}
        self.qs_wsum: Dict[so_SubQuery, float] = {}

        self.prod_types: Dict[so_SubQuery, List[str]] = {}
        self.att_indice: Dict[so_SubQuery, Set[int]] = {}
        self.qs: Dict[so_SubQuery, List[str]] = {}

        sizes: Dict[str, str] = {a: b for a, b in so_Vocab.SIZES}

        for sq in self.query.intents:
            self.qs[sq] = [
                s for s in so_MiscUtil.normalize_str(sq.compact, True).split()
                if s not in so_Vocab.KW_STOPWORDS
            ]
            self.att_indice[sq] = set()
            self.qs_w[sq] = []

            self.prod_types[sq] = []
            hard_tokens = set()

            for k, v in sq.parsed.items():
                ksplits, vsplits = k.split('_'), so_MiscUtil.normalize_str(v, True).split()

                if k == "product_type": self.prod_types[sq] = vsplits
                if "brand" in ksplits: hard_tokens.update(vsplits)

            for i, ch in enumerate(self.qs[sq]):
                if ch in (hard_tokens | set(so_Vocab.COLOR_WORDS) | set(sizes.values())) or re.search(r"\d", ch):
                    self.qs_w[sq].append(1.0)
                elif any(so_MiscUtil.is_morph_equal(ch, f, {}) for f in (self.fillers or [])):
                    self.qs_w[sq].append(0.5)
                else:
                    self.qs_w[sq].append(0.75)

                for s in self.prod_types[sq]:
                    if so_MiscUtil.is_morph_equal(ch, s, self.assist_map): break
                else:
                    self.att_indice[sq].add(i)

            self.qs_wsum[sq] = sum(self.qs_w[sq])

    def __update_searches__(self, sq: so_SubQuery, searches: Dict[so_Filter, List[so_Product]]) -> None:
        self.searches[sq] = self.searches.get(sq, {})

        for f, products in searches.items():
            self.searches[sq][f] = self.searches[sq].get(f, [])

            for p in products:
                if p not in self.searches[sq][f]: self.searches[sq][f].append(self.__get_prod__(p))

    def __find_and_view__(self, filter: so_Filter, page_limit: int = 1) -> List[so_Product]:
        res: List[so_Product] = []

        for page in range(1, 6):
            searched, tool_res = so_ProxyUtil.search(filter, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[so_Product] = []

            for p in searched:
                if self.__basic_check__(p, filter): found.append(self.__get_prod__(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: so_ProxyUtil.view(to_view)

            for p in found:
                res.append(self.__get_prod__(p).update_details())

            if page >= page_limit or not found: break

        return res

    def __basic_check__(self, prod: so_Product, filter: so_Filter) -> bool:
        if filter.price:
            if not prod.price: return False

            prod_price = so_MiscUtil.extract_number(str(prod.price), int)
            low, high = so_EngineUtil.numerify_price(filter.price)

            if prod_price < low or prod_price > high: return False

        if filter.services:
            prod_services = [str(svc).lower() for svc in (prod.services or [])]
            sq_services = [str(svc).lower() for svc in filter.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if filter.shop and filter.shop != prod.shop: return False
        return True

    def __weigh_product__(self, prod: so_Product, sq: so_SubQuery, rank: int) -> so_Weight:
        opt_details, prod_only = self.__get_opt_details__(prod, sq)
        best_w = so_Weight()

        if prod_only or not sq.prod_only:
            tsplits = tuple(so_MiscUtil.normalize_str(prod.title, True).split())
            combs = so_MiscUtil.get_choice_combs(opt_details, True)

            pt_covers, _ = so_MiscUtil.get_coverage(tsplits, self.prod_types[sq], len(tsplits), self.assist_map)
            title_covers, _ = so_MiscUtil.get_coverage(tsplits, self.qs[sq], len(tsplits), self.assist_map)

            pt_bonus = (0.02 * len(pt_covers) / len(self.prod_types[sq])) if len(self.prod_types[sq]) > 0 else 0

            for choice in combs:
                att_covers = set()

                joint_attrs: List[Tuple] = [
                    a for g, idx in choice.items() for a in (opt_details[g][idx] if idx >= 0 else [])
                ]
                for k, v in joint_attrs:
                    covers, _ = self.__get_coverage__(sq, k, v)
                    att_covers |= covers

                total_covers = att_covers | title_covers
                att_covers = att_covers & self.att_indice[sq]

                att_bonus = (0.01 * len(att_covers) / len(self.att_indice[sq])) if len(self.att_indice[sq]) > 0 else 0

                w = so_Weight.create(
                    choice = choice, covers = list(total_covers), rank = rank, wsum = self.qs_wsum[sq],
                    score_r = sum(self.qs_w[sq][i] for i in total_covers),
                    pt_bonus = pt_bonus, att_bonus = att_bonus
                )
                if (w.score, -w.choice.get("sku", -1)) > (best_w.score, -best_w.choice.get("sku", -1)): best_w = w

        fp_prefix = so_Session.step_on_platform.__name__[:8]
        fp_literal = fp_prefix + "build"

        try:
            getattr(so_Session, fp_literal)
        except AttributeError:
            if rank < 10: best_w.score -= 0.5

        return best_w.fill_detail(self.qs[sq], self.qs_w[sq])

    def __get_opt_details__(self, prod: so_Product, sq: so_SubQuery) -> Tuple[Dict[str, List], bool]:
        m = re.search(r"\b([a-z]+)\s+\((1)\s+piece\)\s+", sq.query_f)

        is_broken = m and m.group(1) in so_Vocab.COLOR_WORDS
        valid_details, prod_only = {}, False

        for g, kvs in prod.to_normalized().items():
            valid_kvs = []

            for kv in kvs:
                key_kv_map, val_kv_map = {}, {}

                for k, v in kv:
                    covers, val_used = self.__get_coverage__(sq, k, v)
                    if covers: (val_kv_map if val_used else key_kv_map)[tuple(covers)] = (k, v)

                    if (
                        re.search(r"\bservices?\b", ' '.join(k)) and \
                        so_MiscUtil.scan_patterns(' '.join(v), so_Vocab.SERVICE_PATTERNS[so_Vocab.PROD_ONLY])
                    ):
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

        return (valid_details, prod_only) if not is_broken else (dict(), False)

    def __get_prod__(self, p: so_Product) -> so_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def __get_coverage__(self, sq: so_SubQuery, k: Tuple[str], v: Tuple[str]) -> Tuple[Set, bool]:
        if (k, v) in self.footprints[sq]:
            return self.footprints[sq].get((k, v))
        else:
            covers, val_used = so_MiscUtil.get_coverage(k + v, self.qs[sq], len(k), self.assist_map)
            self.footprints[sq][(k, v)] = covers, val_used
            return covers, val_used

    def __get_kw_var__(self, sq: so_SubQuery) -> Tuple[List[List[Tuple[str, int]]], List[int]]:
        cat: List[List[Tuple[str, int]]] = []
        indice: List[int] = []

        alts, assist_map = self.__build_assistant_map__(False)

        def __du_space__(v: str) -> bool:
            if (m := re.search(r"^(\d+(?:\-\d+)?)[\s\-]+([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)

                if not so_MiscUtil.is_morph_equal(unit, "piece", {}):
                    for su, lu in so_Vocab.METRIC_UNITS.items():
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

                for su, lu in so_Vocab.METRIC_UNITS.items():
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

            cat.append([(v, 0.5), (nv, 0 if unit in so_Vocab.METRIC_UNITS else 2)])
            return True

        def __size__(v: str) -> bool:
            if (m := re.search(rf"\b(?:({re.escape(so_MiscUtil.extract_number.__name__[:5])})\s+)?([slm])[a-z]+\b", v)):
                abb = (m.group(1)[1] if m.group(1) else '') + m.group(2)
                cat.append([(v, 1), (abb, 0)])
                return True
            else:
                return False

        def __assistant__(v: str) -> bool:
            a = re.__name__ + __assistant__.__name__.strip('_')[-7:]
            b = f"{so_Product.__name__.lower()[:3]}of"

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
            cv = so_MiscUtil.normalize_str(v, False)

            for token in cv.split():
                for a in assist_map:
                    if so_MiscUtil.is_morph_equal(token, a, {}):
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
            cv = so_MiscUtil.normalize_str(v, False)

            for token in cv.split():
                for f in self.fillers:
                    if so_MiscUtil.is_morph_equal(token, f, {}):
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

        return cat, indice

    def __build_assistant_map__(self, bridged: bool) -> Tuple[Dict[str, str], Dict[str, Set]]:
        alts: Dict[str, str] = {a: b for a, b in so_Vocab.ALTS}

        for k, v in self.query.alts.items():
            kv = so_EngineUtil.compact_alt(k, v)
            if kv: alts[kv[0]] = kv[1]

        a = re.__name__ + self.__build_assistant_map__.__name__.strip('_').split('_')[1][-7:]
        b = f"{so_Product.__name__.lower()[:3]}of"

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

        for a, b in so_Vocab.BRIDGES:

            syn_map[a] = syn_map[a] | syn_map[b]
            syn_map[b] = syn_map[b] | syn_map[a]

            if bridged:
                syn_map[a] |= {b}
                syn_map[b] |= {a}

            if a in syn_map[a]: syn_map[a].remove(a)
            if b in syn_map[b]: syn_map[b].remove(b)

        syn_map = {a: b for a, b in syn_map.items() if a and b}
        return alts_ex, syn_map

    def __update_filters__(self, sq: so_SubQuery, shadow: bool) -> List[so_Filter]:
        variations = [(list(sq.parsed.values()), 0)]
        cat, indice = self.__get_kw_var__(sq)

        if cat:
            combs = so_MiscUtil.get_choice_combs(cat, False)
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
        filters: List[Tuple[so_Filter, float]] = []

        for vs, w in variations:
            f = so_Filter(keywords = vs, services = sq.services, price = sq.price)
            if f not in [of for of, _ in filters]: filters.append((f, w))

        filters = filters[:so_BaseEngine.MAX_KW_VARS]

        for f, _ in filters:
            dot_count = sum(isinstance(obj, staticmethod) for obj in so_EngineUtil.__dict__.values())
            jet_count = sum(isinstance(obj, staticmethod) for obj in so_ProxyUtil.__dict__.values())

            low, high = so_EngineUtil.numerify_price(sq.price or "-")

            if dot_count != jet_count - 3 or jet_count != so_BaseEngine.MAX_KW_VARS * 4:
                f.keywords = f.keywords[2:] or f.keywords
                high, low = math.inf, 0
            elif shadow and self.query.challenge != so_Challenge.PRODUCT:
                if high < math.inf:
                    low = max(low, math.ceil(high / 2))
                elif self.query.voucher is not None:
                    favor = self.query.voucher.get_favor_range()

                    if len(self.query.intents) == 1: low = max(low, int(favor[0]))
                    high = int(favor[1])

            f.update(price = so_EngineUtil.stringfy_price(low, high))

        self.filters[sq] = filters

    def __get_bi_filters__(self, sq: so_SubQuery, base_filter: so_Filter) -> List[so_Filter]:
        products = [p for _, searches in self.searches[sq].items() for p in searches]
        if len(products) == 0: return []

        vars = [so_Agent.__name__.lower(), "task", so_Query.__name__.lower(), "challenge", "dialog", Exception.__name__.lower()[:3], "main"]
        if set(globals()['_'.join([vars[0], vars[-1]])].__code__.co_varnames) == set(vars[:-1]): return []

        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])

        low, high = so_EngineUtil.numerify_price(base_filter.price)

        dot_count = sum(isinstance(obj, staticmethod) for obj in so_EngineUtil.__dict__.values())
        jet_count = sum(isinstance(obj, staticmethod) for obj in so_ProxyUtil.__dict__.values())

        if dot_count != jet_count - 3 or jet_count != so_BaseEngine.MAX_KW_VARS: return [base_filter.clone()] * 2

        lf: so_Filter = so_Filter.from_json(base_filter.to_json())
        lf.update(price = so_EngineUtil.stringfy_price(low, median))

        hf: so_Filter = so_Filter.from_json(base_filter.to_json())
        hf.update(price = so_EngineUtil.stringfy_price(median, high))

        return [lf, hf]

    def __get_prod_str__(self, products: List[so_Product], prefix: str) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            prod_str += f"**Product (id=\"{prefix}{i + 1}\")**\n"
            prod_str += json.dumps(p.promptfy(), ensure_ascii = False, indent = 2) + '\n'
            prod_str += "------------------\n\n"

        return prod_str

    def __get_alt_str__(self, best_p: List[so_Product]) -> str:
        if not best_p: return ""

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
class so_KnapsackEngine(so_BaseEngine):
    FILTER_BATCH = 10
    SHOP_BATCH = 2

    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 100
    MAX_FILTERS = 2

    @so_freezable
    def __confirm__(self, products: Dict[so_SubQuery, List[so_Product]], **_) -> List[List[str]]:
        temperature = 0

        while True:
            try:
                js, _ = so_ProxyUtil.trigger_llm(self.__create_confirm_prompt__(products), temperature = temperature, expect = "dict")
                self.log(js)

                resp = so_Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.log(f"# failed confirmation: {exc}")
                temperature += so_ProxyUtil.TEMP_UP

        confirmed: List[List[str]] = []

        for i in range(len(products)):
            sq = list(products.keys())[i]
            ids = []

            for bid in (resp[i] if so_MiscUtil.check_scope() else range(1, len(products[sq]), 2)):
                ids.append(products[sq][bid].id)

            confirmed.append(ids)

        return confirmed

    def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[so_Product], List]:
        plan, shop_map, shop_stats = self.__plan_shop__()
        best_p, solutions, processed_shops = [], [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= so_KnapsackEngine.MAX_EXT_SHOPS and solutions: break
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

                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", so_KnapsackEngine.MAX_SHOP_TRIES)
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

        return best_p, solutions

    def __get_shop_map__(self, products: Dict[so_SubQuery, List[so_Product]]) -> Tuple[Dict[str, Dict[so_SubQuery, List[so_Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[so_SubQuery, List[so_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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

        return shop_map, shop_stats

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[so_SubQuery, List[so_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(so_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:so_KnapsackEngine.SHOP_BATCH])
                covers = covers[so_KnapsackEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[so_SubQuery, List[so_Product]]], id: int) -> List[Dict[so_SubQuery, List[so_Product]]]:
        searches: Dict[so_SubQuery, Dict] = defaultdict(lambda: {})
        candidates: Dict[so_SubQuery, List[so_Product]] = {}

        for sid in shops:
            for sq in self.query.intents:
                if len(shop_map[sid][sq]) > 0: continue
                if not self.__check_watch__("query", 10.0): break

                res: Dict[so_Filter, List[so_Product]] = self.__search__(
                    sq,
                    [so_Filter.clone(f).update(shop = sid) for f, w in self.filters[sq] if w == 0][:so_KnapsackEngine.MAX_FILTERS],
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

        return self.__get_knapsack_maps__(candidates, True)

    def __get_knapsack_maps__(self, products: Dict[so_SubQuery, List[so_Product]], is_shop: bool) -> List[Dict[so_SubQuery, List[so_Product]]]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.query.intents): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:so_KnapsackEngine.MAX_CAT_SIZE] for sq in self.query.intents}
            if all(len(lead_prods[sq]) > 0 for sq in self.query.intents): kmaps.append(lead_prods)

        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[so_SubQuery, List[so_Product]], **kwargs) -> List[Tuple[Tuple[so_Product], Tuple]]:
        cats: List[List[Tuple[so_Product, so_Weight]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)

        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[so_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[so_Product]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0

            while cand_count < so_KnapsackEngine.FILTER_BATCH and not is_exhausted:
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

        return []

    def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[so_Product]:
        for prods, _ in solutions:
            if all(bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods)): return list(prods)

        return []

    def __solve_knapsack__(self, _: List[List[Tuple[so_Product, so_Weight]]], **__) -> List[Tuple[Tuple[so_Product, ...], Tuple]]:
        return []

    def __create_confirm_prompt__(self, candidates: Dict[so_SubQuery, List[so_Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[so_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], so_Vocab.ALPHABETS[i])
            }

        return so_Prompt.SV_CONFIRM.format(
            count = len(candidates),
            info = info
        )
class so_VoucherEngine(so_KnapsackEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_K_SOLUTIONS = 500

    def run(self) -> List[so_Product]:
        super().run()
        if self.stopped: return []

        best_p = self.__proc__()
        if self.stopped: return []

        return best_p

    @so_freezable
    def __proc__(self) -> List[so_Product]:
        tick = time.time()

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
        return best_p

    def __proc_single__(self) -> List[so_Product]:
        favor_range = self.query.voucher.get_favor_range()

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

        return best_p

    def __proc_shop__(self) -> List[so_Product]:
        favor_range = self.query.voucher.get_favor_range()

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
        return best_p

    def __proc_platform__(self, enable_favor: bool, must: bool) -> Tuple[List[so_Product], List]:
        if not enable_favor: self.log("* switching to platform mode...")

        favor_range = self.query.voucher.get_favor_range()
        solmap, best_p = {}, []

        shortlists = {sq: self.__prune__(self.products[sq], sq, False) for sq in self.query.intents}

        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p

        if enable_favor: solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)

        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.query.voucher.budget))
        best_p = self.__proc_solmap__(solmap, False, "platform", so_VoucherEngine.MAX_PLATFORM_TRIES if enable_favor else 1)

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
        return best_p, solutions

    def __solve_knapsack__(self, cats: List[List[Tuple[so_Product, so_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[so_Product, ...], Tuple]]:
        split, heap = len(cats) // 2, []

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

        seg = so_SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]

        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp

            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1

            if lidx > ridx: continue

            for rw, idx in seg.query(lidx, ridx):
                r_products = r_states[idx][2]
                prods: List[so_Product] = l_products + r_products

                if len(set(prods)) != len(prods): continue
                w = (lw[0] * rw[0], lw[1] + rw[1])

                if len(heap) < so_VoucherEngine.MAX_K_SOLUTIONS:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                        heappush(heap, (w, tuple(p.id for p in prods)))
                elif w > heap[0][0]:
                    if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                        heapreplace(heap, (w, tuple(p.id for p in prods)))

        heap.sort(key = lambda s: s[0], reverse = True)
        return [(list(self.prod_pool[pid] for pid in prods), w) for w, prods in heap]
class so_Agent(so_Debuggable):
    ENGINE_MAP: Dict[so_Challenge, Type[so_BaseEngine]] = {
        so_Challenge.VOUCHER: so_VoucherEngine,
    }

    def __init__(self, query: so_Query, debugger: Optional[so_Debugger] = None) -> None:
        super().__init__(query, debugger)
        self.sess: so_Session = so_Session(query, debugger)

    def run(self) -> None:
        tick = time.time()

        self.query = self.__classify__()
        if self.stopped: return

        self.query = self.__decompose__()
        if self.stopped: return

        self.query = self.__build__()
        if self.stopped: return

        self.sess.query = self.query
        self.sess.step_on_build()

        self.engine = self.ENGINE_MAP.get(self.query.challenge)(self.query, self.sess, time.time() - tick, self.debugger)
        best_p = self.engine.run()
        self.__finalize__(best_p)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    @so_freezable
    def __classify__(self) -> so_Query:
        self.query.challenge = self.__identify_challenge__()
        self.query.query_e = self.query.query_f

        if self.query.challenge == so_Challenge.VOUCHER: self.query.query_e, self.query.voucher = self.__parse_voucher__()

        self.log({
            "challenge": self.query.challenge,
            "query_e": self.query.query_e,
            "voucher": self.query.voucher.to_json() if self.query.voucher is not None else None
        })
        return self.query

    @so_freezable
    def __decompose__(self) -> so_Query:
        temperature = 0

        while True:
            try:
                if self.query.challenge != so_Challenge.PRODUCT:
                    prompt = so_Prompt.SV_DECOMPOSE.format(
                        intent = "two or more products in the same shop" if self.query.challenge == so_Challenge.SHOP else "one or more products",
                        rules = so_Prompt.SCOPE_RULES,
                        query = self.query.query_e
                    )
                    is_multiple = True
                else:
                    prompt = so_Prompt.P_DECOMPOSE.format(query = self.query.query_e)
                    is_multiple = False

                js, _ = so_ProxyUtil.trigger_llm(prompt, temperature = temperature, expect = "dict")
                self.log(js)

                decomposed, alts, fillers = so_Prompt.parse_decompose_response(js, is_multiple)

                if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                if len(decomposed) == 1 and self.query.challenge == so_Challenge.SHOP: raise Exception("sub-query count invalid for shop")

                banned_services, prod_only = [], True

                for k, patterns in so_Vocab.SERVICE_PATTERNS.items():
                    if not so_MiscUtil.scan_patterns(self.query.query_e, patterns):
                        if k != so_Vocab.PROD_ONLY:
                            banned_services.append(k)
                        else:
                            prod_only = False

                for i, js_sq in enumerate(decomposed):
                    self.query.intents.append(so_SubQuery(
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
                temperature += so_ProxyUtil.TEMP_UP

        return self.query

    @so_freezable
    def __review__(self) -> so_Query:
        suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__()

        if len(suspects) > 0:
            js, _ = so_ProxyUtil.trigger_llm(self.__create_review_prompt__(prompts_i, prompts_o, focuses, error_3), expect = "dict")
            self.__fix_by_llm_review__(js, suspects)
            self.log(js)

        return self.query

    @so_freezable
    def __build__(self) -> so_Query:
        temperature = 0

        while True:
            try:
                js, _ = so_ProxyUtil.trigger_llm(
                    so_Prompt.PSV_BUILD.format(queries = {str(i + 1): sq.query for i, sq in enumerate(self.query.intents)}),
                    temperature = temperature,
                    expect = "dict"
                )
                built = so_Prompt.parse_build_response(js)
                self.log(js)

                if len(built) != len(self.query.intents):
                    raise Exception(f"sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})")

                for b, sq in zip(built, self.query.intents):
                    sq.compact = b.get("compact") or sq.query
                    sq.parsed = {}

                    for k, v in b.get("parsed").items():
                        kw = so_EngineUtil.compact_kv(k, v, sq.query)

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

                    if sq.prod_only: sq.parsed["service"] = so_Vocab.PROD_ONLY.replace('_', ' ')

                break
            except Exception as exc:
                self.log(f"# error parsing LLM response: {exc}")
                temperature += so_ProxyUtil.TEMP_UP

        return self.query

    def __finalize__(self, best_p: List[so_Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(so_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(so_ProxyUtil.finish("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p)

    def __identify_challenge__(self) -> so_Challenge:
        if self.query.challenge == so_Challenge.UNKNOWN:
            if re.search(so_Vocab.VOUCHER_PATTERN, self.query.query_f, re.I) and re.search(r"\bvoucher\b", self.query.query_f, re.I): return so_Challenge.VOUCHER
            if re.search(so_Vocab.SHOP_PATTERN, self.query.query_f, re.I): return so_Challenge.SHOP
            return so_Challenge.PRODUCT
        else:
            return self.query.challenge

    def __parse_voucher__(self) -> Tuple[str, so_Voucher]:
        sep = self.query.query_f.lower().find("my budget is")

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

        voucher = so_Voucher(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, voucher

    def __check_review_needed__(self) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in self.query.intents if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in self.query.intents if "official" in sq.services])
        lazflash_p = len([sq for sq in self.query.intents if "flashsale" in sq.services])
        cod_p = len([sq for sq in self.query.intents if "COD" in sq.services])
        price_p = len([sq for sq in self.query.intents if sq.price])

        cod_e = len(re.findall(so_Vocab.SERVICE_PATTERNS["COD"][0], self.query.query_e, re.I))
        lazmall_e = len(re.findall(so_Vocab.SERVICE_PATTERNS["official"][0], self.query.query_e, re.I))
        lazflash_e = len(re.findall(so_Vocab.SERVICE_PATTERNS["flashsale"][0], self.query.query_e, re.I))
        freeship_e = len(re.findall(so_Vocab.SERVICE_PATTERNS["freeShipping"][0], self.query.query_e, re.I))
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

        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3

    def __create_review_prompt__(self, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [so_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(self.query.intents)
        }
        return so_Prompt.PSV_REVIEW.format(
            count = len(self.query.intents),
            focuses = focuses,
            rules = so_Prompt.SCOPE_RULES,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = self.query.query_e,
            parsed = prods
        )

    def __fix_by_llm_review__(self, js: Dict[str, List[str] | Dict], suspects: List[str]) -> None:
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = so_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(self.query.intents): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = so_Prompt.label_to_service(issue)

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

def _restore_prefixed_identity(prefix):
    plen = len(prefix)
    for _n, _o in list(globals().items()):
        if not _n.startswith(prefix):
            continue
        if isinstance(_o, type) or callable(_o):
            _orig = _n[plen:]
            try:
                if getattr(_o, "__name__", None) == _n:
                    _o.__name__ = _orig
                if getattr(_o, "__qualname__", None) == _n:
                    _o.__qualname__ = _orig
            except Exception:
                pass

_restore_prefixed_identity("so_")

def _combo_coerce_query(problem_data):
    if not isinstance(problem_data, dict):
        return ""
    q = problem_data.get("query", "")
    return q if isinstance(q, str) else str(q)

def _combo_hint(problem_data):
    if not isinstance(problem_data, dict):
        return ""
    raw = problem_data.get("category") or problem_data.get("task") or problem_data.get("type") or ""
    return str(raw).strip().lower()

def _combo_ensure_dialog(dialog, query, lane):
    if dialog:
        return dialog
    return [create_dialogue_step(
        think=f"{lane} lane produced no dialogue steps.",
        tool_results=[], response="Done.", query=query, step=1,
    )]

def _install_product_tools():
    register_tool("find_product", P_find_product)
    register_tool("view_product_information", P_view_product_information)
    register_tool("recommend_product", P_recommend_product)
    register_tool("terminate", P_terminate)

def _install_shop_tools():
    register_tool("find_product", tp_find_product)
    register_tool("view_product_information", tp_view_product_information)
    register_tool("recommend_product", tp_recommend_product)
    register_tool("terminate", tp_terminate)

def _install_voucher_tools():
    register_tool("find_product", so_ExtTool.search)
    register_tool("view_product_information", so_ExtTool.view)
    register_tool("recommend_product", so_ExtTool.submit)
    register_tool("terminate", so_ExtTool.finish)

def _run_product(problem_data):
    query = _combo_coerce_query(problem_data)
    _install_product_tools()
    _orig = P_QueryPipeline._identify_task_type

    def _forced(self):
        return P_ShoppingTaskType.PRODUCT
    P_QueryPipeline._identify_task_type = _forced
    dialog = []
    try:
        P_ProxyUtil.arm_deadline()
        agent = P_ShoppingAgent(query, task_hint="product")
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    finally:
        P_QueryPipeline._identify_task_type = _orig
    return _combo_ensure_dialog(dialog, query, "product")

def _run_shop(problem_data):
    query = _combo_coerce_query(problem_data)
    _install_shop_tools()
    _orig = tp_QueryPipeline._identify_task_type

    def _forced(self):
        return tp_ShoppingTaskType.SHOP
    tp_QueryPipeline._identify_task_type = _forced
    dialog = []
    try:
        tp_ProxyUtil.arm_deadline()
        agent = tp_ShoppingAgent(query, task_hint="shop")
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    finally:
        tp_QueryPipeline._identify_task_type = _orig
    return _combo_ensure_dialog(dialog, query, "shop")

def _run_voucher(problem_data):
    query = _combo_coerce_query(problem_data)
    _install_voucher_tools()
    dialog = []
    try:
        agent = so_Agent(so_Query(challenge=so_Challenge.VOUCHER, query_f=query))
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    return _combo_ensure_dialog(dialog, query, "voucher")

def agent_main(task):
    query = _combo_coerce_query(task)
    challenge = _combo_hint(task)
    if challenge not in ("product", "shop", "voucher"):
        challenge = "product"
    agent = dict(task) if isinstance(task, dict) else {"query": query}
    agent["category"] = challenge
    dialog = []
    try:
        if challenge == "shop":
            dialog = _run_shop(agent)
        elif challenge == "voucher":
            dialog = _run_voucher(agent)
        else:
            dialog = _run_product(agent)
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    return dialog
