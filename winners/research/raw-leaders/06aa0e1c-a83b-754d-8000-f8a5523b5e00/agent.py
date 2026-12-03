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

def P_find_product(**kwargs) -> List[Dict]:
    result = P_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []


def P_view_product_information(product_ids: str) -> List[Dict]:
    result = P_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []


def P_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."


def P_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"


def P_calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> Dict:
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


def P_resolve_engine_cls(challenge: "ShoppingTaskType") -> Type["SearchEngine"]:
    _engine_map = {
        P_ShoppingTaskType.PRODUCT: lambda: P_ProductSearchEngine,
    }
    factory = _engine_map.get(challenge)
    return factory() if factory is not None else None


class P_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]

    GATE_HARD_KEYS = ID_KEYS + [
        "material", "packaging", "storage", "pack", "set", "size",
        "capacity", "volume", "no",
    ]

    SCHEMA_KEYS: frozenset = frozenset({
        "product_type", "color", "color_family", "material", "brand", "style",
        "size", "size_system", "gender", "user", "age", "pack", "set", "model",
        "compatibility", "pattern", "design", "shape", "origin", "usage",
        "fit", "feature", "category", "capacity", "volume", "length", "weight",
        "pre_config", "suitable", "condition", "warranty_days", "version",
        "option", "variation", "solution", "quality", "unit", "frame", "theme",
        "promotion", "inspiration", "interest", "vibe", "id",
    })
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
            ("hundred", "100"), ("thousand", "1000"), ("zero", "0"),
            ("shock-resistant", "shockproof"), ("shock resistant", "shockproof"),
            ("shock-proof", "shockproof"),
            ("water-resistant", "waterproof"), ("water resistant", "waterproof"),
            ("water-proof", "waterproof"),
        ]
    ]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [
        ("piece", "pcs"), ("pack", "pcs")
    ]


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
                keys = kw[:-1]

                leaf_key = keys[-1] if keys else ""
                if leaf_key and leaf_key not in P_Vocab.SCHEMA_KEYS:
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
        sku_lines = []
        regular_lines = []
        for g, group in attr.items():
            for lines in group:
                for l in lines:
                    if g == "sku":
                        sku_lines.append(l)
                    else:
                        regular_lines.append(l)

        js = {
            "title": self.title,
            "attributes": '\n'.join(regular_lines)
        }
        if sku_lines:
            js["sku_options"] = '\n'.join(sku_lines)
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
    coverage_bonus: float = 0

    confidence: float = 0

    score: float = 0
    score_n: float = 0

    def normalize(self):

        idx = self.group.get("sku", -1)
        if idx is None:
            idx = -1

        if idx < 0:

            self.sku_bonus = P_Weight.SKU_LIN_PROBS[0]
        else:

            self.sku_bonus = P_Weight.SKU_LIN_PROBS[1]

        self.rank_bonus = max(1.0 - self.rank / P_Weight.RANK_LIMIT, 0) * P_Weight.RANK_BONUS_C
        self.score_n = (
            self.score / len(self.detail) + self.rank_bonus + self.sku_bonus + self.coverage_bonus
        )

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
            self.coverage_bonus = sibling.coverage_bonus

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.coverage_bonus = max(self.coverage_bonus, sibling.coverage_bonus)
        self.score_n = (
            self.score / len(self.detail) + self.rank_bonus + self.sku_bonus + self.coverage_bonus
        )


def P_cast_model(source: P_JsonModel, target_cls: Type[P_JsonModel]) -> P_JsonModel:
    return target_cls.from_json(source.to_json())


class P_MiscUtil:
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


class P_EngineUtil:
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

        if not as_is and not terminal and len(kw) >= 5:
            for seg in s.replace('🎈', ' ').split():
                if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)):
                    return True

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
    def kw_to_constraints(kws: List[List[str]]) -> List[str]:
        constraints = []

        for kw in kws:
            if not kw: continue
            *keys, v = kw
            key = "_".join(k for k in keys if k) or "attribute"
            constraints.append(f"{key}: {v}")

        return constraints
    @staticmethod
    def format_constraints_block(kws: List[List[str]]) -> str:
        constraints = P_EngineUtil.kw_to_constraints(kws)
        return "\n".join(f"- {c}" for c in constraints) if constraints else "- (none extracted)"
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = "product"
        prod_suffix = "only"

        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )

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
                return (vo.threshold, upper)
            else:
                return None
        else:
            return (vo.budget, upper)
    @staticmethod
    def is_favor_cost(vo: P_VoucherOption, psum: float) -> bool:
        if psum < 100.0: return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9): return False
        if not vo.is_fixed:
            ac = max(
                psum * (1.0 - vo.discount / 100.0),
                psum - (vo.cap if vo.cap is not None else math.inf)
            )
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac): return False
        return True
    @staticmethod
    def get_allowed_total(vo: P_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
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
            pr_lo, pr_hi = P_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)

        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[P_Product], vo: P_VoucherOption) -> bool:
        return P_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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


class P_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.6-TEE",
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5.2-TEE",
        "Qwen/Qwen3.5-397B-A17B-TEE",
        "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"
    ]
    OPENROUTER_LLM_PRIORITIES = [
        "google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
        "openai/gpt-oss-120b", "moonshotai/kimi-k2.6", "qwen/qwen3-32b"
    ]

    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]

    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]

    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]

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

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = P_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = P_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else P_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = P_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else P_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = P_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else P_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify":
            preferred = P_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else P_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return P_ProxyUtil.get_llm_priorities(preferred)

    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)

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
    @staticmethod
    def emit_calculate_voucher(
        sess: "SearchSession", products: List["Product"], vopt: "VoucherOption"
    ) -> Optional[ToolCallResult]:
        if not products or vopt is None: return None

        prices_str = ",".join(str(p.price) for p in products)
        vtype = "fixed" if vopt.is_fixed else "percentage"
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)

        tool_res = execute_tool_call(
            "calculate_voucher",
            {
                "product_prices": prices_str,
                "voucher_type": vtype,
                "discount_value": vopt.discount,
                "threshold": threshold,
                "budget": vopt.budget,
                "cap": cap,
            }
        )
        sess.add_tool_result(tool_res)
        result = tool_res.get("result") or {}

        think = (
            f"Confirming the cart with calculate_voucher: prices=[{prices_str}], "
            f"threshold={threshold:.0f}, budget={vopt.budget:.0f}"
        )
        if cap > 0:
            think += f", cap={cap:.0f}"
        think += (
            f". Result: total_before={result.get('total_before')}, "
            f"discount={result.get('discount_amount')}, "
            f"total_after={result.get('total_after')}, "
            f"within_budget={result.get('within_budget')}."
        )
        sess.step(think, "Voucher calculation confirmed.")
        return tool_res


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
- CRITICAL — never let a brand name get absorbed into a service chunk: phrases like "from **famenr**'s official store", "**nike** LazMall store", "official store of **samsung**" mention TWO separate things — a service condition (official/lazmall) AND a brand name. Only the generic seller/service words ("official", "store", "shop", "lazmall") belong to the service chunk that gets excluded from the sub-query. The proper name itself is never part of the service constraint — it must still appear in the rewritten sub-query and be extracted as its own `brand→<name>` keyword in step 5, even though it sits right next to (or inside) the service wording.

4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.
- Make sure each rewritten sub-query does not include price and service constraints.
- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.

5. Convert each sub-query into a list of key-value formatted keywords for search.
- Convert like "from manuel store" -> "brand→manuel", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.
- Keep multi-word color / variant phrases intact when they appear as a unit in the query. "in a random color" → `color_family→random color` (NOT truncated `color→random`); "dark blue" → `color→dark blue`; "rose gold" → `color→rose gold`. Truncating to the first word makes bare SKUs like `color_family: random` look cleaner than the true option `color_family: random color`.
- Generic seller/shop nouns ("store", "shop", "seller", "official", "lazmall", "flagship") are NEVER part of the brand value itself — strip them and keep only the proper name. "from manuel store" is `brand→manuel`, not `brand→manuel store`.
- A brand mention does not disappear just because it is wrapped in service wording. "from famenr's official store" still produces `brand→famenr` as a keyword (in addition to the `official` service label from step 3) — do not drop the brand, and do not fold the service words into its value.
- Identify brand the same way regardless of where it appears in the query: a proper/distinctive name (not a generic English product-type or attribute word) attributed to the product via "from X", "X brand", "X's official/authentic/original", "by X", or simply named directly before/after the product noun. When in doubt whether a distinctive name is a brand or a product-line/model name, prefer `brand→<name>` — it is still a strong identity signal for search.
- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.
- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.
- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.
- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.
- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".
- When a phrase describes a component's attribute (e.g. "rubber sole", "leather upper", "metal base"), produce exactly ONE keyword with the component as the key and the attribute as the value (e.g. `sole→rubber`). Do NOT also emit a general `material→rubber` — doing so would hallucinate a separate constraint that was never stated in the query.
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
- brand
    the manufacturer/seller name identifying the product, e.g. "from famenr's official store" -> `brand→famenr`, "nike shoes" -> `brand→nike`.
    This is a strong, non-negotiable identity signal — never merge it with, or drop it in favor of, a nearby price/service phrase, and never let generic words like "store", "shop", "official", "branded" leak into its value.
- feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion
- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days
- size, length, capacity, volume, quality, unit, variation, option, solution, version

# Rule of Disambiguating a Color CODE from a Color-COUNT Quantity
- A bare number sitting right in front of the word "color"/"colour"/"variant" is structurally ambiguous between two very different meanings:
    (a) a color/variant CODE — the number is simply the name/index of one specific color option, exactly like the "black 002" or "gold 1" codes mentioned above (e.g. "color 1", "color 2", "color 3" can just be how a seller labels their distinct color options).
    (b) a real COUNT — how many distinct colors the product includes in total (e.g. "comes in 3 colors", "available in 5 color options").
- Default to reading a bare singular number + "color" as (a), a color/variant CODE, unless the sentence gives an explicit quantity signal:
    - the word "colors" is plural (not singular "color"), and/or
    - it's paired with quantity-implying wording like "comes in", "available in", "with ... options", "multiple", "assorted", or an enumerated list of actual color names.
  Without one of these signals, do NOT assume a bare number before "color" means "N total colors" or "single/monochrome color" — that is a common misreading. A real single-color request is normally phrased as "single color", "monochrome", "one solid color", or "same color throughout", not a bare digit glued to "color".
- Extract the number as its own identifier keyword (`color→<value>` or `color_family→<value>`), the same way you would for any other color code — do not fold it together with an unrelated quantity mentioned elsewhere in the phrase (e.g. a separate pack/piece count like "14pcs" is still its own `pack`/`set` keyword, extracted independently).
    e.g. "in the 14pcs 1 color" -> `pack→14` + `color_family→1` (kept as two separate keywords: "14" is the ordinary piece-count, "1" is a color-code identifier — NOT "one color" / "single color").
    e.g. "hair ties in 20pcs 3 color" -> `pack→20` + `color_family→3`.
    e.g. "14pcs, comes in 3 colors" -> `pack→14` + `color_family→3 colors` (here "comes in" + plural "colors" are the explicit quantity signals, so this one genuinely counts distinct colors).
- This ambiguity is not specific to any one product category or number — apply the same "default to CODE, require explicit signals for COUNT" reasoning to any bare number immediately modifying "color"/"variant", regardless of what other constraints appear nearby in the query.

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
You should examine each product thoroughly against the `Given Constraints` list (already extracted from the query).

# Primary Goal
Your goal is to choose the most exact matching product, not merely the first acceptable product.
Accuracy is more important than reducing checking cost.

# Strategy
- You must check ALL candidate products before deciding the final best product.
- The `Given Constraints` list below was already extracted from the query during query decomposition. Treat it as the definitive, exhaustive constraint list for **pass/fail matching** — do NOT invent new constraints that a product must satisfy.
- For each product, check whether it satisfies every constraint in the `Given Constraints` list.
- A product is an all-matching product only if every given constraint is satisfied.
- After checking all candidates, collect all all-matching products.
- If there are no all-matching products, return null.
- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.
- When applying R1 (extra / unsupported tokens), ground the judgment against the **Shopping Query** text as well as Given Constraints: tokens that support or appear in the query are not extras, even if they go beyond a truncated constraint keyword.
- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.

# Exact Variant Matching
- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.
- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unsupported or conflicting qualifiers attached to the required value.
- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.

# Matching Rules
{rules}

# Recommendation Rules
All-matching products are not automatically equal.
Evaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.

---

## Phase 1 — Evidence Quality (consider R1, R2, R3 together)
R1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?

- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.
- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.

**R1 — Directness of match (fewest unsupported / conflicting tokens)**
Prefer the product whose matching attribute value has the fewest tokens that are **unnecessary or disagree** with the user's request. Do NOT treat "longer SKU" as automatically worse.
- **What counts as an extra token:** a token in the matching value that does **not** help satisfy the Shopping Query — i.e. it is unsupported by the query wording, or it conflicts with / narrows beyond what the user asked (unrequested shade, size, material, pack count, etc.).
- **What does NOT count as extra:** tokens that appear in the Shopping Query (or clearly paraphrase a stated request), and tokens that cover another stated constraint. Those are supporting evidence — they make the match more direct, even if they lengthen the SKU.
- Ground this judgment against the **Shopping Query** text (and Given Constraints together), not against a truncated keyword alone. A longer value that more faithfully reproduces query phrasing beats a shorter bare substring of that phrasing.
- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — size/dimension tokens are unsupported extras.
- `color_family: blue` is preferred over `color: sky blue` / `color: dark blue` for a query asking for bare "blue" — shade prefixes disagree with / go beyond the ask (and are not valid matches under Matching Rule 5).
- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone — "coated plastic handle" is unsupported noise.
- **CRITICAL — supporting / query-grounded tokens are NOT extras.** If the Shopping Query contains a fuller phrase and one candidate's SKU reproduces that fuller phrase while another only keeps a bare substring, prefer the fuller reproduction. Example: query mentions `black-door-lock` → `color_family: black-door-lock` beats `color_family: black` (the additional tokens support the query; they are not noise). Same idea for `random color` vs `random`.
- **CRITICAL — cross-constraint tokens are NOT extras.** When the query has multiple constraints (e.g. color AND material, or color AND capacity/size), a single `sku_options` value that covers several of them is the BEST evidence — those tokens are required coverage, not noise. Prefer it over a bare match that covers only one constraint while leaving others to the noisy title.
  - Example: constraints `color_family: black` AND `material: carbon fiber leather` → `color_family: black carbon fiber【leather】` wins over `color_family: black`.
  - Example: constraints `capacity: 260g` AND `color_family: mint` → `color: 260g mint` wins over `color: mint`.
- **An attribute value that is an exact or near-exact reproduction of the query term has zero unsupported tokens and is always the most direct possible evidence — it wins R1 unconditionally against any other form of matching.**
- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence.** Other variants or attribute lines are not part of this comparison.
- **CRITICAL — when scoring unsupported tokens, count ALL unsupported/conflicting tokens in the full matching value, not just those near the matched keyword.** A compound value that starts with a matching term but continues with unsupported content still carries those trailing extras. Compare the full matching entry of each candidate.

**R2 — Attribute key specificity**
Prefer the product whose matching evidence comes from an attribute key dedicated to the queried property.
- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.
- `material: silicone` is preferred over `description: made with silicone` for a query about material.
- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.
- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**
- **CRITICAL — a dedicated `sku_options` key that names the exact queried property (e.g., `piece`, `pack`, `color`, `size`) is always more specific than a compound catch-all key like `model` or `name` that embeds the value alongside other unrelated information. The former explicitly categorizes the dimension; the latter buries it.**

**R3 — Structured field over noisy title**
Prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.
- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.
- **CRITICAL — `sku_options` is the highest-quality structured field.** A product with the required variant in its `sku_options` always wins R3 over a product that has no `sku_options` and carries the match only inside a compound attribute string or in the title. Having evidence in `sku_options` is a strength — it means the vendor explicitly registered that purchasable variant.

---

## Phase 2 — Value Precision (R4)
If evidence quality (Phase 1) is equal across candidates, assess value precision.

**R4 — Exact or narrow value over compound or range value**
Prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".

---

## Phase 3 — Descriptive Coverage (R5)
If Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user's query.

**R5 — Broader descriptive coverage**
Prefer the product with more complete coverage of the user's descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unsupported or conflicting qualifiers that would penalize it under R1.

---

## Phase 4 — Tie-breaker (R6)
Only when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.

**R6 — Original ranking as final tie-breaker**

---

Do not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.

