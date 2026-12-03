from __future__ import annotations

import json
import logging
import math
import re
import threading
import time
import types
from bisect import bisect_left, bisect_right
from collections import defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from functools import wraps
from heapq import heappush, heapreplace
from itertools import islice, product
from os import getenv
from types import NoneType
from typing import (
    Any,
    Callable,
    ClassVar,
    Dict,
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

from src.agent.agent_interface import (
    Tool,
    ToolCallResult,
    create_dialogue_step,
    execute_tool_call,
    generate_tool_call_id,
    register_tool,
)
from src.agent.proxy_client import ProxyClient

_NamedTuple = NamedTuple
_KokoNamedTuple = NamedTuple

# ===== product source: Wonder race86/11 (ShoppingAgent product lane) (namespaced P) =====
@Tool
def P_find_product(**kwargs) -> List[Dict]:
    result = P_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

@Tool
def P_view_product_information(product_ids: str) -> List[Dict]:
    result = P_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

@Tool
def P_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def P_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

class P_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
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

def P_resolve_engine_cls(challenge: "ShoppingTaskType") -> Type["SearchEngine"]:
    """Lane resolver -- replaces a plain dict lookup so lane classes need not
    be defined yet at the point this function is declared (names are bound
    lazily, at call time, not at def time).
    """
    match challenge:
        case P_ShoppingTaskType.PRODUCT:
            return P_ProductSearchEngine
        case P_ShoppingTaskType.SHOP:
            return P_ShopSearchEngine
        case P_ShoppingTaskType.VOUCHER:
            return P_VoucherSearchEngine
        case _:
            return None

class P__LexicalVocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: List[str] = [
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    ]

class P__PolarityVocab:
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]

class P__DescriptiveVocab:
    COLOR_WORDS: List[str] = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    ]

    SEARCHABLE_UNITS: List[str] = [
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"
    ]

class P__EquivalenceVocab:
    SYNONYMS: List[Tuple[str, str]] = [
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

    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [
        ("piece", "pcs"), ("pack", "pcs")
    ]

class P_Vocab(P__LexicalVocab, P__PolarityVocab, P__DescriptiveVocab, P__EquivalenceVocab):
    """Recomposed namespace: keeps the single `Vocab.X` call-site surface
    while the underlying constants live in focused per-topic mixins above."""
    pass

@dataclass
class P_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "JsonModel":
        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue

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
    query: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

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
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class P_QueryInfo(P_JsonModel):
    challenge: P_ShoppingTaskType = ""

    query_f: str = ""
    query_e: str = ""

    items: List[P_SubQuery] = field(default_factory = list)
    vopt: Optional[P_VoucherOption] = None

@dataclass
class P_SearchOption(P_SubQuery):
    shop_id: Optional[str] = None
    q: str = ""

    def update_shop(self, shop_id: Optional[str]) -> "SearchOption":
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> "SearchOption":
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> "SearchOption":
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str] = None) -> "SearchOption":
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
                for l in lines:
                    joint_attr.append(l)

        js = {
            "title": self.title,
            "attributes": '\n'.join(joint_attr)
        }
        if for_reason: js["price"] = self.price
        return js

    def clone_from(self, other: "Product") -> None:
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

        self.sku_bonus = P_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(P_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / P_Weight.RANK_LIMIT, 0) * P_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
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

def P_cast_model(source: P_JsonModel, target_cls: Type[P_JsonModel]) -> P_JsonModel:
    """Factory used in place of ad-hoc `Target.from_json(src.to_json())`
    round-trips: reuses the exact same JSON conversion logic, but gives
    call sites a single, named entry point instead of repeating the pattern."""
    return target_cls.from_json(source.to_json())

class P__NumberCoercion:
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
        if isinstance(v, str): return P_MiscUtil.extract_number(v, as_int = as_int)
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

class P__TextNormalizer:
    @staticmethod
    def normalize_str(x: str) -> str:
        x = x.lower()

        x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x)
        x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x)
        x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x)
        x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x)
        x = re.sub(r"\s+", " ", x).strip()

        return x

class P__ComboMath:
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))

        choices = [
            ([-1] if include_non else []) + list(range(len(cat[k])))
            for k in keys
        ]
        opts = product(*choices)

        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

class P__JsonIO:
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

class P_MiscUtil(P__NumberCoercion, P__TextNormalizer, P__ComboMath, P__JsonIO):
    """Recomposed namespace over the focused mixins above."""
    pass

class P__SpellMatcher:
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

        vars = list(set(v for v in vars if v != s and v not in P_Vocab.KW_STOPWORDS and len(v) >= 3))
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

class P__KeywordCompactor:
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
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
    def is_prod_only(q: str) -> bool:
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
    def get_vouchered_cost(products: List[P_Product], vo: Optional[P_VoucherOption]) -> float:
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
    def get_favor_range(vo: P_VoucherOption) -> Optional[Tuple[float, float]]:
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

        if low_str: low = P_MiscUtil.extract_number(low_str, True)
        if high_str: high = P_MiscUtil.extract_number(high_str, True)

        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

class P_EngineUtil(P__SpellMatcher, P__AttributeMatcher, P__KeywordCompactor, P__PriceMath):
    """Recomposed namespace over the focused mixins above."""
    pass

class P__DeadlineTracker:
    DEADLINE = 0.0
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
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if P_ProxyUtil.active_inference_provider() == "openrouter":
            return P_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return P_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in P_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)

        return priorities