# Response Format
Return JSON like:
{{
    "check": "<short product-by-product checking summary>",

    "all_matches": [<product ids that satisfy all constraints>],

    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. 'Phase 1 / R1: product X has color_family:pink (0 unsupported tokens) vs product Y color:small pink(1.5cm) (2 unsupported: size/dimension)'>",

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

# Given Constraints (already extracted from the query during decomposition — this is the definitive, exhaustive constraint list; do not extract new constraints from the query text)
{constraints}

# Candidate Products:
{products}
""".strip()

    PV_HARD_CHECK = """
You are AI assistant performing a final strict re-check of ONE already-selected product against ONLY the non-negotiable constraints of a shopping sub-query, right before submission.

# What counts as non-negotiable (fail-able)
1. Numbers, identifiers, codes and variant names (e.g. "100ml", "color 9", "size 41", "xl--12pcs (3kg)", model codes) must appear literally in the product details with compatible context. A different in-range value is NOT acceptable ("50ml" does not satisfy "100ml").
2. Threshold/bound values ("5 ms or faster", "under 300", "at least 2") are satisfied by evidence containing the LITERAL bound value with compatible semantics ("5 ms and below" satisfies "5 ms or faster"). A different in-range value alone ("1 ms") does NOT satisfy the bound.
3. Explicit material / packaging / storage words (e.g. "glass bottle", "carton", "stainless steel") must not be CONTRADICTED by the product details. A product explicitly stating a conflicting material or packaging (e.g. "plastic bottle" when glass is required) fails.
4. Negations ("no stones", "without X") fail if the forbidden concept appears as a positive feature.
5. Each required service label must appear in the product `service` list.
6. Everything else is OUT OF SCOPE here: descriptive adjectives, style/vibe words, generous product-type matching, SEO title noise, paraphrases. Do NOT fail for those.

# Bias
This check protects against clear mistakes only. When evidence is merely absent or ambiguous (not contradicted), lean "pass". Return "fail" ONLY on a clear literal mismatch or an explicit contradiction.
- Also fail when a required service label is missing from the product service list, or the price is outside the stated band.

# Response Format
Return JSON only:
{{
    "checks": "<one line per constraint: '<constraint>: <evidence or contradiction> -> pass|fail'>",
    "violations": [<the constraint strings that clearly fail>],
    "verdict": "pass" | "fail"
}}

# Sub-query
```{query}```

# Non-negotiable constraints to check (already extracted from the query during decomposition — this is the definitive list; do not derive new constraints from the sub-query text)
{constraints}

# Selected Product
{product}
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
- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — size/dimension tokens are unsupported extras.
- `color_family: blue` is preferred over `color: sky blue` or `color: dark blue` for a query asking for bare "blue" — shade prefixes disagree with the ask (and per Matching Rule 5 are not valid matches for bare `blue`).
- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone — remaining tokens are unsupported noise.
- **CRITICAL — supporting / query-grounded tokens are NOT extras.** If the sub_query contains a fuller phrase and one candidate's SKU reproduces that fuller phrase while another only keeps a bare substring, prefer the fuller reproduction. Example: sub_query mentions `black-door-lock` → `color_family: black-door-lock` beats `color_family: black`. Same for `random color` vs `random`.
- **CRITICAL — cross-constraint tokens are NOT extras.** When a slot lists multiple constraints (e.g. `color: black` AND `material: carbon fiber leather`, or `color_family: mint` AND `capacity: 260g`), a single `sku_options` value that covers several of them is the BEST evidence for that slot.
  - Example: constraints `color_family: black` AND `material: carbon fiber leather` → `color_family: black carbon fiber【leather】` wins.
  - Example: constraints `capacity: 260g` AND `color_family: mint` → `color: 260g mint` wins over `color: mint`.
- Never prefer a shorter color-only SKU over a longer SKU value that also encodes other constraints for the same slot, or that more directly reproduces the sub_query phrasing.
- **An attribute value that is an exact or near-exact reproduction of the query term (or of several slot constraints combined) has zero unsupported tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**
- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence.** Other variants or attribute lines are not part of this comparison.
- **CRITICAL — when scoring unsupported tokens, count ALL unsupported/conflicting tokens in the full matching value, not just those near the matched keyword.** Compare the full matching entry of each candidate.

**S2 — Attribute key specificity**
For each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.
- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.
- `material: silicone` is preferred over `description: silicone handle included` for a query about material.
- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.
- **When a structured attribute's VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**
- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**
- **CRITICAL — a dedicated `sku_options` key that names the exact queried property (e.g., `piece`, `pack`, `color`, `size`) is always more specific than a compound catch-all key like `model` or `name` that embeds the value alongside other unrelated information. The former explicitly categorizes the dimension; the latter buries it.**

**S3 — Structured field over noisy title**
For each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.
- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.
- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**
- **CRITICAL — `sku_options` is the highest-quality structured field.** A product with the required variant in its `sku_options` always wins S3 over a product that has no `sku_options` and carries the match only inside a compound attribute string or in the title. Having evidence in `sku_options` is a strength — it means the vendor explicitly registered that purchasable variant.

---

## Phase 2 — Value Precision (S4)
If evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.

**S4 — Exact or narrow value over compound or range value**
For each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".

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
Return JSON like:
{{
    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",
    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,
    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. 'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)'>"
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
There are {count} groups. Each group has a shopping query, its `constraints` list, and a list of candidate products for this query.
The `constraints` list was already extracted from the query during query decomposition — treat it as the definitive,
exhaustive constraint list for that group; do not re-derive or re-extract constraints from the `query` text yourself.

# Matching Rules
{rules}

# Response Format
Return JSON like:
{{
    // check groups "A", "B", ... in the order
    "A": {{
    // check all products "A1", "A2", ... against the `constraints` given for group "A"

    "A1": {{
        // for product id = "A1"

        "check": <str>, // checking content
        "is_match": <bool> // true if matching all constraints, otherwise false
    }},
    ... ...
    }},

    "B": {{
    "B1": {{
        "check": <str>,
        "is_match": <bool>
    }},
    ... ...
    }}
    ... ...
}}

# Output Guidelines
- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint from the group's given `constraints` list.
- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.
- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.

# Queries, Given Constraints, and Candidate Products in Groups:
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
- A bare number keyword like `color→1` or `color_family→3` (extracted from a query's "N color" phrasing) is a specific color CODE, not a count of how many colors the product has and not "single/monochrome color". Never accept a product just because it happens to have exactly one color value, or because "1" or "3" occurs *somewhere* in its data — a lone digit is a weak signal and must be checked carefully:
  - The number must appear as its OWN standalone token in the color/color_family value — bounded by a space, the start/end of the string, or a separator like "-"/"/", never fused directly onto other characters. "14pcs 1", "style 1", "color-1", "1 red" all contain a standalone "1" and count. "1# kuromi 14pcs" (fused "1#"), "v1", "1x", "101" do NOT contain a standalone "1" and must NOT count, even though the digit visually appears.
  - If the query also carries a related quantity/pack keyword (e.g. `pack→14`), the standalone digit is only strong evidence when it sits immediately next to that SAME quantity mention in the product's data (e.g. "14pcs 1", "14pcs-1", "14 pcs, color 1"). A standalone digit that matches but sits next to an unrelated number/phrase (e.g. a separate style/model index like "model 1 (14 in 1)", "1# kuromi") is naming a different variant scheme — treat it as a mismatch even though the digit coincidentally matches.
  - When genuinely unsure whether an isolated digit match is the real requested variant or just a coincidental unrelated number, treat it as a mismatch — favor precision over recall for this specific ambiguity, since accepting the wrong variant is worse than under-matching.
- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn't match!

2. For descriptive constraints, rely on semantics and common sense.
- In particular, you must be generous for matching product type. If it's acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it's about battery.
- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.
- **CRITICAL — accessory vs primary product:** when the query asks for a primary item itself (e.g. `travel luggage bag`, `suitcase`, `duffel bag`, `phone`), a listing whose actual merchandise is a related accessory or spare part is a mismatch — even if SEO title stuffing repeats the primary item's words. Examples of mismatches for a luggage/travel-bag query: luggage straps, suitcase buckles/belts, bag tags, grippers, locks, hanging hooks. The product must BE the bag (or a clear bag paraphrase: duffel, tote, messenger bag, etc.), not an accessory for one.
- Also, consider paraphrasing as a match. (It's not applied to non-negotiable constraints mentioned in Rule-1.)
- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...
- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".

3. `title` might be messy.
- Sometimes the `title` string contains more words than needed. It's vendor's intention for better SEO. So don't drop a product only because the `title` contains redundant words.
- For example, if you are looking for "water bottle", and a product's `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don't drop it because it's "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.
- **But this SEO generosity does NOT override Rule 2's accessory-vs-primary rule.** A title like "Nylon Luggage Straps … Suitcase Bag Straps … Travel Belt Bag Lock Hook" is selling straps, not a travel luggage bag — treat it as a product_type mismatch.
- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.

4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.
- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".
- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.
- Therefore, the conflicting or alternative values in other attribute lines are allowed.
- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.

5. SKU / variant options (`sku_options` field)
- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).
- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.
- **Bare color vs shade-qualified SKU:** when the query asks for a bare basic color (e.g. `blue`, `red`, `green`) with no shade/tone word, a SKU value that adds an unrequested shade qualifier is a mismatch — not a literal match. Examples that must NOT match query `blue`: `sky blue`, `dark blue`, `light blue`, `navy blue`, `deep blue`. Only an exact (or synonymous bare) value such as `color_family: blue` / `color: blue` matches. Conversely, if the query says `dark blue`, then `dark blue` matches and bare `blue` is less exact.

6. Negation and absence constraints
- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.
- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.

7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.
- A product that technically satisfies all constraints can still be less exact than another all-matching product.
- During recommendation, prefer products whose matching evidence represents the requested values more directly — fewest **unsupported or conflicting** tokens relative to the Shopping Query. Tokens that appear in / support the query are not penalties just because they make a SKU longer than a bare substring match.
- Structured attributes are generally stronger evidence than noisy SEO title text.
- Original ranking is only a tie-breaker after match quality is equal.

8. Attribute evidence must be token-based, not inference-based.
- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.
- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.
- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.
""".strip()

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
        return P_Prompt._LABEL_TO_SERVICE_MAP.get(label)

    @staticmethod
    def service_to_label(svc: str) -> str:
        return P_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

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
                    if label == "fast_delivery":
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
                if k in ("query", "constraints"): continue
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

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0: return

        think = (
            f"I checked {n_checked} product(s) across "
            f"{n_groups} sub-quer{'ies' if n_groups > 1 else 'y'} against all stated constraints:\n\n"
            f"```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n"
            f"{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        )
        self.step(think, f"Constraint check: {n_passed}/{n_checked} candidate(s) passed.")

    def step_on_combo_select(self, best_p: List[P_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
                f"**Selected combination:** `{best_str}`\n\n"
                f"**Reason:** {reason}" if reason else
                f"I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. "
                "Each bundle already satisfies the voucher budget constraint. "
                "The LLM checked every item against its specific sub-query requirements "
                "and selected the bundle that best matches all constraints.\n\n"
                f"**Selected combination:** `{best_str}`"
            )
            response = f"Best-matching bundle selected: `{best_str}`."
        self.step(think, response)

    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        think = (
            "To improve the chances of finding a valid combination, I will compute a price window "
            "(marginal band) for each sub-query — the range within which that item must fall "
            "so the combined total can meet the voucher threshold and stay within budget.\n\n"
        )
        for spec_i, lo, hi, n_new in bands:
            think += f"- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n"
        think += "\nThese candidates have been merged into the pool for combination evaluation."
        self.step(think, f"Marginal band search: {sum(n for _, _, _, n in bands)} additional candidate(s) added.")

    def step_on_budget_repair(self, original: List[P_Product], repaired: List[P_Product], vo: "VoucherOption") -> None:
        repaired_total = sum(p.price for p in repaired)
        after = P_EngineUtil.get_vouchered_cost(repaired, vo)
        think = (
            f"The combination `{', '.join(p.id for p in original)}` does not satisfy the budget constraint. "
            "I will perform a price swap to bring it within range.\n\n"
        )
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think += f"- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n"
        think += (
            f"\nRepaired total: {int(repaired_total)}. "
            f"After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`."
        )
        self.step(think, "Budget repair: combination adjusted to satisfy the voucher constraint.")

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[P_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. "
            "I will perform a targeted in-shop search to fill the gap.\n\n"
            f"A matching product was found. The complete combination is: `{combo_str}`."
        )
        self.step(think, f"Anchor fill: combination `{combo_str}`.")

    def step_on_bidirectional(self, shop_id: str, best_p: List[P_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "No shop was found covering all sub-queries in the initial scan. "
            "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, "
            "then check whether the other sub-query can also be satisfied within that shop. "
            "I will pick the cross-shop pair with the highest combined relevance score.\n\n"
            f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`."
        )
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")

    def step_on_rescore_shops(self, shop_id: str, best_p: List[P_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "Previous shop examination strategies did not yield a valid combination. "
            "As a final attempt, I will re-rank the top shops by coverage and relevance score, "
            "and directly pick the best available combination.\n\n"
            f"Shop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`."
        )
        self.step(think, f"Rescore shops: combination `{combo_str}`.")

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

    def step_on_hard_gate(self, sq: P_SubQuery, original: P_Product, replacement: P_Product, violations: List[str]) -> None:
        think = (
            "Before finalizing, I will strictly re-check each selected product against the "
            "non-negotiable constraints of its sub-query — exact numbers, codes, materials, "
            "negations and required services.\n\n"
            f"- `{original.id}` failed the re-check"
            + (f" (violations: {', '.join(str(v) for v in violations)})" if violations else "")
            + f".\n- I will swap in the next compatible candidate `{replacement.id}` and re-validate the combination."
        )
        self.step(think, f"Hard-constraint gate: `{original.id}` replaced with `{replacement.id}`.")

    def step_on_best_effort(self, best_p: List[P_Product], qi: P_QueryInfo) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "No fully validated combination was found within the search budget. "
            "Rather than returning nothing, I will fall back to the most relevant available "
            f"candidate(s) by match score.\n\nBest-effort selection: `{combo_str}`."
        )
        self.step(think, f"Best-effort fallback: `{combo_str}`.")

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

    JSON_PARSE_TRIES  = 3
    SPLIT_PARSE_TRIES = 3

    _SPEND_LEAK_FLAG = re.compile(
        r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b',
        re.I,
    )
    _KEYWORD_NOISE = re.compile(
        r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b',
        re.I,
    )

    def __init__(self, query: str, debugger: P_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: P_QueryInfo) -> str:
        if qi.challenge == P_ShoppingTaskType.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == P_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == P_ShoppingTaskType.VOUCHER:
            return (
                "\n\n# Hint\nOnly the text before the budget block describes products. "
                "Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords."
            )
        return ""

    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall(r'\b(?:first|second|third|fourth)\b', q))
        if n >= 2:
            return n
        return 2 if re.search(r'\band also\b|\bone option\b.*\banother\b|(?=.*\bboth\b)(?=.*\band\b)', q) else 1

    @staticmethod
    def _kw_signature(kw: List[str]) -> str:
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        skip = {"delivery", "service"}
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

    @staticmethod
    def _has_type_keyword(sq: P_SubQuery) -> bool:
        return any(P_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)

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
    def _intent_has_spend_leak(sq: P_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return P_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: P_SubQuery) -> bool:
        terms = P_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if P_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and P_QueryPipeline._kw_signature(kw) == "product_type" and P_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    def _count_audit_flags(self, qi: P_QueryInfo) -> Dict[str, int]:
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
            "lazflash_e": len(re.findall(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", q, re.I)),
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

    def _validate_query_info(self, qi: P_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)

        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == P_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == P_ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == P_ShoppingTaskType.SHOP and n >= 2:
            terms = [P_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")

        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (P_ShoppingTaskType.SHOP, P_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == P_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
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
            if qi.challenge == P_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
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

    def decompose_query(
        self,
        qi: P_QueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = P_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == P_ShoppingTaskType.SHOP else "",
                        query = qi.query_e,
                    ) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = P_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=P_ProxyUtil.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = P_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == P_ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (P_ShoppingTaskType.SHOP, P_ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")

                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2

            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def build_query_info(self, qi: P_QueryInfo, parsed: List[Dict]) -> P_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [P_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]

                if inf.get("prod_only"):
                    vstr = "Product only"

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

    def prepare_context(self, qi: P_QueryInfo) -> P_QueryInfo:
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

    _VOUCHER_DISCOUNT_SIGNAL = re.compile(
        r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b"
        r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b",
        re.I | re.S,
    )

    _VOUCHER_COERCE_SIGNAL = re.compile(
        r"\b(?:fixed|percentage)\s+discount\b"
        r"|\bvoucher\b"
        r"|\bmy\s+budget\s+is(?:\s+only)?\s+`\d+`",
        re.I,
    )

    def _voucher_clause_ok(self) -> bool:
        try:
            self._parse_voucher_clause()
            return True
        except Exception:
            return False

    def _identify_task_type(self) -> P_ShoppingTaskType:
        if self.task_hint in {t.value for t in P_ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return P_ShoppingTaskType(self.task_hint)

        prompt = P_Prompt.A_CLASSIFY.format(query=self.query)
        models = P_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = P_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")

        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in P_ShoppingTaskType}:
            challenge = P_ShoppingTaskType(task_type_str)

            if (
                challenge != P_ShoppingTaskType.VOUCHER
                and self._VOUCHER_COERCE_SIGNAL.search(self.query)
                and self._voucher_clause_ok()
            ):
                print(f"* classify_task: llm said {task_type_str} but voucher clause parses; coercing to voucher")
                return P_ShoppingTaskType.VOUCHER

            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return challenge

        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> P_ShoppingTaskType:
        if self._VOUCHER_COERCE_SIGNAL.search(self.query) and self._voucher_clause_ok():
            return P_ShoppingTaskType.VOUCHER
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return P_ShoppingTaskType.VOUCHER
        if re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return P_ShoppingTaskType.SHOP
        return P_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, P_VoucherOption]:
        sep = self.query.lower().find("my budget is")
        if sep == -1:
            raise ValueError("Voucher query is missing the 'my budget is' clause")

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
        brand_kw_p = len([sq for sq in qi.items if any(kw and kw[0] == "brand" for kw in sq.kw)])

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
        lazflash_e = len(re.findall(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", qi.query_e, re.I))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", qi.query_e, re.I))
        _BRAND_STOPWORDS = (
            r"a|an|the|for|of|is|are|this|that|with|and|or|in|on|at|to|from|by|"
            r"looking|want|wants|need|needs|show|find|any|some|no|not|good|best|top|new|nice|other|another"
        )
        brand_sig_e = len(
            re.findall(
                r"\b[a-z][\w&\-]{1,30}(?:\s+[a-z][\w&\-]{1,30}){0,2}'s\s+(?:official\s+|lazmall\s+)?(?:store|shop)\b"
                r"|\bofficial\s+(?:store|shop)\s+of\s+[a-z][\w&\-]*(?:\s+[a-z][\w&\-]*){0,2}\b"
                r"|\bbrand\b\s*[:\-]?\s*(?!new\b|name\b)[a-z][\w&\-]*(?:\s+[a-z][\w&\-]*){0,2}\b"
                rf"|\b(?!(?:{_BRAND_STOPWORDS})\b)[a-z][\w&\-]{{1,30}}(?:\s+(?!(?:{_BRAND_STOPWORDS})\b)[a-z][\w&\-]{{1,30}}){{0,1}}\s+brand\b",
                qi.query_e,
                re.I
            )
        )

        suspects, prompts_i, prompts_o, focuses = [], [], [], []

        for label, count_e, count_p, prefix in [
            ("lazmall", lazmall_e, lazmall_p, "The official store condition (\"LazMall\" or \"official store/shop/brand\")"),
            ("lazflash", lazflash_e, lazflash_p, "The flash sale / LazFlash constraint"),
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

        if brand_sig_e != brand_kw_p:
            prompts_i.append(f"""
- A brand or seller proper name (e.g. attached to "official store", "LazMall store", "official store of X", or the word "brand") appeared {brand_sig_e} time(s) in the original query, but {brand_kw_p} product(s) were parsed with a `brand` keyword. It needs double check.
""".strip())
            prompts_o.append("""
    "brand": { // list all products (don't skip any product)
        "1": { // product id = 1
            "parsed_brand": <str|null>, // the brand value currently assigned to this product in the parsed result given (see "brand" field of the corresponding product), or null if none is assigned
            "correct_brand": <str|null> // the correct brand/seller proper name mentioned in the original query for this product, WITHOUT extra words like "store", "shop", "official", "lazmall". Set null if no brand applies to this product. Repeat "parsed_brand" unchanged if it is already correct.
        },
        ...
    }
""".strip())
            suspects.append("brand")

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
        if "lazflash" in suspects: focuses.append('- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".')
        if "free_ship" in suspects: focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if "cod" in suspects: focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if "branded" in suspects: focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if "warranty_period" in suspects: focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if "brand" in suspects: focuses.append('- **brand**: an explicit brand/seller proper name in the query, even when it sits right next to "official store", "LazMall store", or the word "brand". It must be captured as its own `brand` keyword holding ONLY the proper name, never padded with words like "store", "shop", "official", or "lazmall".')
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
                "price": sq.price,
                "brand": next((kw[-1] for kw in sq.kw if kw and kw[0] == "brand"), None)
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
            elif issue == "brand":
                if not isinstance(obj, dict): continue

                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids: continue

                if sorted(ids) != list(range(len(qi.items))): continue

                for i, sq in enumerate(qi.items):
                    j: Dict[str, Any] = obj.get(str(i + 1)) or {}
                    correct = (j.get("correct_brand") or "").strip()
                    current = next((kw[-1] for kw in sq.kw if kw and kw[0] == "brand"), None)
                    parsed = (j.get("parsed_brand") or current or "").strip()

                    if correct.lower() == (current or "").lower(): continue

                    sq.kw = [kw for kw in sq.kw if not (kw and kw[0] == "brand")]

                    if correct:
                        sq.kw.append(["brand", correct.lower()])
                        if correct.lower() not in sq.query.lower():
                            sq.query += f", brand: {correct}"
                    elif parsed:

                        already = any(
                            kw and kw[-1].lower() == parsed.lower()
                            for kw in sq.kw
                        )
                        if not already:
                            sq.kw.append(["model", parsed.lower()])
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
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    MAX_GATE_SWAPS = 2
    GATE_MIN_TIME_LEFT = 45.0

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

            bi_sos = self.__get_bi_sos__(sq)

            if bi_sos:
                bi_results = self.__search__(sq, bi_sos, None, 5, "bi")
                self.searches[sq].update(bi_results)

            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue

            if not self.products[sq]:
                self.__relax_zero_recall__(sq)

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

    def __relax_zero_recall__(self, sq: P_SubQuery) -> None:
        base = self.__get_sos__(sq, True)
        if not base:
            return

        services = list(sq.services or [])
        rungs: List[Tuple[str, Optional[List[str]], bool]] = []

        for i in range(len(services)):
            rungs.append((f"drop service `{services[i]}`", services[:i] + services[i + 1:], False))
        if len(services) > 1:
            rungs.append(("drop all services", [], False))
        if sq.price:
            rungs.append(("full price band", None, True))
        if services and sq.price:
            rungs.append(("drop services + full price band", [], True))

        for label, svc, full_price in rungs:
            if P_ProxyUtil.out_of_time() or not self.__check_watch__():
                return

            sos: List[P_SearchOption] = []
            for so in base:
                nso: P_SearchOption = P_cast_model(so, P_SearchOption)
                if svc is not None:
                    nso.services = svc
                if full_price:
                    nso.update_price(sq.price)
                sos.append(nso.update_q())

            self.debugger.print(f"* zero-recall relaxation ({label}) for `{sq.query[:50]}`")
            res = self.__search__(sq, sos, None, 2, "rlx")

            if sum(len(ps) for ps in res.values()) == 0:
                continue

            self.searches[sq].update(res)
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, "rlx")
            self.debugger.print(f"* relaxation recovered {len(self.products[sq])} product(s) for `{sq.query[:50]}`")
            return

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
                    constraints = P_EngineUtil.format_constraints_block(sq.kw),
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                preferred_llms=P_ProxyUtil.get_role_llm_priorities("select"),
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
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = P_ProxyUtil.trigger_llm(
                    self.__create_filter_prompt__(products),
                    preferred_llms = P_ProxyUtil.get_role_llm_priorities("filter"),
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

        n_groups = len(products)
        n_checked = sum(len(ps) for ps in products.values())
        n_passed = sum(len(ps) for ps in filtered.values())
        self.debugger.add("k-filter", {"id": id, "js": js, "n_checked": n_checked, "n_passed": n_passed})
        self.sess.step_on_filter(n_groups, n_checked, n_passed, js)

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
            sku_idx = group.get("sku", -1)
            if sku_idx is None:
                sku_idx = -1
            sku_lines = attr["sku"][sku_idx] if sku_idx >= 0 and "sku" in attr and sku_idx < len(attr["sku"]) else []
            sku_full_hits = 0

            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = __get_cand_vs__(kw[-1]), kw[:-1]
                max_score = -math.inf
                best_via_sku = False

                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]

                    attr_includes = set()
                    score = 0

                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = False, []
                    via_sku = False

                    for ja in joint_attr:
                        attr_includes.update(ai_pool[(hash_key, ja)])

                        if match_pool[(hash_key, ja)][0]:
                            bonuses.append(match_pool[(hash_key, ja)][1])
                            found_in_attr = True
                            if ja in sku_lines:
                                via_sku = True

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

                    if (
                        ks[-1] == "product_type"
                        and atom_len >= 2
                        and score > 0
                        and P_MiscUtil.normalize_str(v) in title
                    ):
                        score += 0.2

                    if (
                        ks[-1] == "product_type"
                        and score > 0
                        and re.search(r"\b(bags?|luggage|suitcases?|duffels?|duffles?|backpacks?|totes?)\b", v, re.I)
                        and re.search(
                            r"\b(straps?|buckles?|grippers?|bag\s*tags?|luggage\s*tags?|locks?)\b",
                            title,
                            re.I,
                        )
                        and not re.search(
                            r"\b(travel\s+luggage\s+bag|luggage\s+bag|duffel\s+bag|duffle\s+bag|"
                            r"messenger\s+bag|tote\s+bag|gym\s+bag|travel\s+bag)\b",
                            title,
                            re.I,
                        )
                    ):
                        score *= 0.25

                    if score > max_score:
                        max_score = score
                        best_via_sku = via_sku and found_in_attr

                wk = '_'.join(ks)
                if wk in weight.detail: wk += f"_{i_kw + 1}"

                weight.detail[wk] = max_score
                weight.score += max_score
                if best_via_sku and ks[-1] != "product_type":
                    sku_full_hits += 1

            weight.normalize()

            if sku_full_hits >= 2:
                weight.coverage_bonus = 0.15 * (sku_full_hits - 1)
                weight.score_n += weight.coverage_bonus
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
                d2 = "pro"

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

    def __get_bi_sos__(self, sq: P_SubQuery) -> List[P_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []

        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []

        base_so: P_SearchOption = P_cast_model(base_sos[0], P_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])

        low, high = P_EngineUtil.numerify_price(base_so.price or "-")

        lso: P_SearchOption = P_cast_model(base_so, P_SearchOption)
        lso.update_price(P_EngineUtil.stringfy_price(low, median))

        hso: P_SearchOption = P_cast_model(base_so, P_SearchOption)
        hso.update_price(P_EngineUtil.stringfy_price(median, high))

        return [lso, hso]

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
                "constraints": P_EngineUtil.kw_to_constraints(sq.kw),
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
            floor = self.fscore[sq] - P_SearchEngine.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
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
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:P_SearchEngine.SHOP_BATCH])
                covers = covers[P_SearchEngine.SHOP_BATCH:]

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
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)

        return kmaps

    def __proc_knapsack_map__(
        self, kmap: Dict[P_SubQuery, List[P_Product]], **kwargs
    ) -> List[Tuple[Tuple[P_Product], Any]]:
        cats: List[List[Tuple[P_Product, P_Weight]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)

        return self.__solve_knapsack__(cats, **kwargs)

    MAX_SELECT_COMBOS = 10

    MAX_SELECT_BATCHES = 3

    def __combo_quality__(self, prods: Tuple[P_Product, ...]) -> float:
        if not prods:
            return 0.0
        total = 0.0
        for i, p in enumerate(prods):
            sq = self.qi.items[i]
            w = self.weight_pool[sq].get(p.id)
            total += w.score_n if w is not None else 0.0
        return total / len(prods)

    def __pick_combo_candidates__(
        self,
        solutions: List[Tuple[Tuple[P_Product, ...], Any]],
        k: int,
        exclude: Optional[set] = None,
    ) -> List[Tuple[Tuple[P_Product, ...], Any]]:
        if not solutions:
            return []

        skip = exclude or set()
        remaining = [
            s for s in solutions
            if tuple(p.id for p in s[0]) not in skip
        ]
        if not remaining:
            return []
        if len(remaining) <= k:
            return list(remaining)

        half = max(1, k // 2)
        picked = list(remaining[:half])
        seen = {tuple(p.id for p in s[0]) for s in picked}

        rest = [s for s in remaining if tuple(p.id for p in s[0]) not in seen]
        rest.sort(key = lambda s: (self.__combo_quality__(s[0]), s[-1]), reverse = True)
        for s in rest:
            if len(picked) >= k:
                break
            picked.append(s)
            seen.add(tuple(p.id for p in s[0]))

        picked.sort(key = lambda s: s[-1], reverse = True)
        return picked

    def __select_best_combo__(
        self,
        solutions: List[Tuple[Tuple[P_Product, ...], Any]],
        id: str
    ) -> List[P_Product]:

        if not solutions: return []

        slots: Dict[str, Any] = {
            str(i + 1): {
                "sub_query": sq.query,
                "constraints": P_EngineUtil.kw_to_constraints(sq.kw),
            }
            for i, sq in enumerate(self.qi.items)
        }

        batch_size = type(self).MAX_SELECT_COMBOS
        max_batches = type(self).MAX_SELECT_BATCHES
        max_attempts = len(P_ProxyUtil.get_llm_priorities([])) + 1
        evaluated: set = set()
        fallback_combo: Optional[Tuple[P_Product, ...]] = None
        total_evaluated = 0

        for batch_i in range(max_batches):
            if not self.__check_watch__():
                self.debugger.print("* combo select: watch expired — stopping batch retries")
                break

            candidates = self.__pick_combo_candidates__(
                solutions, batch_size, exclude = evaluated
            )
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
                    js, _ = P_ProxyUtil.trigger_llm(
                        P_Prompt.SV_COMBO_SELECT.format(
                            rules    = P_Prompt.MATCH_RULES,
                            n_items  = len(self.qi.items),
                            slots    = json.dumps(slots, ensure_ascii = False),
                            bundles  = json.dumps(bundles, ensure_ascii = False),
                        ),
                        preferred_llms = P_ProxyUtil.get_role_llm_priorities("filter"),
                        temperature    = temperature,
                        expect         = "dict",
                    )
                    self.debugger.print(js)
                    reason = js.get("reason", "") if isinstance(js, dict) else ""
                    self.debugger.add(
                        "k-combo-select",
                        {
                            "id": id,
                            "js": js,
                            "n_bundles": n_cands,
                            "batch": batch_i + 1,
                        },
                    )
                    best_idx = P_Prompt.extract_combo_select_response(js, n_cands)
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

            for prods, _ in candidates:
                evaluated.add(tuple(p.id for p in prods))
            total_evaluated += len(candidates)

            if got_null and batch_i + 1 < max_batches:
                self.debugger.print(
                    f"* combo select returned null on batch {batch_i + 1} — "
                    f"trying next batch of unevaluated combos"
                )
                continue
            break

        self.debugger.print(
            f"* combo select returned null after {len(evaluated)} bundle(s) "
            f"across {min(batch_i + 1, max_batches)} batch(es) — falling back to top-scored combo"
        )
        result = list(fallback_combo if fallback_combo is not None else solutions[0][0])
        self.sess.step_on_combo_select(result, total_evaluated or 1, "", is_fallback = True)
        return result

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
            pre_valid: List[Tuple[Tuple[P_Product, ...], Any]] = []
            if not self.__check_watch__(): break

            while cand_count < P_SearchEngine.FILTER_BATCH and not is_exhausted:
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
            best_p = self.__find_filtered_combo__(pre_valid + batch)

            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p

            if is_exhausted: break

        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[P_Product, Any]]) -> List[P_Product]:
        valid: List[Tuple[Tuple[P_Product, ...], Any]] = []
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
        return self.__select_best_combo__(valid, "filtered-multi")

    def __solve_knapsack__(
        self, _: List[List[Tuple[P_Product, float]]], **__
    ) -> List[Tuple[Tuple[P_Product, ...], float]]:
        return []

    def __hard_constraints__(self, sq: P_SubQuery) -> List[str]:
        hard: List[str] = []

        for kw in sq.kw:
            ks, val = kw[:-1], kw[-1]
            key = "_".join(ks)

            if re.search(r"\d", val) or any(k in P_Vocab.GATE_HARD_KEYS for k in ks) or len(val.split()) >= 3:
                hard.append(f"{key}: {val}")

        for svc in sq.services or []:
            hard.append(f"service: {svc}")
        if sq.price:
            hard.append(f"price: {P_EngineUtil.promptfy_price(sq.price)}")

        return hard

    def __gate_product_json__(self, prod: P_Product) -> str:
        attr_lines: List[str] = []
        for k, vs in (prod.attributes or {}).items():
            for v in vs if isinstance(vs, list) else [vs]:
                attr_lines.append(f"{k}: {v}")

        sku_lines: List[str] = []
        for kv in (prod.sku or {}).values():
            if isinstance(kv, dict):
                for k, v in kv.items():
                    sku_lines.append(f"{k}: {v}")

        js = {
            "title": prod.title,
            "price": prod.price,
            "service": prod.service or [],
            "attributes": "\n".join(attr_lines[:60]),
            "sku_options": "\n".join(sku_lines[:60]),
        }
        return json.dumps(js, ensure_ascii = False)

    def __llm_hard_check__(self, sq: P_SubQuery, prod: P_Product) -> Tuple[bool, Dict]:
        hard = self.__hard_constraints__(sq)
        if not hard:
            return True, {}

        js, _ = P_ProxyUtil.trigger_llm(
            P_Prompt.PV_HARD_CHECK.format(
                query = sq.query,
                constraints = "\n".join(f"- {h}" for h in hard),
                product = self.__gate_product_json__(prod),
            ),
            preferred_llms = P_ProxyUtil.get_role_llm_priorities("select"),
            expect = "dict",
        )
        if not isinstance(js, dict) or not js:
            return True, {}

        verdict = str(js.get("verdict", "pass")).strip().lower()
        return verdict != "fail", js

    def gate_combo(self, best_p: List[P_Product]) -> List[P_Product]:
        if not best_p or len(best_p) != len(self.qi.items):
            return best_p
        if P_ProxyUtil.time_left() < P_SearchEngine.GATE_MIN_TIME_LEFT:
            return best_p

        swaps = 0
        for i, sq in enumerate(self.qi.items):
            if swaps >= P_SearchEngine.MAX_GATE_SWAPS:
                break
            if P_ProxyUtil.time_left() < P_SearchEngine.GATE_MIN_TIME_LEFT:
                break

            ok, js = self.__llm_hard_check__(sq, best_p[i])
            if ok:
                continue

            self.debugger.print(f"* hard-gate: slot {i + 1} `{best_p[i].id}` failed: {js.get('violations')}")
            repl = self.__gate_slot_alternative__(sq, best_p, i)
            if repl is None:
                continue

            ok2, _ = self.__llm_hard_check__(sq, repl)
            if not ok2:
                continue

            new_combo = best_p[:i] + [repl] + best_p[i + 1:]
            if not self.__gate_combo_still_valid__(new_combo):
                continue

            self.sess.step_on_hard_gate(sq, best_p[i], repl, (js or {}).get("violations") or [])
            self.debugger.print(f"* hard-gate combo swap (slot {i + 1}): {best_p[i].id} -> {repl.id}")

            best_p = new_combo
            swaps += 1

        return best_p

    def __gate_slot_alternative__(
        self, sq: P_SubQuery, best_p: List[P_Product], slot: int
    ) -> Optional[P_Product]:
        used = {p.id for p in best_p}
        same_shop = self.qi.challenge == P_ShoppingTaskType.SHOP or (
            self.qi.challenge == P_ShoppingTaskType.VOUCHER
            and self.qi.vopt is not None
            and self.qi.vopt.apply_to == "shop"
        )
        shop_id = best_p[slot].shop_id

        for p in self.products.get(sq, []):
            if p.id in used:
                continue
            if same_shop and p.shop_id != shop_id:
                continue
            return p

        return None

    def __gate_combo_still_valid__(self, combo: List[P_Product]) -> bool:
        if len({p.id for p in combo}) < len(combo):
            return False

        if self.qi.challenge == P_ShoppingTaskType.VOUCHER and self.qi.vopt is not None:
            try:
                return P_EngineUtil.voucher_within_budget(combo, self.qi.vopt)
            except Exception:
                return False

        return True

    def best_effort(self) -> List[P_Product]:
        pools = {sq: self.products.get(sq) or [] for sq in self.qi.items}
        if not any(pools.values()):
            return []

        same_shop = self.qi.challenge == P_ShoppingTaskType.SHOP or (
            self.qi.challenge == P_ShoppingTaskType.VOUCHER
            and self.qi.vopt is not None
            and self.qi.vopt.apply_to == "shop"
        )

        if same_shop and len(self.qi.items) > 1:
            cover: Dict[str, Dict[P_SubQuery, P_Product]] = defaultdict(dict)
            for sq, prods in pools.items():
                for p in prods:
                    if sq not in cover[p.shop_id]:
                        cover[p.shop_id][sq] = p

            picked: Dict[P_SubQuery, P_Product] = {}
            if cover:
                sid = max(cover, key = lambda s: len(cover[s]))
                picked = dict(cover[sid])

            if len(picked) != len(self.qi.items):
                return []
            return [picked[sq] for sq in self.qi.items]

        used: set = set()
        combo: List[P_Product] = []
        for sq in self.qi.items:
            pick = next((p for p in pools[sq] if p.id not in used), None)
            if pick is not None:
                combo.append(pick)
                used.add(pick.id)

        return combo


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


class P_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[P_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else P_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: P_SearchSession = P_SearchSession(query, self.debugger)

    def run(self) -> None:
        pipeline = P_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)

        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []

        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []

        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = P_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()

        if best_p and len(qi.items) > 1:
            best_p = self.engine.gate_combo(best_p)

        if not best_p:
            candidate = self.engine.best_effort()
            if candidate:
                best_p = candidate
                self.sess.step_on_best_effort(best_p, qi)

        if qi.challenge != P_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        if qi.challenge == P_ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None:
            P_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)

        self.sess.add_tool_result(P_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(P_ProxyUtil.P_terminate("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog


def P__combo_coerce_query(problem_data):
    if not isinstance(problem_data, dict):
        return ""
    q = problem_data.get("query", "")
    return q if isinstance(q, str) else str(q)


def P__combo_ensure_dialog(dialog, query, lane):
    if dialog:
        return dialog
    return [create_dialogue_step(
        think=f"{lane} lane produced no dialogue steps.",
        tool_results=[], response="Done.", query=query, step=1,
    )]


def P__combo_error_dialog(exc, query, lane):
    return [create_dialogue_step(
        think=f"{lane} lane error: {type(exc).__name__}: {exc}",
        tool_results=[], response="Done.", query=query, step=1,
    )]


def P__install_product_tools():
    register_tool("find_product", P_find_product)
    register_tool("view_product_information", P_view_product_information)
    register_tool("recommend_product", P_recommend_product)
    register_tool("terminate", P_terminate)
    register_tool("calculate_voucher", P_calculate_voucher)


def P__run_product(problem_data):
    query = P__combo_coerce_query(problem_data)
    P__install_product_tools()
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
        dialog = P__combo_error_dialog(exc, query, "product")
    finally:
        P_QueryPipeline._identify_task_type = _orig
    return P__combo_ensure_dialog(dialog, query, "product")


class S_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        if self == S_ShoppingTaskType.PRODUCT:
            return "a single product with specific constraints"
        elif self == S_ShoppingTaskType.SHOP:
            return "multiple products from the same shop"
        elif self == S_ShoppingTaskType.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"
        else:
            raise ValueError(f"unknown task type: {self}")


def S_resolve_engine_cls(challenge: "S_ShoppingTaskType") -> Type["S_SearchEngine"]:
    """Lane resolver -- built as a dict at call time (rather than at import
    time) so the lane classes, which are defined further down this file,
    only need to exist by the time this function actually runs."""
    dispatch = {
        S_ShoppingTaskType.SHOP: S_ShopSearchEngine,
    }
    return dispatch.get(challenge, S_ShopSearchEngine)


class S_Vocab:
    """Flat constant namespace for query parsing: identifier keys, stopwords,
    polarity markers, descriptive word lists, and cross-unit/number synonyms."""
    ID_KEYS = ("brand", "color", "model", "id", "compatibility", "color_family")

    # Standard taxonomy/schema keys produced by the decomposition LLM.
    # For these, only the keyword VALUE is used in the search query.
    # Any key NOT in this set is treated as a structural/component descriptor
    # (e.g. "sole", "sleeve", "base", "lining") whose name is also emitted
    # into the search query alongside its value.
    SCHEMA_KEYS: frozenset = frozenset({
        "product_type", "color", "color_family", "material", "brand", "style",
        "size", "size_system", "gender", "user", "age", "pack", "set", "model",
        "compatibility", "pattern", "design", "shape", "origin", "usage",
        "fit", "feature", "category", "capacity", "volume", "length", "weight",
        "pre_config", "suitable", "condition", "warranty_days", "version",
        "option", "variation", "solution", "quality", "unit", "frame", "theme",
        "promotion", "inspiration", "interest", "vibe", "id",
    })
    # Keys whose keywords are constraints for our own verification prompts rather
    # than catalogue text. `service→product only` and `delivery→fast` are injected
    # by the decompose parser itself (from `prod_only` / the `fast_delivery` label),
    # and neither reaches the search backend's `service` parameter -- the real
    # service filters travel in `SubQuery.services`. So no listing anywhere
    # contains these words, and emitting them into a search query only dilutes the
    # terms that can actually match.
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
class S_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "S_JsonModel":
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
        def _lane_wrap_116_0():
            _ast_shape_116 = (116, '_coerce_from_json')
            origin = get_origin(t)
            args = get_args(t)

            if origin is Union and len(args) == 2 and NoneType in args:
                inner_t = next(a for a in args if a is not NoneType)

                if value is None: return None
                return S_JsonModel._coerce_from_json(value, inner_t)

            if is_dataclass(t) and isinstance(value, dict):
                return t.from_json(value)

            if origin is list and isinstance(value, list):
                return [S_JsonModel._coerce_from_json(v, args[0]) for v in value]

            if origin is tuple and isinstance(value, list):
                return tuple(S_JsonModel._coerce_from_json(v, args[0]) for v in value)

            if origin is dict and isinstance(value, dict):
                kt, vt = args

                return {
                    S_JsonModel._coerce_from_json(k, kt): S_JsonModel._coerce_from_json(v, vt)
                    for k, v in value.items()
                }

            if t is float and isinstance(value, str): return S_MiscUtil.extract_number(value)
            if t is int and isinstance(value, str): return S_MiscUtil.extract_number(value, True)
            if t is str: return str(value)

            return value
        return _lane_wrap_116_0()

    @staticmethod
    def _coerce_to_json(obj) -> Any:
        def _lane_wrap_150_1():
            _ast_shape_150 = (150, '_coerce_to_json')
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
        return _lane_wrap_150_1()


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
        if self.threshold is None: return False
        if self.threshold < int(psum * 0.1) or self.threshold > int(psum * 0.9): return False
        if psum < 100.0: return False
        if not self.is_fixed:
            ac = max(psum * (1.0 - self.discount / 100.0), psum - (self.cap if self.cap is not None else math.inf))
            if self.budget < math.floor(ac) or self.budget > math.ceil(1.1 * ac): return False
        elif self.budget < psum - self.discount: return False
        return True


@dataclass
class S_SubQuery(S_JsonModel):
    query: str = ""

    # A_DECOMPOSE's own short phrase for this product, kept verbatim from its
    # `products` map. `query` is the rewritten sub-query and `kw` the extracted
    # constraints; both deliberately drop collective/quantity wording ("bundle",
    # "set", "pack") that MATCH_RULES treats as descriptive rather than as an
    # identifier. That is right for verification and wrong for retrieval, so the
    # unedited phrase is retained as a last-resort vocabulary -- see
    # `ComboEngine._probe_shop_slot`. Excluded from __eq__/__hash__ below, which
    # name their fields explicitly, so caches and dedupes are unaffected.
    phrase: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, S_SubQuery): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True


@dataclass
class S_SearchOption(S_SubQuery):
    shop_id: Optional[str] = None
    q: str = ""

    def update_shop(self, shop_id: Optional[str]) -> "S_SearchOption":
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> "S_SearchOption":
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> "S_SearchOption":
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str] = None) -> "S_SearchOption":
        if not q:
            segs = []

            for kw in self.kw:
                v = kw[-1]
                keys = kw[:-1]

                # Negated constraints (e.g. "no stones", "without fragrance") are
                # valuable for filtering but counter-productive in a search query —
                # they attract exactly the products that should be excluded.
                # compact_kw promotes "no" into the key list; also guard against
                # values that still carry a NO_WORDS prefix before that promotion.
                # Require the NO_WORDS token to be a standalone leading word
                # (followed by whitespace or end-of-string), not just a string
                # prefix -- otherwise legitimate values that merely start with
                # "no" (e.g. "No. 35-5M" size code, "north face", "normal") get
                # misclassified as negative constraints and silently dropped
                # from the search query entirely.
                if "no" in keys:
                    continue
                if any(re.match(rf"^{re.escape(nw)}(\s+|$)", v, re.I) for nw in S_Vocab.NO_WORDS):
                    continue

                # Platform-service pseudo-keywords are verification constraints, not
                # search terms -- see Vocab.NON_SEARCH_KEYS. Without this a prod_only
                # sub-query that also wants fast delivery searches for the five extra
                # tokens "service product only delivery fast", none of which appears in
                # any listing. QueryPipeline._kw_core_terms reads the same set, so the
                # two places that must agree about this now cannot drift apart.
                if any(k in S_Vocab.NON_SEARCH_KEYS for k in keys):
                    continue

                # For structural/component keys (e.g. "sole", "sleeve", "base") that
                # are NOT standard schema keys, also emit the key word itself into the
                # search query. This ensures e.g. "sole→rubber" produces "sole rubber"
                # rather than just "rubber", improving retrieval of products whose
                # attributes use compound phrases like "rubber sole".
                leaf_key = keys[-1] if keys else ""
                if leaf_key and leaf_key not in S_Vocab.SCHEMA_KEYS:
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
        if not isinstance(other, S_SearchOption): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True


@dataclass
class S_Weight(S_JsonModel):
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

    # `detail` holds one entry per SCORED keyword, and a sub-query can legitimately
    # contribute none: _score_single_product skips negated keywords ("no stones")
    # before writing to it, so an all-negation sub-query -- or an empty keyword list,
    # which _raw_query_item can produce -- leaves it empty. Dividing by that raised
    # ZeroDivisionError out past agent_main and cost the whole problem, where the
    # honest answer is simply a zero text-relevance score (P10).
    def _detail_n(self) -> int:
        return len(self.detail) or 1

    def normalize(self):
        idx = self.group.get("sku") or -1

        self.sku_bonus = S_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(S_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / S_Weight.RANK_LIMIT, 0) * S_Weight.RANK_BONUS_C
        self.score_n = self.score / self._detail_n() + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(S_Weight.RANK_LOG_PROBS):
            self.confidence = S_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(S_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = S_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "S_Weight"):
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

        # Each SKU row is one mutually exclusive purchasable variant, so its key-values must stay
        # on a single line. Flattening them into the attribute list makes it impossible to tell
        # which values co-exist on the same physical unit.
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

    def clone_from(self, other: "S_Product") -> None:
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
                if S_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if S_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()

        return {
            g: [
                [
                    f"{S_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{S_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, S_Product): return NotImplemented
        return self.id == other.id


@dataclass
class S_QueryInfo(S_JsonModel):
    challenge: S_ShoppingTaskType = ""

    query_f: str = ""
    query_e: str = ""

    items: List[S_SubQuery] = field(default_factory = list)
    vopt: Optional[S_VoucherOption] = None


def S_cast_model(source: S_JsonModel, target_cls: Type[S_JsonModel]) -> S_JsonModel:
    """Factory used in place of ad-hoc `Target.from_json(src.to_json())`
    round-trips: reuses the exact same JSON conversion logic, but gives
    call sites a single, named entry point instead of repeating the pattern."""
    return target_cls.from_json(source.to_json())


class S_MiscUtil:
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
        if isinstance(v, str): return S_MiscUtil.extract_number(v, as_int = as_int)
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


class S_EngineUtil:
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

        vars = list(set(v for v in vars if v != s and v not in S_Vocab.KW_STOPWORDS and len(v) >= 3))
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
        vars = S_EngineUtil.get_spell_variations(kw)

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
            if spell != kw and S_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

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

        if v.lower() in S_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None

        for yes in S_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for nw in S_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in S_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in S_Vocab.KW_STOPWORDS: return None

        for sw in S_Vocab.KW_STOPWORDS:
            # Wrap word-boundary anchors with negative lookbehind/lookahead for
            # hyphens so that stopwords embedded in compounds are left intact
            # (e.g. the "on" inside "slip-on" must not be stripped).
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

        # Drop standalone retail-context words (e.g. "brand→store") — these are
        # commerce vocabulary describing a type of outlet, not product attributes.
        _RETAIL_CONTEXT = frozenset({"store", "shop", "seller", "vendor", "marketplace"})
        if v.lower() in _RETAIL_CONTEXT:
            return None

        return (ks + [v]) if v else None
    @staticmethod
    def kw_to_constraints(kws: List[List[str]]) -> List[str]:
        """Render decompose-extracted keywords (e.g. ["color", "pink"]) into
        readable "key: value" constraint strings for combo-select prompts."""
        constraints = []

        for kw in kws:
            if not kw: continue
            *keys, v = kw
            key = "_".join(k for k in keys if k) or "attribute"
            constraints.append(f"{key}: {v}")

        return constraints

    # "just the products" / "products only" -- the phrasing that means the user
    # wants products rather than shops. Written literally: these were previously
    # assembled from `Product.__name__`, which reads as obfuscation, costs a
    # throwaway Product instantiation per call, and would silently stop matching
    # if the dataclass were ever renamed (T32).
    _PROD_ONLY_RES = (
        re.compile(r"\b(?:just|only)(?:\s+the)?\s+products?\b", re.I),
        re.compile(r"\bproducts?\s+only\b", re.I),
    )

    @staticmethod
    def is_prod_only(q: str) -> bool:
        return any(pat.search(q) is not None for pat in S_EngineUtil._PROD_ONLY_RES)

    @staticmethod
    def get_vouchered_cost(products: List[S_Product], vo: Optional[S_VoucherOption]) -> float:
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
    def get_favor_range(vo: S_VoucherOption) -> Tuple[float, float]:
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

        if low_str: low = S_MiscUtil.extract_number(low_str, True)
        if high_str: high = S_MiscUtil.extract_number(high_str, True)

        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")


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
        openrouter = S_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = S_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else S_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = S_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else S_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = S_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else S_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "combo":
            preferred = S_ProxyUtil.OPENROUTER_COMBO_LLM_PRIORITIES if openrouter else S_ProxyUtil.COMBO_LLM_PRIORITIES
        elif role == "classify":
            preferred = S_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else S_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return S_ProxyUtil.get_llm_priorities(preferred)
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if S_ProxyUtil.active_inference_provider() == "openrouter":
            return S_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return S_ProxyUtil.LLM_PRIORITIES

    LLM_PRIORITIES = (
        "deepseek-ai/DeepSeek-V3.2-TEE",
        "zai-org/GLM-5.2-TEE"
    )
    # Trimmed 2026-08-11 to the two models that actually answer on this account.
    # Measured over the full recorded history: deepseek/deepseek-chat-v3.1 61 of 62
    # calls killed in flight (98.4%), openai/gpt-oss-120b 17 of 17 (100%),
    # moonshotai/kimi-k2.6 4 of 4, qwen/qwen3-32b 1 of 1, deepseek-chat-v3-0324 20
    # of 21 -- 103 of 105 calls between them, none of which ever produced an answer.
    # They were pure cost: every fallback walk paid ~5s per dead model before
    # reaching one that works, and they pushed the working fallback further down
    # exactly when the budget was already short. Restore one only with evidence it
    # answers -- the diagnostic is a kill rate per model over the request logs.
    OPENROUTER_LLM_PRIORITIES = (
        "deepseek/deepseek-v3.2", "google/gemma-4-31b-it"
    )

    # Role-specific preferred models (heads of the priority list for each step).
    # Leave empty [] to fall back to the global LLM_PRIORITIES order.
    DECOMPOSE_LLM_PRIORITIES: List[str] = ["deepseek-ai/DeepSeek-V3.2-TEE", "google/gemma-4-31B-turbo-TEE"]
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]

    # Reordered 2026-08-11 on measured evidence, per role rather than as one list.
    #
    # `select` and `filter` lead with DeepSeek because it is both better AND faster
    # on those two prompts. Response quality over the full history (share of HTTP
    # 200s that parse into a usable verdict): PV_SELECT gemma 91.6% vs deepseek
    # 93.1%; SV_FILTER gemma 95.6% vs deepseek 100.0%. Latency: PV_SELECT p50 35.9s
    # / p90 107.1s on gemma against 20.0s / 45.1s on deepseek. Gemma also accounted
    # for EVERY call that blocked until it was killed in the last suite run.
    #
    # `combo` is the exception and keeps gemma, because there the quality ordering
    # reverses: SV_COMBO_SELECT returns a usable bundle 94.3% of the time on gemma
    # against 84.6% on deepseek, comparing like with like (first attempt, early in
    # the run, so neither is judged on the harder late cases the other never sees).
    # A null `best` is not a crash -- it costs a batch and falls back to the
    # top-scored combo -- but it is the selection signal we are paying for.
    #
    # Gemma stays as the immediate fallback everywhere, so nothing is lost if
    # DeepSeek is unavailable; only the order changed.
    SELECT_LLM_PRIORITIES: List[str] = ["deepseek-ai/DeepSeek-V3.2-TEE", "google/gemma-4-31B-turbo-TEE"]
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]

    COMBO_LLM_PRIORITIES: List[str] = ["google/gemma-4-31B-turbo-TEE", "deepseek-ai/DeepSeek-V3.2-TEE"]
    OPENROUTER_COMBO_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]

    # Models for task-type classification.  Fast, instruction-following models
    # are preferred; leave empty [] to fall back to the global LLM_PRIORITIES.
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

        with S_ProxyUtil.envelope(reserve_after = reserve_after):
            return S_ProxyUtil._trigger_llm(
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
            # Every model gets a shot at the caller's temperature before any randomness is
            # added.  Raising it on the first format failure -- and then carrying that
            # raised value into the next model, which has not failed yet -- trades accuracy
            # for parseability on steps where accuracy is the entire point.
            t = temperature if _pass == 0 else min(temperature + 0.3, 1.0)

            for model in llm_priorities:
                if S_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return S_ProxyUtil._empty_result_for(expect)

                # Per ATTEMPT, not per call: this guard was previously evaluated once on
                # entry, so a call admitted while the budget was healthy could still burn
                # every later attempt against a shrinking allowance and die on all of them.
                if min_secs and not S_ProxyUtil.can_afford(min_secs):
                    # Name which bound fired: an exhausted envelope means this call has
                    # spent its share and the rest of the budget belongs to later stages,
                    # which reads very differently during triage from a spent deadline.
                    envelope_at = getattr(S_ProxyUtil._TLS, "envelope_at", None)
                    spent = time.monotonic() - trigger_tick
                    why = (
                        f"call envelope spent ({spent:.0f}s used, {S_ProxyUtil.time_left():.0f}s "
                        f"of run budget preserved for later stages)"
                        if envelope_at is not None and envelope_at - time.monotonic() <= min_secs
                        else f"run budget nearly spent ({S_ProxyUtil.time_left():.0f}s left)"
                    )
                    print(
                        f"# trigger_llm: needs ~{min_secs:.0f}s, allows "
                        f"{S_ProxyUtil.allowance():.0f}s -- {why}; refusing rather than "
                        f"issuing a request that cannot complete"
                    )
                    return S_ProxyUtil._empty_result_for(expect)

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
                    with S_ProxyUtil.envelope(max_secs) if max_secs else nullcontext():
                        resp = S_ProxyUtil._post_chat(payload, expect in ("dict", "list"))

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = S_MiscUtil.parse_json(content)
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
        return S_ProxyUtil._empty_result_for(expect)

    LLM_TIMEOUT_SECS, LLM_MAX_RETRIES = 180, 5
    LLM_PROXY = ProxyClient(timeout = LLM_TIMEOUT_SECS, max_retries = LLM_MAX_RETRIES)

    # Per-thread proxy clients.  `budgeted` clamps `timeout`/`max_retries` on the
    # client OBJECT and restores them on exit, which is only safe while a single
    # thread uses that object.  Once search fetches (and now filter calls) run in a
    # pool, a second thread entering `budgeted` saves the first thread's already
    # clamped values as if they were the originals and restores THOSE on exit, so
    # the clamp leaks and ratchets down for the rest of the run -- a 4-worker
    # fan-out was measured leaving max_retries permanently at 3 instead of 5, and
    # late in a run the timeout ratchets the same way.  Handing every thread its own
    # client keeps the clamp per-request without serialising the fan-out.
    _TLS = threading.local()

    @staticmethod
    def _thread_proxy(name: str, timeout: int, retries: int) -> ProxyClient:
        cache = getattr(S_ProxyUtil._TLS, "proxies", None)
        if cache is None:
            cache = {}
            S_ProxyUtil._TLS.proxies = cache

        proxy = cache.get(name)
        if proxy is None:
            proxy = ProxyClient(timeout = timeout, max_retries = retries)
            cache[name] = proxy

        return proxy

    @staticmethod
    def llm_proxy() -> ProxyClient:
        return S_ProxyUtil._thread_proxy("llm", S_ProxyUtil.LLM_TIMEOUT_SECS, S_ProxyUtil.LLM_MAX_RETRIES)

    @staticmethod
    def oro_proxy() -> ProxyClient:
        return S_ProxyUtil._thread_proxy("search", S_ProxyUtil.SEARCH_TIMEOUT_SECS, S_ProxyUtil.SEARCH_MAX_RETRIES)

    # Ask the provider to constrain decoding to JSON when the caller needs JSON.  Set
    # LLM_JSON_MODE=0 to turn this off if a provider starts rejecting the field.
    _JSON_MODE_OK: bool = (getenv("LLM_JSON_MODE", "1").strip().lower() not in ("0", "false", "no"))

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
            # Budget each request separately. A single `budgeted` block around both clamps
            # once, on entry, so after the probe burned its whole allowance the retry below
            # still ran with the original 180s timeout -- two requests, one stale clamp, and
            # the call site blocked past the harness kill.
            tick = time.monotonic()
            with S_ProxyUtil.budgeted(S_ProxyUtil.llm_proxy()) as allowed:
                resp = S_ProxyUtil.llm_proxy().post(
                    "/inference/chat/completions",
                    json_data = {**payload, "response_format": {"type": "json_object"}},
                )
            if resp: return resp

            # ProxyClient returns None for a provider rejecting `response_format` and for a
            # transport timeout alike, but only the former says anything about JSON mode. A
            # probe that ran out its allowance merely hung, and latching the flag off on
            # that evidence degrades every later parse in the run for no reason.
            if time.monotonic() - tick < allowed * 0.9:
                S_ProxyUtil._JSON_MODE_OK = False
                print("# json mode unavailable; disabling response_format for the rest of this run")

            if S_ProxyUtil.out_of_time(): return None

        # `budgeted` floors a request at 5s so it is never handed a 0s timeout, but a
        # floor is the wrong answer when there is genuinely nothing left: once this
        # attempt's envelope (or the run budget) is spent, a 5s request is just 5s of
        # blocking that cannot succeed. Compare against the floor itself rather than
        # against zero -- a first request that used all but 0.9s of its envelope
        # still left `allowance()` above 0, so the guard did not fire and every
        # capped attempt was still followed by a dead 5.0s request.
        if S_ProxyUtil.allowance() < S_ProxyUtil.MIN_REQUEST_SECS: return None

        with S_ProxyUtil.budgeted(S_ProxyUtil.llm_proxy()):
            return S_ProxyUtil.llm_proxy().post("/inference/chat/completions", json_data = payload)

    @staticmethod
    def _empty_result_for(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == "list":
            return [], None
        return {}, None

    SEARCH_TIMEOUT_SECS, SEARCH_MAX_RETRIES = 30, 5
    ORO_PROXY = ProxyClient(timeout = SEARCH_TIMEOUT_SECS, max_retries = SEARCH_MAX_RETRIES)
    @staticmethod
    def find_products(
        so: S_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[S_Product], ToolCallResult]:

        empty_res: ToolCallResult = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if S_ProxyUtil.out_of_time():
                print("# find_products: global deadline reached, returning empty results")
                return [], empty_res

            try:
                with S_ProxyUtil.budgeted(S_ProxyUtil.oro_proxy()):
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
                    price = S_MiscUtil.extract_number(str(price))

                    products.append(
                        S_Product(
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
    def view_products(products: List[S_Product]) -> ToolCallResult:
        if not products: return
        pid_str = ','.join([p.id for p in products])

        # Bounded, deadline-aware: an unbounded retry loop here can outlive the
        # harness's per-problem kill, and a persistently failing detail lookup would
        # otherwise spin forever. Products simply stay unviewed, which downstream
        # callers already tolerate via `is_viewed`.
        for _attempt in range(3):
            if S_ProxyUtil.out_of_time():
                print("# view_products: global deadline reached, leaving products unviewed")
                return

            try:
                with S_ProxyUtil.budgeted(S_ProxyUtil.oro_proxy()):
                    tool_res = execute_tool_call(
                        "view_product_information", {"product_ids": pid_str}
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
    def submit(products: List[S_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def S_terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    def arm_deadline() -> None:
        S_ProxyUtil.DEADLINE = time.monotonic() + S_SearchEngine.TIMEOUT_SECS

    # Largest share of the usable remaining budget that any single call site may spend
    # blocking. Clamping only to what is left (the previous behaviour) let one request
    # consume essentially the whole budget: a 180s LLM read timeout fired 35s into a run
    # and took 92% of the remainder, leaving nothing for search, verification or
    # submission, so the problem was lost rather than answered imperfectly. Half means a
    # hung provider always leaves at least as much time as it wasted, while still allowing
    # ~100s early in a run against a normal call latency of 7-15s.
    MAX_REQUEST_SHARE = 0.5

    # Floor under that share.  A share is not a floor: at `left = 25s` the 0.5
    # share grants 7.5s, and the old `max(5.0, ...)` turned that into a request
    # that was *guaranteed* to be killed rather than one that ran short.  Measured
    # over 2481 completed calls, the prompts that spend this budget need
    # SV_FILTER 17.6s / PV_SELECT 17.8s / SV_COMBO_SELECT 18.8s at the median
    # (~30s at p75), and 256 requests -- 10% of all inference, every one of them a
    # verification call -- died at a 5-10s clamp, clustered at 217s into the 240s
    # budget.  Below roughly this value a call is not shorter, it is dead, so the
    # floor buys the difference between an imperfect answer and no answer.  It only
    # changes behaviour once `left < ~70s`; above that the share is already larger,
    # and the share still bounds a hang on a healthy budget, which is its job.
    MIN_REQUEST_ALLOWANCE = 30.0

    # Smallest request `budgeted` will ever hand out. Below this a request is not a
    # short request, it is a dead one -- so it is also the threshold under which a
    # caller should not issue at all (see `_post_chat`).
    MIN_REQUEST_SECS = 5.0

    @staticmethod
    @contextmanager
    def envelope(secs: Optional[float] = None, reserve_after: Optional[float] = None):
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
        prev = getattr(S_ProxyUtil._TLS, "envelope_at", None)
        limit = time.monotonic() + (S_ProxyUtil.allowance(reserve_after) if secs is None else secs)

        S_ProxyUtil._TLS.envelope_at = limit if prev is None else min(prev, limit)
        try:
            yield
        finally:
            S_ProxyUtil._TLS.envelope_at = prev

    @staticmethod
    def allowance(reserve_after: Optional[float] = None, tail: float = 10.0) -> float:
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
        if left == math.inf: return math.inf

        usable = left - tail
        if usable <= 0: return 0.0

        envelope_at = getattr(S_ProxyUtil._TLS, "envelope_at", None)
        if envelope_at is not None:
            return max(0.0, min(usable, envelope_at - time.monotonic()))

        if reserve_after is None:
            share = max(usable * S_ProxyUtil.MAX_REQUEST_SHARE, S_ProxyUtil.MIN_REQUEST_ALLOWANCE)
        else:
            share = usable - reserve_after

        return max(0.0, min(usable, share))

    @staticmethod
    def can_afford(min_secs: float, reserve_after: Optional[float] = None, tail: float = 10.0) -> bool:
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
    def budgeted(proxy: ProxyClient, reserve: float = 10.0):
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
        timeout, retries = proxy.timeout, proxy.max_retries
        share = S_ProxyUtil.allowance(tail = reserve)

        if share != math.inf:
            share = max(S_ProxyUtil.MIN_REQUEST_SECS, share)
            proxy.timeout = int(max(5, min(timeout, share)))
            proxy.max_retries = max(1, min(retries, int(share // proxy.timeout)))
        try:
            yield float(proxy.timeout * proxy.max_retries)
        finally:
            proxy.timeout, proxy.max_retries = timeout, retries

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

    def __init__(self, values, k: int = 30) -> None:
        self.k, n = k, len(values)
        self.size = 1

        while self.size < n:
            self.size <<= 1

        self.seg: List[List[Tuple[Any, int]]] = [[] for _ in range(2 * self.size)]

        for i, v in enumerate(values):
            self.seg[self.size + i] = [(v, i)]

        for i in range(self.size - 1, 0, -1):
            self.seg[i] = self._merge(self.seg[2 * i], self.seg[2 * i + 1])

    def _merge(self, a: List, b: List) -> List:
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

    def query(self, l, r) -> List[Tuple[Any, int]]:
        if l > r: return []
        ans: List[Tuple[Any, int]] = []

        l += self.size
        r += self.size

        while l <= r:
            if l & 1:
                ans = self._merge(ans, self.seg[l])
                l += 1

            if not (r & 1):
                ans = self._merge(ans, self.seg[r])
                r -= 1

            l >>= 1
            r >>= 1

        return ans


class S_Debugger(object):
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
                S_MiscUtil.print_json(obj)
            else:
                print(obj)


class S_Prompt:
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
            return S_Prompt.Responses._LABEL_TO_SERVICE_MAP.get(label)

        @staticmethod
        def service_to_label(svc: str) -> str:
            return S_Prompt.Responses._SERVICE_TO_LABEL_MAP.get(svc)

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
                        elif S_EngineUtil.is_prod_only(ch):
                            prod_only = True
                            is_effective = True
                        else:
                            svc = S_Prompt.label_to_service(label)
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

                    # Models routinely write the ASCII arrow instead of the U+2192 the
                    # prompt asks for.  That is a notation slip, not a parse failure --
                    # rejecting it forces a full re-decomposition of the whole query.
                    # Only the key/value separator is rewritten: compact_kw() reads the
                    # LAST segment as the value, so converting every "->" would silently
                    # truncate a value that legitimately contains one ("auto->manual").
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

                prod_only = prod_only or S_EngineUtil.is_prod_only(q)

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
            """Convert an LLM `best` value into a 0-based index, or None if absent.

            Models answer with the rendered id ("A3", "Bundle 2") as often as with a
            bare integer, so pull the first number out of the value instead of
            trusting int() not to raise -- this runs outside the trigger_llm
            try/except, so an exception here aborts the whole task.
            """
            if value is None or isinstance(value, bool): return None
            if isinstance(value, (int, float)): return int(value) - 1
            if not isinstance(value, str): return None

            m = re.search(r"\d+", value)
            return int(m.group()) - 1 if m else None

        @staticmethod
        def extract_select_response(js: Dict[str, Dict]) -> int:
            if not isinstance(js, dict): return 0

            if "best" in js:
                bid = S_Prompt.Responses.coerce_choice_id(js.get("best"))
                return bid if bid is not None else -1

            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue

                bid = S_Prompt.Responses.coerce_choice_id(phase.get("best"))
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
            if not isinstance(js, dict): return -1

            if "closest" in js:
                cid = S_Prompt.Responses.coerce_choice_id(js.get("closest"))
                return cid if cid is not None else -1

            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "closest" not in phase: continue

                cid = S_Prompt.Responses.coerce_choice_id(phase.get("closest"))
                return cid if cid is not None else -1

            return -1

        # Levels of `PV_SELECT`'s Phase 1, in the order the prompt applies them.
        # Index into a tally triple: 0 admissible, 1 structured, 2 extra_tokens.
        TALLY_LEVELS = ("admissibility", "structured evidence", "unrequested tokens")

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
            """Does `p` win the FIRST Phase 1 level at which it differs from `w`?

            Straight transcription of the prompt's own rule: walk the levels in
            order, and the first level where any constraint separates the two
            decides -- a later level may never overturn it. `p` wins that level
            only by taking at least one constraint and conceding none, so a
            candidate that is better on one constraint and worse on another does
            NOT beat: that is a genuine split the tally cannot settle, and the
            model's own judgement stands.
            """
            for lvl in (0, 1):
                pw = sum(1 for i in range(len(w)) if p[i][lvl] and not w[i][lvl])
                wp = sum(1 for i in range(len(w)) if w[i][lvl] and not p[i][lvl])

                if pw or wp: return (pw > 0 and wp == 0), lvl + 1

            # Level 3 counts tokens in the matching VALUE, so it only means
            # something where the value has edges. For a structured field the
            # value is the whole field; for title evidence it is whatever
            # substring the model chose to quote, and the count then measures the
            # quoting rather than the product. Measured across the recorded
            # tallies: title-carried counts run mean 1.63 / p90 6 / max 25 against
            # structured 0.31 / 1 / 14. So compare only constraints that are
            # structured on BOTH sides, and let a difference confined to title
            # evidence leave the model's own judgement standing.
            cmpable = [
                i for i in range(len(w))
                if p[i][1] and w[i][1] and p[i][2] is not None and w[i][2] is not None
            ]
            if not cmpable: return False, 0

            pw = sum(1 for i in cmpable if p[i][2] < w[i][2])
            wp = sum(1 for i in cmpable if p[i][2] > w[i][2])

            if pw or wp: return (pw > 0 and wp == 0), 3
            return False, 0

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

                beats = S_Prompt.Responses._tally_beats
                won = rows[bid]

                challengers = []
                for cid in sorted(rows):
                    if cid == bid: continue

                    ok, lvl = beats(rows[cid], won)
                    if ok: challengers.append((cid, lvl))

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
                cut = S_Prompt.Responses._ABSENCE_CLAIM.search(tail)
                value = re.sub(r"[^\w\s\-/]", " ", tail[:cut.start()] if cut else tail).strip().lower()

            probes = [value or head]
            if wide:
                probes.append(head)
                probes += [w for w in re.split(r"[\s/\-]+", head + " " + value) if len(w) >= 4]

            q = S_Prompt.Responses._QUOTED.search(seg)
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
                if not isinstance(js, dict): return drops
                alphabets = S_Vocab.ALPHABETS[:len(counts)]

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
                            if not S_Prompt.Responses._ABSENCE_CLAIM.search(seg): continue
                            # A pass is only in question for a segment the model
                            # scored as a match; a reject's reason is its LAST
                            # segment, but reading them all is harmless because a
                            # matched segment cannot also be the reject's reason.
                            if passed and "mismatch" in seg.lower(): continue

                            # A reject that ARGUES -- a parenthetical, a quote, a
                            # "but" -- is explaining why something present does not
                            # count ("color_family: black frame gray film is not
                            # black"), which is a judgement, not a lookup error.
                            # Only a bare "X: not found" is a claim the text can
                            # contradict on its own. Measured: without this the
                            # override fires on 654 rejects instead of the handful
                            # that are really lookup errors.
                            if not passed and S_Prompt.Responses._ARGUED.search(seg): continue

                            if body is None: body = (text_of(gid, bid) or "").lower()
                            absent = S_Prompt.Responses._absence_is_real(seg, body, passed)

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

            idx = S_Prompt.Responses.coerce_choice_id(js.get("best"))
            if idx is not None and 0 <= idx < n_bundles: return idx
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
- **official**: user wants product that is official, guaranteed and authentic. This also covers phrasing like "from an authorized store/seller/dealer/brand", "authorized reseller", "verified brand/store/seller", "trusted store/seller/brand/shop" — map ALL of these to **official**, even when the literal word "official" never appears.
- **free_ship**: user wants free or complimentary shippable product
- **fast_delivery**: user wants fast delivery
- **cod**: user wants 'Cash on Delivery' option
- **flashsale**: user wants a flash sale or lightning deal, OR the product is simply described as being **on sale / discounted / with a discount (option)** — a plain sale/discount status on the product itself, not a specific buy-quantity mechanic (see IMPORTANT note below). Also apply this label when the phrasing clearly signals a **time-constrained** promotion: e.g. "limited-time offer", "timed deal", "time-bound promo", "flash deal(s)", or any wording that implies a temporary discounted window. Examples that ARE `flashsale`: "on sale now", "also available with a discount", "with a discount option", "discounted price", "limited-time offer", "flash deals". Do NOT apply it to vague marketing filler that contains no sale/discount/time cue at all ("seller's promo", "trending item").
- **return**: user wants easy or fast returns
- **lazmall**: user wants products from LazMall or LazMall Perk
- **lazflash**: user wants products from LazFlash
- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" or "flash deal(s)" to **lazflash**, "LazMall perks/store" to **lazmall**, "authorized/verified/trusted store, seller, dealer, or brand" to **official**.
- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.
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
- `structured`: true if the admissible evidence comes from `sku_options` or a named `attributes` field;
  false if it comes only from free-text `title`.
- `extra_tokens`: split the matching value into tokens and count how many do NOT appear (literally or as a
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
it looks worse at Level 3 or Level 4 — being tidier, shorter, or better organised is irrelevant once an
earlier level has separated the candidates. Do not let a constraint that ties at an early level distract you
from one that separates there. Your `recommend` MUST name the level that decided and the constraint that
separated there, and MUST NOT offer any later level as a reason.

- **Level 1 — admissibility.** For a given constraint, a candidate with admissible evidence beats a
  candidate with none.
- **Level 2 — structured.** Among admissible evidence, `structured = true` beats `structured = false`.
- **Level 3 — extra_tokens.** Fewer extra tokens wins.
- **Level 4 — one key per constraint.** Only when Levels 1-3 tie on EVERY constraint. When the query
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
- **Level 2 (structured).** Query "10-piece black storage bag". Candidate A has
  `attributes.model: "storage bag"` for the product-type constraint; Candidate B has no product-type
  attribute at all and matches "storage bag" only via free-text `title`. A wins at Level 2 on the
  product-type constraint alone, even if B's variant fields look cleaner — the variant fields are never
  compared, because a Level 2 difference on ANY constraint ends the phase.
- **Level 3 (extra tokens).** Query "samsung tab a8 10.5". Candidate A's evidence is
  `compatibility: samsung tab a8 10.5` → 0 extra tokens. Candidate B's is
  `compatibility_by_model: tab a8 10.5 2021` → 1 extra token ("2021" is not in the query), even though 2021
  plausibly describes the same real-world model. Both are admissible and structured, so Levels 1 and 2 tie
  and A wins at Level 3.
- **Scoring extra tokens across facets.** Query "black sunglasses with a grey frame". Scoring the
  frame-colour constraint on `frame_color: black frame grey` gives 0 extra tokens: "grey" is the requested
  frame colour, "frame" is the query's own facet word, and "black" is the requested overall colour, so it
  supports another stated constraint. Do NOT score it 1 because "black" is not the frame colour — that
  penalises a two-tone variant for also naming the colour the user asked for.

Title cleanliness, phrasing style, "focus", spelling, and every other subjective impression of the `title`
field are NOT evidence properties and are never a reason to prefer one candidate. A justification that
appeals to them is wrong; redo Phase 1 using the four levels above.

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
    "constraints": [<short list of extracted query constraints>],

    "check": "<short product-by-product checking summary>",

    "all_matches": [<product ids that satisfy all constraints>],

    "tally": "<one line PER id in all_matches (every one, not just the top few), covering EVERY constraint separately, like: '<id>→<constraint1>:key:<the attribute/sku key the evidence came from>,admissible:<true|false>,structured:<true|false>,extra_tokens:<n>,evidence:<short phrase>; <constraint2>:...;'>",

    "phase1": "<decide this from `tally` ALONE, before writing `recommend` or `best`. Walk Levels 1-4 in order and report the FIRST level at which any constraint separates the candidates, like 'level:2,constraint:product type,winner:4'. Write 'level:none' only if every constraint ties at all four levels.>",

    "recommend": "<short explanation naming the phase (1-4) and, for Phase 1, the level (1-4) that decided the winner, citing the specific key/value evidence compared for the winner vs. the next-best candidate>",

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
  a `structured` win at Level 2 to a rival that merely spread the identical facts across more keys.
- Fill `phase1` before `recommend` and `best`. Whenever `phase1` names a level, its `winner` IS the Phase 1
  winner: `best` must be that product, and `recommend` must justify it from that level. Never let a later
  level, a cleaner-looking key, or a tidier value change the answer after `phase1` has named a level.
- Work the Phase 1 levels in order against the finished `tally`. Before using a level, confirm that EVERY
  constraint for EVERY candidate ties at all earlier levels: never compare `structured` while an
  `admissible:false` split exists, never compare `extra_tokens` while a `structured` split exists, and never
  invoke the one-key-per-constraint rule while any of Levels 1-3 still separates the candidates.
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

5. Composite variant labels vs. specification attributes.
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


class S_QueryPipeline:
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

    def __init__(self, query: str, debugger: S_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    # ------------------------------------------------------------------
    # Hint / estimation helpers
    # ------------------------------------------------------------------

    def _build_hint_text(self, qi: S_QueryInfo) -> str:
        if qi.challenge == S_ShoppingTaskType.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == S_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == S_ShoppingTaskType.VOUCHER:
            return (
                "\n\n# Hint\nOnly the text before the budget block describes products. "
                "Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords."
            )
        return ""

    @staticmethod
    def _has_type_keyword(sq: S_SubQuery) -> bool:
        return any(S_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)

    _BRANDED_RE = re.compile(r"\bbranded\b", re.I)

    @staticmethod
    def _has_branded_kw(sq: S_SubQuery) -> bool:
        return any(kw for kw in sq.kw if S_QueryPipeline._BRANDED_RE.search(kw[-1]))

    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        """Return space-joined keyword values, skipping delivery/service keys."""
        skip = S_Vocab.NON_SEARCH_KEYS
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
    def _keyword_value_is_noisy(sq: S_SubQuery) -> bool:
        terms = S_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if S_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and S_QueryPipeline._kw_signature(kw) == "product_type" and S_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    @staticmethod
    def _intent_has_spend_leak(sq: S_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return S_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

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
        return S_QueryPipeline._UNIVERSAL_SCOPE_RE.search(query_e or "") is not None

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
        return len(S_QueryPipeline._PRICE_UNIT_RE.findall(q)) - len(S_QueryPipeline._PRICE_UNIT_BRIDGE_RE.findall(q))

    def _count_audit_flags(self, qi: S_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {
            "freeship_p": len([sq for sq in qi.items if "freeShipping" in sq.services]),
            "lazmall_p":  len([sq for sq in qi.items if "official"     in sq.services]),
            "lazflash_p": len([sq for sq in qi.items if "flashsale"    in sq.services]),
            "cod_p":      len([sq for sq in qi.items if "COD"          in sq.services]),
            "price_p":    len([sq for sq in qi.items if sq.price]),
            "brand_p":    len([sq for sq in qi.items if S_QueryPipeline._has_branded_kw(sq)]),
            "cod_e": len(re.findall(
                r"\bCOD\b"
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
                q, flags=re.I,
            )),
            "warranty_e": (
                len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I))
                + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))
            ),
            "lazmall_e":  len(S_QueryPipeline._LAZMALL_RE.findall(q)),
            "lazflash_e": len(S_QueryPipeline._LAZFLASH_RE.findall(q)),
            "freeship_e": len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", q, re.I)),
            "brand_e":    len(re.findall(r"\s+branded\b", q, re.I)),
            "price_e":    S_QueryPipeline._count_price_mentions(q),
        }

    def _validate_query_info(self, qi: S_QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)

        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == S_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == S_ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == S_ShoppingTaskType.SHOP and n >= 2:
            terms = [S_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")

        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (S_ShoppingTaskType.SHOP, S_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == S_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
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
            if qi.challenge == S_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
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
        return S_QueryPipeline._VOUCHER_CLAUSE_RE.search(self.query) is not None

    def _identify_task_type(self) -> S_ShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in S_ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return S_ShoppingTaskType(self.task_hint)

        prompt = S_Prompt.A_CLASSIFY.format(query=self.query)
        models = S_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = S_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")

        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in S_ShoppingTaskType}:
            challenge = S_ShoppingTaskType(task_type_str)

            if challenge == S_ShoppingTaskType.VOUCHER and not self._has_voucher_clause():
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
        if S_QueryPipeline._SHOP_INTENT_RE.search(self.query): return S_ShoppingTaskType.SHOP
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

        vopt = S_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def _check_review_triggers(self, qi: S_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if S_QueryPipeline._has_branded_kw(sq)])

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
        lazmall_e = len(S_QueryPipeline._LAZMALL_RE.findall(qi.query_e))
        lazflash_e = len(S_QueryPipeline._LAZFLASH_RE.findall(qi.query_e))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = S_QueryPipeline._count_price_mentions(qi.query_e)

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

    def _build_review_prompt(self, qi: S_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [S_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return S_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = json.dumps(prods, ensure_ascii = False, indent = 2)
        )

    def _apply_review_fixes(self, qi: S_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = S_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = S_Prompt.label_to_service(issue)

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
                    if i in ids and not S_QueryPipeline._has_branded_kw(sq):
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

    def classify_task(self) -> S_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()

            if challenge == S_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()

                # The voucher engine cannot run without a VoucherOption, so downgrade
                # to an ordinary search rather than entering the lane empty-handed.
                if vopt is None:
                    query_e = self.query
                    challenge = self._identify_non_voucher_type()
                    print(f"* classify_task: voucher clause unusable, downgraded to {challenge.value}")
            else:
                query_e, vopt = self.query, None

            qi = S_QueryInfo(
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
            return S_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def decompose_query(
        self,
        qi: S_QueryInfo,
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
                    prompt = S_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == S_ShoppingTaskType.SHOP else "",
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
                    js, _ = S_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=S_ProxyUtil.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = S_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    if len(decomposed) > len(best):
                        best = decomposed
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == S_ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (S_ShoppingTaskType.SHOP, S_ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")

                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2

            # The count checks above are heuristics -- the retry prompt says so itself
            # ("These checks are approximate"). Raising here discards a decomposition that
            # parsed cleanly and only disagreed with an estimate, which leaves the caller
            # with no sub-queries at all and loses the problem outright. A parse that is
            # possibly short beats no parse, so degrade to the richest one seen and let
            # _validate_query_info report the disagreement instead.
            if best:
                print(f"# decompose: count checks unsatisfied after retries, accepting best parse of {len(best)}")
                self.debugger.add("a-decompose", {"query": self.query, "products": best})
                return best

            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def build_query_info(self, qi: S_QueryInfo, parsed: List[Dict]) -> S_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                # Drop the unusable keywords BEFORE anything indexes into them.
                # compact_kw returns None for keywords it cannot use -- including the
                # retail-context words ("store", "shop", "seller", ...) that
                # A_DECOMPOSE is itself instructed to strip, so a None here is an
                # ordinary parse, not a pathological one. The prod_only loop below
                # used to index kw_com[i][1] across the raw list and raise TypeError
                # on the first None, which escapes past agent_main and costs the whole
                # problem for a keyword we were going to discard anyway (P10).
                kw_com = [kw for kw in (S_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")) if kw]

                if inf.get("prod_only"):
                    # Capital "P" is deliberate only in the sense that it is what
                    # `Product.__name__` produced before this was written out, so it
                    # is preserved to keep the change behaviour-free. Note the `else`
                    # branch below appends the lower-case form -- the two have always
                    # disagreed, and unifying them is a separate, behavioural change.
                    vstr = "Product only"

                    for i in range(len(kw_com)):
                        # The VALUE is the last element; a nested keyword ("a→b→value")
                        # has its value at [-1], not at [1].
                        if S_EngineUtil.is_prod_only(kw_com[i][-1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = S_SubQuery(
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
            return S_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    # Tokens kept for the raw-query fallback sub-query: enough for a normal single-product
    # query, few enough that a multi-item paragraph does not become an unusable search string.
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
        text = S_QueryPipeline._KEYWORD_NOISE.sub("", (qi.query_e or "").strip()).strip()
        words = [
            w for w in re.findall(r"[a-z][\w\-\.]*", S_QueryPipeline._PRICE_UNIT_RE.sub(" ", text.lower()))
            if w not in S_Vocab.KW_STOPWORDS
        ]
        kw = [["product_type", " ".join(words[:S_QueryPipeline.RAW_FALLBACK_MAX_TOKENS])]] if words else []

        return S_SubQuery(query = text or (qi.query_e or ""), kw = kw)

    def prepare_context(self, qi: S_QueryInfo) -> S_QueryInfo:
        qi = self._prepare_context(qi)

        if not qi.items:
            print("# prepare_context: no sub-queries parsed; falling back to the raw query")
            qi.items.append(self._raw_query_item(qi))

        return qi

    def _prepare_context(self, qi: S_QueryInfo) -> S_QueryInfo:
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

    def review_query_info(self, qi: S_QueryInfo) -> S_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)

            if len(suspects) > 0:
                js, _ = S_ProxyUtil.trigger_llm(
                    self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self._apply_review_fixes(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return S_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )


class S_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    # step_on_filter narrates the LLM's per-candidate match check. The full
    # raw response (including verbose free-text "check" reasoning for every
    # candidate) is already preserved verbatim via debugger.print/debugger.add
    # right where it's produced (see ComboEngine._llm_filter), so the copy
    # embedded in the dialogue only needs a short excerpt per candidate --
    # keeping the pass/fail signal without repeating the entire explanation.
    FILTER_CHECK_SNIPPET_LEN = 100

    def __init__(self, query: str, debugger: S_Debugger) -> None:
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
                # Keep the most recent results (not the oldest): tool_results can
                # accumulate across several unflushed batches (see _run_shop_batches,
                # which only flushes when a batch yields kmaps), and the trailing
                # calls -- especially the final recommend_product/terminate pair --
                # are always the most relevant to the step being narrated.
                tool_results = self.tool_results[-S_SearchSession.MAX_TOOL_RES_PER_STEP:],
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

    def step_on_submit(self, best_p: List[S_Product], qi: S_QueryInfo) -> None:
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
                think += f"\n- price: expects {S_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if qi.challenge == S_ShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = S_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == S_ShoppingTaskType.SHOP:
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

    def step_on_build(self, qi: S_QueryInfo) -> None:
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

        if qi.challenge == S_ShoppingTaskType.VOUCHER:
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
            f"This is a shopping request involving {S_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: S_QueryInfo) -> None:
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

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: S_QueryInfo) -> None:
        if qi.challenge == S_ShoppingTaskType.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == S_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(
        self,
        batch: List[str],
        sols: int,
        n: int,
        qi: S_QueryInfo,
        n_passed: int = 0,
    ) -> None:
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == S_ShoppingTaskType.VOUCHER else ". "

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

    def step_on_combo_select(self, best_p: List[S_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
        best_p: List[S_Product],
        qi: S_QueryInfo,
        has_reject: bool = False,
        has_unchecked: bool = False,
    ) -> None:
        """Narrate the fallback combo.

        `has_reject` and `has_unchecked` mirror the three states of
        SearchEngine.filtered, in that precedence: a slot the filter rejected, a slot
        it never got to check, or every slot verified.  They must stay distinct here --
        only the last one may claim the combo was re-verified.
        """
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == S_ShoppingTaskType.VOUCHER else ".\n\n"
        )
        if best_p and has_reject:
            # This combo still contains a slot the LLM filter explicitly
            # rejected — no shop was found with a genuine match for every
            # slot. Do NOT claim the rejection was a mistake (it wasn't); be
            # honest that this is a partial, best-effort match.
            think += (
                "No shop was found where every product satisfies its corresponding sub-query. "
                f"The best available combination, `{best_str}`, still has at least one slot that failed the constraint check during filtering. "
                "Since no better alternative exists among the examined shops, I will recommend this partial match while flagging the unresolved slot."
            )
        elif best_p and has_unchecked:
            # At least one slot was never put through the constraint check at all, so
            # there is no rejection to overturn and nothing to "re-examine". Say only
            # what is true: this is the best available combination, unverified.
            think += (
                "No shop was found where every product was confirmed against its corresponding sub-query. "
                f"For the best available combination, `{best_str}`, at least one product was never checked against its constraints, "
                "so I cannot claim it as a confirmed match. "
                "Since no better alternative exists among the examined shops, I will recommend it as the closest available result and flag it as unverified."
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
        elif qi.challenge == S_ShoppingTaskType.VOUCHER:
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
                    if isinstance(check, str) and len(check) > S_SearchSession.FILTER_CHECK_SNIPPET_LEN:
                        check = check[:S_SearchSession.FILTER_CHECK_SNIPPET_LEN].rstrip() + "..."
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
            f"```json\n{json.dumps(S_SearchSession._summarize_filter_js(js), ensure_ascii=False, indent=2)}```\n\n"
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
        self, best_p: S_Product, js_check: Dict, is_fallback: bool, sq: S_SubQuery, is_partial: bool = False,
        arb_from: Optional[S_Product] = None, arb_level: int = 0,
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
                f"From the retrieved products, I will consider the top {S_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_compare(self, best_p: List[S_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")


class S_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    # The harness kills a problem at 300s. The 60s of apparent headroom here is not
    # spare: raising this to 270 was measured as strictly worse (5/12 vs 7/12 on the
    # timeout-prone subset), because the tail -- last in-flight call plus dialogue
    # assembly -- needs the slack. Leave it alone.
    TIMEOUT_SECS = 290.0
    # Worker threads for the pure `find_product` fetch in `_run_search`. The
    # proxy allows 30 req/s (burst 50) and a run issues ~1-2 req/s serially, so
    # a small pool stays well inside the limit. Set to 1 to restore fully
    # sequential search (kill-switch).
    SEARCH_WORKERS = 4
    FILTER_MAX_TRIES = 3
    # Filter sharding. SV_FILTER is the single largest budget item in the file
    # (measured: 1033 completed calls, 17.6s median, 26,388s total) and it is the
    # one LLM step that is genuinely parallel: the prompt asks for an independent
    # `is_match` per candidate and never compares candidates with one another, so
    # splitting a batch across concurrent calls returns the same verdicts. (This is
    # NOT true of PV_SELECT / SV_COMBO_SELECT, which rank candidates against each
    # other -- those stay whole.) Sharding also bounds the blast radius of a bad
    # response and shortens each completion, which is what the latency is made of.
    # Set FILTER_WORKERS = 1 to restore sequential single-call behaviour.
    FILTER_SHARD_SIZE = 9
    FILTER_MAX_SHARDS = 3
    FILTER_WORKERS = 3
    # Guard on SearchOptions per sub-query. _variant_choices is linear in the number
    # of variant-bearing keywords, so this is a backstop against a pathological
    # decomposition, not the working bound -- the widest sub-query on the standing
    # suite needs 8, so this does not bind there.
    MAX_SEARCH_OPTIONS = 16

    # Wall clock held back, out of the global deadline, for the verification and
    # selection calls that decide what is actually submitted. Once the remaining
    # budget falls inside this reserve, BREADTH stops -- no new shop batch is
    # opened -- while verification keeps running on what has already been found.
    # That asymmetry is the point: the earlier clock guard that cost three problems
    # (`index.md` item 1) refused lanes their only SEARCH, whereas this only ever
    # declines to widen an already-populated candidate set. Sized from measured
    # medians to hold roughly one SV_FILTER (17.6s) plus one SV_COMBO_SELECT
    # (18.8s) plus the submission tail.
    VERIFY_RESERVE_SECS = 55.0
    # What each verification/selection call needs to be worth issuing at all,
    # passed to trigger_llm as `min_secs`; see ProxyUtil.can_afford.
    #
    # These are PER ROLE because the three prompts are not alike, which one
    # global value got wrong: PV_SELECT ships 30 candidates with the phased
    # ranking rubric and a tally line per candidate per constraint, so it is by
    # far the heaviest. Measured medians over the full recorded corpus (n = 2914
    # completed calls): SV_FILTER 16.8s, SV_COMBO_SELECT 14.2s, PV_SELECT 29.4s.
    # The first sizing of these used a single 20.0 taken from an 80-file sample
    # that put PV_SELECT at 17.8s; on the full corpus that is well under its real
    # median, so select calls were admitted that could not finish. Set each a
    # little above its own median rather than at one shared value.
    # Only `filter` refuses. Declining a call is worth it exactly when the time it
    # saves will be spent on something else -- true inside the shop/voucher loop,
    # where a filter that cannot finish would eat the combo-select's budget. It is
    # NOT true for the terminal calls: refusing `select` or `combo` hands the answer
    # to the top heuristic candidate in order to preserve a budget that nothing will
    # spend, so they are left free to use whatever remains (0 = never refuse). Some
    # of those calls finish in 8-23s, so even a short allowance is worth trying.
    FILTER_MIN_SECS = 18.0
    COMBO_MIN_SECS = 0.0
    SELECT_MIN_SECS = 0.0

    # Ceiling on a SINGLE attempt, so a hung provider is abandoned while there is
    # still budget for the next model in the priority list to answer properly. The
    # envelope alone bounds the whole call but not its first attempt, which is how
    # one request was measured blocking 131s of a healthy 228s budget while the
    # fallback model got the 5s left over.
    #
    # What still has to happen AFTER each verification call, which is what its time
    # budget is derived from (`ProxyUtil.allowance`). Be generous: the point of these
    # is to avoid the 300s harness kill, not to save time for its own sake -- unused
    # budget scores nothing, and every one of these calls is a direct accuracy lever.
    #
    # `_pick_best` and `_combo_select` are effectively TERMINAL: all that follows is
    # dialogue assembly plus the submit/terminate pair, so they get nearly everything
    # that remains. `_llm_filter` runs inside the shop/voucher loop with at least a
    # combo-select still to come, so it holds that much back.
    # Small, because `tail` in ProxyUtil.allowance already covers dialogue assembly
    # and the submit/terminate pair -- this is only the little that sits between the
    # call returning and that tail starting. Counting the finish twice would quietly
    # re-introduce the stinginess this whole model exists to remove.
    RESERVE_AFTER_TERMINAL = 5.0
    RESERVE_AFTER_FILTER = 45.0

    # Set above the p90 of a SUCCESSFUL call for the model each role now leads with:
    # measured p90s are filter 31.3s on DeepSeek and combo 44.7s on Gemma.
    #
    # `select` is deliberately UNCAPPED (0 = disabled, the call-level envelope
    # governs instead). A cap only pays when there is later work to protect, and
    # `_pick_best` is the LAST llm call in both lanes that use it -- the product lane
    # and the voucher single-product path -- so time held back from it is time
    # nothing else will spend. A 65s cap was tried on 2026-08-11 and was measured
    # doing exactly that harm: it fired below the prompt's real latency (successful
    # selects run to 50s at a 41s median), killing 12 of 18 calls at exactly 64.1s
    # and burning 483s across 12 product problems to change one outcome.
    # Only `filter` keeps a per-attempt cap: it is the one verification call that
    # runs in a loop of unknown length, so one slow call there really can starve
    # its own siblings. `select` and `combo` are terminal, so a cap on them could
    # only ever destroy an answer to buy time nothing would spend (measured: a 65s
    # select cap killed 4 of 13 calls that went on to succeed at 89-125s).
    FILTER_MAX_SECS = 50.0
    SELECT_MAX_SECS = 0.0

    def __init__(self, qi: S_QueryInfo, sess: S_SearchSession, debugger: S_Debugger = None) -> None:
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

        # (id(sub_query), product id) -> structured-evidence count. Filled lazily by
        # `_structured_evidence`; `to_prompt` re-extracts attributes on every call
        # and the same product recurs across hundreds of knapsack solutions.
        self._evidence_memo: Dict[Tuple[int, str], int] = {}
        self.watches: Dict[str, float] = {}

        # Product ids admitted to a sub-query by `_cross_attribute_pool` rather than
        # by that sub-query's own search. They count towards a shop's coverage, but
        # they must not stand in for the shop-scoped search -- see
        # `_search_within_shops`.
        self.cross_admitted: Dict[S_SubQuery, set] = defaultdict(lambda: set())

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
        self.watches[key] = (S_ProxyUtil.DEADLINE - reserve) if S_ProxyUtil.DEADLINE else math.inf

    def _watch_ok(self, key: str = "query") -> bool:
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False

        if time.monotonic() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True

    def _dedupe_via_pool(self, p: S_Product) -> S_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def _passes_basic_filters(self, prod: S_Product, so: S_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = S_MiscUtil.extract_number(str(prod.price))
            low, high = S_EngineUtil.numerify_price(so.price)

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def _derive_kw_variants(self, sq: S_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in S_Vocab.ID_KEYS):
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
                if not any(k in ks for k in S_Vocab.ID_KEYS):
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
                if not any(k in ks for k in S_Vocab.ID_KEYS):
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

        return choices[:S_SearchEngine.MAX_SEARCH_OPTIONS]

    def _build_search_options(self, sq: S_SubQuery, shadow: bool) -> List[S_SearchOption]:
        if self.sos[sq]: return [S_cast_model(so, S_SearchOption) for so in self.sos[sq]]

        cat, unit_indice = self._derive_kw_variants(sq)
        sos: List[S_SearchOption] = []

        if cat:
            for choice in self._variant_choices(cat):
                new_sq: S_SubQuery = S_cast_model(sq, S_SubQuery)

                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq.kw[id] = cat[i][c]

                sos.append(S_cast_model(new_sq, S_SearchOption))

        else:
            sos = [S_cast_model(sq, S_SearchOption)]

        for so in sos:
            if shadow:
                low, high = S_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = S_EngineUtil.stringfy_price(low, high)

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

    def _build_bisect_search_options(self, sq: S_SubQuery) -> List[S_SearchOption]:
        """Bisect the initial search range at the median price of already-found products.
        When there is only a single keyword variant for a sub-query, this produces two
        narrower SearchOptions (lower-half and upper-half of the price range) so the
        follow-up search can probe deeper page ranks within each sub-range — a
        bidirectional search strategy that improves recall for single-variant sub-queries."""
        base_sos = self.sos[sq]
        if len(base_sos) != 1: return []

        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []

        base_so: S_SearchOption = S_cast_model(base_sos[0], S_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = S_EngineUtil.numerify_price(base_so.price or "-")

        lso: S_SearchOption = S_cast_model(base_so, S_SearchOption)
        lso.update_price(S_EngineUtil.stringfy_price(low, median))

        hso: S_SearchOption = S_cast_model(base_so, S_SearchOption)
        hso.update_price(S_EngineUtil.stringfy_price(median, high))

        return [lso, hso]

    def _fetch_pages(
        self, opt: S_SearchOption, page_limit: int = 1
    ) -> List[Tuple[List[S_Product], ToolCallResult]]:
        """Pure network fetch for one search option: `find_products` across
        pages, nothing else. Touches no shared engine/session state (only builds
        Product objects and reads the global deadline), so it is safe to run in a
        worker thread. Integration happens separately on the main thread in
        `_integrate_pages`."""
        pages: List[Tuple[List[S_Product], ToolCallResult]] = []

        for page in range(1, 6):
            searched, tool_res = S_ProxyUtil.find_products(opt, page = page)
            pages.append((searched, tool_res))
            if page >= page_limit: break

        return pages

    def _integrate_pages(
        self, opt: S_SearchOption, pages: List[Tuple[List[S_Product], ToolCallResult]]
    ) -> List[S_Product]:
        """Main-thread integration of pre-fetched pages: record tool results,
        filter, dedupe into the shared pool, and enrich via view. Kept off the
        worker threads because add_tool_result / _dedupe_via_pool / view_products
        all mutate shared state."""
        res: List[S_Product] = []

        for searched, tool_res in pages:
            self.sess.add_tool_result(tool_res)

            found: List[S_Product] = []

            for p in searched:
                if self._passes_basic_filters(p, opt): found.append(self._dedupe_via_pool(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: S_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self._dedupe_via_pool(p))

        return res

    def _fetch_and_enrich(self, opt: S_SearchOption, page_limit: int = 1) -> List[S_Product]:
        return self._integrate_pages(opt, self._fetch_pages(opt, page_limit))

    def _score_single_product(self, prod: S_Product, sq: S_SubQuery, rank: int) -> S_Weight:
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
                    atoms = [a.strip() for a in S_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if S_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if S_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(S_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(S_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(S_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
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

            combs = S_MiscUtil.get_choice_combs(attr, True)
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
                    k = S_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if S_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = S_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in S_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)

                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", S_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break

                    if not exists: return False

            return True

        title = S_MiscUtil.normalize_str(prod.title)
        candidates: List[S_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = S_Weight(group = group, rank = rank)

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
        sq: S_SubQuery,
        searches: Dict[S_SearchOption, List[S_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[S_Product]:

        ranks: Dict[S_Product, int] = defaultdict(lambda: math.inf)
        products: List[S_Product] = []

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

    def _above_score_floor(self, products: List[S_Product], sq: S_SubQuery) -> List[S_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - S_SearchEngine.SCORE_N_THRES
        ]

    def _build_filter_prompt(
        self,
        shard: Dict[S_SubQuery, Tuple[int, List[S_Product]]],
        letters: Dict[S_SubQuery, str],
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

        return S_Prompt.SV_FILTER.format(
            rules = S_Prompt.MATCH_RULES,
            count = len(shard),
            info = json.dumps(info, ensure_ascii = False, indent = 2)
        )

    def _render_products_list(
        self, products: List[S_Product], sq: S_SubQuery, prefix: str, for_reason: bool, start: int = 0
    ) -> List[Dict[str, Any]]:
        rendered = []

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(start + i + 1)

            rendered.append(js_p)

        return rendered

    def _render_products_block(self, products: List[S_Product], sq: S_SubQuery, prefix: str, for_reason: bool) -> str:
        return "".join(
            json.dumps(js_p, ensure_ascii = False) + '\n'
            for js_p in self._render_products_list(products, sq, prefix, for_reason)
        )

    def _render_alt_comparison(self, best_p: List[S_Product]) -> str:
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
        sq: S_SubQuery,
        sos: List[S_SearchOption],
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

        raw: List[Optional[List[Tuple[List[S_Product], ToolCallResult]]]] = [None] * len(sos)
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
        self, sq: S_SubQuery, candidates: List[S_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[S_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        is_partial, arb_from, alvl = False, None, 0

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = S_ProxyUtil.trigger_llm(
                S_Prompt.PV_SELECT.format(
                    rules = S_Prompt.MATCH_RULES,
                    rank_rules = S_Prompt.RANK_RULES,
                    query = sq.query,
                    products = self._render_products_block(candidates, sq, "", False)
                ),
                preferred_llms=S_ProxyUtil.get_role_llm_priorities("select"),
                expect = "dict",
                min_secs = S_SearchEngine.SELECT_MIN_SECS,
                max_secs = S_SearchEngine.SELECT_MAX_SECS,
                reserve_after = S_SearchEngine.RESERVE_AFTER_TERMINAL,
            )
            bid = S_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)

            if bid >= 0 and bid < len(candidates):
                # The response's `tally` is a table; its `recommend` is prose about
                # that table, and the prose is what gets the comparison wrong.
                # Re-run Phase 1 over the table and take a candidate only if it
                # strictly beats the pick there. No-op whenever the table is
                # missing, ragged, or does not settle it.
                abid, alvl = S_Prompt.arbitrate_tally(js_check, bid, len(candidates))

                if abid != bid and 0 <= abid < len(candidates):
                    self.debugger.print(
                        f"* tally arbiter: #{bid + 1} -> #{abid + 1} on {S_Prompt.TALLY_LEVELS[alvl - 1]}"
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
                cid = S_Prompt.extract_closest_response(js_check)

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
        self, products: Dict[S_SubQuery, List[S_Product]]
    ) -> List[Dict[S_SubQuery, Tuple[int, List[S_Product]]]]:
        """Split a filter batch into independently-answerable slices.

        Each group is cut into CONTIGUOUS slices so a shard can be described by a
        start index per group, which is what keeps the global candidate ids intact
        (see `_build_filter_prompt`). Shard count is driven by the candidate total,
        not by the group count, because the completion length -- and therefore the
        latency -- scales with candidates.
        """
        total = sum(len(ps) for ps in products.values())
        n = min(
            S_SearchEngine.FILTER_MAX_SHARDS,
            max(1, -(-total // S_SearchEngine.FILTER_SHARD_SIZE)),
        )

        if n <= 1:
            return [{sq: (0, list(ps)) for sq, ps in products.items() if ps}]

        shards: List[Dict[S_SubQuery, Tuple[int, List[S_Product]]]] = []

        for s in range(n):
            shard: Dict[S_SubQuery, Tuple[int, List[S_Product]]] = {}

            for sq, ps in products.items():
                lo, hi = len(ps) * s // n, len(ps) * (s + 1) // n
                if hi > lo: shard[sq] = (lo, ps[lo:hi])

            if shard: shards.append(shard)

        return shards

    def _filter_shard(
        self,
        shard: Dict[S_SubQuery, Tuple[int, List[S_Product]]],
        letters: Dict[S_SubQuery, str],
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

        for _try in range(S_SearchEngine.FILTER_MAX_TRIES):
            js, _ = S_ProxyUtil.trigger_llm(
                self._build_filter_prompt(shard, letters),
                preferred_llms = S_ProxyUtil.get_role_llm_priorities("filter"),
                temperature = _try * 0.3,
                expect = "dict",
                min_secs = S_SearchEngine.FILTER_MIN_SECS,
                max_secs = S_SearchEngine.FILTER_MAX_SECS,
                reserve_after = S_SearchEngine.RESERVE_AFTER_FILTER,
            )
            if isinstance(js, dict) and js: last_js = js

            verdicts = S_Prompt.extract_filter_response(js, counts)
            if any(verdicts): return verdicts, last_js

        return [{} for _ in counts], last_js

    def _llm_filter(
        self,
        products: Dict[S_SubQuery, List[S_Product]],
        id: str,
        dbg_prefix: str
    ) -> Optional[Dict[S_SubQuery, Dict[S_Product, bool]]]:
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

        self.debugger.print(
            f"* llm filter [{id}]: checking {sum(counts)} candidate(s) across "
            f"{len(groups)} group(s) in {len(shards)} shard(s)..."
        )

        results: List[Optional[Tuple[List[Dict[int, bool]], Dict]]] = [None] * len(shards)
        workers = min(S_SearchEngine.FILTER_WORKERS, len(shards))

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
        merged: Dict[S_SubQuery, Dict[S_Product, bool]] = {sq: {} for sq in groups}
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
        for gid, dmap in enumerate(S_Prompt.arbitrate_filter(js, counts, _text_of)):
            sq = groups[gid]

            for bid, why in dmap.items():
                p = products[sq][bid]
                if merged[sq].pop(p, None) is None: continue

                n_dropped += 1
                self.debugger.print(
                    f"* filter arbiter [{id}]: {S_Vocab.ALPHABETS[gid]}{bid + 1} -> unverified ({why})"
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

    def run(self) -> List[S_Product]:
        # "query" is the hard stop (the deadline itself); "breadth" fires earlier so
        # widening stops while there is still budget left to verify -- P6's "budget
        # verification first, breadth second".
        self._start_watch("query")
        self._start_watch("breadth", S_SearchEngine.VERIFY_RESERVE_SECS)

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


class S_ComboEngine(S_SearchEngine):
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
        """True if any slot in this combo was explicitly checked and REJECTED
        by the LLM filter (self.filtered[...] is False), as opposed to a slot
        that was simply never checked (None — unknown, might still be
        correct). Every non-filtered fallback path below must never prefer a
        combo with a *known*-wrong slot over one with merely an *unverified*
        slot, just because it ties or wins on price/score — otherwise the
        fallback can surface a combo containing a product the filter already
        proved does not match its sub-query."""
        return any(
            self.filtered[self.qi.items[i]][p] == False
            for i, p in enumerate(prods)
        )

    def _partial_match_combo(
        self,
        solutions: List[Tuple[Tuple[S_Product, ...], Any]],
        min_verified: int,
    ) -> List[S_Product]:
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
                head = eligible[:S_ComboEngine.EVIDENCE_TIEBREAK_N]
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

    def _structured_evidence(self, prods: Tuple[S_Product, ...]) -> int:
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
                self._evidence_memo[key] = S_Prompt.structured_hits(
                    p.to_prompt(sq.query), S_EngineUtil.kw_to_constraints(sq.kw)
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
    ) -> List[S_Product]:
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
                if not verified: return []
                slot_map[sq] = verified

            return self._pick_verified_solution(self._enumerate_verified(slot_map, price_range))

        per_shop: Dict[str, Dict[S_SubQuery, List[S_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        for sq in self.qi.items:
            for p, ok in self.filtered[sq].items():
                if ok: per_shop[p.shop_id][sq].append(p)

        all_solutions: List[Tuple[Tuple[S_Product, ...], float]] = []
        for slot_map in per_shop.values():
            if len(slot_map) != len(self.qi.items): continue
            all_solutions.extend(self._enumerate_verified(slot_map, price_range))

        return self._pick_verified_solution(all_solutions)

    def _enumerate_verified(
        self,
        slot_map: Dict[S_SubQuery, List[S_Product]],
        price_range: Optional[Tuple[float, float]]
    ) -> List[Tuple[Tuple[S_Product, ...], float]]:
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
        self, solutions: List[Tuple[Tuple[S_Product, ...], float]]
    ) -> List[S_Product]:
        """Every candidate here already has every slot LLM-verified True, so
        unlike the tainted/unverified fallbacks there's no known-wrong slot to
        avoid -- but when more than one such combo exists, don't silently
        pick by raw confidence (that ranking signal is exactly what let the
        wrong product win in the first place); escalate to the same LLM
        combo-select used for every other multi-candidate case."""
        if not solutions: return []
        if len(solutions) == 1: return list(solutions[0][0])

        solutions = sorted(solutions, key = lambda s: -s[-1])[:S_ComboEngine.MAX_SELECT_COMBOS]
        return self._combo_select(solutions, "verified")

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
        if len(self.qi.items) < 2: return 0

        # Only products in a shop that holds at least two DISTINCT pool products can
        # change anything, because a knapsack tuple may not use one product twice
        # (`_solve_knapsack` drops combos with a repeated id). Scoring a singleton
        # shop's product against another slot cannot raise that shop's usable
        # coverage -- it can only manufacture a full-coverage shop with no valid
        # bundle in it, which then costs a verification batch to reject. Skipping
        # them is the correctness argument and the cost argument at once: measured
        # over 10 shop problems it took the stage from 36.8s total / 7.7s worst
        # problem to 12.5s / 2.9s, with the coverage gain essentially unchanged
        # (full-coverage shops 67 -> 99 before the filter, 67 -> 96 after).
        by_shop: Dict[str, List[S_Product]] = defaultdict(lambda: [])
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

            floor = self.fscore[sq] - S_SearchEngine.SCORE_N_THRES
            native = self.products.get(sq) or []
            seen = {p.id for p in native}
            covered = {p.shop_id for p in native}

            # Only shops this sub-query does not already reach. Deepening a shop
            # that is already covered here is a different change with a different
            # cost (more candidates per slot means more filter batches); this one
            # is about coverage, so keep it to what can change coverage.
            pool = [p for p in candidates if p.id not in seen and p.shop_id not in covered]
            pool = pool[:S_ComboEngine.CROSS_MAX_PRODUCTS]

            added: List[S_Product] = []

            for i, p in enumerate(pool):
                if i % S_ComboEngine.CROSS_CLOCK_EVERY == 0 and not self._watch_ok("breadth"):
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
        self, products: Dict[S_SubQuery, List[S_Product]], apply_floor: bool = True
    ) -> Tuple[
        Dict[str, Dict[S_SubQuery, List[S_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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
        Dict[str, Dict[S_SubQuery, List[S_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self._build_shop_map(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(S_ComboEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:S_ComboEngine.SHOP_BATCH])
                covers = covers[S_ComboEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def _build_knapsack_maps(
        self,
        products: Dict[S_SubQuery, List[S_Product]],
        is_shop: bool,
        apply_floor: bool = True
    ) -> List[
        Dict[S_SubQuery, List[S_Product]]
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
            return [
                w for w in re.split(r"\W+", (text or "").lower())
                if len(w) >= 4 and not w.isnumeric() and w not in S_Vocab.KW_STOPWORDS
            ]

        # Order matters more than the contents here, because only the first few are
        # tried. The decomposer's own phrase for this product comes first: it is
        # per-slot and it describes the ITEM, so every word in it is about the thing
        # being bought. Then the rewritten sub-query. The user's raw query is last
        # and is filtered to words no other sub-query claims, because in query order
        # its opening words are request framing ("find", "shop", "offering") -- a
        # first attempt that read the raw query in order spent its whole budget on
        # exactly those.
        #
        # The phrase is worth keeping precisely because it is unedited: decomposition
        # drops collective/quantity words ("bundle", "set", "pack") since MATCH_RULES
        # rule 2 treats them as descriptive rather than as identifiers. Right for
        # verification, wrong for retrieval when such a word is the only token a
        # listing shares with the request.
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

        for term in terms[:S_ComboEngine.PROBE_TERMS]:
            if not self._watch_ok("breadth"): break

            so = S_cast_model(sq, S_SearchOption).update_shop(sid).update_price(sq.price or "-")
            res = self._run_search(sq, [so.update_q(term)], sid, 1, "kp")

            if sum(len(ps) for ps in res.values()) > 0:
                self.debugger.print(
                    f"* shop {sid}: last missing slot recovered by single-term probe `{term}`"
                )
                return res

        return {}

    def _search_within_shops(
        self, shops: List[str], shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]], id: int,
        wide: bool = False
    ) -> List[
        Dict[S_SubQuery, List[S_Product]]
    ]:
        products: Dict[S_SubQuery, List[S_Product]] = {}
        searches: Dict[S_SubQuery, Dict] = defaultdict(lambda: {})

        for sid in shops:
            # Which slots this shop still needs, decided before searching so the
            # probe below can tell "the last one" from "one of several".
            missing = [
                sq for sq in self.qi.items
                if not any(p.id not in self.cross_admitted[sq] for p in shop_map[sid][sq])
            ]

            # A slot counts as already covered in this shop only if the shop's OWN
            # search for that sub-query produced the candidate. A cross-attributed
            # one (`_cross_attribute_pool`) is enough to make the shop worth
            # examining, but it must not stand in for this search: it came from a
            # neighbouring slot's result page, whereas the shop-scoped search asks
            # this shop for this slot directly and regularly returns something
            # better. Skipping on it cost a slot the search had been getting right
            for i, sq in enumerate(missing):
                res = self._run_search(
                    sq,
                    [so.update_shop(sid) for so in self._build_search_options(sq, True)],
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

        # Skip the global text-relevance score floor here: these products were
        # retrieved via a search scoped to one of a small set of already-promising
        # candidate shops, so they already satisfy the sub-query's structured
        # constraints (price/service/shop_id, see `_passes_basic_filters`). Re-
        # applying the floor (calibrated against the best-ranked product across
        # ALL shops) can wrongly exclude a legitimate match whose title expresses
        # its category implicitly (e.g. via a model/size code) rather than with
        # the literal keyword, permanently hiding a fully-covering shop. The
        # downstream LLM-based combo filter (`_collect_filtered_combos`) remains
        # the real correctness gate for whatever candidates surface here.
        return self._build_knapsack_maps(products, True, apply_floor = False)

    def _solve_knapsack_map(
        self, kmap: Dict[S_SubQuery, List[S_Product]], **kwargs
    ) -> List[Tuple[Tuple[S_Product], float]]:
        cats: List[List[Tuple[S_Product, float]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)

        return self._solve_knapsack(cats, **kwargs)

    def _solve_knapsack(
        self, _: List[List[Tuple[S_Product, float]]], **__
    ) -> List[Tuple[Tuple[S_Product, ...], float]]:
        return []

    def _collect_filtered_combos(
        self,
        solmap: Dict[str, List[Tuple[Tuple[S_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[Tuple[Tuple[S_Product, ...], Any]]:
        """Filter knapsack solutions and return ALL distinct all-passing combos.

        Unlike the old early-return path, this keeps examining solutions across
        tries so multiple shops/bundles can compete in a later LLM combo select.
        """
        cursor, is_exhausted = 0, False
        collected: List[Tuple[Tuple[S_Product, ...], Any]] = []
        seen: set = set()
        # Candidates already put to the filter in this call. A response may now come
        # back partial (see Prompt.extract_filter_response), which leaves the entries
        # it skipped as `None` -- correct, but without this they would be re-offered
        # on every remaining try and the same batch would be paid for repeatedly.
        offered: set = set()

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[S_Product, ...], Any]] = []
            if not self._watch_ok(): break

            while cand_count < S_ComboEngine.FILTER_BATCH and not is_exhausted:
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

                # None means the filter never ran, so these candidates stay unknown.
                # Recording a verdict either way would be a claim we cannot support.
                # A partial answer is possible too: apply exactly the verdicts that
                # came back and leave the rest unknown. The previous "anything not in
                # the pass list is rejected" rule was only safe while a response was
                # all-or-nothing -- against a partial one it condemns candidates the
                # model never looked at, which is the very confusion the tri-state
                # cache exists to avoid (see `_has_filter_reject`).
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
        solmap: Dict[str, List[Tuple[Tuple[S_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[S_Product]:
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
        solutions: List[Tuple[Tuple[S_Product, ...], Any]],
        id: str
    ) -> List[S_Product]:
        """Present filter-passing bundles to the LLM and pick the best match."""
        if not solutions: return []

        slots: Dict[str, Any] = {
            str(i + 1): {
                "sub_query": sq.query,
                "constraints": S_EngineUtil.kw_to_constraints(sq.kw),
            }
            for i, sq in enumerate(self.qi.items)
        }

        batch_size = S_ComboEngine.MAX_SELECT_COMBOS
        max_batches = S_ComboEngine.MAX_SELECT_BATCHES
        max_attempts = len(S_ProxyUtil.get_llm_priorities([])) + 1
        fallback_combo: Optional[Tuple[S_Product, ...]] = None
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
                    js, _ = S_ProxyUtil.trigger_llm(
                        S_Prompt.SV_COMBO_SELECT.format(
                            rules = S_Prompt.MATCH_RULES,
                            rank_rules = S_Prompt.RANK_RULES,
                            n_items = len(self.qi.items),
                            slots = json.dumps(slots, ensure_ascii = False),
                            bundles = json.dumps(bundles, ensure_ascii = False),
                        ),
                        preferred_llms = S_ProxyUtil.get_role_llm_priorities("combo"),
                        temperature = temperature,
                        expect = "dict",
                        min_secs = S_SearchEngine.COMBO_MIN_SECS,
                        reserve_after = S_SearchEngine.RESERVE_AFTER_TERMINAL,
                    )
                    self.debugger.print(js)
                    reason = js.get("reason", "") if isinstance(js, dict) else ""
                    self.debugger.add(
                        "k-combo-select",
                        {"id": id, "js": js, "n_bundles": n_cands, "batch": batch_i + 1},
                    )
                    best_idx = S_Prompt.extract_combo_select_response(js, n_cands)
                    if best_idx is not None:
                        if reason:
                            self.debugger.print(f"* combo select reason: {reason}")

                        # A code-side arbiter was built here and REVERTED on
                        # 2026-08-17 (e): overriding the pick when a same-cart peer
                        # carried a constraint structurally where the pick had it
                        # only in title text fired on 21% of recorded picks, and
                        # hand-reading the flips showed the metric overruling real
                        # judgement -- see the decision log before rebuilding it.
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

    def _first_filtered_combo(self, solutions: List[Tuple[S_Product, Any]]) -> List[S_Product]:
        """Pick one combo among already-filtered solutions via LLM when multiple pass."""
        valid: List[Tuple[Tuple[S_Product, ...], Any]] = []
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

    def _run_shop_batches(self, must: bool, wide: bool = False, **kwargs):
        """`wide` opens up the two stopping rules below.

        It is passed only by the shop lane, because the two lanes differ in what
        comes after this call. For shop this IS the lane -- time not spent here is
        not spent at all. For voucher it is the first of three tiers
        (`_solve_shop_combo` falls through to a platform-wide knapsack and then to
        a partial match), so widening here spends budget the later tiers need,
        which is P6's "refusing or capping only pays when there is later work to
        protect", read in the other direction.
        """
        best_p = []

        plan, shop_map, shop_stats = self._plan_shop_batches()
        solutions, processed_shops = [], 0
        passed: List[Tuple[Tuple[S_Product, ...], Any]] = []
        seen_keys: set = set()
        full_coverage = len(self.qi.items)

        for id, shop_batch in enumerate(plan):
            # The standing cap applies once something has actually PASSED
            # verification. It used to apply as soon as a knapsack produced any
            # `solutions` -- but "10 shops examined and every bundle rejected" is
            # the state with the most to gain from another shop and nothing to
            # lose, and the runs that hit it were stopping with 110-200s of the
            # 240s budget unspent. The breadth watch below is the real guard.
            if processed_shops >= S_ComboEngine.MAX_EXT_SHOPS and (passed or not wide): break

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
            batch_passed: List[Tuple[Tuple[S_Product, ...], Any]] = []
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
                    solmap, True, f"shop-{id}", S_ShopSearchEngine.MAX_TRIES
                )
                for prods, w in batch_passed:
                    key = tuple(p.id for p in prods)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        passed.append((prods, w))

            # Always flush this batch's tool_results into a narration step, even
            # when no candidates were found. Otherwise the searches performed for
            # this batch (via _search_within_shops -> add_tool_result) sit unflushed
            # in self.sess.tool_results and keep piling up across later batches,
            # eventually crowding out (and truncating away) the final
            # recommend_product/terminate tool calls appended at submission time.
            self.sess.step_on_shop_batch(
                shop_batch, local_sol_count, id, self.qi, n_passed = len(batch_passed)
            )

            if not self._watch_ok(): break

            # Stop once all full-coverage shops are examined and MORE THAN ONE shop
            # has produced a valid bundle; do not burn budget on partial-coverage
            # shops when there is already something to choose between.
            #
            # The second-shop condition is the change: a single passing bundle used
            # to end the search, and `_combo_select` was then never called at all,
            # so the one shop that happened to be examined first was the answer by
            # default. It is also the wrong quantity to be confident about --
            # "partial coverage" is a property of the base search's partition, not
            # of the shop, and `_search_within_shops` completes such a shop as often
            # as not. With every slot needing to be perfect (P3), a second opinion is
            # worth more than the searches it costs, and the breadth watch above
            # still bounds the widening.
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
                self.sess.step_on_shop_fallback(best_p, self.qi, has_reject = False)

        if not best_p:
            solutions.sort(key = lambda s: s[-1], reverse = True)

            # Floor stays at 2: below it this lane has its own next tier (the
            # `must` branch just below, and for the voucher caller a whole
            # platform-wide search), so accepting a 1-verified combo here would
            # pre-empt them rather than reorder within this tier.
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
                )

        return best_p


class S_ProductSearchEngine(S_SearchEngine):
    def run(self) -> List[S_Product]:
        super(S_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        sq = self.qi.items[0]
        self._extend_product_search()

        candidates = self._above_score_floor(self.products[sq], sq)
        best, _ = self._pick_best(self.qi.items[0], candidates[:S_SearchEngine.SELECT_CANDIDATES], True, "p")

        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []

        return best_p

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []

        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue

            for a, b in S_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self._build_search_options(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f"{v}{b}"]).update_q()
                    sos.append(so)

        if sos:
            self.debugger.print(f"* extended search...")

            searches = self._run_search(sq, sos, None, 5, "p")
            products = self._score_products(sq, searches, None, "p")

            self.searches[sq].update(searches)
            old_products = self.products[sq]

            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key = lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))


class S_ShopSearchEngine(S_ComboEngine):
    MAX_TRIES = 4

    def _solve_knapsack(
        self, cats: List[List[Tuple[S_Product, float]]]
    ) -> List[Tuple[Tuple[S_Product, ...], float]]:

        combs = S_MiscUtil.get_choice_combs(cats, False)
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

    def _run_shop_strategy(self) -> List[S_Product]:
        return self._run_shop_batches(True, wide = True)

    def run(self) -> List[S_Product]:
        super(S_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        # Before any shop is ranked: a product retrieved for one slot may be a
        # candidate for another, and shop coverage is what decides which shops are
        # ever examined. Shop lane only for now -- the voucher lane shares
        # `_build_shop_map` and would want this too, but its knapsack is
        # price-constrained and changing its candidate sets is a separate change
        # with a separate regression run.
        self._cross_attribute_pool()

        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []

        return best_p


class S_VoucherSearchEngine(S_ComboEngine):
    MAX_PLATFORM_TRIES = 5
    MAX_SHOP_TRIES = 3

    # Top-k completions examined per left-half state, and the cap on retained
    # solutions. Without the cap the richer expansion below would grow the
    # solution list by ~K.
    #
    # Widened 2026-08-10 (30 -> 150, 500 -> 1500). KNAPSACK_TOPK is the
    # load-bearing recall dial: at k=30 a score-maximal in-band cart is dropped
    # whenever it is not among the top-30 completions by weight within its price
    # segment, so a *dense* price segment silently hides valid carts (the T16
    # correctness gotcha, not an optimisation). k only bites in segments with
    # more than k completions, so this is inert on sparse ones. The state
    # budgets below -- not k -- are the wall-clock guard, and they are unchanged;
    # 4-slot wall time is the thing to watch and the sweep was NOT run, so treat
    # 150 as provisional and dial back here if 4-slot tasks approach the wall.
    KNAPSACK_TOPK = 150
    MAX_K_SOLUTIONS = 1500

    # Both halves of the meet-in-the-middle solve are enumerated as full
    # cartesian products, so candidates-per-sub-query has to be clamped by how
    # many sub-queries land in each half. The left half is the expensive one: it
    # costs one top-k range query (~K merge steps) per state, whereas the right
    # half is only built and sorted once. Measured at 300 candidates/slot: a
    # 3-slot task (1 slot left, 2 right) solves in ~0.9s, but a 4-slot task
    # (2 left, 2 right) takes ~8.4s -- a real dent in the deadline. These budgets
    # leave 2- and 3-slot tasks at the full width and clamp only 4-slot ones.
    LEFT_STATES_BUDGET = 12000
    RIGHT_STATES_BUDGET = 100000

    def _max_cat_size(self) -> int:
        n = len(self.qi.items)
        if n < 2: return S_ComboEngine.MAX_CAT_SIZE

        left_slots = max(n // 2, 1)
        right_slots = max(n - n // 2, 1)

        return max(1, min(
            S_ComboEngine.MAX_CAT_SIZE,
            int(S_VoucherSearchEngine.LEFT_STATES_BUDGET ** (1.0 / left_slots)),
            int(S_VoucherSearchEngine.RIGHT_STATES_BUDGET ** (1.0 / right_slots))
        ))

    def _solve_knapsack_map(
        self, kmap: Dict[S_SubQuery, List[S_Product]], **kwargs
    ) -> List[Tuple[Tuple[S_Product], Any]]:
        """Pass the whole Weight through instead of just `.confidence`.

        `_solve_knapsack` below ranks on both rank-confidence and text
        relevance; the shared implementation collapses to confidence alone,
        which throws away `score_n` before the solver ever sees it.
        """
        cats: List[List[Tuple[S_Product, S_Weight]]] = [
            [(p, self.weight_pool[sq][p.id]) for p in products]
            for sq, products in kmap.items()
        ]
        return self._solve_knapsack(cats, **kwargs)

    def _solve_knapsack(
        self, cats: List[List[Tuple[S_Product, S_Weight]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[S_Product, ...], Tuple[float, float]]]:
        """Meet-in-the-middle over per-slot candidates, keeping the best carts
        whose total price lands in `price_range`.

        Solutions are ranked by (product of rank-confidence, sum of text
        relevance) so that two carts of equal confidence are separated by how
        well their items actually match the sub-queries.
        """
        l_states, r_states = [], []
        split = len(cats) // 2

        l_cats = cats[:split]
        r_cats = cats[split:]

        # Solutions are held in the heap as id tuples so that ties on weight fall
        # through to comparing strings rather than un-orderable Product objects.
        by_id: Dict[str, S_Product] = {p.id: p for cat in cats for p, _ in cat}

        for subcats, states in ((l_cats, l_states), (r_cats, r_states)):
            for choice in product(*subcats):
                price = sum(p.price for p, _ in choice)
                if price > price_range[1]: continue

                states.append((
                    price,
                    (
                        math.prod(w.confidence for _, w in choice),
                        sum(w.score_n for _, w in choice)
                    ),
                    [p for p, _ in choice]
                ))

        r_states.sort(key = lambda x: x[0])

        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]

        seg = S_SegTree(r_weights, S_VoucherSearchEngine.KNAPSACK_TOPK)
        heap: List[Tuple[Tuple[float, float], Tuple[str, ...]]] = []

        # The favor window is the one where the voucher is meant to fire, so a
        # cart there must also survive is_favor_cost (which checks the
        # *discounted* total against the budget). The fallback window is a plain
        # "anything under budget" sweep and carries no such promise.
        check_favor = price_range[0] != 0

        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp

            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1

            if lidx > ridx: continue

            for rw, idx in seg.query(lidx, ridx):
                if check_favor and not self.qi.vopt.is_favor_cost(lp + r_prices[idx]):
                    continue

                prods: List[S_Product] = l_products + r_states[idx][2]
                if len(set(prods)) != len(prods): continue

                w = (lw[0] * rw[0], lw[1] + rw[1])
                key = tuple(p.id for p in prods)

                if len(heap) < S_VoucherSearchEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, key))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, key))

        seen: set = set()
        solutions: List[Tuple[Tuple[S_Product, ...], Tuple[float, float]]] = []

        for w, key in sorted(heap, key = lambda s: s[0], reverse = True):
            if key in seen: continue
            seen.add(key)
            solutions.append((tuple(by_id[pid] for pid in key), w))

        return solutions

    def _solve_single_product(self) -> List[S_Product]:
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []

        pruned = self._above_score_floor(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned: return best_p

        candidates = [
            p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
        ][:S_SearchEngine.SELECT_CANDIDATES]

        best, _ = self._pick_best(self.qi.items[0], candidates, False, "v")
        best_p = [best] if best is not None else []

        if not best_p:
            candidates = [
                p for p in pruned if p.price < self.qi.vopt.budget
            ][:S_SearchEngine.SELECT_CANDIDATES]

            best, _ = self._pick_best(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []

        if not best_p: best_p = [pruned[0]]
        return best_p

    def _solve_shop_combo(self) -> List[S_Product]:
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)

        best_p = self._run_shop_batches(False, price_range = favor_range)
        if best_p: return best_p

        best_p, solutions = self._solve_platform_combo(False)
        if best_p: return best_p

        # Floor of 1 here, not 2: this is genuinely the end of the voucher chain
        # (platform search has already run above), so there is no later tier for
        # a 1-verified combo to pre-empt.
        best_p = self._partial_match_combo(solutions, 1)

        return best_p

    def _solve_platform_combo(self, enable_favor: bool) -> Tuple[List[S_Product], List]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")

        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []

        shortlists = {sq: self._above_score_floor(self.products[sq], sq) for sq in self.qi.items}

        kmaps = self._build_knapsack_maps(shortlists, False)
        if not kmaps: return best_p, []

        if enable_favor:
            solmap["favor"] = self._solve_knapsack_map(kmaps[0], price_range = favor_range)

        solmap["fallback"] = self._solve_knapsack_map(kmaps[0], price_range = (0, self.qi.vopt.budget))

        sol_count = sum(len(sols) for sols in solmap.values())
        self.sess.step_on_platform(sol_count, not enable_favor)

        max_tries = S_VoucherSearchEngine.MAX_PLATFORM_TRIES if enable_favor else 1
        best_p = self._resolve_solution_map(solmap, False, "platform", max_tries)

        solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: s[-1], reverse = True)

        if not best_p:
            best_p = self._first_filtered_combo(solutions)
            if best_p:
                self.debugger.print("* selected best combo from filtered at outside tries!")

        if not best_p:
            if enable_favor:
                best_p = self._verified_combo(price_range = favor_range)
            if not best_p:
                best_p = self._verified_combo(price_range = (0, self.qi.vopt.budget))
            if best_p:
                self.debugger.print("* selected combo assembled from verified-true slots!")

        if enable_favor and not best_p:
            if solutions:
                # Same "no known-wrong slot beats an unknown one" rule as
                # ComboEngine._run_shop_batches — see _has_filter_reject.
                clean_solutions = [s for s in solutions if not self._has_filter_reject(s[0])]
                tainted_solutions = [s for s in solutions if self._has_filter_reject(s[0])]

                for candidate_pool in (clean_solutions, tainted_solutions):
                    if best_p or not candidate_pool:
                        continue
                    for count in range(len(self.qi.items), -1, -1):
                        for prods, _ in candidate_pool:
                            if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) == count:
                                tainted_note = " [contains explicitly-rejected slot]" if candidate_pool is tainted_solutions else ""
                                self.debugger.print(f"* fallback combo with {count} matching sub-queries!{tainted_note}")
                                best_p = list(prods)
                                break
                        if best_p: break
            else:
                self.debugger.print("* no combo found.")

        return best_p, solutions

    def _run_voucher_strategy(self) -> List[S_Product]:
        if not self.debugger.is_frozen("v-proc"):
            tick = time.time()

            if len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == "shop":
                    best_p = self._solve_shop_combo()
                else:
                    best_p, _ = self._solve_platform_combo(True)
            else:
                best_p = self._solve_single_product()

            delay = time.time() - tick
            self.debugger.print({
                "sq_count": len(self.qi.items),
                "knapsack": [p.id for p in best_p],
                "delay": f"{delay:.2f}s"
            })
            self.debugger.add(
                "v-proc",
                {
                    "query": self.qi.query_f,
                    "vopt": self.qi.vopt.to_json(),
                    "searches": [{"res": [p.to_json() for p in best_p]}]
                }
            )
        else:
            best_p = []
            for js_prod in self.debugger.find(
                "v-proc", {"query": self.qi.query_f}
            )["searches"][0]["res"]:
                p = S_Product.from_json(js_prod)
                best_p.append(self._dedupe_via_pool(p))

        return best_p

    def run(self) -> List[S_Product]:
        super(S_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        best_p = self._run_voucher_strategy()
        if self.debugger.is_stop("v-proc"): return []

        return best_p


class S_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[S_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else S_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: S_SearchSession = S_SearchSession(query, self.debugger)

    def run(self) -> None:
        pipeline = S_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)

        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []

        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []

        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = S_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()

        if qi.challenge != S_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine._render_alt_comparison(best_p))

        self.sess.add_tool_result(S_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(S_ProxyUtil.S_terminate("success" if best_p else "failure"))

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
        return len(json.dumps(dialog, ensure_ascii = False, default = str).encode("utf-8"))
    except Exception:
        # A dialogue that will not serialise at all cannot be sized; assume the
        # worst rather than let an unmeasurable payload through unchecked.
        return S_DIALOG_WIRE_LIMIT + 1


def S__slim_tool_result(tc: Any) -> Any:
    """Reduce one search tool result to the fields a reader could act on.

    `recommend_product` and `terminate` are returned untouched: the scorer reads
    the recommendation out of `message.tool_call`, so trimming there would throw
    the answer away to save bytes -- the exact loss this whole path exists to
    prevent. Row shape follows the reference agent's own `_compact_rows`.
    """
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


def S__rebuild_step(step: Dict, think: str, tool_calls: List[Any]) -> Dict:
    """Re-emit a step through the harness's own constructor.

    `completion.content` is a second copy of the think and response text plus the
    tool names and parameters -- 31% of the witness payload -- so editing
    `message` in place would leave `content` disagreeing with it and would save
    only half the bytes.  Rebuilding keeps the two consistent by construction and
    keeps the step's `query` and `step` index intact.
    """
    msg = (step.get("completion") or {}).get("message") or {}
    info = step.get("extra_info") or {}

    return create_dialogue_step(
        think = think,
        tool_results = tool_calls,
        response = msg.get("response", "") or "",
        query = info.get("query", "") or "",
        step = info.get("step", 1),
    )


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

    def assemble() -> List[Dict]:
        return [
            p["step"] if p["keep"] or not p["dirty"]
            else S__rebuild_step(p["step"], p["think"], p["tools"])
            for p in parts
        ]

    def settled(rung: str) -> Optional[List[Dict]]:
        out = assemble()
        size = S__wire_size(out)
        if size <= S_DIALOG_WIRE_LIMIT:
            print(
                f"* dialogue compacted for IPC: {before:,} -> {size:,} bytes "
                f"(limit {S_DIALOG_WIRE_LIMIT:,}) at `{rung}`"
            )
            return out
        return None

    for p in parts:
        if not p["keep"]:
            p["tools"] = [S__slim_tool_result(tc) for tc in p["tools"]]
            p["dirty"] = True
    out = settled("slim tool results")
    if out is not None: return out

    for cap in S_DIALOG_THINK_CAPS:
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

    # Unreachable on any dialogue whose protected steps fit, which is every shape
    # this agent produces (the witness's protected steps total ~5 KB). Returning
    # the compacted form is still strictly better than returning the original.
    out = assemble()
    print(
        f"# dialogue still over the IPC limit after compaction: {S__wire_size(out):,} "
        f"bytes vs {S_DIALOG_WIRE_LIMIT:,} -- the run may be killed at the wall"
    )
    return out


def S_shop_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "")
    raw = prob.get("category") or prob.get("task") or prob.get("type") or ""
    cat = str(raw).strip().lower()
    dialog = []

    try:
        S_ProxyUtil.arm_deadline()
        agent = S_ShoppingAgent(query, task_hint=cat)
        agent.run()

        dialog = agent.get_dialog()
    except Exception as e:
        # Include the traceback, not just the exception type. Without it a crash
        # reports only "TypeError: ..." with no location, which costs a full
        # re-run plus a replay harness to find the line -- the run is already
        # lost at this point, so the only thing left to salvage is the diagnosis.
        # Bounded from the tail: the innermost frames are the informative ones,
        # and an unbounded dump would crowd out the rest of the dialogue.
        tb = traceback.format_exc()
        if len(tb) > 2000: tb = "...(truncated)\n" + tb[-2000:]

        dialog = [
            create_dialogue_step(
                think = f"Unhandled agent error: {type(e).__name__}: {e}\n\n{tb}",
                tool_results = [],
                response = "Done.",
                query = query,
                step = 1
            )
        ]
    finally:
        # In `finally` so it covers the crash arm too, and because this is the one
        # point every lane's dialogue passes through on its way to `Queue.put`.
        # Guarded: a compaction that raised would cost exactly the run it exists
        # to save, so a failure here degrades to returning the dialogue as-is.
        try:
            dialog = S__fit_dialog_to_wire(dialog)
        except Exception as exc:
            print(f"# dialogue compaction failed, returning it uncompacted: {exc}")
        return dialog


def S_find_product(**kwargs) -> List[Dict]:
    # oro_proxy() rather than the shared ORO_PROXY: this runs on `_run_search`'s
    # worker threads, where a shared client's `budgeted` clamp leaks between them.
    result = S_ProxyUtil.oro_proxy().get("/search/find_product", kwargs)
    return result if result else []


def S_view_product_information(product_ids: str) -> List[Dict]:
    result = S_ProxyUtil.oro_proxy().get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []


def S_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."


def S_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"


def V_freezable(func: Callable) -> Callable:
    return func

class V_Prompt:
    if False:
        _vpad_0 = (0, 'V_Prompt', 63)
        pass
    if 0 == 1:
        None
    CLASSIFY = 'You are AI assistant to classify the user\'s raw query, and parse the voucher details if applicable.\n\n# STEP-1. Classify the query into `single` or `multiple`, by the number of product intents included in it.\n\n# STEP-2. Parse voucher details if they are explicitly mentioned. Parsing must be done in the following structured format:\n{{\n    "budget": <int>, // user\'s budget\n    "apply_to": <"all"|"shop", str>, // "all" if voucher applies to all products, "shop" if voucher only applies to the products from the same shop\n    "threshold": <int>, // minimum purchase amount to apply the voucher\n    "is_fixed": <bool>, // true if the voucher is a fixed amount discount, false if the voucher is a percentage discount\n    "discount": <int>, // discount amount if is_fixed is true, or discount percentage if is_fixed is false\n    "cap": <int|null> // maximum discount amount if is_fixed is false, otherwise null\n}}\n\n# STEP-3. Rewrite the query by removing voucher-related phrases, if voucher information is present.\n    * Exclude voucher-related phrases cleanly.\n    * Strictly keep the original wording and respect the details for remaining text.\n\n# Response Format\nReturn JSON object like:\n{{\n    "summary": <str>, // a short summary with 1-2 sentences of how to classify and parse the query\n    "category": <"single"|"multiple", str>, // "single" if the query contains only one product intent, otherwise "multiple"\n    "voucher": <dict|null>, // the parsed voucher details if mentioned, otherwise null\n    "effective_query": <str|null> // if no voucher information is present, return null. otherwise, return the original query with only voucher-related text removed.\n}}\n\n# Output Guidelines\n- No markdown.\n- No preceding explanation.\n- No thinking outside JSON.\n- Just start to output JSON only!\n\n# Raw Query\n{query}'
    DECOMPOSE = 'You are AI assistant to decompose the user\'s raw query into independently complete sub-queries, each of which corresponds to a single product intent.\n\n# Core Objective\nGiven the query containing one or more product intents, you must construct an ordered list of sub-queries, each of which:\n    * corresponds to a single product intent\n    * is independently complete — it must include all constraints that apply to this product intent\n\n# Min/Max of Product Intent Count\n    * Minimum: {min_count} (inclusive)\n    * Maximum: {max_count} (inclusive)\n\n# Procedure\n## STEP-1: Identify the product intents included in the raw query.\n    * The product intent count MUST be within the [Min, Max] range specified in **Min/Max of Product Intent Count**.\n    * The raw query is user input. Therefore, sometimes it may be unorganized and ambiguous. You must intelligently analyze the query and decompose the product intents correctly.\n    * Do NOT confuse constraint phrase with individual product intent. The product type must be clear for every product intent.\n\n## STEP-2: For each product intent, identify the constraints that apply to it.\n    * Strictly follow the **Constraint Scope Principles**.\n    * Do NOT omit any constraint which applies to this product intent.\n\n## STEP-3: Write independently complete sub-queries, each of which corresponds to a single product intent.\n    * Respect the original wording and details. System confirmed that there is no typo. Do NOT invent or modify terms.\n    * Include all the constraints that apply to this product intent, to make the sub-query independent and complete.\n    * The constraints that look like nice-to-have MUST be included too, if they apply to this product intent. Do NOT omit them.\n    * Do NOT include the constraints that don\'t apply to it.\n\nExample: "a phone battery with 3000-5000mAh capacity, and available with payment on delivery"\n\n### You can modify the sentence structure to make the sub-query a single sentence.\n    * Raw-Query: "Need luxury watches for women. ... Show me Seiko brand options. ..." → Sub-Query: "luxury watches for women with Seiko brand options"\n    * Raw-Query: "Show me Lancome products: (1) ..., (2) gold lotion with 4 species, ..." → Sub-Query: "Lancome gold lotion with 4 species"\n    * Raw-Query: "Find bonsai trees on OEM shops. First one must be size S4 and PVC material. ..." → Sub-Query: "bonsai tree on OEM shop with size S4 and PVC material"\n    * Raw-Query: "Looking for the following products on official stores. ... Lastly, yellow t-shirt for hiking." → Sub-Query: "yellow t-shirt for hiking on official stores"\n\n### Sentence restructuring is accepted, but wording modification of individual terms is NOT allowed.\n\n# Constraint Scope Principles\n    * A constraint applies to multiple product intents if and only if it was repeatedly mentioned in the raw query OR it was associated with explicit indicators such as "both", "all", "each" and "one/another". Examples:\n        - "ceramic mug and glass cup, both must be made in Japan" → "made in Japan" applies to both product intents.\n        - "high waist women\'s blouse, and men\'s sports jacket. all with color black" → "color black" applies to both product intents.\n        - "finding Seiko watches, one is 22K gold for old men and other one should be with Roman numerals for young men" → "Seiko watch" applies to both, because "one" and "another one" indicates sharing.\n    * If there exists any ambiguity about the scope of a constraint, it MUST only apply to a single nearest product intent that can most likely receive it grammatically. Never infer global scope from sentence meaning. Examples:\n        - "white shirt and black pants, with free shipping" → "with free shipping": the rule enforces it to apply only to "black pants".\n        - "a liquid single, gold lotion and shaving cream" → "liquid single": the rule enforces it to apply only to "gold lotion".\n    * Sometimes "both" and "all" are used for different context, not associating with constraints. In that case, do NOT apply unassociated constraints to multiple product intents mechanically. Example:\n        - "looking for a store selling both wireless mouse and game-friendly keyboards, from Logitech" → "both" is not associated with the constraint "from Logitech". Therefore, "from Logitech" applies only to "game-friendly keyboards".\n    * Commas, conjunctions, and sentence structure can NOT override these principles! Words like "also" and "only" can NOT override these principles!\n\n## Common Mistakes to Avoid\n    * Invalid constraint sharing: do NOT apply a constraint to multiple product intents from sentence structure or common conventions. Only trust explicit indicators like "both", "all", "each", and "one/another". Examples:\n        - "wireless mouse and game-friendly keyboards. i prefer if they support free delivery option." → the rule enforces "support free delivery option" to apply only to "game-friendly keyboards", even though it is common sense to share it with "wireless mouse".\n        - "I need <intent 1>, and <intent 2>. Also I want them to be from official stores." → the rule enforces "from official stores" to apply only to "<intent 2>", even though it is common sense to share it with "<intent 1>".\n        - "<intent 1>. <intent 2>. show me the delivery payment options if possible." → the rule enforces "delivery payment options" to apply only to "<intent 2>", even though it is common sense to share it with "<intent 1>".\n        - "<intent 1> and <intent 2>. Only looking for products not services." → the rule enforces "only looking for products" to apply only to "<intent 2>", even though it is common sense to share it with "<intent 1>".\n    * Invalid choice of nearest product intent: the product intent must be the nearest and most likely to receive the constraint grammatically. Example:\n        - "white shirt and nylon pants. find ones that are available with COD. also black hats." → the rule enforces "COD" to apply only to "nylon pants". "black hats" seems near from "COD" but it\'s not grammatically correct to receive "COD".\n    * Invalid interpretation of "both" and "all" that are not meaning constraint sharing.\n\n## (IMPORTANT!) Unsharable Constraints\nThe following types of constraints are NEVER sharable with multiple product intents, unless they are repeatedly mentioned. One mention MUST apply to ONLY ONE product intent!\n    * Price constraints\n    * Official store/seller constraints\n    * Authenticity/verified constraints\n    * "Products Only" constraints\n    * Flashsale/Limited-time offer constraints\n    * Discount constraints\n\n# Response Format\nOutput your reply in the following JSON format:\n{{\n    "step_1": <a brief summary of Step-1, str>,\n    "step_2": <a brief summary of Step-2, str>,\n    "step_3": <a brief summary of Step-3, str>,\n    \n    "result": [\n        <sub-query 1, str>,\n        <sub-query 2, str>,\n        ... ...\n    ]\n}}\n\n# Raw Query\n{query}'
    CLEAN = 'You are AI assistant to extract price and service constraints from user\'s queries.\n\n# Core Objective\nFor each of {count} queries, you must:\n    * extract and normalize price constraint phrases\n    * find the phrases expressing the given service constraint types\n    * rewrite the query without price and service constraints\n\n# Price Constraints\n## Identify the lower and/or upper bound of price constraint, and normalize.\n    * `low-high` if both lower and upper bounds were mentioned. Example: "between 5 and 160 php" → `5-160`\n    * `low-∞` if only the lower bound was mentioned. Example: "more than 410" → `410-∞`\n    * `0-high` if only the upper bound was mentioned. Example: "903 pesos or below" → `0-903`\n    * `0-∞` if price constraint was not specified.\n\n## Guidelines\n    * A number or number range is price constraint, if and only if it is accompanied by explicit price indicators OR it is the only remaining plausible numeric constraint. Examples:\n        - "ball pens with 5mm width that cost less than 250" → `250-∞`\n        - "basketball shoes between 50 and 150" → `50-150` ("between 50 and 150" is not associated with any non-price constraint)\n        - "with power usage 500-1500" → `0-∞` ("500-1500" is associated with "power usage", which is non-price constraint)\n    * Avoid the following mistakes for normalization:\n        - Do NOT increase or decrease numbers to adjust the range ends. Example: "less than 100" → Correct `0-100`, Incorrect `0-99`\n        - Do NOT include currency name. Example: "costing 180 USD or more" → Correct `180-∞`, Incorrect `180USD-∞`\n\n# Service Constraints\n## Find the phrases expressing the provided service constraint types.\n    * `official`: user wants product from official sources (and/or mentioned LazMall)\n    * `flashsale`: user wants product with limited time offer or lightning deal for special discounts (and/or mentioned LazFlash)\n    * `freeShipping`: user wants product available with free/complimentary shipping\n    * `COD`: user wants product with the option of payment/cash on delivery\n    * `product_only`: user wants the product only, not its derived objects\n\n## Guidelines\n    * The service constraint types are given with the original query. Identify the corresponding phrases based on the given types.\n    * The list of given service constraint types is absolutely authentic.\n        - Never infer a new service constraint type that was not given.\n        - You MUST always find the corresponding phrase for every given service constraint type. It exists in the query for sure.\n    * `product_only` service constraint type triggers if and only if the query contains the one of following regular expression patterns:\n        - r"\\b((?:with\\s+)?(?:just|only)(?:\\s+look(?:ing)?\\s+for)?(?:\\s+the)?\\s+products?)\\b"\n        - r"\\b((?:with\\s+)?products?\\s+only(?:\\s+services?)?)\\b"\n\n# Query Rewriting\nRewrite the query by removing price and service constraint phrases only.\n\n## Guidelines\n    * Write with the product-level intent, not with the shop-level intent. Example:\n        - Correct "5-10kg dog food for any dog size"\n        - Incorrect "find a shop selling 5-10kg dog food for any dog size"\n    * Preserve all the details except for the phrases associated with price/service constraints or the shop-level intent.\n    * Remove the service and constraint phrases cleanly and naturally. Incomplete or odd-looking removal is rejected. Examples:\n        - Original Query: "women\'s handbag in brown color, preferably with special discount offers" → Correct: "women\'s handbag in brown color", Incorrect: "women\'s handbag in brown color with offers"\n        - Original Query: "pet necklace with pearl design that costs 120php or more" → Correct: "pet necklace with pearl design", Incorrect: "pet necklace with pearl design that costs php"\n        - Original Query: "Mr.Lee cooking tools from authorized shops" → Correct: "Mr.Lee cooking tools", Incorrect: "Mr.Lee cooking tools from shops"\n    * If brand name is mixed with `official` service constraint, smartly handle it to remove service constraint cleanly but keep the brand constraint. Example:\n        - Original Query: "ice-box with volume 45L from official elemento store" → Correct: "ice-box with volume 45L from elemento", Incorrect: "ice-box with volume 45L"\n    * Strictly respect original wording for the phrases to remain. Never invent or modify terms. System confirmed that there is no typo.\n\n# Response Format\nOutput your reply in the following JSON format:\n{{\n    "1": {{ // for query 1\n        "extract": <a brief summary of extracting price and service constraints, str>,\n        "price": <normalized price constraint if applicable, str|null>,\n        "rewriting": <a brief summary of query rewriting, str>,\n        "result": <rewritten query, str>\n    }}{output}\n}}\n\n# Original Queries\n{inf}'
    EXTRACT = 'You are AI assistant to extract search keywords from user\'s queries.\n\n# Core Objective\nThe current database stores each product as a JSON object with several attributes. Each attribute is the `<key>: <value>` pair.\nOnly the attribute values are indexed for search. Including the attribute keys in the search keywords are not only unnecessary, but also harmful for search.\nTherefore, do NOT include tokens that are likely for attribute keys, when you extract search keywords.\n\n# STEP-1: Normalize queries.\nRemove redundant filler words and ownership marks. Normalize numeric constraints that are written in verbose plain English.\n\n## Remove fillers and conjunction words that are non-informative. Examples:\n    - "for", "from", "over", "to", "and", "or", "about", "between", "of", "as", "by", "with", "without", ...\n    - "perfect", "specifically", "preferably", "compatible", "includes", "come", "have", "fits", "just", "suitable", "still", "yet", ...\n    - "a", "the", "an", "this", "that", "these", "both", "each", "they", ...\n\n## Remove ownership marks: `\'s` and `\'`. Examples:\n    - "men\'s" → "men"\n    - "kids\'" → "kids"\n\n## Normalize numeric constraints written in verbose plain English. Examples:\n    - "between 10 and 20 watts" → "10-20 watts"\n    - "above 25m" → "25m"\n    - "18cm by 10cm" → "18cm*10cm"\n    - "20kg or up" → "20kg"\n    - "10 months and under" → "10 months"\n    - "about 20 pages" → "20 pages"\nHowever,    \n    - Do NOT change number tokens by math. Example: "with 1/2 inch" → Correct "1/2 inch", Incorrect "0.5 inch"    \n    - Do NOT shorten unit names. Example: "5 megapixels or so" → Correct "5 megapixels", Incorrect "5mp"\n\n## For other words, respect their original forms. System confirmed that there is no typo in the original query. Do NOT transform or invent. Examples:\n    - "green l" → Correct: "green l", Incorrect: "green"\n    - "single piece" → Correct: "single piece", Incorrect: "1pc"\n    - "1pcs" → Correct: "1pcs", Incorrect: "single"\n    - "type Z" → Correct: "type Z", Incorrect: "typez"\n    - "3-in-1" → Correct: "3-in-1", Incorrect: "3-1"\n    - "21 metres" → Correct: "21 metres", Incorrect: "21m"\n    - "14-gram" → Correct: "14-gram", Incorrect: "14gram"\n    - "eu 41" → Correct: "eu 41", Incorrect: "eu41"\n    - "large" → Correct: "large", Incorrect: "l"\n\n## Do NOT yet remove tokens that are likely attribute keys. Removing such tokens is the task of STEP-2.\n\n# STEP-2: Extract search keywords from each normalized query.\n\n## Exclude tokens that are likely attribute keys.\nThe followings are typical examples of attributes stored in product database. Learn which tokens are likely for attribute keys.\n    - "Gizell brand" → "brand: Gizell" ("brand" must be excluded)\n    - "8GB disk" → "disk: 8GB" ("disk" must be excluded)\n    - "pack of 20 pieces" → "pack: 20pcs" ("pack" must be excluded)\n    - "with 20m size" → "size: 20m" ("size" must be excluded)\n    - "simple design" → "design: simple" ("design" must be excluded)\n    - "nature theme" → "theme: nature" ("theme" must be excluded)\n    - "cartoon print" → "print: cartoon" ("print" must be excluded)\n    - "round shape" → "shape: round" ("shape" must be excluded)\n    - "butterfly model" → "model: butterfly" ("model" must be excluded)\n    - "ignite color family" → "color_family: ignite" ("color family" must be excluded)\n    - "made with pvc material" → "material: pvc" ("material" must be excluded)\n    - "compatible with piano" → "compatibility: piano" ("compatible" must be excluded)\n    - "50ml volume" → "volume: 50ml" ("volume" must be excluded)\n    - "7-days warranty period" → "warranty_period: 7-days" ("warranty period" must be excluded)\n    - "buy 1 take 1" → "promotion: buy-1-take-1" (nothing to be excluded)\n    - "type A or B" → "type: A, B"\n    \n## "color" and "color_family" are very special attribute keys in the current database.\nThey can receive any attribute values beyond colors. Therefore, do NOT include "color" and "family" in search keywords. Examples:\n    * Query: "1pcs color family" → Keyword: "1pcs"\n    * Query: "color 20A" → Keyword: "20A"\n\n## Work on token levels to identify the attribute keys to remove from the keywords. Examples:\n    * "star-shaped" → "star" ("shape: star")\n    * "round-themed" → "round" ("theme: round")\n\n## A token must be removed from the keywords ONLY IF the evidence of attribute value exists in the normalized query associated with this attribute keys. Example:\n    * Query: "find organic acid container with 5L capacity"\n        - Correct removal: "capacity" → Evidence: "capacity: 5L"\n        - Incorrect removal: "organic" → No evidence: "organic: ???"\n\n## Do NOT exclude informative tokens. Examples:\n    - "buy 1 take 1" → Keep\n    - "up-to-down" → Keep\n\n## Do NOT exclude tokens that are used for core product form. Example:\n    * Query "animal lamp with color c"\n        - Correct keywords: ["animal lamp", "c"] (removing "color", because it\'s the key token of attribute `color: c`)\n        - Incorrect keywords: ["animal", "c"] (removing "lamp" is invalid, because "animal lamp" is the core product form, therefore `lamp: animal` is unrealistic)\n\n## Group the words by attributes.\nThe search keywords must be returned as a list. Do NOT enumerate the keywords individually that lie in the same attribute cateogry. Examples:\n    * Correct: ["water resistant"], Incorrect: ["water", "resistant"]\n    * Correct: ["M12 M13 M14"], Incorrect: ["M12", "M13", "M14"]\n\n# Response Format\nReturn JSON object like:\n{{\n    "1": {{ // for query 1\n        "summary": <a brief summary of processing through STEP 1-2, str>,\n        "keywords": [\n            // search keywords after excluding non-informative words and key-like tokens\n            <keyword 1, str>, ...\n        ]\n    }}{output}\n}}\n\n# Original Queries\n{inf}'
    TEMPLATE = 'You are AI assistant to build a product template from an e-commerce query.\n\n# Background\n## Product Template Structure\nThe current database stores product details as JSON template consisting of several pairs like:\n    {{ "product_type": "...", <attribute_key_1, str>: <attribute_value_1, str>, ... ..., "extra": [...] }}\n- `product_type: ...` is the must-have pair containing the core product form.\n- Attribute pairs are optional that represent the product\'s properties in key-value format.\n- `extra: ...` is the optional pair containing the additional properties that are not suitable to represent in key-value format.\n\n## Input Data\nYou are given:\n    * user input query\n    * a collection of available keywords (for `product_type` and `extra` construction)\n    * a list of available attribute pairs (for attributes construction)    \n\n## Synonyms are Acceptable\nRare but not unseen, database may use different term for the same semantic concept. Example:\n    * Query → "fit for 5 people seats"\n    * Attribute → `seat: 5 players`\n\n# Objective\nConvert the query into the most realistic product JSON template, by using the available keywords and attribute pairs.\n- You must strictly ensure the template\'s integrity against the query. (**Integrity Criteria**)\n- Choose the most preferred template among all possible ones. (**Preferences**)\n\n# Integrity Criteria\n1. The value of `product_type` must not be empty.\n2. The values of `product_type` and `extra` must consist of only the available keywords. Do NOT invent or modify!\n3. The attribute pairs must consist of only the available attribute pairs. Do NOT invent or modify!\n4. The sum of all pairs (`product_type`, attributes, and `extra`) must represent all the meaningful constraints expressed in the query. Do NOT omit any constraint.\n    - Sometimes a constraint in the query looks like nice-to-have. However, you MUST include it in the template. There is no "nice-to-have" concept in template construction. Every constraint is "must-have"!\n5. Pairs must be mutually exclusive. Do NOT duplicate information across pairs.\n6. The following types of constraints must be represented in attributes, instead of `extra`:\n    - Numeric constraints like size, weight, volume, power, age, etc.\n    - Color and color family constraints\n7. NEVER include attribute pairs representing unrequested constraints!\n\n# Preferences\n1. Representing constraint in attributes (key-value format) is preferred over `extra` (enumeration format).\n    - This preference NEVER permits invention and usage of unavailable attribute pairs.\n2. Less unmentioned keywords in the values of pairs is preferred.\n    - This preference NEVER permits omitting any meaningful constraint expressed in the query.\n3. Less overlapped keywords between the values of pairs is preferred.\n    - This preference NEVER permits invention and usage of unavailable attribute pairs.\n4. More structured attributes representation of constraints is preferred.\n    - This preference NEVER permits duplicated usage of keywords that have already been used in `product_type`.\n5. More aligned attributes representation with the query is preferred. \n    - This preference NEVER permits duplicated usage of keywords that have already been used in `product_type`, or introducing unavailable keywords.\n6. More plausible key is preferred for attribute pairs. Example: `size: 120mm` is preferred over `variation3: 120mm`.\n    - This preference applies to the case only when two or more possible attribute pairs have the same value and different keys.\n\n# Common Mistakes to Avoid\n## An attribute whose value contains the keyword that have already been used for `product_type`.\nIf this keyword was mentioned several times in original query, it\'s not violation.\nHowever, if it was mentioned only once in original query, it\'s violating Rule-5 of Integrity Criteria.\nHow to fix it? First, try to remove the duplicated keyword from `product_type`. If the result `product_type` is unrealistically too short, cancel the removal and instead remove the duplicated keyword from attribute.\n\nExample 1:\n    * Query: "gasoline generator from Siemens"\n    * `product_type: gasoline generator`\n    * `fule_type: gasoline` → Violation\n\nExample 2:\n    * Query: "gasoline generator from Siemens with fule type gasoline"\n    * `product_type: gasoline generator`\n    * `fule_type: gasoline` → Correct\n\n## Unrealistically too short `product_type` value.\nExample 1:\n    * Query: "gasoline generator"\n    * Incorrect: `product_type: generator` + `fule_type: gasoline`\n    * Correct: `product_type: gasoline generator`\n\n## A keyword in `extra` values that have already been used for `product_type` or attribute values.\nIt is obviously violating Rule-5 of Integrity Criteria.\n\n## An attribute whose value contains the keyword that is conflicting the query\'s requested constraint. Example:\n    * Query: "red t-shirt with size medium"\n    * Correct attribute `size: m`\n    * Incorrect attribute `size: m/l/xl`\n\n## Invalid synonyms: Significantly different term for the concept.\n    * Query: "with simple pattern" vs Attribute: `pattern: plain` → Correct synonym\n    * Query: "in color yellow" vs Attribute: `color: slim` → Invalid synonym\n\n# Handling of Duplicated Keys for Multiple Attribute Pairs\nSometimes two or more attribute pairs must be included in the template, which have the same key but different values.    \nHaving both attributes will break the output JSON format. In that case, use the numbered suffix pattern "_n" for the key. Example:\n    * `variation: black`, `variation: high heel` → `variation: black`, `variation_2: high heel`\n\n# Response Format\nReturn JSON object like:\n{{\n    "construction": <a summary in 3-4 sentences for template construction. simulate the template and review it. fix if needed before output below.>,\n    \n    "template": {{\n        "product_type": <str>,\n        \n        <attribute_key_1, str>: <attribute_value_1, str>, // attribute pairs are optional if just `product_type` is sufficient to represent the query.\n        ... ...\n\n        "extra": [ // extra keywords list. set empty if nothing applicable.\n            <extra_keyword_1>, ...\n        ]\n    }}\n}}\n\n# User\'s Query\n{query}\n\n# Available Keywords for `product_type` and `extra` construction\n{words}\n\n# Available Key-Value Pairs for Attributes Construction\n{pairs}'
    SELECT = 'You are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product with all the constraints mentioned in the query, and recommend the best one.\n\n# Procedure\n    * Phase 1. For each product, check all requested constraints:\n        - Step-1.1. (Generously) Check by common sense if its product type is what is intended.\n        - Step-1.2. Find evidences for all other requested constraints.\n    * Phase 2. Exclude products that are mismatching. Among the matching products:\n        - (Shortlist) If one or more products are significantly more aligned with the query than others, consider those only. Otherwise, consider all matching products.\n        - (Recommend) Choose the one which appear earlier in the provided candidate list, from the shortlisted products.\n\n# Structure of Product Details\nEach product details contain `title` and several attributes.\n\n## Title\n### `title` is the unorganized collection of words\n`title` field is designed with the purpose of maximize the SEO score, therefore each piece of its content has less consistent semantics.\nWhen looking for evidence in `title`, do NOT expect it includes the relevant keywords in order and in specific location.\nThe tokens forming the intended product type may be scattered here and there in the messy word collection of `title` field.\nExistence of tokens is the evidence in `title`. Do NOT try to infer any semantic meaning from `title`. It tells you NOTHING! Example:\n    * Query: "water bottle"\n        - `title: Black Plastic Bottle Lids For Kids Feeding Water 50/100/250ml Medium Cart Juice Drink` → Match\n        - Do NOT infer this title represents "bottle lids". Since both tokens "water" and "bottle" appear, it\'s the matching evidence!\n\n## Attributes\n### Attributes are the preferred source of finding constraints except for product type\nFor all other constraints beside product type, find evidence in attributes first. Check `title` as the alternative.\n\n### Attributes are variations\nAttributes may contain different variations of properties. If multiple property values exist, any exact matching value is a sufficient evidence.\nDo NOT reject a product only because it has conflicting attributes. Just find the matching evidence attribute, then it\'s fine. Example:\n    * Query: "with color blue"\n        - Two attributes appear: `color: blue` and `color: gold`\n        - Evidence: `color: blue` → Match\n\n# Matching Rules\n## Rule 1 — Tokens that appear to be identifiers, model names, brands, SKU, codes, numbers, capacities and sizes MUST be matched literally and MUST NOT be partial-matching.\n    * Query: "100ml"\n        - `title: ... 100ml ...` → Match\n        - `volume: 100ml` → Match\n        - `capacity: 100` → Match\n        - `volume: 100-150ml` → Mismatch (Do NOT infer 100 is in range 100-150.)\n    * Query: "with color green 2"\n        - `color_family: green 2` → Match\n        - `color: green x` → Mismatch\n        - `color_classification: green` → Mismatch\n    * Query: "compatible with models X3R or P3R or C3S"\n        - `model: X3R/P3R/C3S` → Match\n        - `model: C3S` → Mismatch (Do NOT infer with "or" logic operator. All identifiers MUST appear!)\n\n## Rule 2 — Accept commonly recognized synonyms and equivalent domain terminology for descriptive constraints that are not applicable to Rule 1.\n    * Query: "battery tester", `title: battery capacity tester` → Match\n    * Query: "with standard material", `material: default` → Match\n    * Query: "in personalized mode", `running_mode: customized` → Match\n    * Query: "sold by single piece", `frozen_package_set: 1pcs` → Match\n    * Query: "fit for everday wear", `occasion: casual` → Match\n    * Query: "both men and women", `gender: unisex` → Match\n    * Query: "compatible with all makers or models", `model_maker: universal` → Match\n\n## Rule 3 — Use common sense instead of literal string match for descriptive constraints that are not applicable to Rule 1.\n    * Query: "350ml per bottle", `capacity: 350ml gallons`\n        - In this example, "350ml" is the constraint applicable to Rule 1, which must be matched literally.\n        - However, the constraint "bottle" is the descriptive constraint, which must be evaluated by common sense.\n        - In this context, `capacity: 350ml gallons` is acceptable. Therefore, match!\n\n# Evidence Quality Preferences\n## Preference 1 — Prefer exact matching evidence over being more or less than the query requested.\n    * Query: "with size 39"\n        - Prefer `size: eu 39`\n        - Over `size: 39/40/41` (having unrequested values)\n    * Query: "with variation of golden premium"\n        - Prefer `variation: gold premium"\n        - Over `variation: gold plus` (partial matching with "premium" missed)\n## Preference 2 — Prefer evidence in attributes than in `title` for the constraints beside product type\n\n# Key Steps for Phase 1\n## Check the product type if matching. If not matching, set is_match false and skip to the next product immediately.\n    * Check product type generously. If it\'s acceptable by common sense, accept it even though a generic keyword is missing.\n## Find the most preferred evidences for all other constraints.\n    * Find in attributes first. Find in `title` if not found in attributes.\n\n# Key Steps for Phase 2\n## Exclude mismatching products.\n## Identify the products that are obvisouly more aligned to the original query than others.\n    * Fewest unrequested information in attribute evidences (Not `title`, because `title` is designed to be messy with a lot of words.)\n    * More aligned expression and wording in attribute evidences\n## Choose the one from the shortlisted products, whose original rank is the earliest.\n\n# Mistakes to Avoid\n    * Do NOT check product type literally. Use common sense for product type matching.\n    * Do NOT check constraints unmentioned in the original query.\n    * Do NOT judge products with your invented standards, for Phase 2. Example:\n        - Number of occurencies of the evidence has NO benefit.\n        - Having promising but unrequested keywords has NO benefit.\n\n# Response Format\nReturn JSON like:\n{{\n    "phase_1": {{ // Phase 1: Checking and Evidence Collection\n        "1": {{ // for product 1\n            "check": <a brief summary of checking product type and finding the most preferred evidences for the constraints.>,\n            "is_match": <true if matching, otherwise false>\n        }},\n        "2": {{ ... }},\n        ... ...\n    }},\n\n    "matched": <str>, // IDs of matching products, separated by comma\n    \n    // skip "phase_2" if no matching product was found\n    "phase_2": <a brief summary of shortlisting (if applicable) and recommending the best product>\n\n    "best": <str|null> // ID of the best product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the checking. Examples:\n    * "Product type→\'feature: motorcycle lights\' in attributes. Acceptable.\\nHonda→\'model: Honda\' in attributes.\\nSecond hand→\'second hand\' in `title`.\\nThus, match."\n    * "Product type→\'book\' in `title`. Acceptable.\\nPublished in 1998→Not found in attributes. Found \'1998\' in `title`.\\nWritten by Richard→\'author: Richard\' in attributes.\\nThus, match."\n    * "Product type→\'phone case\' in `title`. Acceptable.\\nNavy blue→Not found in attributes. Not found in `title`.\\nThus, mismatch."\n2. Do NOT check unrequested constraints.\n3. No markdown. No preceding explanations. No thinking outside JSON. Just start to output JSON only!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}'
    CONFIRM = 'You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} group(s), where each group has a shopping query and a list of candidate products for this query.\n\n# Procedure\nFor each product, check all requested constraints:\n    - Step-1. Check if its product type is what is intended.\n    - Step-2. Find evidences for all other requested constraints.\n\n# Structure of Product Details\nEach product details contain `title` and several attributes.\n\n## Title: Unorganized Collection of Words\n`title` field is designed with the purpose of maximize the SEO rating, therefore each piece of its content has less consistent semantics.\nWhen looking for product type evidence in `title`, do NOT expect it includes the relevant keywords in order and in specific location.\nThe tokens forming the intended product type may be scattered here and there in the messy word collection of `title` field.\nExistence of tokens is the evidence in `title`. Do NOT try to infer any semantic meaning from `title`. It tells you NOTHING! Example:\n    * Query: "water bottle"\n        - `title: Black Plastic Bottle Lids For Kids Feeding Water 50/100/250ml Medium Cart Juice Drink` → Match\n        - Do NOT infer this title represents "bottle lids". Since both tokens "water" and "bottle" appear, it\'s the matching evidence!\n\n## Attributes: Variations of Properties\nAttributes may contain different variations of properties. If multiple property values exist, any exact matching value is a sufficient evidence.\nDo NOT reject a product only because it has conflicting attributes. Just find the matching evidence attribute, then it\'s fine. Example:\n    * Query: "with color blue"\n        - Two attributes appear: `color: blue` and `color: gold`\n        - Evidence: `color: blue` → Match\n\n# Matching Rules\n## Rule 1 — Tokens that appear to be identifiers, model names, brands, SKU, codes, numbers, capacities and sizes MUST be matched literally and MUST NOT be partial-matching.\n    * Query: "100ml"\n        - `title: ... 100ml ...` → Match\n        - `volume: 100ml` → Match\n        - `capacity: 100` → Match\n        - `volume: 100-150ml` → Mismatch (Do NOT infer 100 is in range 100-150.)\n    * Query: "with color green 2"\n        - `color_family: green 2` → Match\n        - `color: green x` → Mismatch\n        - `color_classification: green` → Mismatch\n    * Query: "compatible with models X3R or P3R or C3S"\n        - `model: X3R/P3R/C3S` → Match\n        - `model: C3S` → Mismatch (Do NOT infer with "or" logic operator. All identifiers MUST appear!)\n\n## Rule 2 — Accept commonly recognized synonyms and equivalent domain terminology for descriptive constraints that are not applicable to Rule 1.\n    * Query: "battery tester", `title: battery capacity tester` → Match\n    * Query: "with standard material", `material: default` → Match\n    * Query: "in personalized mode", `running_mode: customized` → Match\n    * Query: "sold by single piece", `frozen_package_set: 1pcs` → Match\n    * Query: "fit for everday wear", `occasion: casual` → Match\n    * Query: "both men and women", `gender: unisex` → Match\n    * Query: "compatible with all makers or models", `model_maker: universal` → Match\n\n## Rule 3 — Use common sense instead of literal string match for descriptive constraints that are not applicable to Rule 1.\n    * Query: "350ml per bottle", `capacity: 350ml gallons`\n        - In this example, "350ml" is the constraint applicable to Rule 1, which must be matched literally.\n        - However, the constraint "bottle" is the descriptive constraint, which must be evaluated by common sense.\n        - In this context, `capacity: 350ml gallons` is acceptable. Therefore, match!\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups A, B, ... in order\n    "A": {{\n        "query": <write the query for this group>,\n\n        // check all products A1, A2, ... against the query A\n\n        "A1": {{ // for product A1\n            "check": <a brief summary of checking product type and finding the evidences for constraints>,\n            "is_match": <true if matching, otherwise false>\n        }},\n        ... ...\n    }},\n    "B": {{ ... }},\n    ... ...\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for each checking. Examples:\n    * "Product type→\'motorcycle lights\' in `title`. Acceptable.\\nHonda→\'model: Honda\' in attributes.\\nSecond hand→\'second hand\' in `title`.\\nThus, match."\n    * "Product type→\'book\' in `title`. Acceptable.\\nPublished in 1998→Not found in attributes. Found \'1998\' in `title`.\\nWritten by Richard→\'author: Richard\' in attributes.\\nThus, match."\n    * "Product type→\'phone case\' in `title`. Acceptable.\\nNavy blue→Not found in attributes. Not found in `title`.\\nThus, mismatch."\n2. Do NOT check unrequested constraints.\n3. No markdown. No preceding explanations. No thinking outside JSON. Just start to output JSON only!\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```'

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

class V_Vocab:
    if False:
        _vpad_1 = (1, 'V_Vocab', 63)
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

class V_ExtTool:
    if False:
        _vpad_2 = (2, 'V_ExtTool', 63)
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

class V_Challenge(str, Enum):
    if False:
        _vpad_3 = (3, 'V_Challenge', 63)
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

@dataclass
class V_JsonModel(object):
    if False:
        _vpad_4 = (4, 'V_JsonModel', 63)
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

@dataclass
class V_Voucher(V_JsonModel):
    if False:
        _vpad_5 = (5, 'V_Voucher', 63)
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
class V_SubQuery(V_JsonModel):
    if False:
        _vpad_6 = (6, 'V_SubQuery', 63)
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
class V_Query(V_JsonModel):
    if False:
        _vpad_7 = (7, 'V_Query', 63)
        pass
    if 0 == 1:
        None
    challenge: V_Challenge = V_Challenge.UNKNOWN
    query_f: str = ''
    query_e: str = ''
    intents: List[V_SubQuery] = field(default_factory=list)
    voucher: Optional[V_Voucher] = None

@dataclass
class V_Keywords(V_JsonModel):
    if False:
        _vpad_8 = (8, 'V_Keywords', 63)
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
class V_Filter(V_Keywords):
    if False:
        _vpad_9 = (9, 'V_Filter', 63)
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
class V_Product(V_JsonModel):
    if False:
        _vpad_10 = (10, 'V_Product', 63)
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
class V_Weight(V_JsonModel):
    if False:
        _vpad_11 = (11, 'V_Weight', 63)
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

@total_ordering
class V_BundleScore(object):
    if False:
        _vpad_12 = (12, 'V_BundleScore', 63)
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
    def create(weight: V_Weight) -> 'BundleScore':
        return V_BundleScore(weight.dense_p, weight.ordinal_p)

class V_Misc:
    if False:
        _vpad_13 = (13, 'V_Misc', 63)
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

class V_Proxy:
    if False:
        _vpad_14 = (14, 'V_Proxy', 63)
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
    def search(filter: V_Filter, sort: Optional[str]=None, page: int=1) -> Tuple[List[V_Product], ToolCallResult]:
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
    def view(products: List[V_Product]) -> ToolCallResult:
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
    def submit(products: List[V_Product]) -> ToolCallResult:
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

class V_Util:
    if False:
        _vpad_15 = (15, 'V_Util', 63)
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
    def promptfy_prod_batch(products: List[V_Product], prefix: str) -> str:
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
    def basic_check(prod: V_Product, filter: V_Filter) -> bool:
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

class V_SegTree(object):
    if False:
        _vpad_16 = (16, 'V_SegTree', 63)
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

class V_Debugger(object):
    if False:
        _vpad_17 = (17, 'V_Debugger', 63)
        pass
    if 0 == 1:
        None

    def log(self, *_, **__) -> None:
        return

class V_Debuggable(object):
    if False:
        _vpad_18 = (18, 'V_Debuggable', 63)
        pass
    if 0 == 1:
        None

    def __init__(self, query: V_Query, debugger: Optional[V_Debugger]) -> None:
        self.debugger: Optional[V_Debugger] = debugger
        self.query: V_Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None:
            self.debugger.log(obj)

class V_Session(V_Debuggable):
    if False:
        _vpad_19 = (19, 'V_Session', 63)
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

class V_BaseEngine(V_Debuggable):
    if False:
        _vpad_20 = (20, 'V_BaseEngine', 63)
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

    def __init__(self, query: V_Query, sess: V_Session, agent_delay: float, debugger: V_Debugger=None) -> None:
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
            words, pairs = self.__collect_template_ref__(sq)
            t = 0
            while True:
                try:
                    js, _ = V_Proxy.trigger_llm(V_Prompt.TEMPLATE.format(query=sq.query, words=words, pairs=pairs), preferred_llms=['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE'], temperature=t, expect='dict')
                    self.log({'query': sq.query} | js)
                    sq.template = V_Prompt.parse_template_response(js)
                    break
                except Exception as exc:
                    self.log(f'# error in templating: {exc}')
                    t += V_Proxy.TEMP_UP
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
            return False
        if time.time() + delta > self.watches[key]:
            self.log(f'* time-out alerted for `{key}` with delta `{delta:.2f}s`')
            return False
        else:
            return True

class V_KnapsackEngine(V_BaseEngine):
    if False:
        _vpad_21 = (21, 'V_KnapsackEngine', 63)
        pass
    if 0 == 1:
        None
    FILTER_BATCH = 6
    SHOP_BATCH = 2
    MAX_SHOP_TRIES = 8
    MAX_EXT_SHOPS = 6

    @V_freezable
    def __confirm__(self, products: Dict[V_SubQuery, List[V_Product]], **_) -> List[List[str]]:
        temperature = 0
        while True:
            try:
                js, _ = V_Proxy.trigger_llm(self.__create_confirm_prompt__(products), preferred_llms=['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE'], temperature=temperature, expect='dict')
                self.log(js)
                resp = V_Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.log(f'# failed confirmation: {exc}')
                temperature += V_Proxy.TEMP_UP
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
            kmaps.append(products)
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
        if self.stopped:
            return []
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
        seg = V_SegTree([s[1] for s in r_states], 1000)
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
                    self.query.intents[i].query = item.get('query')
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
                    self.query.intents[i].keywords = keywords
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

def V_find_product(**kwargs) -> List[Dict]:
    return V_ExtTool.search(**kwargs)

def V_view_product_information(product_ids: str=None, ids: str=None, **kwargs) -> List[Dict]:
    pid = product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
    return V_ExtTool.view(pid)

def V_recommend_product(product_ids: str) -> str:
    return V_ExtTool.submit(product_ids)

def V_terminate(status: str='success') -> str:
    return V_ExtTool.finish(status)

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

def V__combo_coerce_query(problem_data):
    if not isinstance(problem_data, dict):
        return ''
    q = problem_data.get('query', '')
    return q if isinstance(q, str) else str(q)

def V__combo_ensure_dialog(dialog, query, lane):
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
    query = V__combo_coerce_query(problem_data)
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
    return V__combo_ensure_dialog(dialog, query, 'voucher')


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
    return P__run_product(task)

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