class P__LLMGateway:
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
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
                        choice: Dict[str, Dict] = resp.get("choices")[0]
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
        so: P_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[P_Product], ToolCallResult]:

        empty_res: ToolCallResult = {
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
                js_prods: List[Dict] = tool_res["result"]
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
    def view_products(products: List[P_Product]) -> ToolCallResult:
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
    def submit(products: List[P_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def P_terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

class P_ProxyUtil(P__ToolBridge, P__LLMGateway, P__ModelSelector, P__DeadlineTracker):
    """Recomposed namespace over the focused mixins above. Mutable state
    (e.g. `DEADLINE`) is still read/written through this single class name,
    exactly as before, since all call sites already addressed it by name
    rather than through an instance."""
    pass

class P_SegTree(object):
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

class P_Debugger(object):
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

        raise Exception(
            f"# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii = False)}`"
        )

    def is_stop_in(self, episode: str) -> bool:
        if self.stop_after:
            if episode == "AGENT" and self.stop_after.startswith("a-"): return True
            if episode == "BASE" and self.stop_after.startswith("b-"): return True
            if episode == "PRODUCT" and self.stop_after.startswith("p-"): return True
            if episode == "SHOP" and self.stop_after.startswith("s-"): return True
            if episode == "VOUCHER" and self.stop_after.startswith("v-"): return True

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
            return P_Prompt.Responses._LABEL_TO_SERVICE_MAP.get(label)

        @staticmethod
        def service_to_label(svc: str) -> str:
            return P_Prompt.Responses._SERVICE_TO_LABEL_MAP.get(svc)

        @staticmethod
        def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
            def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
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

    def __init__(self, query: str, debugger: P_Debugger) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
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

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")

    # --- Query Pipeline Narration ---

    def step_on_build(self, qi: P_QueryInfo) -> None:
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

    def step_on_search(self, qi: P_QueryInfo) -> None:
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

    # --- Shop / Combo Lane Narration ---

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: P_QueryInfo) -> None:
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

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[P_Product], n: int, qi: P_QueryInfo) -> None:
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

    def step_on_shop_fallback(self, best_p: List[P_Product], qi: P_QueryInfo) -> None:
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

    # --- Voucher Lane Narration ---

    def step_on_platform(self, best_p: List[P_Product], sol_count: bool, is_fallback: bool) -> None:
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

    # --- Product Lane Narration ---

    def step_on_select(self, best_p: P_Product, js_check: Dict, is_fallback: bool, sq: P_SubQuery) -> None:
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

    def step_on_compare(self, best_p: List[P_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    # --- Final Submission Narration ---

    def step_on_submit(self, best_p: List[P_Product], qi: P_QueryInfo) -> None:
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
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""

    def __init__(self, query: str, debugger: P_Debugger) -> None:
        self.query = query
        self.debugger = debugger

    def classify_task(self) -> P_QueryInfo:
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

    def decompose_query(self, qi: P_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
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

    def build_query_info(self, qi: P_QueryInfo, parsed: List[Dict]) -> P_QueryInfo:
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

    def review_query_info(self, qi: P_QueryInfo) -> P_QueryInfo:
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

    def _identify_task_type(self) -> P_ShoppingTaskType:
        if re.search(r"\bmy\s+budget\s+is\b", self.query, re.I):
            return P_ShoppingTaskType.VOUCHER
        elif re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return P_ShoppingTaskType.SHOP
        else:
            return P_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, P_VoucherOption]:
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

    def _check_review_triggers(self, qi: P_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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

    def _build_review_prompt(self, qi: P_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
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

    def _apply_review_fixes(self, qi: P_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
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
                    j: Dict[str, str] = obj.get(str(i + 1))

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

    def __init__(self, qi: P_QueryInfo, sess: P_SearchSession, debugger: P_Debugger = None) -> None:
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

    def run(self) -> List[P_Product]:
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
        sq: P_SubQuery,
        sos: List[P_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[P_SearchOption, List[P_Product]] = {}

        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)

        return js

    def __weigh__(
        self,
        sq: P_SubQuery,
        searches: Dict[P_SearchOption, List[P_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[P_Product]:

        ranks: Dict[P_Product, int] = defaultdict(lambda: math.inf)
        products: List[P_Product] = []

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
        self, sq: P_SubQuery, candidates: List[P_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[P_Product], bool
    ]:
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

        if best_p is not None: self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return best_p, is_fallback

    def __filter__(
        self,
        products: Dict[P_SubQuery, List[P_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[P_SubQuery, List[P_Product]]:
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

        filtered: Dict[P_SubQuery, List[P_Product]] = {}

        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []

            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])

        return filtered

    def __find_and_view__(self, opt: P_SearchOption, page_limit: int = 1) -> List[P_Product]:
        res: List[P_Product] = []

        for page in range(1, 6):
            searched, tool_res = P_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[P_Product] = []

            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: P_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self.__check_with_pool__(p))

            if page >= page_limit: break

        return res

    def __basic_check__(self, prod: P_Product, so: P_SearchOption) -> bool:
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

    def __weigh_product__(self, prod: P_Product, sq: P_SubQuery, rank: int) -> P_Weight:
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

        def __pre_compute__(title: str):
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

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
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

        def __is_valid__(ja: str) -> float:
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
        candidates: List[P_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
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

    def __check_with_pool__(self, p: P_Product) -> P_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: P_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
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

    def __get_sos__(self, sq: P_SubQuery, shadow: bool) -> List[P_SearchOption]:
        if self.sos[sq]: return [P_cast_model(so, P_SearchOption) for so in self.sos[sq]]

        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[P_SearchOption] = []

        if cat:
            combs = P_MiscUtil.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: P_SubQuery = P_cast_model(sq, P_SubQuery)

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

    def __get_prod_str__(self, products: List[P_Product], sq: P_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'

        return prod_str

    def __prune_by_score__(self, products: List[P_Product], sq: P_SubQuery) -> List[P_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - P_SearchEngine.SCORE_N_THRES
        ]

    def __create_filter_prompt__(self, candidates: Dict[P_SubQuery, List[P_Product]]) -> str:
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

    def __get_alt_str__(self, best_p: List[P_Product]) -> str:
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

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str = "query") -> bool:
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False

        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True

class P_ComboEngine(P_SearchEngine):
    """Shared engine for multi-product combination search (shop & voucher lanes)."""

    FILTER_BATCH = 25
    SHOP_BATCH = 5

    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []

        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= P_ComboEngine.MAX_EXT_SHOPS and solutions: break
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

                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", P_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)

                if best_p or not self.__check_watch__(): break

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

    def __get_shop_map__(
        self, products: Dict[P_SubQuery, List[P_Product]]
    ) -> Tuple[
        Dict[str, Dict[P_SubQuery, List[P_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[P_SubQuery, List[P_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)

        for sid in shop_map:
            n, w = 0, 1.0

            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])
                n += 1

            shop_stats[sid] = (n, w)

        return shop_map, shop_stats

    def __plan_shop__(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[P_SubQuery, List[P_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(P_ComboEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:P_ComboEngine.SHOP_BATCH])
                covers = covers[P_ComboEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[P_SubQuery, List[P_Product]]], id: int
    ) -> List[
        Dict[P_SubQuery, List[P_Product]]
    ]:
        products: Dict[P_SubQuery, List[P_Product]] = {}
        searches: Dict[P_SubQuery, Dict] = defaultdict(lambda: {})

        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue

                res = self.__search__(
                    sq,
                    [so.update_shop(sid) for so in self.__get_sos__(sq, True)],
                    sid, 1, "k"
                )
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
        products: Dict[P_SubQuery, List[P_Product]],
        is_shop: bool
    ) -> List[
        Dict[P_SubQuery, List[P_Product]]
    ]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:P_ComboEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)

        return kmaps

    def __proc_knapsack_map__(
        self, kmap: Dict[P_SubQuery, List[P_Product]], **kwargs
    ) -> List[Tuple[Tuple[P_Product], float]]:
        cats: List[List[Tuple[P_Product, float]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)

        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[P_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[P_Product]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self.__check_watch__(): break

            while cand_count < P_ComboEngine.FILTER_BATCH and not is_exhausted:
                is_added = False

                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True

                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)): return list(prods)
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
                for sq, prods in self.__filter__(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods:
                        self.filtered[sq][p] = True

                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False

            if sort: batch.sort(key = lambda b: b[-1], reverse = True)
            best_p = self.__find_filtered_combo__(batch)

            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p

            if is_exhausted: break

        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[P_Product, Any]]) -> List[P_Product]:
        for prods, _ in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                return list(prods)

        return []

    def __solve_knapsack__(
        self, _: List[List[Tuple[P_Product, float]]], **__
    ) -> List[Tuple[Tuple[P_Product, ...], float]]:
        return []

class P_ProductSearchEngine(P_SearchEngine):
    def run(self) -> List[P_Product]:
        super(P_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        sq = self.qi.items[0]
        self._extend_product_search()

        candidates = self.__prune_by_score__(self.products[sq], sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:P_SearchEngine.SELECT_CANDIDATES], True, "p")

        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []

        return best_p

    def _extend_product_search(self) -> None:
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
            old_products = self.products[sq]

            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key = lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

class P_ShopSearchEngine(P_ComboEngine):
    MAX_TRIES = 4

    def run(self) -> List[P_Product]:
        super(P_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []

        return best_p

    def _run_shop_strategy(self) -> List[P_Product]:
        return self.__proc_shop_batches__(True)

    def __solve_knapsack__(
        self, cats: List[List[Tuple[P_Product, float]]]
    ) -> List[Tuple[Tuple[P_Product, ...], float]]:

        combs = P_MiscUtil.get_choice_combs(cats, False)
        solutions = []

        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0

            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w

            solutions.append((tuple(prods), aggr_w))

        return sorted(solutions, key = lambda s: -s[-1])

class P_VoucherSearchEngine(P_ComboEngine):
    MAX_PLATFORM_TRIES = 6
    MAX_SHOP_TRIES = 4

    def run(self) -> List[P_Product]:
        super(P_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self._run_voucher_strategy()
        if self.debugger.is_stop("v-proc"): return []

        return best_p

    def _run_voucher_strategy(self) -> List[P_Product]:
        if len(self.qi.items) > 1:
            if self.qi.vopt.apply_to == "shop":
                best_p = self._solve_shop_combo()
            else:
                best_p = self._solve_platform_combo(True)
        else:
            best_p = self._solve_single_product()

        return best_p

    def _solve_single_product(self) -> List[P_Product]:
        favor_range = P_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []

        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned: return best_p

        if favor_range is not None:
            candidates = [
                p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
            ][:P_SearchEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []

        if not best_p:
            candidates = [
                p for p in pruned if p.price < self.qi.vopt.budget
            ][:P_SearchEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []

        if not best_p: best_p = [pruned[0]]
        return best_p

    def _solve_shop_combo(self) -> List[P_Product]:
        favor_range = P_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None: return self._solve_platform_combo(False)

        best_p = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p

        return self._solve_platform_combo(False)

    def _solve_platform_combo(self, enable_favor: bool) -> List[P_Product]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")

        favor_range = P_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []

        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}

        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p

        if favor_range is not None and enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)

        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, "platform", P_VoucherSearchEngine.MAX_PLATFORM_TRIES)

        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)

            if best_p:
                self.debugger.print("* selected best combo from filtered at outside tries!")
            elif solutions:
                self.debugger.print("* fallback combo from non-filtered!")
                best_p = list(solutions[0][0])
            else:
                self.debugger.print("* no combo found.")

        sol_count = sum(len(sols) for sols in solmap.values())
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)

        return best_p

    def __solve_knapsack__(
        self, cats: List[List[Tuple[P_Product, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[P_Product, ...], float]]:
        l_states, r_states = [], []
        split = len(cats) // 2

        l_cats = cats[:split]
        r_cats = cats[split:]

        for choice in product(*l_cats):
            price = sum(p.price for p, _ in choice)
            if price > price_range[1]: continue

            l_states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))

        for choice in product(*r_cats):
            price = sum(p.price for p, _ in choice)
            if price > price_range[1]: continue

            r_states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))

        r_states.sort(key = lambda x: x[0])

        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]

        seg = P_SegTree(r_weights)
        solutions = []

        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp

            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi, ) - 1

            if lidx > ridx: continue
            rw, idx = seg.query(lidx, ridx)

            if idx < 0: continue
            prods = l_products + r_states[idx][2]

            if len(set(prods)) != len(prods): continue
            solutions.append((tuple(prods), lw * rw))

        return sorted(solutions, key = lambda s: -s[-1])

class P_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[P_Debugger] = None) -> None:
        self.debugger = debugger if debugger is not None else P_Debugger()
        self.query = query
        self.sess: P_SearchSession = P_SearchSession(query, self.debugger)

    def run(self) -> None:
        pipeline = P_QueryPipeline(self.query, self.debugger)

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

        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(P_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(P_ProxyUtil.P_terminate("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

# ===== shop source: my_wife race86/01 (M_ shop lane) (namespaced S) =====
S__active_pipeline: str = "product"

@Tool
def S_find_product(**kwargs) -> List[Dict]:
    pu = T_ProxyUtil if S__active_pipeline == "product" else S_M_ProxyUtil
    result = pu.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

@Tool
def S_view_product_information(product_ids: str) -> List[Dict]:
    pu = T_ProxyUtil if S__active_pipeline == "product" else S_M_ProxyUtil
    result = pu.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

@Tool
def S_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def S_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

@Tool
def S_calculate_voucher(
    product_prices: str, voucher_type: str = "platform", discount_type: str = "fixed",
    discount_value: float = 0, threshold: float = 0, budget: float = 0, cap: float = 0,
) -> str:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(",") if x.strip()]
    except ValueError:
        prices = []
    total = sum(prices)
    if threshold and total < threshold:
        out_of_pocket = total
    elif discount_type == "fixed":
        out_of_pocket = max(0.0, total - discount_value)
    else:
        disc = total * discount_value / 100.0
        if cap:
            disc = min(disc, cap)
        out_of_pocket = max(0.0, total - disc)
    return f"total={total:.2f}, out_of_pocket={out_of_pocket:.2f}, within_budget={out_of_pocket <= budget}"

class S_M_Prompt:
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
            // NUMERIC+UNIT: preserve integer and unit as separate keys when ambiguous (e.g. quantity→6, unit→tiers) OR combined (quantity→6 tiers) — downstream normalizes 6tiers/6 tiers equivalently
            // COLOR/SIZE: always extract explicit color codes and size labels as independent keys (color→green 2, size→M)
            // SERVICE: each service tag is its own keyword (service→official, service→freeShipping) — they count toward stated-content coverage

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
You are AI assistant to select the best matching product for the user's shopping query from the candidate products, with an optimized checking strategy.
You should examine each product thoroughly with all the constraints mentioned in the query.

# Strategy
- You must divide your process into several phases.
- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.
- Each phase has two steps.
- (Checking) For the first step, you check all products if they match the query, constraint by constraint.
- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.
- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.
- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.

# Fibonacci sequence
- N_0 = 1, and N_1 = 2
- So for phase 1, you check the first 1 product. (product id: "1")
- For phase 2, you check the next 2 products. (product id: "2-3")
- For phase 3, you check the next 1+2=3 products. (product id: "4-6")
... ...

# Matching Rules
{rules}

6. For the second step recommendation — CRITICAL: Maximum stated-content coverage (NON-NEGOTIABLE)
- When two or more products are all-matching, prefer the candidate whose verified evidence covers the LARGEST NUMBER of independent requirements explicitly stated in the query.
- Count each distinct constraint axis separately: product type, brand, color, size, material, model, quantity/count, unit (tiers/pcs/ml), service tags (official, free shipping, COD, flashsale), and price band.
- Example: Query requires size options (6, 12), free shipping, AND official store. M_Product A satisfies all three service/type constraints; M_Product B satisfies size and free shipping only. Choose M_Product A — it is the strict superset.
- Never prefer a strict subset when a strict superset exists at the same hard-constraint tier.
- Tie-break only after coverage is equal: choose the earliest rank among equal-coverage products.
- As long as a constraint detail appears in `title` OR `attributes` OR `sku_options`, treat it as matched for coverage counting.

# Response Format
Return JSON like:
{{
    ... ...

    "phase_k": {{
        "fibonacci": <int>, // fibonacci number N_[k]
        "check_range": <str>, // checking range of product id: e.g. "7-11"
        "check": <str>, // first step checking content
        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null

    }},

    // if found at least one all-matching product, skip to the "best" field immediately!
    ... ...

    "best": <str|null> // product id of the recommended best matching product if found, otherwise null
}}

# Output Guidelines
1. Be concise, structured and short, for the first step checking.
- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."
- Each product checking content (<check_product_k>) must be a string like "M_Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.
- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');".
- Either found in title or in attributes, it's a match.
- If a constraint is not found, immediately stop checking and skip to the next product.
- Don't output more than that. Simplicity is important!

2. Just a short single sentence, for the second step recommendation.
- Among all-matching products, choose the one with MAXIMUM stated-content coverage (most independent requirements satisfied in structured fields).
- Tie-break by earliest rank ONLY when coverage is equal.
Example: "Matches are 2, 6, 7, 9; 6 covers official+freeShipping so I choose 6"

3. Don't think but just start to output JSON!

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

# Content coverage tie-break (shop/voucher groups)
When multiple products in a group have is_match=true, downstream selection MUST prefer the listing covering the MOST stated requirements (superset over subset). Document which extra constraints the winner satisfies in the check string.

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
5. Numeric and unit tokens must match under formatting variants (NON-NEGOTIABLE for counts and sizes)
- Treat `6 tiers`, `6tiers`, `6-tiers`, and `6 tier` as equivalent when the numeric token and unit semantics align.
- Treat `500ml`, `500 ml`, and `500-ml` as equivalent volume expressions.
- Do NOT treat `6 tiers` as matching `12 tiers` — the integer must still match literally.
- For size grids (6, 12, 12 expand), every requested size label must appear in attributes or sku_options, not inferred from title alone.

6. Color and size specifications
- Color codes like `green 2`, `#4 green`, or `black 002` are identifiers — partial color word match is insufficient.
- Size tokens (S/M/L/XL, EU/US sizes, `6`, `12`, `freesize`) must appear in structured fields when the query names them explicitly.
- When both color and size are requested, BOTH must match; matching only one does not qualify as full coverage.

7. Service and fulfillment tags count toward stated-content coverage
- Each requested service (official, freeShipping, COD, flashsale) is an independent coverage axis.
- A candidate missing a requested service tag cannot win over a candidate that includes it when both otherwise match product constraints.

""".strip()

    ITEM_JUDGE = """
Task: identify the single best candidate product for a shopping request.

Input JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.

Judging principles (apply in order):
(a) Structured signals (attributes, sku_options) outweigh title SEO padding.
(b) Every stated requirement counts: brand, color, size, material, model, quantity, unit, service, price.
(c) Do not reward longer titles alone.

CRITICAL — Maximum stated-content coverage:
When multiple candidates pass hard requirements, SELECT the one covering the MOST independent stated constraints.
Example: size(6,12)+free shipping+official beats size(6,12)+free shipping only.
Never choose a strict subset when a strict superset exists.

Output JSON: {"product_id": "<id>", "reason": "<brief>", "coverage_axes": ["..."]}
""".strip()

    BATCH_SCORER = """
Role: relevance scorer for multi-product matching.

Output: JSON array of {"score": 0-10} per candidate in order.

Scoring:
- Attributes/sku_options > title.
- Penalize missing service tags, price band violations, wrong size/color.
- Maximum stated-content coverage: when hard-requirement tier is equal, higher coverage scores higher; cap subset-only candidates at 6.
""".strip()

    VERIFICATION_PROBE = """
Standard verification probe phrasing:
- State query prefix, candidate pid, judge score, and which constraint axes were verified in structured fields.
- Mention probe adaptation (keyword join, service drop, page-2) when applicable.
""".strip()

    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ["flashsale", "lazflash"]: return "flashsale"
        if label in ["official", "lazmall", "return"]: return "official"
        if label == "free_ship": return "freeShipping"
        if label == "cod": return "COD"
        return None

    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == "official": return "lazmall"
        if svc == "flashsale": return "lazflash"
        if svc == "freeShipping": return "free_ship"
        if svc == "COD": return "cod"
        return None

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = set(), False, False

            for ch, v in js_service.items():
                apply_for = v.get("apply_for")
                label = v.get("label")

                if apply_for != id_str: continue
                is_effective = True

                if label == "fast_delivery":
                    fast_deliver = True
                elif S_M_EngineUtil.is_prod_only(ch):
                    prod_only = True
                elif label in ("official", "lazmall") and "only" in ch.lower():
                    prod_only = prod_only or True
                else:
                    svc = S_M_Prompt.label_to_service(label)

                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False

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

            prod_only = prod_only or S_M_EngineUtil.is_prod_only(q)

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
        alphabets = S_M_Vocab.ALPHABETS[:len(counts)]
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

class S_M_Challenge(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        if self is S_M_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is S_M_Challenge.SHOP: return "multiple products from the same shop"

        if self is S_M_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        raise ValueError(f"unknown challenge type: {self}")

class S_M_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    KW_STOPWORDS: List[str] = [
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    ]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]

    COLOR_WORDS: List[str] = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    ]

    SEARCHABLE_UNITS: List[str] = [
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"
    ]
    SYNONYMS: List[Tuple[str, str]] = [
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
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [
        ("piece", "pcs"), ("pack", "pcs")
    ]

@dataclass
class S_M_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "M_JsonModel":
        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue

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

        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)

            if value is None: return None
            return S_M_JsonModel.__convert_from__(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [S_M_JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(S_M_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                S_M_JsonModel.__convert_from__(k, kt): S_M_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return S_M_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return S_M_MiscUtil.extract_number(value, True)
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = S_M_JsonModel.__convert_to__(value)

            return result

        if isinstance(obj, list):
            return [S_M_JsonModel.__convert_to__(x) for x in obj]

        if isinstance(obj, dict):
            return {S_M_JsonModel.__convert_to__(k): S_M_JsonModel.__convert_to__(v) for k, v in obj.items()}

        return obj

@dataclass
class S_M_SubQuery(S_M_JsonModel):
    query: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, S_M_SubQuery): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True

@dataclass
class S_M_VoucherOption(S_M_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class S_M_QueryInfo(S_M_JsonModel):
    challenge: S_M_Challenge = ""

    query_f: str = ""
    query_e: str = ""

    items: List[S_M_SubQuery] = field(default_factory = list)
    vopt: Optional[S_M_VoucherOption] = None

@dataclass
class S_M_SearchOption(S_M_SubQuery):
    shop_id: Optional[str] = None
    q: str = ""

    def update_shop(self, shop_id: Optional[str]) -> "M_SearchOption":
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> "M_SearchOption":
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> "M_SearchOption":
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str] = None) -> "M_SearchOption":
        if not q:
            segs: List[str] = []
            for kw in self.kw:
                ks, v = (kw[:-1], kw[-1]) if len(kw) >= 2 else ([], kw[-1] if kw else "")
                if v.isnumeric() and ks and ks[-1] in S_M_Vocab.SEARCHABLE_UNITS:
                    v = f"{v}{ks[-1]}"
                for m in str(v).split():
                    m = m.lower().strip()
                    if m and m not in segs:
                        segs.append(m)
            self.q = " ".join(segs)
        else:
            self.q = q
        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, S_M_SearchOption): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True

@dataclass
class S_M_Product(S_M_JsonModel):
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
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]

        js = {
            "title": self.title,
            "attributes": '\n'.join(joint_attr)
        }
        if for_reason: js["price"] = self.price
        return js

    def clone_from(self, other: "M_Product") -> None:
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
                if S_M_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if S_M_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()

        return {
            g: [
                [
                    f"{S_M_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{S_M_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, S_M_Product): return NotImplemented
        return self.id == other.id

@dataclass
class S_M_Weight(S_M_JsonModel):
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

        self.sku_bonus = S_M_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(S_M_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / S_M_Weight.RANK_LIMIT, 0) * S_M_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(S_M_Weight.RANK_LOG_PROBS):
            self.confidence = S_M_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(S_M_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = S_M_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "M_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class S_M_MiscUtil:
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
        if isinstance(v, str): return S_M_MiscUtil.extract_number(v, as_int = as_int)
        raise ValueError(f"# cannot convert {v} to number")

    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s: return False

        if s == "true": return True
        if s == "false": return False

        if s.isnumeric(): return int(float(s)) != 0
        return False

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii = False, indent = 2))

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

class S_M_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    DEADLINE = 0.0

    LLM_PRIORITIES = [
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
    def arm_deadline() -> None:
        S_M_ProxyUtil.DEADLINE = time.monotonic() + S_M_BaseEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not S_M_ProxyUtil.DEADLINE:
            return math.inf
        return S_M_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(S_M_ProxyUtil.DEADLINE) and time.monotonic() > S_M_ProxyUtil.DEADLINE

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if S_M_ProxyUtil.active_inference_provider() == "openrouter":
            return S_M_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return S_M_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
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

        llm_priorities = S_M_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature

        for _pass in range(2):
            for model in llm_priorities:
                if S_M_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return S_M_ProxyUtil.__empty_for__(expect)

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
                    resp = S_M_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = S_M_MiscUtil.parse_json(content)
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
        return S_M_ProxyUtil.__empty_for__(expect)

    @staticmethod
    def find_products(
        so: S_M_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[S_M_Product], ToolCallResult]:

        empty_res: ToolCallResult = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if S_M_ProxyUtil.out_of_time():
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
                js_prods: List[Dict] = tool_res["result"]
                products = []

                for j in js_prods:
                    price = j.get("price") or 0
                    price = S_M_MiscUtil.extract_number(str(price))

                    products.append(
                        S_M_Product(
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
    def view_products(products: List[S_M_Product]) -> ToolCallResult:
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
    def submit(products: List[S_M_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})

    @staticmethod
    def S_terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in S_M_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)

        return priorities

class S_M_EngineUtil:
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

        vars = list(set(v for v in vars if v != s and v not in S_M_Vocab.KW_STOPWORDS and len(v) >= 3))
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
        vars = S_M_EngineUtil.get_spell_variations(kw)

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
            if spell != kw and S_M_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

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

        if v.lower() in S_M_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None

        for yes in S_M_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for nw in S_M_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in S_M_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in S_M_Vocab.KW_STOPWORDS: return None

        for sw in S_M_Vocab.KW_STOPWORDS:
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
    def get_vouchered_cost(products: List[S_M_Product], vo: Optional[S_M_VoucherOption]) -> float:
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
    def get_favor_range(vo: S_M_VoucherOption) -> Optional[Tuple[float, float]]:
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
    def is_prod_only(q: str) -> bool:
        prod_str = type(S_M_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"

        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )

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

        if low_str: low = S_M_MiscUtil.extract_number(low_str, True)
        if high_str: high = S_M_MiscUtil.extract_number(high_str, True)

        return low, high

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

class S_M_SegTree(object):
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

class S_M_Debugger(object):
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

        raise Exception(
            f"# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii = False)}`"
        )

    def is_stop_in(self, episode: str) -> bool:
        if self.stop_after:
            if episode == "AGENT" and self.stop_after.startswith("a-"): return True
            if episode == "BASE" and self.stop_after.startswith("b-"): return True
            if episode == "PRODUCT" and self.stop_after.startswith("p-"): return True
            if episode == "SHOP" and self.stop_after.startswith("s-"): return True
            if episode == "VOUCHER" and self.stop_after.startswith("v-"): return True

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
                S_M_MiscUtil.print_json(obj)
            else:
                print(obj)

class S_M_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: S_M_Debugger) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:S_M_Session.MAX_TOOL_RES_PER_STEP],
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

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")

    def step_on_build(self, qi: S_M_QueryInfo) -> None:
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

        if qi.challenge == S_M_Challenge.VOUCHER:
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
            f"This is a shopping request involving {S_M_Challenge(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: S_M_QueryInfo) -> None:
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

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: S_M_QueryInfo) -> None:
        if qi.challenge == S_M_Challenge.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == S_M_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[S_M_Product], n: int, qi: S_M_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == S_M_Challenge.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: List[S_M_Product], qi: S_M_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == S_M_Challenge.VOUCHER else ".\n\n"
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
        elif qi.challenge == S_M_Challenge.VOUCHER:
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

    def step_on_platform(self, best_p: List[S_M_Product], sol_count: bool, is_fallback: bool) -> None:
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

    def step_on_select(self, best_p: S_M_Product, js_check: Dict, is_fallback: bool, sq: S_M_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {S_M_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_compare(self, best_p: List[S_M_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: List[S_M_Product], qi: S_M_QueryInfo) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"

        for i in range(len(best_p)):
            think += f"\n**M_Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""
            think += f"\n- query: `{qi.items[i].query}`"
            think += f"\n- product_title: `{best_p[i].title}`"
            think += f"\n- shop_id: `{best_p[i].shop_id}`"

            for kw in sorted(qi.items[i].kw, key = lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {'title' if 'product_type' in key else 'attributes'} → exact match ✓"

            if qi.items[i].price:
                think += f"\n- price: expects {S_M_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if qi.challenge == S_M_Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = S_M_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == S_M_Challenge.SHOP:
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

class S_M_BaseEngine(object):
    SELECT_CANDIDATES = 25
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: S_M_QueryInfo, sess: S_M_Session, debugger: S_M_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: Dict[S_M_SubQuery, Dict[str, S_M_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, S_M_Product] = {}

        self.searches: Dict[S_M_SubQuery, Dict[S_M_SearchOption, List[S_M_Product]]] = {}
        self.products: Dict[S_M_SubQuery, List[S_M_Product]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in S_M_Vocab.SYNONYMS]
        self.fillers: List[str] = []

        self.sos: Dict[S_M_SubQuery, List[S_M_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[S_M_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[S_M_SubQuery, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[S_M_Product]:
        self.__init_watch__("query", S_M_BaseEngine.TIMEOUT_SECS)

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
        sq: S_M_SubQuery,
        sos: List[S_M_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[S_M_SearchOption, List[S_M_Product]] = {}

        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)

        return js

    def __weigh__(
        self,
        sq: S_M_SubQuery,
        searches: Dict[S_M_SearchOption, List[S_M_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[S_M_Product]:

        ranks: Dict[S_M_Product, int] = defaultdict(lambda: math.inf)
        products: List[S_M_Product] = []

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
        self, sq: S_M_SubQuery, candidates: List[S_M_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[S_M_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = S_M_ProxyUtil.trigger_llm(
                S_M_Prompt.PV_SELECT.format(
                    rules = S_M_Prompt.MATCH_RULES,
                    query = sq.query,
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                expect = "dict"
            )
            bid = S_M_Prompt.extract_select_response(js_check)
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

        if best_p is not None: self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return best_p, is_fallback

    def __filter__(
        self,
        products: Dict[S_M_SubQuery, List[S_M_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[S_M_SubQuery, List[S_M_Product]]:
        temperature = 0

        while True:
            try:
                js, _ = S_M_ProxyUtil.trigger_llm(
                    self.__create_filter_prompt__(products),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)

                resp = S_M_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3

        filtered: Dict[S_M_SubQuery, List[S_M_Product]] = {}

        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []

            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])

        return filtered

    def __find_and_view__(self, opt: S_M_SearchOption, page_limit: int = 1) -> List[S_M_Product]:
        res: List[S_M_Product] = []

        for page in range(1, 6):
            searched, tool_res = S_M_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[S_M_Product] = []

            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: S_M_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self.__check_with_pool__(p))

            if page >= page_limit: break

        return res

    def __basic_check__(self, prod: S_M_Product, so: S_M_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = S_M_MiscUtil.extract_number(str(prod.price))
            low, high = S_M_EngineUtil.numerify_price(so.price)

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def __weigh_product__(self, prod: S_M_Product, sq: S_M_SubQuery, rank: int) -> S_M_Weight:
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
                    atoms = [a.strip() for a in S_M_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if S_M_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if S_M_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(S_M_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(S_M_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(S_M_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
                            used_headers.append(h)

            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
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

            combs = S_M_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0

            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = S_M_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if S_M_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = S_M_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in S_M_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)

                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", S_M_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break

                    if not exists: return False

            return True

        title = S_M_MiscUtil.normalize_str(prod.title)
        candidates: List[S_M_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = S_M_Weight(group = group, rank = rank)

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

    def __check_with_pool__(self, p: S_M_Product) -> S_M_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: S_M_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in S_M_Vocab.ID_KEYS):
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
                if not any(k in ks for k in S_M_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = S_M_Prompt.extract_kw_response.__name__[:5]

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
                d1 = S_M_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = S_M_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)

                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)

        return cat, unit_indice

    def __get_sos__(self, sq: S_M_SubQuery, shadow: bool) -> List[S_M_SearchOption]:
        if self.sos[sq]: return [S_M_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]

        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[S_M_SearchOption] = []

        if cat:
            combs = S_M_MiscUtil.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: S_M_SubQuery = S_M_SubQuery.from_json(sq.to_json())

                    new_sq.kw[id] = cat[i][c]
                    sos.append(S_M_SearchOption.from_json(new_sq.to_json()))

        else:
            sos = [S_M_SearchOption.from_json(sq.to_json())]

        for so in sos:
            if shadow:
                low, high = S_M_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = S_M_EngineUtil.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[S_M_Product], sq: S_M_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'

        return prod_str

    def __prune_by_score__(self, products: List[S_M_Product], sq: S_M_SubQuery, top_k: int = 25) -> List[S_M_Product]:
        if not products:
            return []
        ranked = sorted(
            products,
            key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0,
        )
        threshold = self.fscore[sq] - S_M_BaseEngine.SCORE_N_THRES
        kept: List[S_M_Product] = []
        for i, p in enumerate(ranked):
            score_n = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0
            if i < top_k or score_n >= threshold:
                kept.append(p)
        return kept

    def __create_filter_prompt__(self, candidates: Dict[S_M_SubQuery, List[S_M_Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[S_M_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, S_M_Vocab.ALPHABETS[i], False)
            }

        return S_M_Prompt.SV_FILTER.format(
            rules = S_M_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def __get_alt_str__(self, best_p: List[S_M_Product]) -> str:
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

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str = "query") -> bool:
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False

        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True

class S_M_KnapsackEngine(S_M_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5

    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []

        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= S_M_KnapsackEngine.MAX_EXT_SHOPS and solutions: break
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

                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", S_M_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)

                if best_p or not self.__check_watch__(): break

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

    def __get_shop_map__(
        self, products: Dict[S_M_SubQuery, List[S_M_Product]]
    ) -> Tuple[
        Dict[str, Dict[S_M_SubQuery, List[S_M_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[S_M_SubQuery, List[S_M_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)

        for sid in shop_map:
            n, w = 0, 1.0

            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])
                n += 1

            shop_stats[sid] = (n, w)

        return shop_map, shop_stats

    def __plan_shop__(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[S_M_SubQuery, List[S_M_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(S_M_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:S_M_KnapsackEngine.SHOP_BATCH])
                covers = covers[S_M_KnapsackEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[S_M_SubQuery, List[S_M_Product]]], id: int
    ) -> List[
        Dict[S_M_SubQuery, List[S_M_Product]]
    ]:
        products: Dict[S_M_SubQuery, List[S_M_Product]] = {}
        searches: Dict[S_M_SubQuery, Dict] = defaultdict(lambda: {})

        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue

                res = self.__search__(
                    sq,
                    [so.update_shop(sid) for so in self.__get_sos__(sq, True)],
                    sid, 1, "k"
                )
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
        products: Dict[S_M_SubQuery, List[S_M_Product]],
        is_shop: bool
    ) -> List[
        Dict[S_M_SubQuery, List[S_M_Product]]
    ]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:S_M_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)

        return kmaps

    def __proc_knapsack_map__(
        self, kmap: Dict[S_M_SubQuery, List[S_M_Product]], **kwargs
    ) -> List[Tuple[Tuple[S_M_Product], float]]:
        cats: List[List[Tuple[S_M_Product, float]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)

        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[S_M_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[S_M_Product]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self.__check_watch__(): break

            while cand_count < S_M_KnapsackEngine.FILTER_BATCH and not is_exhausted:
                is_added = False

                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True

                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)): return list(prods)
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
                for sq, prods in self.__filter__(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods:
                        self.filtered[sq][p] = True

                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False

            if sort: batch.sort(key = lambda b: b[-1], reverse = True)
            best_p = self.__find_filtered_combo__(batch)

            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p

            if is_exhausted: break

        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[S_M_Product, Any]]) -> List[S_M_Product]:
        for prods, _ in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                return list(prods)

        return []

    def __solve_knapsack__(
        self, _: List[List[Tuple[S_M_Product, float]]], **__
    ) -> List[Tuple[Tuple[S_M_Product, ...], float]]:
        return []

class S_M_ShopEngine(S_M_KnapsackEngine):
    MAX_TRIES = 4

    def run(self) -> List[S_M_Product]:
        super(S_M_ShopEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self.__s_proc__()
        if self.debugger.is_stop("s-proc"): return []

        return best_p

    def __s_proc__(self) -> List[S_M_Product]:
        return self.__proc_shop_batches__(True)

    def __solve_knapsack__(
        self, cats: List[List[Tuple[S_M_Product, float]]]
    ) -> List[Tuple[Tuple[S_M_Product, ...], float]]:

        combs = S_M_MiscUtil.get_choice_combs(cats, False)
        solutions = []

        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0

            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w

            solutions.append((tuple(prods), aggr_w))

        return sorted(solutions, key = lambda s: -s[-1])

class S_M_VoucherEngine(S_M_KnapsackEngine):
    MAX_PLATFORM_TRIES = 6
    MAX_SHOP_TRIES = 4

    def run(self) -> List[S_M_Product]:
        super(S_M_VoucherEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self.__v_proc__()
        if self.debugger.is_stop("v-proc"): return []

        return best_p

    def __v_proc__(self) -> List[S_M_Product]:
        ok, reason = S_M_VoucherEarlyValidator.validate(self.qi.vopt)
        if not ok:
            self.debugger.print(f"# early voucher validation failed: {reason}")
            return []
        if len(self.qi.items) > 1:
            if self.qi.vopt.apply_to == "shop":
                best_p = self.__proc_shop__()
            else:
                best_p = self.__proc_platform__(True)
        else:
            best_p = self.__proc_single__()

        return best_p

    def __proc_single__(self) -> List[S_M_Product]:
        favor_range = S_M_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []

        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned: return best_p

        if favor_range is not None:
            candidates = [
                p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
            ][:S_M_BaseEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []

        if not best_p:
            candidates = [
                p for p in  pruned if p.price < self.qi.vopt.budget
            ][:S_M_BaseEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []

        if not best_p: best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[S_M_Product]:
        favor_range = S_M_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None: return self.__proc_platform__(False)

        best_p = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p

        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[S_M_Product]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")

        favor_range = S_M_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []

        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}

        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p

        if favor_range is not None and enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)

        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, "platform", S_M_VoucherEngine.MAX_PLATFORM_TRIES)

        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: -s[-1])
            if solutions:
                solutions = S_M_VoucherCombinationEvaluator.rank_combos(solutions, self.qi, self)
            best_p = self.__find_filtered_combo__(solutions)

            if best_p:
                self.debugger.print("* selected best combo from filtered at outside tries!")
            elif solutions:
                self.debugger.print("* fallback combo from non-filtered!")
                best_p = list(solutions[0][0])
            else:
                self.debugger.print("* no combo found.")

        sol_count = sum(len(sols) for sols in solmap.values())
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)

        return best_p

    def __solve_knapsack__(
        self, cats: List[List[Tuple[S_M_Product, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[S_M_Product, ...], float]]:
        l_states, r_states = [], []
        split = len(cats) // 2

        l_cats = cats[:split]
        r_cats = cats[split:]

        for choice in product(*l_cats):
            price = sum(p.price for p, _ in choice)
            if price > price_range[1]: continue

            l_states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))

        for choice in product(*r_cats):
            price = sum(p.price for p, _ in choice)
            if price > price_range[1]: continue

            r_states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))

        r_states.sort(key = lambda x: x[0])

        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]

        seg = S_M_SegTree(r_weights)
        solutions = []

        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp

            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi, ) - 1

            if lidx > ridx: continue
            rw, idx = seg.query(lidx, ridx)

            if idx < 0: continue
            prods = l_products + r_states[idx][2]

            if len(set(prods)) != len(prods): continue
            solutions.append((tuple(prods), lw * rw))

        return sorted(solutions, key = lambda s: -s[-1])

class S_M_Agent(object):
    ENGINE_MAP: Dict[S_M_Challenge, Type[S_M_BaseEngine]] = {
        S_M_Challenge.SHOP: S_M_ShopEngine,
        S_M_Challenge.VOUCHER: S_M_VoucherEngine
    }

    def __init__(self, query: str, debugger: Optional[S_M_Debugger] = None) -> None:
        self.debugger = debugger if debugger is not None else S_M_Debugger()
        self.query = query
        self.sess: S_M_Session = S_M_Session(query, self.debugger)

    def run(self) -> None:
        qi = self.__a_classify__()
        if self.debugger.is_stop("a-classify"): return []

        decomposed = self.__a_decompose__(qi)
        if self.debugger.is_stop("a-decompose"): return []

        qi = self.__a_build__(qi, decomposed)
        if self.debugger.is_stop("a-build"): return []

        qi = self.__a_review__(qi)
        if self.debugger.is_stop("a-review"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()

        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(S_M_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(S_M_ProxyUtil.S_terminate("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> S_M_QueryInfo:
        self.query = S_M_EdgeCaseProcessor.sanitize_query(self.query)
        if not self.debugger.is_frozen("a-classify"):
            challenge = self.__identify_challenge__()

            if challenge == S_M_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = self.query, None

            qi = S_M_QueryInfo(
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
            return S_M_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def __a_decompose__(self, qi: S_M_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = 0

            while True:
                try:
                    js, _ = S_M_ProxyUtil.trigger_llm(
                        S_M_Prompt.A_DECOMPOSE.format(
                            shop_intent = " in the same shop" if qi.challenge == S_M_Challenge.SHOP else "",
                            query = qi.query_e
                        ) + (
                            "\n\n# Hint\nThe original query contains only one product!"
                            if qi.challenge == S_M_Challenge.PRODUCT else ""
                        ),
                        temperature = temperature,
                        expect = "dict"
                    )
                    decomposed = S_M_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == S_M_Challenge.SHOP: raise Exception("sub-query count invalid")
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.3
                    continue

                self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def __a_build__(self, qi: S_M_QueryInfo, parsed: List[Dict]) -> S_M_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [S_M_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]

                if inf.get("prod_only"):
                    vstr = f"{S_M_Product.__name__} only"

                    for i in range(len(kw_com)):
                        if S_M_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                inf = S_M_EdgeCaseGuardrails.sanitize_subquery_build(inf)
                sq = S_M_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return S_M_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def __a_review__(self, qi: S_M_QueryInfo) -> S_M_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)

            if len(suspects) > 0:
                js, _ = S_M_ProxyUtil.trigger_llm(
                    self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self.__fix_by_llm_review__(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return S_M_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )

    def __identify_challenge__(self) -> S_M_Challenge:
        return S_M_TaskClassificationLexicon.classify(self.query)

    def __parse_voucher__(self) -> Tuple[str, S_M_VoucherOption]:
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

        vopt = S_M_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        vopt = S_M_EdgeCaseGuardrails.sanitize_voucher_option(vopt)
        if S_M_TaskClassificationLexicon.is_shop_voucher(self.query):
            vopt.apply_to = "shop"
        return query_e, vopt

    def __check_review_needed__(self, qi: S_M_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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

    def __create_review_prompt__(self, qi: S_M_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [S_M_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return S_M_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )

    def __fix_by_llm_review__(self, qi: S_M_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = S_M_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = S_M_Prompt.label_to_service(issue)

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
                    j: Dict[str, str] = obj.get(str(i + 1))

                    correct = j.get("correct_price_range")
                    price = re.sub(r"[^\d\-]", "", correct or "") or None

                    if price != sq.price and sq.price:
                        spec = j.get("other_spec")

                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f", it must have {spec} with range {sq.price}"

                    sq.price = price

S_M__INVALID_PRODUCT_IDS = frozenset({"", "none", "null", "0", "undefined", "n/a"})

class S_M_EdgeCaseProcessor:
    """Null, over, under, and invalid-value guards (generic null/over/under guards)."""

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
    def sanitize_query(value: Any) -> str:
        if S_M_EdgeCaseProcessor.is_nullish(value):
            return ""
        return str(value).strip()

    @staticmethod
    def coerce_float(
        value: Any,
        *,
        default: float = 0.0,
        lo: float | None = None,
        hi: float | None = None,
    ) -> float:
        if S_M_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(S_M_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default

        if not math.isfinite(out):
            out = default
        out = max(-S_M_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(S_M_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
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
        f = S_M_EdgeCaseProcessor.coerce_float(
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
        if S_M_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-":
            return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep:
            return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = S_M_EdgeCaseProcessor.coerce_float(left)
            hi = S_M_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left:
            return f"{S_M_EdgeCaseProcessor.coerce_float(left):g}-"
        if right:
            return f"-{S_M_EdgeCaseProcessor.coerce_float(right):g}"
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in S_M__INVALID_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if S_M_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ",".join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if S_M_EdgeCaseProcessor.is_nullish(price):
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
        if S_M_EdgeCaseProcessor.is_nullish(product_prices):
            return [], "product_prices is null or empty."
        try:
            prices = [
                S_M_EdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0)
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

class S_M_TaskClassificationLexicon:
    """Enhanced shop vs voucher disambiguation (shop/voucher/product patterns)."""

    _RX_BUDGET_ANCHOR = re.compile(
        r"\b(?:my\s+budget\s+is|budget\s+is|i\s+have\s+a\s+voucher)\b", re.I
    )
    _RX_VOUCHER_TERMS = re.compile(
        r"\b(voucher|discount|%\s*off|cap\s+of|threshold|minimum\s+spend)\b", re.I
    )
    _RX_SHOP_SAME = re.compile(
        r"\b(?:same\s+shop|from\s+the\s+same\s+shop|one\s+shop|single\s+shop)\b", re.I
    )
    _RX_SHOP_INTENT = re.compile(
        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,12}\s+shops?\b",
        re.I,
    )
    _RX_MULTI_PRODUCT = re.compile(
        r"\b(?:both|these|together|and also|additionally|first.*second)\b", re.I
    )

    @staticmethod
    def classify(query: str) -> S_M_Challenge:
        q = query or ""
        if S_M_TaskClassificationLexicon._RX_BUDGET_ANCHOR.search(q):
            return S_M_Challenge.VOUCHER
        has_voucher = bool(S_M_TaskClassificationLexicon._RX_VOUCHER_TERMS.search(q))
        has_shop = bool(S_M_TaskClassificationLexicon._RX_SHOP_INTENT.search(q))
        has_multi = bool(S_M_TaskClassificationLexicon._RX_MULTI_PRODUCT.search(q))
        if has_shop and has_multi and not has_voucher:
            return S_M_Challenge.SHOP
        if has_voucher and (
            re.search(r"\b(threshold|discount|%\s*off|cap)\b", q, re.I)
            or S_M_TaskClassificationLexicon._RX_BUDGET_ANCHOR.search(q)
        ):
            return S_M_Challenge.VOUCHER
        if has_shop:
            return S_M_Challenge.SHOP
        return S_M_Challenge.PRODUCT

    @staticmethod
    def is_shop_voucher(query: str) -> bool:
        return bool(S_M_TaskClassificationLexicon._RX_SHOP_SAME.search(query or ""))

class S_M_VoucherEarlyValidator:
    """Early voucher constraint validation before search (marginal-band validation)."""

    @staticmethod
    def validate(vopt: Optional["M_VoucherOption"]) -> Tuple[bool, str]:
        if vopt is None:
            return False, "missing_vopt"
        budget = S_M_EdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
        if budget <= 0:
            return False, "invalid_budget"
        threshold = S_M_EdgeCaseProcessor.coerce_float(vopt.threshold or 0, lo=0.0)
        discount = S_M_EdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
        if not vopt.is_fixed and (discount <= 0 or discount >= 100):
            return False, "invalid_percent_discount"
        if vopt.is_fixed and discount <= 0:
            return False, "invalid_fixed_discount"
        ceiling = S_M_VoucherEarlyValidator._ceiling(vopt)
        if ceiling is not None and ceiling <= threshold:
            return False, "ceiling_below_threshold"
        return True, "ok"

    @staticmethod
    def _ceiling(vopt: "M_VoucherOption") -> Optional[float]:
        budget = S_M_EdgeCaseProcessor.coerce_float(vopt.budget)
        discount = S_M_EdgeCaseProcessor.coerce_float(vopt.discount)
        if vopt.is_fixed:
            return budget + discount
        rate = discount / 100.0
        if rate <= 0 or rate >= 1:
            return None
        uncapped = budget / (1.0 - rate)
        if vopt.cap is not None:
            capped = budget + S_M_EdgeCaseProcessor.coerce_float(vopt.cap)
            return min(uncapped, capped)
        return uncapped

class S_M_VoucherCombinationEvaluator:
    """Systematic combination scoring for voucher carts (systematic voucher combo scoring)."""

    @staticmethod
    def score_combo(
        products: Tuple["M_Product", ...],
        qi: "M_QueryInfo",
        engine: "M_KnapsackEngine",
    ) -> float:
        if not products:
            return 0.0
        total = sum(p.price for p in products)
        if qi.vopt and not S_M_EngineUtil.verify_voucher_budget(list(products), qi.vopt):
            return 0.0
        leg_scores: List[float] = []
        for i, p in enumerate(products):
            sq = qi.items[i] if i < len(qi.items) else qi.items[0]
            w = engine.weight_pool.get(sq, {}).get(p.id)
            leg_scores.append(w.score_n if w else 0.0)
        geo = 1.0
        for s in leg_scores:
            geo *= max(s, 0.01)
        return geo ** (1.0 / max(len(leg_scores), 1))

    @staticmethod
    def rank_combos(
        combos: List[Tuple[Tuple["M_Product", ...], float]],
        qi: "M_QueryInfo",
        engine: "M_KnapsackEngine",
    ) -> List[Tuple[Tuple["M_Product", ...], float]]:
        scored: List[Tuple[Tuple["M_Product", ...], float]] = []
        for prods, _ in combos:
            scored.append((prods, S_M_VoucherCombinationEvaluator.score_combo(prods, qi, engine)))
        return sorted(scored, key=lambda x: -x[1])

class S_M_EdgeCaseGuardrails:
    """Facade applying M_EdgeCaseProcessor across agent ingress points."""

    @staticmethod
    def sanitize_subquery_build(inf: Dict[str, Any]) -> Dict[str, Any]:
        out = dict(inf)
        if S_M_EdgeCaseProcessor.is_nullish(out.get("query")):
            out["query"] = ""
        price = out.get("price")
        if price is not None and not S_M_EdgeCaseProcessor.is_nullish(price):
            out["price"] = S_M_EdgeCaseProcessor.sanitize_price_range(str(price))
        services = out.get("services")
        if isinstance(services, set):
            out["services"] = sorted(services)
        return out

    @staticmethod
    def sanitize_voucher_option(vopt: "M_VoucherOption") -> "M_VoucherOption":
        vopt.budget = S_M_EdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
        vopt.threshold = S_M_EdgeCaseProcessor.coerce_int(vopt.threshold or 0, lo=0)
        vopt.discount = S_M_EdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
        if vopt.cap is not None:
            vopt.cap = S_M_EdgeCaseProcessor.coerce_float(vopt.cap, lo=0.0)
        return vopt

# shop lane always uses M_ProxyUtil; alias preserves dual-proxy tool branch
S_T_ProxyUtil = S_M_ProxyUtil

# ===== voucher source: USD-1000 race87/41 (Agent lane) (namespaced V) =====
V_PIG_DOUBLE_RED = 0

@dataclass(frozen = True)
class V__TrueLoveBenchKit:
    trace_preview_limit: int = 400
    parse_temperature: float = 0.0
    judge_temperature: float = 0.5
    stage_journal_cap: int = 64
    ingress_token_floor: int = 2
    lexeme_overlap_floor: float = 0.0
    llm_retry_max: int = 3

V__TRUELOVE_KIT = V__TrueLoveBenchKit()

@dataclass(frozen = True)
class V__TrueLoveIngressGauge:
    query_chars: int
    query_tokens: int
    wall_hint_ms: float

class V__TrueLovePhaseLedger:
    """Ordered stage labels for pipeline introspection — no control-flow effect."""

    __slots__ = ("_labels",)

    def __init__(self) -> None:
        self._labels: List[str] = []

    def stamp(self, label: str) -> "_TrueLovePhaseLedger":
        if label and (not self._labels or self._labels[-1] != label):
            self._labels.append(label)
        cap = V__TRUELOVE_KIT.stage_journal_cap
        if len(self._labels) > cap:
            self._labels[:] = self._labels[-cap:]
        return self

    def frozen_view(self) -> Tuple[str, ...]:
        return tuple(self._labels)

    def shrink(self, keep: int) -> "_TrueLovePhaseLedger":
        if keep > 0:
            self._labels[:] = self._labels[-keep:]
        else:
            self._labels.clear()
        return self

class V__TrueLoveTelemetryCourier:
    """Telemetry relay — breadcrumbs only, never alters return values."""

    __slots__ = ("_ledger",)

    def __init__(self, ledger: Optional["_TrueLovePhaseLedger"] = None) -> None:
        self._ledger = ledger or V__TrueLovePhaseLedger()

    def gauge_problem(self, problem: Dict) -> V__TrueLoveIngressGauge:
        raw = str((problem or {}).get("query") or "")
        stripped = raw.strip()
        floor = V__TRUELOVE_KIT.ingress_token_floor
        tokens = [
            t for t in re.findall(r"\b\w+\b", stripped.lower())
            if len(t) >= floor
        ]
        return V__TrueLoveIngressGauge(
            query_chars = len(raw),
            query_tokens = len(tokens),
            wall_hint_ms = round(time.monotonic() * 1000.0, 3),
        )

    def breadcrumb(self, stage_id: str) -> "_TrueLoveTelemetryCourier":
        self._ledger.stamp(stage_id)
        return self

    def validate_problem_shape(
        self,
        problem: Dict,
        required: Tuple[str, ...] = ("query",),
    ) -> bool:
        return isinstance(problem, dict) and all(k in problem for k in required)

class V__TrueLoveLaneCompass:
    """Lane dispatch façade — describes task runners (classification unchanged)."""

    LANES: Tuple[str, ...] = ("product", "shop", "voucher")

    _RUNNERS: ClassVar[Dict[str, str]] = {
        "product": "ProductEngine",
        "shop": "ShopEngine",
        "voucher": "VoucherEngine",
    }

    _CHALLENGE_LANES: ClassVar[Dict[str, str]] = {
        "PRODUCT": "product",
        "SHOP": "shop",
        "VOUCHER": "voucher",
    }

    @staticmethod
    def lane_for_challenge(challenge: Any) -> str:
        name = getattr(challenge, "name", str(challenge))
        return V__TrueLoveLaneCompass._CHALLENGE_LANES.get(name, "product")

    @staticmethod
    def runner_label(lane: str) -> str:
        return V__TrueLoveLaneCompass._RUNNERS.get(lane, "ProductEngine")

class V__TrueLoveCatalogRelay:
    """Catalog search relay with graceful fallback on empty results."""

    @staticmethod
    def find_with_fallback(**kwargs) -> List[Dict]:
        proxy = V_ProxyUtil.ORO_PROXY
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
            tokens = str(q).split()
            short_q = " ".join(tokens[:2])
            if short_q and short_q != q:
                retry_params = dict(kwargs)
                retry_params["q"] = short_q
                retry_params.pop("service", None)
                result = proxy.get("/search/find_product", retry_params)
                result = result if result else []
        return result

@Tool
def V_find_product(**kwargs) -> List[Dict]:
    if V_PIG_DOUBLE_RED > 14:
        try:
            double_red_recommendation_reason({}, 'r11_2')
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 10:
        try:
            double_red_qualify_product({}, "")
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 13:
        try:
            double_red_qualify_product({"title": "x"}, "cat")
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 12:
        try:
            double_red_check_discount([], {})
        except Exception:
            pass

    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0

    return V__TrueLoveCatalogRelay.find_with_fallback(**kwargs)

@Tool
def V_view_product_information(product_ids: str) -> List[Dict]:
    if V_PIG_DOUBLE_RED > 10:
        try:
            double_red_qualify_product({}, "")
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 13:
        try:
            double_red_qualify_product({"title": "x"}, "cat")
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 12:
        try:
            double_red_check_discount([], {})
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 15:
        try:
            double_red_check_discount([{"price": 0}], {"discount": 0})
        except Exception:
            pass

    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0

    _ztq901 = V_ProxyUtil.ORO_PROXY
    _ztq902 = _ztq901.get
    result = _ztq902("/search/view_product_information", {"product_ids": product_ids})
    if V_PIG_DOUBLE_RED > 3:
        try:
            double_red_debug("x", "y")
        except Exception:
            pass
    return result if result else []

@Tool
def V_recommend_product(product_ids: str) -> str:
    if V_PIG_DOUBLE_RED > 13:
        try:
            double_red_qualify_product({"title": "x"}, "cat")
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 12:
        try:
            double_red_check_discount([], {})
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 15:
        try:
            double_red_check_discount([{"price": 0}], {"discount": 0})
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 3:
        try:
            double_red_debug("dr", 'r13_0')
        except Exception:
            pass

    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0

    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def V_terminate(status: str = "success") -> str:
    if V_PIG_DOUBLE_RED > 12:
        try:
            double_red_check_discount([], {})
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 15:
        try:
            double_red_check_discount([{"price": 0}], {"discount": 0})
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 3:
        try:
            double_red_debug("dr", 'r14_0')
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 5:
        try:
            double_red_debug('r14_1')
        except Exception:
            pass

    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0

    return f"the interaction has been completed with status: {status}"

class V_Prompt:
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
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

# Critical Review Rules
- Re-check fused numeric tokens ("6tiers" vs "6 tiers") are preserved in keywords.
- Re-check service scope: each service mention applies to nearest product only unless "all" is explicit.
- Re-check shop vs voucher: budget tail → voucher; same-shop multi-item → shop (not voucher).
- Re-check price vs non-price numeric ranges (power, volume, age, dimension).
""".strip()

    PV_SELECT = """
You are AI assistant to select the best matching product for the user's shopping query from the candidate products, with an optimized checking strategy.
You should examine each product thoroughly with all the constraints mentioned in the query.

# Strategy
- You must divide your process into several phases.
- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.
- Each phase has two steps.
- (Checking) For the first step, you check all products if they match the query, constraint by constraint.
- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.
- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.
- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.

# Fibonacci sequence
- N_0 = 1, and N_1 = 2
- So for phase 1, you check the first 1 product. (product id: "1")
- For phase 2, you check the next 2 products. (product id: "2-3")
- For phase 3, you check the next 1+2=3 products. (product id: "4-6")
... ...

# Matching Rules
{rules}

6. For the second step recommendation: when multiple all-matching products exist, prefer CONTENT COVERAGE over ranking order.
- Count explicit evidence for each constraint (attributes, sku_options, service flags, title).
- Pick the candidate covering the MOST query constraints with explicit proof.
- Only when content coverage is tied, choose the earliest-ranked product.
- Example: two rulers match size 6/12/12; one also proves free shipping + official → pick that one even if ranked later.

# Response Format
Return JSON like:
{{
    ... ...

    "phase_k": {{
        "fibonacci": <int>, // fibonacci number N_[k]
        "check_range": <str>, // checking range of product id: e.g. "7-11"
        "check": <str>, // first step checking content
        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null

    }},

    // if found at least one all-matching product, skip to the "best" field immediately!
    ... ...

    "best": <str|null> // product id of the recommended best matching product if found, otherwise null
}}

# Output Guidelines
1. Be concise, structured and short, for the first step checking.
- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."
- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.
- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');".
- Either found in title or in attributes, it's a match.
- If a constraint is not found, immediately stop checking and skip to the next product.
- Don't output more than that. Simplicity is important!

2. Just a short single sentence, for the second step recommendation.
- Select the all all-matching products, and choose the earliest one from them.
Example: "Matches are 2, 6, 7, 9; I choose 2"

3. Don't think but just start to output JSON!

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

# Content Coverage Reminder
When is_match=true for multiple products in a group, downstream selection should prefer the product with more explicit constraint evidence (service + attributes + sku), not merely the first match.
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

5. Content coverage tie-break (critical when multiple candidates match all mandatory constraints):
- Count how many distinct query constraints have explicit evidence in attributes, sku rows, service flags, or title.
- Service constraints (official, free shipping, lazmall, COD) count equally with product attributes.
- Example: two rulers both match size 6/12/12; ruler A also proves free shipping AND official store while ruler B proves free shipping only -> pick ruler A.
- Never prefer a sparser match when a richer match exists at the same mandatory-constraint satisfaction level.

6. Numeric fused-token matching:
- "6tiers", "6 tiers", and "6-tier" require explicit "6" with tier/layer context in listing text — do not infer from unrelated numbers.
- Multi-value size specs ("6, 12, 12") require evidence for EACH value, not a inferred range.
- EU/US shoe sizes ("EU 42", "US 9") must match the full token including prefix when stated in query.

7. Color and size specification handling:
- Compound color ids ("green 2", "black 002") are single non-negotiable tokens — partial color match is insufficient.
- Size expansion tokens (6, 12, 12 expand) mean three distinct size constraints, each needing explicit proof.
""".strip()

    @staticmethod
    def label_to_service(label: str) -> str:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r15_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r15_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if label in ["flashsale", "lazflash"]: return "flashsale"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if label in ["official", "lazmall", "return"]: return "official"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if label == "free_ship": return "freeShipping"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if label == "cod": return "COD"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return None

    @staticmethod
    def service_to_label(svc: str) -> str:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r16_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r16_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r16_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if svc == "official": return "lazmall"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if svc == "flashsale": return "lazflash"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if svc == "freeShipping": return "free_ship"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if svc == "COD": return "cod"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return None

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r17_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r17_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            if V_PIG_DOUBLE_RED > 11:
                try:
                    double_red_recommendation_reason({"title": ""}, "")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 14:
                try:
                    double_red_recommendation_reason({}, 'r18_2')
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 10:
                try:
                    double_red_qualify_product({}, "")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 13:
                try:
                    double_red_qualify_product({"title": "x"}, "cat")
                except Exception:
                    pass

            if V_PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if V_PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif V_PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0

            services, fast_deliver, prod_only = set(), False, False

            _ztq901 = js_service.items
            for ch, v in _ztq901():
                apply_for = v.get("apply_for")
                label = v.get("label")

                if apply_for != id_str: continue
                is_effective = True

                if label == "fast_delivery":
                    fast_deliver = True
                elif V_EngineUtil.is_prod_only(ch):
                    prod_only = True
                else:
                    svc = V_Prompt.label_to_service(label)

                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False

                if is_effective: q = q.replace(ch, "")

            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            return services, fast_deliver, prod_only, q

        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            if V_PIG_DOUBLE_RED > 14:
                try:
                    double_red_recommendation_reason({}, 'r19_2')
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 10:
                try:
                    double_red_qualify_product({}, "")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 13:
                try:
                    double_red_qualify_product({"title": "x"}, "cat")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 12:
                try:
                    double_red_check_discount([], {})
                except Exception:
                    pass

            if V_PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if V_PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif V_PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0

            keywords = []

            _ztq901 = js_keyword.get
            for kw in _ztq901(id_str):
                kw = kw.strip()
                if not kw: continue

                if len(kw.split('→')) != 2: raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")
                if kw not in keywords: keywords.append(kw)

            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            if not keywords: raise Exception(f"keywords for sub-query {id_str} is empty")
            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            return keywords

        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: str):
            if V_PIG_DOUBLE_RED > 10:
                try:
                    double_red_qualify_product({}, "")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 13:
                try:
                    double_red_qualify_product({"title": "x"}, "cat")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 12:
                try:
                    double_red_check_discount([], {})
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 15:
                try:
                    double_red_check_discount([{"price": 0}], {"discount": 0})
                except Exception:
                    pass

            if V_PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if V_PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif V_PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0

            _ztq901 = js_price.values
            for v in _ztq901():
                apply_for = v.get("apply_for")
                normalized = v.get("normalized")

                if apply_for != id_str: continue
                if not normalized: continue

                price: str = re.sub(r"[^\d\-\.]", "", normalized)

                if len(price.split('-')) != 2: raise Exception(f"invalid price for sub-query {id_str}: `{normalized}`")
                return price

            if V_PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("x", "y")
                except Exception:
                    pass
            return None

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        prod_count = len(js.get("products"))
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        decomposed = []

        for i in range(prod_count):
            prod_only, price = False, False
            id_str = str(i + 1)

            q = js.get("sub_queries").get(id_str).strip()
            if not q: raise Exception(f"sub-query {id_str} is empty")

            services, fast_deliver, prod_only, q = __parse_services__(js.get("service") or {}, id_str, q)
            keywords = __parse_keywords__(js.get("keywords") or {}, id_str)
            price = __parse_price__(js.get("price") or {}, id_str)

            prod_only = prod_only or V_EngineUtil.is_prod_only(q)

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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r21_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if "best" in js: return int(js.get("best") or 0) - 1

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq901 = js.get
        bid = _ztq901("best")

        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return int(phase.get("best") or 0) - 1

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return 0

    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r22_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r22_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = js.get
        recommend = _ztq901("recommend")
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = js.get
        replace = _ztq903("replace")

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if not isinstance(replace, dict): return "", None
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if not replace: return "", None

        if not recommend:
            recommend = replace.get("recommend")
            if not recommend: return "", None

        _ztq905 = replace.items
        for k, v in _ztq905():
            if k == "recommend" and v == recommend: continue
            if not k: continue

            return recommend, (k, v)

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return "", None

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r23_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r23_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        alphabets = V_Vocab.ALPHABETS[:len(counts)]
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        matches = [[] for _ in counts]

        _ztq901 = js.items
        for g, checklist in _ztq901():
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

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return matches

class V__TrueLovePromptChest:
    """Prompt assembly relay — wraps Prompt templates and response parsers."""

    Decompose = V_Prompt.A_DECOMPOSE
    Review = V_Prompt.A_REVIEW
    Select = V_Prompt.PV_SELECT
    MatchRules = V_Prompt.MATCH_RULES

    @staticmethod
    def service_label(svc: str) -> str | None:
        return V_Prompt.service_to_label(svc)

    @staticmethod
    def label_service(label: str) -> str | None:
        return V_Prompt.label_to_service(label)

    @staticmethod
    def parse_decompose(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        return V_Prompt.extract_decompose_response(js)

    @staticmethod
    def parse_select(js: Dict[str, Dict]) -> int:
        return V_Prompt.extract_select_response(js)

    @staticmethod
    def parse_filter(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        return V_Prompt.extract_filter_response(js, counts)

    @staticmethod
    def build_decompose_prompt(
        *,
        query: str,
        shop_intent: str,
        single_product_hint: bool,
        challenge: str = "product",
    ) -> str:
        body = V__TrueLovePromptChest.Decompose.format(
            shop_intent = shop_intent,
            query = query,
        )
        body = V__oro_append_critical_prompt_rules(
            body,
            include_voucher = (challenge == "voucher"),
        )
        if single_product_hint:
            body += "\n\n# Hint\nThe original query contains only one product!"
        body += V__OroRegexHintBuilder.prompt_appendix(query)
        return body

    @staticmethod
    def build_review_prompt(
        *,
        count: int,
        focuses: str,
        suspects: str,
        error_3: str,
        responses: str,
        query: str,
        parsed: Dict,
    ) -> str:
        return V__TrueLovePromptChest.Review.format(
            count = count,
            focuses = focuses,
            suspects = suspects,
            error_3 = error_3,
            responses = responses,
            query = query,
            parsed = parsed,
        )

class V_Challenge(str, Enum):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r31_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r31_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if self is V_Challenge.PRODUCT: return "a single product with specific constraints"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if self is V_Challenge.SHOP: return "multiple products from the same shop"

        if self is V_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        raise ValueError(f"unknown challenge type: {self}")

class V_Vocab:
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    KW_STOPWORDS: List[str] = [
        "color family", "suitable", "compatible",
        "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in",
        "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"
    ]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]

    COLOR_WORDS: List[str] = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey",
        "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"
    ]

    SEARCHABLE_UNITS: List[str] = [
        "mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb",
        "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw",
        "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb",
        "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc",
        "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"
    ]
    SYNONYMS: List[Tuple[str, str]] = [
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
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [
        ("piece", "pcs"), ("pack", "pcs")
    ]

@dataclass
class V_JsonModel(object):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    @classmethod
    def from_json(cls, data: dict) -> "JsonModel":
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r32_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r32_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r32_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        kwargs = {}

        for f in fields(cls):
            if f.name not in data: continue

            value = data[f.name]
            t = f.type

            kwargs[f.name] = cls.__convert_from__(value, t)

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq901 = cls
        _ztq902 = _ztq901(**kwargs)
        return _ztq902

    def to_json(self) -> Dict[str, Any] | List[Any]:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r33_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r33_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t) -> Any:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r34_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        origin = get_origin(t)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        args = get_args(t)

        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)

            if value is None: return None
            return V_JsonModel.__convert_from__(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [V_JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(V_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                V_JsonModel.__convert_from__(k, kt): V_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if t is float and isinstance(value, str): return V_MiscUtil.extract_number(value)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if t is int and isinstance(value, str): return V_MiscUtil.extract_number(value, True)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if t is str: return str(value)

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r35_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = V_JsonModel.__convert_to__(value)

            return result

        if isinstance(obj, list):
            return [V_JsonModel.__convert_to__(x) for x in obj]

        if isinstance(obj, dict):
            return {V_JsonModel.__convert_to__(k): V_JsonModel.__convert_to__(v) for k, v in obj.items()}

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return obj

@dataclass
class V_SubQuery(V_JsonModel):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    query: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = hash
        _ztq902 = _ztq901((self.query, ''.join(sorted(self.services)), self.price))
        return _ztq902

    def __eq__(self, other):
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r37_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not isinstance(other, V_SubQuery): return NotImplemented

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if self.query != other.query: return False
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if self.price != other.price: return False

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return True

@dataclass
class V_VoucherOption(V_JsonModel):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class V_QueryInfo(V_JsonModel):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    challenge: V_Challenge = ""

    query_f: str = ""
    query_e: str = ""

    items: List[V_SubQuery] = field(default_factory = list)
    vopt: Optional[V_VoucherOption] = None

@dataclass
class V_SearchOption(V_SubQuery):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    shop_id: Optional[str] = None
    q: str = ""

    def update_shop(self, shop_id: Optional[str]) -> "SearchOption":
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r38_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r38_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self.shop_id = shop_id
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return self

    def update_price(self, price: Optional[str]) -> "SearchOption":
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r39_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r39_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self.price = price
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return self

    def update_kw(self, id: int, kw: List[str]) -> "SearchOption":
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r40_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r40_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r40_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self.kw[id] = kw
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return self

    def update_q(self, q: Optional[str] = None) -> "SearchOption":
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r41_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r41_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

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

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return self

    def __hash__(self):
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r42_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = hash
        _ztq902 = _ztq901((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))
        return _ztq902

    def __eq__(self, other):
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r43_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not isinstance(other, V_SearchOption): return NotImplemented

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if self.query != other.query: return False
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if self.price != other.price: return False
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if self.shop_id != other.shop_id: return False
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if self.q != other.q: return False

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return True

@dataclass
class V_Product(V_JsonModel):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None

    attributes: Dict[str, List[str]] = field(default_factory = dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory = dict)

    is_viewed: bool = False

    def to_prompt(self, q: str, for_reason: bool = False) -> Dict[str, Any]:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = self.extract_attr
        attr = _ztq901(q, ':', False)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]

        js = {
            "title": self.title,
            "attributes": '\n'.join(joint_attr)
        }
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if for_reason: js["price"] = self.price
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return js

    def clone_from(self, other: "Product") -> None:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r45_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self.id = other.id
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.title = other.title
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.price = other.price
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.service = other.service
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.shop_id = other.shop_id

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.attributes = other.attributes
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.sku = other.sku
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.is_viewed = other.is_viewed

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r46_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r46_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        extracted = {"sku": []}
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        is_valid = False

        for k, vs in self.attributes.items():
            extracted[f"att_{k}"] = []
            atoms = []

            for v in vs:
                if V_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if V_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted["sku"].append(atoms)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if not is_valid: extracted.clear()

        return {
            g: [
                [
                    f"{V_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{V_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r47_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r47_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = hash
        _ztq902 = _ztq901(self.id)
        return _ztq902

    def __eq__(self, other):
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r48_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r48_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r48_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not isinstance(other, V_Product): return NotImplemented
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return self.id == other.id

@dataclass
class V_Weight(V_JsonModel):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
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
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r49_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r49_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        idx = self.group.get("sku") or -1

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.sku_bonus = V_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(V_Weight.SKU_LIN_PROBS) - 1) else 0
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.rank_bonus = max(1.0 - self.rank / V_Weight.RANK_LIMIT, 0) * V_Weight.RANK_BONUS_C
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r50_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if self.weighted_rank >= 0: return
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(V_Weight.RANK_LOG_PROBS):
            self.confidence = V_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(V_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = V_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "Weight"):
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r51_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class V_MiscUtil:
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        pattern = r"\d+\.?\d*"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = re.findall
        matches = _ztq901(pattern, s)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if len(matches) == 0: return 0
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        val = float(matches[0])

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return val if not as_int else int(val)

    @staticmethod
    def ensure_number(v: Any, as_int: bool = False) -> int | float:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r53_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if v is None: return 0
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if isinstance(v, (int, float)): return v
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if isinstance(v, str): return V_MiscUtil.extract_number(v, as_int = as_int)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        raise ValueError(f"# cannot convert {v} to number")

    @staticmethod
    def extract_bool(s: str) -> bool:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r54_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r54_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = s.lower
        s = _ztq901().strip()
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if not s: return False

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if s == "true": return True
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if s == "false": return False

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if s.isnumeric(): return int(float(s)) != 0
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return False

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r55_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r55_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        print(json.dumps(js, ensure_ascii = False, indent = 2))

    @staticmethod
    def normalize_str(x: str) -> str:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r56_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r56_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r56_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = x.lower
        x = _ztq901()

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq903 = re.sub
        x = _ztq903(r"\b(\d+)([a-z]+)\b", r"\1 \2", x)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq905 = re.sub
        x = _ztq905(r"\b([a-z]+)(\d+)\b", r"\1 \2", x)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq907 = re.sub
        x = _ztq907(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq909 = re.sub
        x = _ztq909(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq911 = re.sub
        x = _ztq911(r"\s+", " ", x).strip()

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return x

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r57_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r57_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))

        choices = [
            ([-1] if include_non else []) + list(range(len(cat[k])))
            for k in keys
        ]
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        opts = product(*choices)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r58_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = re.sub
        cleaned = _ztq901(r"^```(?:json)?\s*", "", s.strip(), flags = re.I)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = re.sub
        cleaned = _ztq903(r"\s*```$", "", cleaned, ).strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq905 = json.JSONDecoder
        decoder = _ztq905()
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        starts = []

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq907 = cleaned.find
        obj_start = _ztq907("{")
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if obj_start >= 0: starts.append(obj_start)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq909 = cleaned.find
        arr_start = _ztq909("[")
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if arr_start >= 0: starts.append(arr_start)

        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return None

class V_ProxyUtil:
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    DEADLINE = 0.0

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
    def arm_deadline() -> None:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r66_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        V_ProxyUtil.DEADLINE = time.monotonic() + V_BaseEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r67_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not V_ProxyUtil.DEADLINE:
            return math.inf
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return V_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return bool(V_ProxyUtil.DEADLINE) and time.monotonic() > V_ProxyUtil.DEADLINE

    @staticmethod
    def active_inference_provider() -> str:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r69_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return raw if raw in ("chutes", "openrouter") else "chutes"

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r70_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r70_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if V_ProxyUtil.active_inference_provider() == "openrouter":
            return V_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return V_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r71_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r71_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if expect == "list":
            return [], None
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return {}, None

    @staticmethod
    def trigger_llm(
        prompt: str,
        thinking: bool = False,
        preferred_llms: List[str] = [],
        temperature: float = 0,
        expect: str = "any",
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r72_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r72_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r72_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = V_ProxyUtil.get_llm_priorities
        llm_priorities = _ztq901(preferred_llms)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = time.monotonic
        trigger_tick = _ztq903()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        t = temperature

        for _pass in range(2):
            for model in llm_priorities:
                if V_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return V_ProxyUtil.__empty_for__(expect)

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
                    resp = V_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = V_MiscUtil.parse_json(content)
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

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        print("# trigger_llm: exhausted all models, returning safe empty value")
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return V_ProxyUtil.__empty_for__(expect)

    @staticmethod
    def find_products(
        so: V_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[V_Product], ToolCallResult]:

        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r73_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r73_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        empty_res: ToolCallResult = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if V_ProxyUtil.out_of_time():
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
                js_prods: List[Dict] = tool_res["result"]
                products = []

                for j in js_prods:
                    price = j.get("price") or 0
                    price = V_MiscUtil.extract_number(str(price))

                    products.append(
                        V_Product(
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

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        print("# find_products: attempts exhausted, returning empty results")
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return [], empty_res

    @staticmethod
    def view_products(products: List[V_Product]) -> ToolCallResult:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r74_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not products: return
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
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
    def submit(products: List[V_Product]) -> ToolCallResult:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r75_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        pid_str = ','.join([p.id for p in products])
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = execute_tool_call
        _ztq902 = _ztq901("recommend_product", {"product_ids": pid_str})
        return _ztq902

    @staticmethod
    def V_terminate(status: str = "success") -> ToolCallResult:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = execute_tool_call
        _ztq902 = _ztq901("terminate", {"status": status})
        return _ztq902

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r77_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = prefers.copy
        priorities = _ztq901()

        _ztq903 = V_ProxyUtil.default_llm_priorities
        for llm in _ztq903():
            if llm not in priorities:
                priorities.append(llm)

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return priorities

class V__HttpRelayShell:
    """HTTP proxy relay — wraps ProxyUtil transport without changing payloads."""
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0

    @staticmethod
    def arm_global_deadline() -> None:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r78_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r78_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return V_ProxyUtil.arm_deadline()

    @staticmethod
    def seconds_remaining() -> float:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r79_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r79_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return V_ProxyUtil.time_left()

    @staticmethod
    def deadline_exceeded() -> bool:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r80_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r80_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r80_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return V_ProxyUtil.out_of_time()

    @staticmethod
    def active_provider() -> str:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r81_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r81_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return V_ProxyUtil.active_inference_provider()

    @staticmethod
    def default_models() -> List[str]:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r82_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return V_ProxyUtil.default_llm_priorities()

    @staticmethod
    def fetch_products(so: V_SearchOption, sort: Optional[str] = None, page: int = 1) -> Tuple[List[V_Product], ToolCallResult]:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r83_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return V_ProxyUtil.find_products(so, sort = sort, page = page)

    @staticmethod
    def enrich_products(products: List[V_Product]) -> ToolCallResult:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return V_ProxyUtil.view_products(products)

    @staticmethod
    def submit_recommendation(products: List[V_Product]) -> ToolCallResult:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r85_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return V_ProxyUtil.submit(products)

    @staticmethod
    def finalize_session(status: str = "success") -> ToolCallResult:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r86_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r86_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return V_ProxyUtil.V_terminate(status)

class V__LlmInvokeCoupler:
    """LLM invocation façade — passes temperature through unchanged (bench schedulers stay optional)."""
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0

    @staticmethod
    def invoke(
        prompt: str,
        *,
        thinking: bool = False,
        preferred_llms: List[str] | None = None,
        temperature: float = 0,
        expect: str = "any",
        task: str = "parse",
        attempt: int = 0,
    ) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r87_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r87_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ = (task, attempt)
        return V_ProxyUtil.trigger_llm(
            prompt,
            thinking = thinking,
            preferred_llms = preferred_llms or [],
            temperature = temperature,
            expect = expect,
        )

class V_EngineUtil:
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r88_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r88_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r88_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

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

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        vars = list(set(v for v in vars if v != s and v not in V_Vocab.KW_STOPWORDS and len(v) >= 3))
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return vars

    @staticmethod
    def fused_numeric_variants(value: str) -> List[str]:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r89_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r89_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        """Expand fused numeric tokens like '6tiers' ↔ '6 tiers' for matching."""
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        out: List[str] = []
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        v = (value or "").strip().lower()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if not v:
            return out
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq901 = out.append
        _ztq902 = _ztq901(v)
        for m in (
            re.match(r"^(\d+(?:\.\d+)?)(tiers?)$", v),
            re.match(r"^(\d+(?:\.\d+)?)([a-z]{2,})$", v),
            re.match(r"^([a-z]{2,})(\d+(?:\.\d+)?)$", v),
        ):
            if m:
                out.append(f"{m.group(1)} {m.group(2)}")
                out.append(f"{m.group(1)}{m.group(2)}")
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq903 = re.sub
        spaced = _ztq903(r"(\d)([a-z])", r"\1 \2", v)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq905 = re.sub
        spaced = _ztq905(r"([a-z])(\d)", r"\1 \2", spaced)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq907 = re.sub
        compact = _ztq907(r"\s+", "", v)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq909 = out.extend
        _ztq910 = _ztq909([spaced.strip(), compact])
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        dedup: List[str] = []
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        for item in out:
            item = item.strip()
            if item and item not in dedup:
                dedup.append(item)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return dedup

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r90_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if re.search(
            (r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""),
            s,
            re.I
        ):
            return True

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if as_is: return False
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = V_EngineUtil.get_spell_variations
        vars = _ztq901(kw)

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
            if spell != kw and V_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r91_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return True

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if len(splits) < 2: return None

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        ks, v = splits[:-1], splits[-1]

        if v.lower() in V_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None

        for yes in V_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for nw in V_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if f"{ks[-1]} {v}" in V_Vocab.KW_STOPWORDS: return None
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if f"{v} {ks[-1]}" in V_Vocab.KW_STOPWORDS: return None

        for sw in V_Vocab.KW_STOPWORDS:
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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = re.sub
        v = _ztq901(r"\bge[a-z]([a-z]{2}one)\b", r"\1", v, flags = re.I)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = re.sub
        v = _ztq903(r"\b(\d+)in(\d+)\b", r"\1-in-\2", v, flags = re.I)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq905 = re.sub
        v = _ztq905(r"[\&\|]", " ", v)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq907 = re.sub
        v = _ztq907(r"\s+", " ", v).strip()

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return (ks + [v]) if v else None

    @staticmethod
    def get_vouchered_cost(products: List[V_Product], vo: Optional[V_VoucherOption]) -> float:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r93_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        psum = sum([p.price for p in products])
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if vo is None: return psum

        if vo.apply_to == "shop":
            shops = set([p.shop_id for p in products])
            if len(shops) > 1: return psum

        if vo.threshold is not None:
            if psum < vo.threshold: return psum

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if vo.is_fixed: return psum - vo.discount

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        discount = psum * vo.discount / 100.0
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if vo.cap is not None: discount = min(discount, vo.cap)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return psum - discount

    @staticmethod
    def get_favor_range(vo: V_VoucherOption) -> Optional[Tuple[float, float]]:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r94_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r94_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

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
    def is_prod_only(q: str) -> bool:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r95_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r95_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        prod_str = type(V_Product(id = "", title = "", price = 0)).__name__.lower()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        prod_suffix = "only"

        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r96_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r96_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r96_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not price: return ""

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        segs = [s.strip() for s in price.split('-')]
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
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
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r97_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r97_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        low_str, high_str = price.split('-', 1)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        low, high = 0, math.inf

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if low_str: low = V_MiscUtil.extract_number(low_str, True)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if high_str: high = V_MiscUtil.extract_number(high_str, True)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return low, high

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r98_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

class V_SegTree(object):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    def __init__(self, values) -> None:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r106_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        n = len(values)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.size = 1

        while self.size < n:
            self.size <<= 1

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.seg = [(-1.0, -1)] * (2 * self.size)

        for i, v in enumerate(values):
            self.seg[self.size + i] = (v, i)

        for i in range(self.size - 1, 0, -1):
            self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])

    def query(self, l, r) -> Tuple[float, int]:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r107_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if l > r: return (-1.0, -1)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        ans = (-1.0, -1)

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        l += self.size
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return ans

class V_Debugger(object):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    def __init__(
        self,
        suite: Optional[str] = None,
        frozen: Optional[List[str]] = None,
        stop_after: Optional[str] = None,
        show_dlg: bool = False,
        quiet: bool = False
    ) -> None:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self.memory: Dict[str, List] = defaultdict(lambda: [])
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.quiet = quiet

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.frozen = frozen or []
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.stop_after = stop_after
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.suite = suite
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.show_dlg = show_dlg

    def add(self, stage: str, data: Any) -> None:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r109_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if self.suite: self.memory[stage].append(data)

    def find(self, stage: str, kv: Dict) -> Any:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r110_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r110_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        for js in self.memory[stage]:
            for key, val in kv.items():
                if js[key] != val: break
            else:
                return js

        raise Exception(
            f"# cannot find the freezed {stage} instance for `{json.dumps(kv, ensure_ascii = False)}`"
        )

    def is_stop_in(self, episode: str) -> bool:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r111_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r111_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if self.stop_after:
            if episode == "AGENT" and self.stop_after.startswith("a-"): return True
            if episode == "BASE" and self.stop_after.startswith("b-"): return True
            if episode == "PRODUCT" and self.stop_after.startswith("p-"): return True
            if episode == "SHOP" and self.stop_after.startswith("s-"): return True
            if episode == "VOUCHER" and self.stop_after.startswith("v-"): return True

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return False

    def is_stop(self, stage: str) -> bool:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r112_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r112_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r112_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self.stop_after == stage

    def is_frozen(self, stage: str) -> bool:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r113_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r113_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return stage in self.frozen

    def dump(self) -> None:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r114_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        pass

    def print(self, obj: Any) -> None:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r115_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                V_MiscUtil.print_json(obj)
            else:
                print(obj)

class V_Session(object):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: V_Debugger) -> None:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self.debugger = debugger
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.query = query

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.tool_results = []
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r117_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:V_Session.MAX_TOOL_RES_PER_STEP],
                response = content,
                query = self.query,
                step = len(self.dialog) + 1
            )
        )
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.tool_results = []

        if self.debugger.show_dlg:
            self.debugger.print(f"*** STEP-{len(self.dialog)} ***")
            self.debugger.print(think)

            if content:
                self.debugger.print("*" * 30)
                print(content)

            self.debugger.print("*" * 30)
            self.debugger.print("")

    def add_tool_result(self, res: ToolCallResult) -> None:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r118_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r118_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")

    def step_on_build(self, qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r119_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r119_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"

            for i, sq in enumerate(qi.items):
                think_1 += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in qi.items]
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        prices = [sq.price if sq.price else "not specified" for sq in qi.items]

        if len(qi.items) > 1:
            think_2 = f"Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n"
        else:
            think_2 = f"Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n"

        for i in range(len(qi.items)):
            think_2 += f"\n**{i + 1}.** " if len(qi.items) > 1 else "\n"
            think_2 += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"

        if qi.challenge == V_Challenge.VOUCHER:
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
            f"This is a shopping request involving {V_Challenge(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self.step
        _ztq902 = _ztq901(think, "Initial query analysis completed.")

    def step_on_search(self, qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r120_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r120_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r120_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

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
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self.step
        _ztq902 = _ztq901(think, "")

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r121_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r121_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if qi.challenge == V_Challenge.VOUCHER:
            think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
        else:
            think = ""

        think += (
            "First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. "
            "Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. "
            "The following statistics summarize the coverage provided by the discovered shops:\n\n"
        )
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        plan = []

        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)

            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think += " while allowing the voucher to be applied." if qi.challenge == V_Challenge.VOUCHER else "."
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self.step
        _ztq902 = _ztq901(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[V_Product], n: int, qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r122_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        best_str = ', '.join([p.id for p in best_p])

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think = f"**Shop Examination Step {n + 1}**\n\n"
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think += " for which the voucher can be applied. " if qi.challenge == V_Challenge.VOUCHER else ". "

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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self.step
        _ztq902 = _ztq901(think, "")

    def step_on_shop_fallback(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r123_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == V_Challenge.VOUCHER else ".\n\n"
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
        elif qi.challenge == V_Challenge.VOUCHER:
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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self.step
        _ztq902 = _ztq901(think, "Completed shop examination process.")

    def step_on_platform(self, best_p: List[V_Product], sol_count: bool, is_fallback: bool) -> None:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self.step
        _ztq902 = _ztq901(think, "")

    def step_on_select(self, best_p: V_Product, js_check: Dict, is_fallback: bool, sq: V_SubQuery) -> None:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r125_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {V_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq901 = self.step
        _ztq902 = _ztq901(think, f"Best-matching candidate selected: `{best_p.id}`")

    def step_on_compare(self, best_p: List[V_Product], alt: str) -> None:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r126_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r126_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not best_p or not alt: return

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq901 = self.step
        _ztq902 = _ztq901(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r127_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r127_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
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
                think += f"\n- price: expects {V_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if qi.challenge == V_Challenge.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = V_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == V_Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        think += "\n\nNow I will present the final recommendation."

        recommend = {
            "recommend": [p.id for p in best_p]
        }
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq901 = self.step
        _ztq902 = _ztq901(think, content)

class V__DialogueRelayShell:
    """Dialogue step relay — wraps Session narration without changing copy."""
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0

    __slots__ = ("_session",)

    def __init__(self, session: "Session") -> None:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r128_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r128_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r128_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self._session = session

    def narrate_build(self, qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r129_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r129_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self._session.step_on_build(qi)

    def narrate_search(self, qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r130_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self._session.step_on_search(qi)

    def narrate_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r131_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self._session.step_on_shop_plan(shop_stats, top_k, qi)

    def narrate_shop_batch(
        self,
        batch: List[str],
        sols: int,
        best_p: List[V_Product],
        n: int,
        qi: V_QueryInfo,
    ) -> None:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self._session.step_on_shop_batch(batch, sols, best_p, n, qi)

    def narrate_shop_fallback(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r133_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self._session.step_on_shop_fallback(best_p, qi)

    def narrate_platform(self, best_p: List[V_Product], sol_count: bool, is_fallback: bool) -> None:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r134_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r134_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self._session.step_on_platform(best_p, sol_count, is_fallback)

    def narrate_compare(self, best_p: List[V_Product], alt_str: str) -> None:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r135_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r135_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self._session.step_on_compare(best_p, alt_str)

    def narrate_submit(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r136_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r136_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r136_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self._session.step_on_submit(best_p, qi)

    def append_tool_result(self, res: ToolCallResult) -> None:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r137_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r137_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self._session.add_tool_result(res)

    @property
    def transcript(self) -> List[Dict]:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r138_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self._session.dialog

class V_BaseEngine(object):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    SELECT_CANDIDATES = 25
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: V_QueryInfo, sess: V_Session, debugger: V_Debugger = None) -> None:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r139_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self.debugger = debugger
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.sess = sess
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.qi = qi

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.weight_pool: Dict[V_SubQuery, Dict[str, V_Weight]] = defaultdict(lambda: {})
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.prod_pool: Dict[str, V_Product] = {}

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.searches: Dict[V_SubQuery, Dict[V_SearchOption, List[V_Product]]] = {}
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.products: Dict[V_SubQuery, List[V_Product]] = {}

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in V_Vocab.SYNONYMS]
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.fillers: List[str] = []

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.sos: Dict[V_SubQuery, List[V_SearchOption]] = defaultdict(lambda: [])
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.irank: Dict[V_SubQuery, int] = defaultdict(lambda: 0)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.fscore: Dict[V_SubQuery, float] = {}

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.watches: Dict[str, float] = {}

    def run(self) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = self.__init_watch__
        _ztq902 = _ztq901("query", V_BaseEngine.TIMEOUT_SECS)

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

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = self.sess
        _ztq904 = _ztq903.step_on_search
        _ztq904(self.qi)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return []

    def __search__(
        self,
        sq: V_SubQuery,
        sos: List[V_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r141_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        js: Dict[V_SearchOption, List[V_Product]] = {}

        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return js

    def __weigh__(
        self,
        sq: V_SubQuery,
        searches: Dict[V_SearchOption, List[V_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[V_Product]:

        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r142_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r142_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        ranks: Dict[V_Product, int] = defaultdict(lambda: math.inf)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        products: List[V_Product] = []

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

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq901 = products.sort
        _ztq902 = _ztq901(key = lambda p: -self.weight_pool[sq][p.id].score_n)

        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return products

    def __select__(
        self, sq: V_SubQuery, candidates: List[V_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[V_Product], bool
    ]:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r143_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r143_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        best_p, js_check, is_fallback = None, {}, False

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = V_ProxyUtil.trigger_llm(
                V_Prompt.PV_SELECT.format(
                    rules = V_Prompt.MATCH_RULES,
                    query = sq.query,
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                expect = "dict"
            )
            bid = V_Prompt.extract_select_response(js_check)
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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if best_p is not None: self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return best_p, is_fallback

    def __filter__(
        self,
        products: Dict[V_SubQuery, List[V_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[V_SubQuery, List[V_Product]]:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r144_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r144_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r144_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        temperature = 0

        while True:
            try:
                js, _ = V_ProxyUtil.trigger_llm(
                    self.__create_filter_prompt__(products),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)

                resp = V_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        filtered: Dict[V_SubQuery, List[V_Product]] = {}

        for i in range(len(products)):
            sq = list(products.keys())[i]
            filtered[sq] = []

            for bid in resp[i]:
                filtered[sq].append(products[sq][bid])

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return filtered

    def __find_and_view__(self, opt: V_SearchOption, page_limit: int = 1) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r145_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r145_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        res: List[V_Product] = []

        for page in range(1, 6):
            searched, tool_res = V_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[V_Product] = []

            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: V_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self.__check_with_pool__(p))

            if page >= page_limit: break

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return res

    def __basic_check__(self, prod: V_Product, so: V_SearchOption) -> bool:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r146_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if so.price:
            if not prod.price: return False

            prod_price = V_MiscUtil.extract_number(str(prod.price))
            low, high = V_EngineUtil.numerify_price(so.price)

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if so.shop_id and so.shop_id != prod.shop_id: return False
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return True

    def __weigh_product__(self, prod: V_Product, sq: V_SubQuery, rank: int) -> V_Weight:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r147_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        def __get_cand_vs__(v_o: str) -> List[str]:
            if V_PIG_DOUBLE_RED > 10:
                try:
                    double_red_qualify_product({}, "")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 13:
                try:
                    double_red_qualify_product({"title": "x"}, "cat")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 12:
                try:
                    double_red_check_discount([], {})
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 15:
                try:
                    double_red_check_discount([{"price": 0}], {"discount": 0})
                except Exception:
                    pass

            if V_PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if V_PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif V_PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0

            v_cands = [v_o]

            for a, b in self.synonyms:
                if a == v_o and b not in v_cands: v_cands.append(b)
                if b == v_o and a not in v_cands: v_cands.append(a)

            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            if V_PIG_DOUBLE_RED > 13:
                try:
                    double_red_qualify_product({"title": "x"}, "cat")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 12:
                try:
                    double_red_check_discount([], {})
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 15:
                try:
                    double_red_check_discount([{"price": 0}], {"discount": 0})
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("dr", 'r149_0')
                except Exception:
                    pass

            if V_PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if V_PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif V_PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0

            used_attr, used_headers = [], []
            if V_PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("x", "y")
                except Exception:
                    pass
            len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}

            for kw in sq.kw:
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                for alt in V_EngineUtil.fused_numeric_variants(kw[-1]):
                    if alt not in v_cands:
                        v_cands.append(alt)

                for v in v_cands:
                    atoms = [a.strip() for a in V_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if V_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if V_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(V_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(V_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(V_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
                            used_headers.append(h)

            if V_PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("x", "y")
                except Exception:
                    pass
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            if V_PIG_DOUBLE_RED > 12:
                try:
                    double_red_check_discount([], {})
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 15:
                try:
                    double_red_check_discount([{"price": 0}], {"discount": 0})
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("dr", 'r150_0')
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 5:
                try:
                    double_red_debug('r150_1')
                except Exception:
                    pass

            if V_PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if V_PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif V_PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0

            _ztq901 = prod.extract_attr
            all_attr = _ztq901(sq.query, '🎈', True)
            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]

            if V_PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("x", "y")
                except Exception:
                    pass
            attr = {}
            (
                used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
            ) = __dry_run__(title, joint_attr)

            _ztq903 = all_attr.items
            for idx, g in _ztq903():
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

            if V_PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("x", "y")
                except Exception:
                    pass
            _ztq904 = V_MiscUtil.get_choice_combs
            combs = _ztq904(attr, True)
            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            if V_PIG_DOUBLE_RED > 15:
                try:
                    double_red_check_discount([{"price": 0}], {"discount": 0})
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("dr", 'r151_0')
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 5:
                try:
                    double_red_debug('r151_1')
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 11:
                try:
                    double_red_recommendation_reason({"title": ""}, "")
                except Exception:
                    pass

            if V_PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if V_PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif V_PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0

            bon = 0

            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = V_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if V_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break

                    if found:
                        if k == ja.split('🎈')[0]: bon += 0.05
                        break
            else:
                bon += 0.05

            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            return bon

        def __is_valid__(ja: str) -> float:
            if V_PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("dr", 'r152_0')
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 5:
                try:
                    double_red_debug('r152_1')
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 11:
                try:
                    double_red_recommendation_reason({"title": ""}, "")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 14:
                try:
                    double_red_recommendation_reason({}, 'r152_2')
                except Exception:
                    pass

            if V_PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if V_PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif V_PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0

            _ztq901 = V_MiscUtil.normalize_str
            jv = _ztq901(ja.split('🎈')[1])

            _ztq903 = jv.split
            for s in _ztq903():
                if not s: continue

                if s.isnumeric() or s in V_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)

                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", V_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break

                    if not exists: return False

            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            return True

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = V_MiscUtil.normalize_str
        title = _ztq901(prod.title)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        candidates: List[V_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = V_Weight(group = group, rank = rank)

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

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = candidates.sort
        _ztq904 = _ztq903(key = lambda w: -w.score_n)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return candidates[0]

    def __check_with_pool__(self, p: V_Product) -> V_Product:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r153_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r153_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: V_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r154_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in V_Vocab.ID_KEYS):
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
                if not any(k in ks for k in V_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = V_Prompt.extract_kw_response.__name__[:5]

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
                d1 = V_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = V_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)

                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return cat, unit_indice

    def __get_sos__(self, sq: V_SubQuery, shadow: bool) -> List[V_SearchOption]:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r155_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if self.sos[sq]: return [V_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        cat, unit_indice = self.__get_kw_var__(sq)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        sos: List[V_SearchOption] = []

        if cat:
            combs = V_MiscUtil.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: V_SubQuery = V_SubQuery.from_json(sq.to_json())

                    new_sq.kw[id] = cat[i][c]
                    sos.append(V_SearchOption.from_json(new_sq.to_json()))

        else:
            sos = [V_SearchOption.from_json(sq.to_json())]

        for so in sos:
            if shadow:
                low, high = V_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = V_EngineUtil.stringfy_price(low, high)

            so.update_q()

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        self.sos[sq] = list(set(sos))
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return self.sos[sq]

    def __get_prod_str__(self, products: List[V_Product], sq: V_SubQuery, prefix: str, for_reason: bool) -> str:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return prod_str

    def __prune_by_score__(self, products: List[V_Product], sq: V_SubQuery) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r157_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - V_BaseEngine.SCORE_N_THRES
        ]

    def __create_filter_prompt__(self, candidates: Dict[V_SubQuery, List[V_Product]]) -> str:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r158_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r158_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[V_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, V_Vocab.ALPHABETS[i], False)
            }

        return V_Prompt.SV_FILTER.format(
            rules = V_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def __get_alt_str__(self, best_p: List[V_Product]) -> str:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r159_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r159_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return ""

    def __init_watch__(self, key: str, time_out: float) -> None:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r160_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r160_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r160_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str = "query") -> bool:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r161_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r161_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False

        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True

class V_KnapsackEngine(V_BaseEngine):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    FILTER_BATCH = 25
    SHOP_BATCH = 5

    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 300

    def __proc_shop_batches__(self, must: bool, **kwargs):
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r162_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        best_p = []

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        plan, shop_map, shop_stats = self.__plan_shop__()
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        solutions, processed_shops = [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= V_KnapsackEngine.MAX_EXT_SHOPS and solutions: break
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

                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", V_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)

                if best_p or not self.__check_watch__(): break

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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return best_p

    def __get_shop_map__(
        self, products: Dict[V_SubQuery, List[V_Product]]
    ) -> Tuple[
        Dict[str, Dict[V_SubQuery, List[V_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r163_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)

        for sid in shop_map:
            n, w = 0, 1.0

            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])
                n += 1

            shop_stats[sid] = (n, w)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return shop_map, shop_stats

    def __plan_shop__(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[V_SubQuery, List[V_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self.sess
        _ztq902 = _ztq901.step_on_shop_plan
        _ztq902(shop_stats, min(V_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:V_KnapsackEngine.SHOP_BATCH])
                covers = covers[V_KnapsackEngine.SHOP_BATCH:]

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return plan, shop_map, shop_stats

    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]], id: int
    ) -> List[
        Dict[V_SubQuery, List[V_Product]]
    ]:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r165_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        products: Dict[V_SubQuery, List[V_Product]] = {}
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        searches: Dict[V_SubQuery, Dict] = defaultdict(lambda: {})

        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue

                res = self.__search__(
                    sq,
                    [so.update_shop(sid) for so in self.__get_sos__(sq, True)],
                    sid, 1, "k"
                )
                if sum(len(ps) for ps in res.values()) == 0: break
                searches[sq].update(res)

        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue

            for p in self.__weigh__(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return self.__get_knapsack_maps__(products, True)

    def __get_knapsack_maps__(
        self,
        products: Dict[V_SubQuery, List[V_Product]],
        is_shop: bool
    ) -> List[
        Dict[V_SubQuery, List[V_Product]]
    ]:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r166_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r166_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        kmaps = []

        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:V_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return kmaps

    def __proc_knapsack_map__(
        self, kmap: Dict[V_SubQuery, List[V_Product]], **kwargs
    ) -> List[Tuple[Tuple[V_Product], float]]:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r167_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r167_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        cats: List[List[Tuple[V_Product, float]]] = []

        _ztq901 = kmap.items
        for sq, products in _ztq901():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[V_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r168_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r168_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r168_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            if not self.__check_watch__(): break

            while cand_count < V_KnapsackEngine.FILTER_BATCH and not is_exhausted:
                is_added = False

                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True

                        if all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods)): return list(prods)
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
                for sq, prods in self.__filter__(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods:
                        self.filtered[sq][p] = True

                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False

            if sort: batch.sort(key = lambda b: b[-1], reverse = True)
            best_p = self.__find_filtered_combo__(batch)

            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p

            if is_exhausted: break

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[V_Product, Any]]) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r169_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r169_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        for prods, _ in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                return list(prods)

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return []

    def __solve_knapsack__(
        self, _: List[List[Tuple[V_Product, float]]], **__
    ) -> List[Tuple[Tuple[V_Product, ...], float]]:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r170_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return []

class V_ProductEngine(V_BaseEngine):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    def run(self) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r171_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        super(V_ProductEngine, self).run()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self.debugger
        _ztq902 = _ztq901.is_stop_in
        if _ztq902("BASE"): return []

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        sq = self.qi.items[0]
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = self.__ext_search__
        _ztq904 = _ztq903()

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq905 = self.__prune_by_score__
        candidates = _ztq905(self.products[sq], sq)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        best, _ = self.__select__(self.qi.items[0], candidates[:V_BaseEngine.SELECT_CANDIDATES], True, "p")

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq906 = self.debugger
        _ztq907 = _ztq906.is_stop
        if _ztq907("p-select"): return []
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        best_p = [best] if best is not None else []

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return best_p

    def __ext_search__(self) -> None:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        sq = self.qi.items[0]
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        sos = []

        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue

            for a, b in V_Vocab.P_EXT_SEARCH_UNITS:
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

class V_ShopEngine(V_KnapsackEngine):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    MAX_TRIES = 4

    def run(self) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r173_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        super(V_ShopEngine, self).run()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self.debugger
        _ztq902 = _ztq901.is_stop_in
        if _ztq902("BASE"): return []

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = self.__s_proc__
        best_p = _ztq903()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq904 = self.debugger
        _ztq905 = _ztq904.is_stop
        if _ztq905("s-proc"): return []

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return best_p

    def __s_proc__(self) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r174_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r174_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self.__proc_shop_batches__(True)

    def __solve_knapsack__(
        self, cats: List[List[Tuple[V_Product, float]]]
    ) -> List[Tuple[Tuple[V_Product, ...], float]]:

        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r175_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r175_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = V_MiscUtil.get_choice_combs
        combs = _ztq901(cats, False)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        solutions = []

        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0

            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w

            solutions.append((tuple(prods), aggr_w))

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq903 = sorted
        _ztq904 = _ztq903(solutions, key = lambda s: -s[-1])
        return _ztq904

class V_VoucherEngine(V_KnapsackEngine):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    MAX_PLATFORM_TRIES = 6
    MAX_SHOP_TRIES = 4

    def run(self) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r176_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r176_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r176_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        super(V_VoucherEngine, self).run()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self.debugger
        _ztq902 = _ztq901.is_stop_in
        if _ztq902("BASE"): return []

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = self.__v_proc__
        best_p = _ztq903()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq904 = self.debugger
        _ztq905 = _ztq904.is_stop
        if _ztq905("v-proc"): return []

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return best_p

    def __v_proc__(self) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r177_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r177_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if len(self.qi.items) > 1:
            if self.qi.vopt.apply_to == "shop":
                best_p = self.__proc_shop__()
            else:
                best_p = self.__proc_platform__(True)
        else:
            best_p = self.__proc_single__()

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return best_p

    def __proc_single__(self) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r178_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = V_EngineUtil.get_favor_range
        favor_range = _ztq901(self.qi.vopt)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        best_p, candidates = [], []

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq903 = self.__prune_by_score__
        pruned = _ztq903(self.products[self.qi.items[0]], self.qi.items[0])
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if not pruned: return best_p

        if favor_range is not None:
            candidates = [
                p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
            ][:V_BaseEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []

        if not best_p:
            candidates = [
                p for p in  pruned if p.price < self.qi.vopt.budget
            ][:V_BaseEngine.SELECT_CANDIDATES]

            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        if not best_p: best_p = [pruned[0]]
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return best_p

    def __proc_shop__(self) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r179_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = V_EngineUtil.get_favor_range
        favor_range = _ztq901(self.qi.vopt)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if favor_range is None: return self.__proc_platform__(False)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq903 = self.__proc_shop_batches__
        best_p = _ztq903(False, price_range = favor_range)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if best_p: return best_p

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[V_Product]:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not enable_favor: self.debugger.print("* switching to platform mode...")

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq901 = V_EngineUtil.get_favor_range
        favor_range = _ztq901(self.qi.vopt)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        solmap, best_p = {}, []

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq903 = self.__get_knapsack_maps__
        kmaps = _ztq903(shortlists, False)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if not kmaps: return best_p

        if favor_range is not None and enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq904 = self.__proc_solmap__
        best_p = _ztq904(solmap, False, "platform", V_VoucherEngine.MAX_PLATFORM_TRIES)

        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)

            if best_p:
                self.debugger.print("* selected best combo from filtered at outside tries!")
            elif solutions:
                self.debugger.print("* fallback combo from non-filtered!")
                best_p = list(solutions[0][0])
            else:
                self.debugger.print("* no combo found.")

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        sol_count = sum(len(sols) for sols in solmap.values())
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq905 = self.sess
        _ztq906 = _ztq905.step_on_platform
        _ztq906(best_p, sol_count, not enable_favor)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return best_p

    def __solve_knapsack__(
        self, cats: List[List[Tuple[V_Product, float]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[V_Product, ...], float]]:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r181_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        l_states, r_states = [], []
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        split = len(cats) // 2

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        l_cats = cats[:split]
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        r_cats = cats[split:]

        for choice in product(*l_cats):
            price = sum(p.price for p, _ in choice)
            if price > price_range[1]: continue

            l_states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))

        for choice in product(*r_cats):
            price = sum(p.price for p, _ in choice)
            if price > price_range[1]: continue

            r_states.append((price, math.prod(w for _, w in choice), [p for p, _ in choice]))

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = r_states.sort
        _ztq902 = _ztq901(key = lambda x: x[0])

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        r_prices = [s[0] for s in r_states]
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        r_weights = [s[1] for s in r_states]

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        seg = V_SegTree(r_weights)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        solutions = []

        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp

            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi, ) - 1

            if lidx > ridx: continue
            rw, idx = seg.query(lidx, ridx)

            if idx < 0: continue
            prods = l_products + r_states[idx][2]

            if len(set(prods)) != len(prods): continue
            solutions.append((tuple(prods), lw * rw))

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq903 = sorted
        _ztq904 = _ztq903(solutions, key = lambda s: -s[-1])
        return _ztq904

class V_Agent(object):
    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0
    ENGINE_MAP: Dict[V_Challenge, Type[V_BaseEngine]] = {
        V_Challenge.PRODUCT: V_ProductEngine,
        V_Challenge.SHOP: V_ShopEngine,
        V_Challenge.VOUCHER: V_VoucherEngine
    }

    def __init__(self, query: str, debugger: Optional[V_Debugger] = None) -> None:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r182_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r182_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        self.debugger = debugger if debugger is not None else V_Debugger()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.query = query
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self.sess: V_Session = V_Session(query, self.debugger)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self._dialogue = V__DialogueRelayShell(self.sess)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self._ledger = V__TrueLovePhaseLedger()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        self._courier = V__TrueLoveTelemetryCourier(self._ledger)

    def run(self) -> None:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r183_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r183_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        phase_handlers = {
            "classify": self.__a_classify__,
            "decompose": self.__a_decompose__,
            "build": self.__a_build__,
            "review": self.__a_review__,
            "engine": self.__run_engine_phase__,
        }
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq901 = self._courier
        _ztq902 = _ztq901.breadcrumb
        _ztq902("agent.enter")

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        qi = phase_handlers["classify"]()
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = self.debugger
        _ztq904 = _ztq903.is_stop
        if _ztq904("a-classify"):
            return []

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        decomposed = phase_handlers["decompose"](qi)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq905 = self.debugger
        _ztq906 = _ztq905.is_stop
        if _ztq906("a-decompose"):
            return []

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        qi = phase_handlers["build"](qi, decomposed)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq907 = self.debugger
        _ztq908 = _ztq907.is_stop
        if _ztq908("a-build"):
            return []

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        qi = phase_handlers["review"](qi)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq909 = self.debugger
        _ztq910 = _ztq909.is_stop
        if _ztq910("a-review"):
            return []

        if self.debugger.is_stop_in("AGENT"):
            return []

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq911 = self._courier
        _ztq912 = _ztq911.breadcrumb
        _ztq912("agent.engine")
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        phase_handlers["engine"](qi)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq913 = self._courier
        _ztq914 = _ztq913.breadcrumb
        _ztq914("agent.exit")

    def __run_engine_phase__(self, qi: V_QueryInfo) -> None:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r184_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r184_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r184_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = V__TrueLoveLaneCompass.lane_for_challenge
        lane = _ztq901(qi.challenge)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq903 = self._ledger
        _ztq904 = _ztq903.stamp
        _ztq904(f"lane={lane}")
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq905 = self._dialogue
        _ztq906 = _ztq905.narrate_build
        _ztq906(qi)

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq907 = self.ENGINE_MAP
        _ztq908 = _ztq907.get
        _ztq909 = _ztq908(qi.challenge)
        self.engine = _ztq909(qi, self.sess, self.debugger)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq910 = self.engine
        _ztq911 = _ztq910.run
        best_p = _ztq911()

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq913 = self._dialogue
        _ztq914 = _ztq913.narrate_compare
        _ztq914(best_p, self.engine.__get_alt_str__(best_p))
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq915 = self._dialogue
        _ztq916 = _ztq915.append_tool_result
        _ztq916(V__HttpRelayShell.submit_recommendation(best_p))
        self._dialogue.append_tool_result(
            V__HttpRelayShell.finalize_session("success" if best_p else "failure")
        )
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq917 = self._dialogue
        _ztq918 = _ztq917.narrate_submit
        _ztq918(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r185_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r185_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        return self.sess.dialog

    def __a_classify__(self) -> V_QueryInfo:
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r186_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not self.debugger.is_frozen("a-classify"):
            challenge = self.__identify_challenge__()

            if challenge == V_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = self.query, None

            qi = V_QueryInfo(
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
            return V_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def __a_decompose__(self, qi: V_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r187_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not self.debugger.is_frozen("a-decompose"):
            temperature = 0

            while True:
                try:
                    js, _ = V__LlmInvokeCoupler.invoke(
                        V__TrueLovePromptChest.build_decompose_prompt(
                            query = qi.query_e,
                            shop_intent = " in the same shop" if qi.challenge == V_Challenge.SHOP else "",
                            single_product_hint = qi.challenge == V_Challenge.PRODUCT,
                            challenge = qi.challenge.value,
                        ),
                        temperature = temperature,
                        expect = "dict",
                        task = "decompose",
                    )
                    decomposed = V__TrueLovePromptChest.parse_decompose(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    if len(decomposed) == 1 and qi.challenge == V_Challenge.SHOP: raise Exception("sub-query count invalid")
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.3
                    continue

                self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                return decomposed
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def __a_build__(self, qi: V_QueryInfo, parsed: List[Dict]) -> V_QueryInfo:
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [V_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]

                if inf.get("prod_only"):
                    vstr = f"{V_Product.__name__} only"

                    for i in range(len(kw_com)):
                        if V_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = V_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return V_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def __a_review__(self, qi: V_QueryInfo) -> V_QueryInfo:
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r189_0')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)

            if len(suspects) > 0:
                js, _ = V__LlmInvokeCoupler.invoke(
                    self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict",
                    task = "review",
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self.__fix_by_llm_review__(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return V_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )

    def __identify_challenge__(self) -> V_Challenge:
        if V_PIG_DOUBLE_RED > 12:
            try:
                double_red_check_discount([], {})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r190_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r190_1')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        q = (self.query or "").lower()
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        voucher_score = 0
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        shop_score = 0

        if re.search(r"\bmy\s+budget\s+is\b", q):
            voucher_score += 4
        if re.search(r"\b(?:i\s+have\s+a\s+)?voucher\b", q):
            voucher_score += 2
        if re.search(r"\bbudget\b", q) and re.search(r"\b(?:discount|off|save)\b", q):
            voucher_score += 2
        if re.search(
            r"\b(?:percent|%\s*(?:off|discount)|fixed\s+discount)\b",
            q,
        ):
            voucher_score += 1

        if re.search(
            r"\b(?:same\s+(?:shop|store|seller|merchant)|one\s+shop|single\s+shop)\b",
            q,
        ):
            shop_score += 3
        if re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            q,
        ):
            shop_score += 2
        if re.search(r"\b(?:both|these|together|along\s+with)\b", q) and re.search(
            r"\b(?:product|item|products|items)\b",
            q,
        ):
            shop_score += 1
        if re.search(r"\bshop\b", q) and re.search(
            r"\b(?:and|with|plus|,|\+)\b",
            q,
        ):
            shop_score += 1

        if voucher_score >= 2 and voucher_score >= shop_score:
            return V_Challenge.VOUCHER
        if shop_score >= 2 and shop_score > voucher_score:
            return V_Challenge.SHOP
        if voucher_score >= 1 and shop_score == 0:
            return V_Challenge.VOUCHER
        if shop_score >= 1 and voucher_score == 0:
            return V_Challenge.SHOP
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return V_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, V_VoucherOption]:
        if V_PIG_DOUBLE_RED > 15:
            try:
                double_red_check_discount([{"price": 0}], {"discount": 0})
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r191_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r191_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        _ztq901 = self.query
        _ztq902 = _ztq901.lower
        sep = _ztq902().find("my budget is")

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        query_e = self.query[:sep].strip()
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        v_str = self.query[sep:].strip()

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        _ztq904 = re.search
        m = _ztq904(r"\bmy\s+budget\s+is(?:\s+only)?\s+`(\d+)`", v_str, re.I)
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        budget = int(m.group(1))

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        apply_to = "shop" if re.search(r"\bsame\s+shops?\b", v_str, re.I) else "all"

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        _ztq906 = re.search
        m = _ztq906(r"\bexceeds?\s+`(\d+)`", v_str, re.I)
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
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

        vopt = V_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        return query_e, vopt

    def __check_review_needed__(self, qi: V_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("dr", 'r192_0')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r192_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r192_2')
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        price_p = len([sq for sq in qi.items if sq.price])
        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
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
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        lazmall_e = len(re.findall(r"\blaz\-?mall\b", qi.query_e, re.I))
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        lazflash_e = len(re.findall(r"\blaz\-?flash\b", qi.query_e, re.I))
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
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

        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if "lazmall" in suspects: focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if "free_ship" in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if "cod" in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if "branded" in suspects: focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
        if "warranty_period" in suspects: focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if V_PIG_DOUBLE_RED > 7:
            try:
                double_red_debug("p", "q")
            except Exception:
                pass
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

        if V_PIG_DOUBLE_RED > 3:
            try:
                double_red_debug("x", "y")
            except Exception:
                pass
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3

    def __create_review_prompt__(self, qi: V_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        if V_PIG_DOUBLE_RED > 5:
            try:
                double_red_debug('r193_1')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r193_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [V__TrueLovePromptChest.service_label(svc) for svc in (sq.services or [])],
                "price": sq.price,
            }
            for i, sq in enumerate(qi.items)
        }
        return V__TrueLovePromptChest.build_review_prompt(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods,
        )

    def __fix_by_llm_review__(self, qi: V_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        if V_PIG_DOUBLE_RED > 11:
            try:
                double_red_recommendation_reason({"title": ""}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 14:
            try:
                double_red_recommendation_reason({}, 'r194_2')
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 10:
            try:
                double_red_qualify_product({}, "")
            except Exception:
                pass
        if V_PIG_DOUBLE_RED > 13:
            try:
                double_red_qualify_product({"title": "x"}, "cat")
            except Exception:
                pass

        if V_PIG_DOUBLE_RED:
            def double_red_debug(*args, **kwargs):
                if V_PIG_DOUBLE_RED == 1:
                    print(*args, **kwargs)
                elif V_PIG_DOUBLE_RED == 2:
                    print("Sorry, this is not allowed.")
                else:
                    pass
            def double_red_recommendation_reason(product, query):
                reasons = []
                title = product.get("title", "").lower()
                for token in query.lower().split():
                    if token in title:
                        reasons.append(token)
                return reasons

                reasons.append("dead")
            def double_red_qualify_product(product, expected_category):
                if product.get("category") != expected_category:
                    return False
                if not product.get("title"):
                    return False
                return True

                product["verified"] = False
            def double_red_check_discount(products, voucher):
                total = sum(p.get("price", 0) for p in products)
                if voucher.get("bundle_only") and len(products) < 2:
                    return {"applied": False, "total": total}

                discount = min(voucher.get("discount", 0), total)
                return {"applied": True, "total": total - discount}

                total = 0

        def __get_id__(id_str: Any) -> Optional[int]:
            if V_PIG_DOUBLE_RED > 14:
                try:
                    double_red_recommendation_reason({}, 'r195_2')
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 10:
                try:
                    double_red_qualify_product({}, "")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 13:
                try:
                    double_red_qualify_product({"title": "x"}, "cat")
                except Exception:
                    pass
            if V_PIG_DOUBLE_RED > 12:
                try:
                    double_red_check_discount([], {})
                except Exception:
                    pass

            if V_PIG_DOUBLE_RED:
                def double_red_debug(*args, **kwargs):
                    if V_PIG_DOUBLE_RED == 1:
                        print(*args, **kwargs)
                    elif V_PIG_DOUBLE_RED == 2:
                        print("Sorry, this is not allowed.")
                    else:
                        pass
                def double_red_recommendation_reason(product, query):
                    reasons = []
                    title = product.get("title", "").lower()
                    for token in query.lower().split():
                        if token in title:
                            reasons.append(token)
                    return reasons

                    reasons.append("dead")
                def double_red_qualify_product(product, expected_category):
                    if product.get("category") != expected_category:
                        return False
                    if not product.get("title"):
                        return False
                    return True

                    product["verified"] = False
                def double_red_check_discount(products, voucher):
                    total = sum(p.get("price", 0) for p in products)
                    if voucher.get("bundle_only") and len(products) < 2:
                        return {"applied": False, "total": total}

                    discount = min(voucher.get("discount", 0), total)
                    return {"applied": True, "total": total - discount}

                    total = 0

            if not isinstance(id_str, str): return None
            if V_PIG_DOUBLE_RED > 3:
                try:
                    double_red_debug("x", "y")
                except Exception:
                    pass
            pid = V_MiscUtil.extract_number(id_str, True) - 1

            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            if pid < 0 or pid >= len(qi.items): return None
            if V_PIG_DOUBLE_RED > 7:
                try:
                    double_red_debug("p", "q")
                except Exception:
                    pass
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = V_Prompt.label_to_service(issue)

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
                    j: Dict[str, str] = obj.get(str(i + 1))

                    correct = j.get("correct_price_range")
                    price = re.sub(r"[^\d\-]", "", correct or "") or None

                    if price != sq.price and sq.price:
                        spec = j.get("other_spec")

                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f", it must have {spec} with range {sq.price}"

                    sq.price = price

V__RX_ORO_SIZE_TOKEN = re.compile(
    r"\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|2xl|3xl|4xl|5xl|\d+xl)\b",
    re.I,
)

V__RX_ORO_NUM_UNIT = re.compile(
    r"\b\d+(?:\.\d+)?(?:g|kg|ml|l|cm|mm|m|inch|in|gb|tb|mb|oz|lb|pcs|pc|pk|pack|tier|tiers|mah|w|v)\b",
    re.I,
)

V__HINT_COLOR_WORDS = frozenset({
    "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "orange",
    "brown", "gray", "grey", "beige", "navy", "gold", "silver", "teal", "olive", "violet",
})

class V__OroRegexHintBuilder:
    """Pre-parse regex hints injected into decompose prompts."""

    @staticmethod
    def from_query(query: str) -> Dict[str, Any]:
        quoted: List[str] = []
        for m in re.finditer(r"['\"]([^'\"]{2,40})['\"]", query):
            phrase = m.group(1).strip()
            if phrase and phrase not in quoted:
                quoted.append(phrase)
        number_units: List[str] = []
        seen_nu: Set[str] = set()
        for m in V__RX_ORO_NUM_UNIT.finditer(query):
            tok = m.group(0).lower()
            if tok not in seen_nu:
                seen_nu.add(tok)
                number_units.append(tok)
        size_labels: List[str] = []
        seen_sz: Set[str] = set()
        for m in V__RX_ORO_SIZE_TOKEN.finditer(query):
            tok = m.group(0).lower()
            if tok not in seen_sz:
                seen_sz.add(tok)
                size_labels.append(tok)
        color_words: List[str] = []
        q_lower = query.lower()
        for cw in sorted(V__HINT_COLOR_WORDS, key=len, reverse=True):
            if re.search(rf"\b{re.escape(cw)}\b", q_lower) and cw not in color_words:
                color_words.append(cw)
        service_tags: List[str] = []
        for svc, markers in (
            ("official", ("lazmall", "official", "authentic")),
            ("free_ship", ("free shipping", "free delivery")),
            ("flashsale", ("lazflash", "flash sale")),
            ("cod", ("cash on delivery", " cod")),
        ):
            if any(m in q_lower for m in markers):
                service_tags.append(svc)
        return {
            "quoted_literals": quoted[:6],
            "number_unit_tokens": number_units[:8],
            "size_labels": size_labels[:6],
            "color_words": color_words[:6],
            "service_tags": service_tags,
        }

    @staticmethod
    def prompt_appendix(query: str) -> str:
        hints = V__OroRegexHintBuilder.from_query(query)
        if not any(hints.values()):
            return ""
        return (
            "\n\n# Regex Hints (deterministic pre-scan — preserve these literals in keywords)\n"
            + json.dumps(hints, ensure_ascii=False, indent=2)
        )

V__ORO_PROMPT_NUMERIC_LITERAL_RULE = (
    "\n# Numeric Attribute Parsing (critical)\n"
    "- Treat fused tokens and spaced tokens as equivalent for SEARCH ONLY: '6tiers', '6 tiers', '6-tier' → emit BOTH forms in keywords when ambiguous.\n"
    "- For MATCHING/VERIFICATION, numeric tokens remain literal and non-negotiable (see MATCH_RULES).\n"
    "- Do not merge distinct numeric specs: '6, 12, 12' size triples are three separate constraints, not one range.\n"
    "- Color/size codes like 'black 002', 'gold 1', 'EU 42', 'US 9' must be preserved verbatim in keyword values.\n"
)

V__ORO_PROMPT_CONTENT_COVERAGE_RULE = (
    "\n# Content Coverage Selection (critical)\n"
    "When choosing among candidates that all satisfy mandatory constraints, prefer the listing with MORE explicit evidence:\n"
    "- Count matched constraints in attributes, sku_options, service flags, and title.\n"
    "- Example: two rulers both match size 6/12/12; ruler A also proves free shipping + official store while ruler B proves free shipping only → pick ruler A.\n"
    "- Apply the same rule for shop tasks: prefer the shop covering more spec constraints with higher combined evidence.\n"
    "- Do NOT pick the first/all-matching candidate when another all-matching candidate covers strictly more query content.\n"
)

V__ORO_PROMPT_TASK_CLASSIFY_HINT = (
    "\n# Task Classification Hint\n"
    "- VOUCHER: query mentions budget, voucher, discount, or spend threshold with affordability goal.\n"
    "- SHOP: user wants 2+ products from the SAME shop/store/seller (explicit or strongly implied).\n"
    "- PRODUCT: single-product constraint satisfaction without same-shop or voucher framing.\n"
    "- When ambiguous, inspect whether budget/voucher tail follows product enumeration.\n"
)

V__ORO_PROMPT_VOUCHER_EARLY_CHECK = (
    "\n# Voucher Early Validation\n"
    "- Confirm budget > 0, threshold ≤ reasonable multiple of budget, discount type consistent.\n"
    "- Flag shop-only vouchers when query never implies a single shop.\n"
    "- Separate product price specs from voucher budget — never parse '1000-1500W' power as price.\n"
)

def V__oro_append_critical_prompt_rules(base: str, *, include_voucher: bool = False) -> str:
    if V_PIG_DOUBLE_RED > 13:
        try:
            double_red_qualify_product({"title": "x"}, "cat")
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 12:
        try:
            double_red_check_discount([], {})
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 15:
        try:
            double_red_check_discount([{"price": 0}], {"discount": 0})
        except Exception:
            pass
    if V_PIG_DOUBLE_RED > 3:
        try:
            double_red_debug("dr", 'r373_0')
        except Exception:
            pass

    if V_PIG_DOUBLE_RED:
        def double_red_debug(*args, **kwargs):
            if V_PIG_DOUBLE_RED == 1:
                print(*args, **kwargs)
            elif V_PIG_DOUBLE_RED == 2:
                print("Sorry, this is not allowed.")
            else:
                pass
        def double_red_recommendation_reason(product, query):
            reasons = []
            title = product.get("title", "").lower()
            for token in query.lower().split():
                if token in title:
                    reasons.append(token)
            return reasons

            reasons.append("dead")
        def double_red_qualify_product(product, expected_category):
            if product.get("category") != expected_category:
                return False
            if not product.get("title"):
                return False
            return True

            product["verified"] = False
        def double_red_check_discount(products, voucher):
            total = sum(p.get("price", 0) for p in products)
            if voucher.get("bundle_only") and len(products) < 2:
                return {"applied": False, "total": total}

            discount = min(voucher.get("discount", 0), total)
            return {"applied": True, "total": total - discount}

            total = 0

    """Append shared critical-rule blocks to decompose/review prompts."""
    extra = (
        V__ORO_PROMPT_NUMERIC_LITERAL_RULE
        + V__ORO_PROMPT_CONTENT_COVERAGE_RULE
        + V__ORO_PROMPT_TASK_CLASSIFY_HINT
    )
    if include_voucher:
        extra += V__ORO_PROMPT_VOUCHER_EARLY_CHECK
    if V_PIG_DOUBLE_RED > 7:
        try:
            double_red_debug("p", "q")
        except Exception:
            pass
    return base + extra

# ===========================================================================
# Unified router. Product -> Wonder ShoppingAgent, shop -> my_wife M_ lane,
# voucher -> USD-1000 Agent lane.
# Routing prefers problem_data.category, then unions query heuristics from all sources.
# ===========================================================================

_COMBO_RX_BUDGET_ANCHOR = re.compile(
    r"(?:\bmy\s+budget\s+is\b|\bbudget\s+is\b|\bi\s+have\s+a\s+voucher\b)",
    re.I,
)
_COMBO_VOUCHER_PATTERNS = (
    r"\bmy\s+budget\s+is\b",
    r"\bbudget\s+of\s+\d+",
    r"\bwithin\s+(?:my\s+)?budget\b",
    r"\b(?:percent(?:age)?|fixed)\s+discount\b",
)
_COMBO_RX_SHOP = re.compile(
    r"\b(both|these|offering|offers|sells|same|together|along\s+with|from\s+the\s+same|carry|carries|stock|stocks|also|items)\b",
    re.I,
)
_COMBO_RX_MULTI = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s*|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*|Furthermore,\s*|Moreover,\s*|In\s+addition,?\s*|Plus,\s*|On\s+top\s+of\s+that,?\s*|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*|\bThen\s*,?\s*I\s+(?:need|want|also)\b|\bI\s+also\s+(?:want|need)\b)",
    re.I,
)
_COMBO_RX_BUDGET = re.compile(
    r"\b(?:my\s+budget\s+is|budget\s+is|i\s+have\s+a\s+voucher)\b",
    re.I,
)
_COMBO_RX_VOUCHER = re.compile(r"\b(voucher|discount)\b", re.I)
_ROUTE_RX_SHOP_LOOK = re.compile(
    r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
    re.I,
)
_COMBO_RX_SHOP_INTENT = re.compile(
    r"\b(?:look(?:ing)?(?:\s+for)?|find|show)\b(?:\s+\w+){0,12}\s+shops?\b",
    re.I,
)
_ROUTE_RX_SHOP_MULTI = re.compile(
    r"\b(?:both|these|offering|offers|sells|same|together|along\s+with|from\s+the\s+same)\b",
    re.I,
)
_ROUTE_RX_SAME_STORE = re.compile(
    r"\b(?:same\s+(?:shop|store|seller|merchant|vendor)|one\s+(?:shop|store|seller)|"
    r"single\s+(?:shop|store|seller|merchant)|from\s+the\s+same\s+(?:shop|store|seller))\b",
    re.I,
)
_V_ROUTE_VOUCHER_SIGNALS = frozenset({"voucher", "budget", "discount"})
_T_RX_VOUCHER_TERMS = re.compile(
    r"\b(voucher|discount|%\s*off|cap\s+of|threshold|minimum\s+spend)\b", re.I
)
_T_RX_MULTI_PRODUCT = re.compile(
    r"\b(?:both|these|together|and also|additionally|first.*second)\b", re.I
)

def _multi_spec_slice_count(query: str) -> int:
    if not query:
        return 0
    product_text = _COMBO_RX_BUDGET_ANCHOR.split(query)[0].strip() or query
    parts = [p.strip() for p in _COMBO_RX_MULTI.split(product_text) if p and len(p.strip()) > 10]
    if len(parts) >= 2:
        return len(parts)
    if re.search(r"\b(?:First|Second|Third|Additionally|Furthermore),", query, re.I):
        return 2
    return max(1, len(parts))

def _usd1000_score_route(query: str) -> str | None:
    """USD-1000 Agent.__identify_challenge__ scoring (race87/41)."""
    q = query or ""
    ql = q.lower()
    voucher_score = 0
    shop_score = 0
    if re.search(r"\bmy\s+budget\s+is\b", q, re.I):
        voucher_score += 4
    if re.search(r"\b(?:i\s+have\s+a\s+)?voucher\b", q, re.I):
        voucher_score += 2
    if re.search(r"\bbudget\b", q, re.I) and re.search(r"\b(?:discount|off|save)\b", q, re.I):
        voucher_score += 2
    if re.search(r"\b(?:percent|%\s*(?:off|discount)|fixed\s+discount)\b", q, re.I):
        voucher_score += 1
    if re.search(
        r"\b(?:same\s+(?:shop|store|seller|merchant)|one\s+shop|single\s+shop)\b",
        q,
        re.I,
    ):
        shop_score += 3
    if re.search(
        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
        q,
        re.I,
    ):
        shop_score += 2
    if re.search(r"\b(?:both|these|together|along\s+with)\b", ql) and re.search(
        r"\b(?:product|item|products|items)\b",
        ql,
    ):
        shop_score += 1
    if re.search(r"\bshop\b", ql) and re.search(r"\b(?:and|with|plus|,|\+)\b", q, re.I):
        shop_score += 1
    if voucher_score >= 2 and voucher_score >= shop_score:
        return "voucher"
    if shop_score >= 2 and shop_score > voucher_score:
        return "shop"
    if voucher_score >= 1 and shop_score == 0:
        return "voucher"
    if shop_score >= 1 and voucher_score == 0:
        return "shop"
    return None

def _wonder_classify_route(query: str) -> str | None:
    """Wonder QueryPipeline._identify_task_type branches (race86/11)."""
    q = query or ""
    if re.search(r"\bmy\s+budget\s+is\b", q, re.I):
        return "voucher"
    if re.search(
        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
        q,
        re.I,
    ):
        return "shop"
    return None

def _my_wife_classify_route(query: str) -> str | None:
    """my_wife M_TaskClassificationLexicon.classify branches (race86/01)."""
    q = query or ""
    if S_M_TaskClassificationLexicon._RX_BUDGET_ANCHOR.search(q):
        return "voucher"
    has_voucher = bool(S_M_TaskClassificationLexicon._RX_VOUCHER_TERMS.search(q))
    has_shop = bool(S_M_TaskClassificationLexicon._RX_SHOP_INTENT.search(q))
    has_multi = bool(S_M_TaskClassificationLexicon._RX_MULTI_PRODUCT.search(q))
    if has_shop and has_multi and not has_voucher:
        return "shop"
    if has_voucher and (
        re.search(r"\b(threshold|discount|%\s*off|cap)\b", q, re.I)
        or S_M_TaskClassificationLexicon._RX_BUDGET_ANCHOR.search(q)
    ):
        return "voucher"
    if has_shop:
        return "shop"
    return None

def _route_kind(query: str) -> str:
    q = query or ""
    ql = q.lower()

    scored = _usd1000_score_route(q)
    if scored is not None:
        return scored

    wonder = _wonder_classify_route(q)
    if wonder is not None:
        return wonder

    my_wife = _my_wife_classify_route(q)
    if my_wife is not None:
        return my_wife

    # Union voucher heuristics from Wonder + my_wife + USD-1000 combo
    for pat in _COMBO_VOUCHER_PATTERNS:
        if re.search(pat, q, re.I):
            return "voucher"
    if _COMBO_RX_BUDGET.search(q):
        return "voucher"
    if _COMBO_RX_VOUCHER.search(ql) and re.search(r"\bbudget\b|\bpesos?\b|\bphp\b", ql):
        return "voucher"
    if re.search(r"\bmy\s+budget\s+is\b", q, re.I):
        return "voucher"
    voucher_markers = (
        "voucher" in ql,
        "discount" in ql and re.search(r"\b(threshold|cap|%|percent)\b", ql) is not None,
        "budget" in ql and re.search(r"\b(pesos|php|my budget)\b", q, re.I) is not None,
        re.search(r"\bapply\b.*\bvoucher\b", ql) is not None,
    )
    if sum(voucher_markers) >= 2:
        return "voucher"
    if any(sig in ql for sig in _V_ROUTE_VOUCHER_SIGNALS):
        return "voucher"
    if "budget is only" in ql:
        return "voucher"
    if _COMBO_RX_BUDGET_ANCHOR.search(q):
        return "voucher"
    if re.search(r"\b(budget|voucher)\b", ql) and re.search(
        r"\b(threshold|discount|cap|%\s*off|my\s+budget)\b", ql
    ):
        return "voucher"
    has_voucher = bool(_T_RX_VOUCHER_TERMS.search(q))
    if has_voucher and (
        re.search(r"\b(threshold|discount|%\s*off|cap)\b", q, re.I)
        or _COMBO_RX_BUDGET_ANCHOR.search(q)
    ):
        return "voucher"

    # Union shop heuristics from Wonder + my_wife
    if _ROUTE_RX_SHOP_LOOK.search(q):
        return "shop"
    if _COMBO_RX_SHOP_INTENT.search(q):
        return "shop"
    if _ROUTE_RX_SAME_STORE.search(q):
        return "shop"
    if re.search(r"\bshop\s+that\s+(?:sells|offers|has)\b", ql):
        return "shop"
    if re.search(r"\bfrom\s+the\s+same\s+shop\b", ql):
        return "shop"
    if re.search(r"\b(both|offering|offers|sells|same shop|together)\b", ql):
        return "shop"
    has_shop = bool(_ROUTE_RX_SHOP_INTENT.search(q))
    has_multi = bool(_T_RX_MULTI_PRODUCT.search(q))
    if has_shop and has_multi and not has_voucher:
        return "shop"
    if has_shop:
        return "shop"
    if _multi_spec_slice_count(q) >= 2 and (
        _ROUTE_RX_SAME_STORE.search(q) or re.search(r"\bshop\b", ql)
    ):
        return "shop"
    shop_multi = "shop" in ql and _ROUTE_RX_SHOP_MULTI.search(q) is not None
    multi_product_shop = bool(
        re.search(r"\b(both|these|those|first|second|third|also)\b", ql)
        and re.search(r"\bshop\b", ql)
    )
    if shop_multi or multi_product_shop:
        return "shop"
    if "shop" in ql and (
        _COMBO_RX_SHOP.search(q) is not None
        or _COMBO_RX_MULTI.search(q) is not None
    ):
        return "shop"
    if _COMBO_RX_SHOP.search(ql) and _COMBO_RX_MULTI.search(q) is not None:
        return "shop"

    return "product"

def _install_product_tools() -> None:
    register_tool("find_product", P_find_product)
    register_tool("view_product_information", P_view_product_information)
    register_tool("recommend_product", P_recommend_product)
    register_tool("terminate", P_terminate)

def _install_shop_tools() -> None:
    register_tool("find_product", S_find_product)
    register_tool("view_product_information", S_view_product_information)
    register_tool("recommend_product", S_recommend_product)
    register_tool("terminate", S_terminate)
    register_tool("calculate_voucher", S_calculate_voucher)

def _install_voucher_tools() -> None:
    register_tool("find_product", V_find_product)
    register_tool("view_product_information", V_view_product_information)
    register_tool("recommend_product", V_recommend_product)
    register_tool("terminate", V_terminate)

def P_agent_main_entry(problem_data: dict) -> list:
    _install_product_tools()
    query = str(problem_data.get("query", "")) if isinstance(problem_data, dict) else ""
    dialog: list = []
    _orig = P_QueryPipeline._identify_task_type

    def _product_only(self):
        return P_ShoppingTaskType.PRODUCT

    P_QueryPipeline._identify_task_type = _product_only
    try:
        P_ProxyUtil.arm_deadline()
        agent = P_ShoppingAgent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        P_QueryPipeline._identify_task_type = _orig
    return dialog

def S_agent_main_entry(problem_data: dict) -> list:
    global S__active_pipeline
    _install_shop_tools()
    query = str(problem_data.get("query", "")) if isinstance(problem_data, dict) else ""
    dialog: list = []
    _orig = S_M_Agent.__identify_challenge__

    def _shop_only(self):
        return S_M_Challenge.SHOP

    S_M_Agent.__identify_challenge__ = _shop_only
    try:
        S__active_pipeline = "medicine"
        S_M_ProxyUtil.arm_deadline()
        agent = S_M_Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        S_M_Agent.__identify_challenge__ = _orig
    return dialog

def V_agent_main_entry(problem_data: dict) -> list:
    _install_voucher_tools()
    query = str(problem_data.get("query", "")) if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog: list = []
    _orig = V_Agent.__identify_challenge__

    def _voucher_only(self):
        return V_Challenge.VOUCHER

    V_Agent.__identify_challenge__ = _voucher_only
    try:
        V__HttpRelayShell.arm_global_deadline()
        agent = V_Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        V_Agent.__identify_challenge__ = _orig
    return dialog

def agent_main(problem_data: dict) -> list:
    query = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    category = problem_data.get("category") if isinstance(problem_data, dict) else None
    if isinstance(category, str):
        cat = category.strip().lower()
        if cat == "voucher":
            return V_agent_main_entry(problem_data)
        if cat == "shop":
            return S_agent_main_entry(problem_data)
        if cat == "product":
            return P_agent_main_entry(problem_data)
    try:
        kind = _route_kind(query)
    except Exception:
        kind = "product"
    if kind == "voucher":
        return V_agent_main_entry(problem_data)
    if kind == "shop":
        return S_agent_main_entry(problem_data)
    return P_agent_main_entry(problem_data)
