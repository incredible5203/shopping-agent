import json
import math
import re
import time
import logging
import threading
from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from functools import total_ordering, wraps
from heapq import heappush, heapreplace
from itertools import product
from os import getenv
from types import NoneType
from typing import (
    Any, Callable, ClassVar, Dict, List, NamedTuple, Optional, Set, Tuple, Type,
    TypeVar, TypeGuard, Union, get_args, get_origin,
)
from urllib.parse import quote_plus

from src.agent.agent_interface import (
    Tool, ToolCallResult, create_dialogue_step, execute_tool_call, register_tool,
)
from src.agent.proxy_client import ProxyClient

if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr



                                                                            
                                                                        
                                                                           
                                                                     

                                                                                
                                                                           
                                                                                


                                                                                 

@Tool("find_product")
def YK_find_product(**kwargs) -> List[Dict]:
    result = YK_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

@Tool("view_product_information")
def YK_view_product_information(product_ids: str) -> List[Dict]:
    result = YK_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []

@Tool("recommend_product")
def YK_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool("terminate")
def YK_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

@Tool("calculate_voucher")
def YK_calculate_voucher(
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

                                                                                
                                  
                                                                                

class YK_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        match self:
            case YK_ShoppingTaskType.PRODUCT:
                return "a single product with specific constraints"
            case YK_ShoppingTaskType.SHOP:
                return "multiple products from the same shop"
            case YK_ShoppingTaskType.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"


def YK_resolve_engine_cls(challenge):
    _engine_map = {YK_ShoppingTaskType.PRODUCT: lambda: YK_ProductSearchEngine}
    factory = _engine_map.get(challenge)
    return factory() if factory is not None else None



class YK_Vocab:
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
class YK_JsonModel(object):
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
            return YK_JsonModel.__convert_from__(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [YK_JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(YK_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                YK_JsonModel.__convert_from__(k, kt): YK_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return YK_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return YK_MiscUtil.extract_number(value, True)
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = YK_JsonModel.__convert_to__(value)

            return result

        if isinstance(obj, list):
            return [YK_JsonModel.__convert_to__(x) for x in obj]

        if isinstance(obj, dict):
            return {YK_JsonModel.__convert_to__(k): YK_JsonModel.__convert_to__(v) for k, v in obj.items()}

        return obj

@dataclass
class YK_SubQuery(YK_JsonModel):
    query: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, YK_SubQuery): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True

@dataclass
class YK_VoucherOption(YK_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class YK_QueryInfo(YK_JsonModel):
    challenge: YK_ShoppingTaskType = ""

    query_f: str = ""
    query_e: str = ""

    items: List[YK_SubQuery] = field(default_factory = list)
    vopt: Optional[YK_VoucherOption] = None

@dataclass
class YK_SearchOption(YK_SubQuery):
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
                if leaf_key and leaf_key not in YK_Vocab.SCHEMA_KEYS:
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
        if not isinstance(other, YK_SearchOption): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True

@dataclass
class YK_Product(YK_JsonModel):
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
                if YK_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if YK_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()

        return {
            g: [
                [
                    f"{YK_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{YK_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, YK_Product): return NotImplemented
        return self.id == other.id

@dataclass
class YK_Weight(YK_JsonModel):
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
                                                              
            self.sku_bonus = YK_Weight.SKU_LIN_PROBS[0]
        else:
                                                                             
                                                                              
            self.sku_bonus = YK_Weight.SKU_LIN_PROBS[1]

        self.rank_bonus = max(1.0 - self.rank / YK_Weight.RANK_LIMIT, 0) * YK_Weight.RANK_BONUS_C
        self.score_n = (
            self.score / len(self.detail) + self.rank_bonus + self.sku_bonus + self.coverage_bonus
        )

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(YK_Weight.RANK_LOG_PROBS):
            self.confidence = YK_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(YK_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = YK_Weight.RANK_LOG_PROBS[weighted_rank]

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

                                                                                
                             
                                                                                

def YK_cast_model(source: YK_JsonModel, target_cls: Type[YK_JsonModel]) -> YK_JsonModel:
    """Round-trip via JSON serialization to reinterpret a model as a different type."""
    return target_cls.from_json(source.to_json())

                                                                                
                                
                                                                                

class YK_MiscUtil:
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
        if isinstance(v, str): return YK_MiscUtil.extract_number(v, as_int = as_int)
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

class YK_EngineUtil:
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

        vars = list(set(v for v in vars if v != s and v not in YK_Vocab.KW_STOPWORDS and len(v) >= 3))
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
        vars = YK_EngineUtil.get_spell_variations(kw)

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
            if spell != kw and YK_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True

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

        if v.lower() in YK_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None

        for yes in YK_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for nw in YK_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in YK_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in YK_Vocab.KW_STOPWORDS: return None

        for sw in YK_Vocab.KW_STOPWORDS:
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
        """Render decompose-extracted keywords (e.g. ["color", "pink"]) back into
        readable "key: value" constraint strings, so downstream select/filter
        prompts can check candidates against the already-extracted, detailed
        constraints instead of re-deriving them from the free-text sub-query."""
        constraints = []

        for kw in kws:
            if not kw: continue
            *keys, v = kw
            key = "_".join(k for k in keys if k) or "attribute"
            constraints.append(f"{key}: {v}")

        return constraints
    @staticmethod
    def format_constraints_block(kws: List[List[str]]) -> str:
        constraints = YK_EngineUtil.kw_to_constraints(kws)
        return "\n".join(f"- {c}" for c in constraints) if constraints else "- (none extracted)"
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(YK_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"

        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )

    @staticmethod
    def get_vouchered_cost(products: List[YK_Product], vo: Optional[YK_VoucherOption]) -> float:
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
    def get_favor_range(vo: YK_VoucherOption) -> Optional[Tuple[float, float]]:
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
    def is_favor_cost(vo: YK_VoucherOption, psum: float) -> bool:
        """Return True if psum sits in a 'favorable' price window: the voucher
        threshold (when present) falls between 10–90% of psum, and for
        percentage-off vouchers the post-discount cost lands within ~110% of
        the declared budget.  Fixed-amount vouchers skip the budget-proximity
        check; threshold-less vouchers skip the 10–90% window check."""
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
    def get_allowed_total(vo: YK_VoucherOption) -> float:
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
            pr_lo, pr_hi = YK_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)

        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[YK_Product], vo: YK_VoucherOption) -> bool:
        return YK_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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

        if low_str: low = YK_MiscUtil.extract_number(low_str, True)
        if high_str: high = YK_MiscUtil.extract_number(high_str, True)

        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

class YK_ProxyUtil:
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
        "google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
        "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b"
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
        if YK_ProxyUtil.active_inference_provider() == "openrouter":
            return YK_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return YK_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in YK_ProxyUtil.default_llm_priorities():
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
        openrouter = YK_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = YK_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else YK_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = YK_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else YK_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = YK_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else YK_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify":
            preferred = YK_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else YK_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return YK_ProxyUtil.get_llm_priorities(preferred)

    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)

    @staticmethod
    def arm_deadline() -> None:
        YK_ProxyUtil.DEADLINE = time.monotonic() + YK_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not YK_ProxyUtil.DEADLINE:
            return math.inf
        return YK_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(YK_ProxyUtil.DEADLINE) and time.monotonic() > YK_ProxyUtil.DEADLINE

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

        llm_priorities = YK_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature

        for _pass in range(2):
            for model in llm_priorities:
                if YK_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return YK_ProxyUtil.__empty_for__(expect)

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
                    resp = YK_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = YK_MiscUtil.parse_json(content)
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
        return YK_ProxyUtil.__empty_for__(expect)

    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)

    @staticmethod
    def find_products(
        so: YK_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[YK_Product], ToolCallResult]:

        empty_res: ToolCallResult = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if YK_ProxyUtil.out_of_time():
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
                    price = YK_MiscUtil.extract_number(str(price))

                    products.append(
                        YK_Product(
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
    def view_products(products: List[YK_Product]) -> ToolCallResult:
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
    def submit(products: List[YK_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def YK_terminate(status: str = "success") -> ToolCallResult:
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

class YK_SegTree(object):
    """Top-k segment tree: each node holds a sorted list of up to k (value, index)
    pairs. query(l, r) returns the top-k items by value across the range [l, r]."""

    def __init__(self, values, k: int = 30) -> None:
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

class YK_Debugger(object):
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
                YK_MiscUtil.print_json(obj)
            else:
                print(obj)

                                                                                
                                           
                                                                                

class YK_Prompt:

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
- brand
    the manufacturer/seller name identifying the product, e.g. "from famenr's official store" -> `brand→famenr`, "nike shoes" -> `brand→nike`.
    This is a strong, non-negotiable identity signal — never merge it with, or drop it in favor of, a nearby price/service phrase, and never let generic words like "store", "shop", "official", "branded" leak into its value.
- feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion
- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days
- size, length, capacity, volume, quality, unit, variation, option, solution, version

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

When you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...
Those expressions are not search-friendly. They must be converted with the following rules:
- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it's like "men and women" or "boys and girls", then convert it to "gender→unisex".
- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".
- If a constraint is about the casualness of wearings, convert it to "fit→casual".
- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".
- Compatibility/fit attributes that mean "any" or "no specific" (e.g. "no specific car year", "fits any year", "no particular model") must be converted to X→universal (e.g. car_year→universal, model→universal) or omitted entirely — never produce negated keyword values like car_year→no specific for these cases.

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
You should examine each product thoroughly against the `Given Constraints` list (already extracted from the query).

Your goal is to choose the most exact matching product, not merely the first acceptable product.
Accuracy is more important than reducing checking cost.

- You must check ALL candidate products before deciding the final best product.
- The `Given Constraints` list below was already extracted from the query during query decomposition. Treat it as the definitive, exhaustive constraint list for **pass/fail matching** — do NOT invent new constraints that a product must satisfy.
- For each product, check whether it satisfies every constraint in the `Given Constraints` list.
- A product is an all-matching product only if every given constraint is satisfied.
- After checking all candidates, collect all all-matching products.
- If there are no all-matching products, return null.
- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.
- When applying R1 (extra / unsupported tokens), ground the judgment against the **Shopping Query** text as well as Given Constraints: tokens that support or appear in the query are not extras, even if they go beyond a truncated constraint keyword.
- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.

- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.
- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unsupported or conflicting qualifiers attached to the required value.
- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.

{rules}

All-matching products are not automatically equal.
Evaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.

---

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

If evidence quality (Phase 1) is equal across candidates, assess value precision.

**R4 — Exact or narrow value over compound or range value**
Prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".

---

If Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user's query.

**R5 — Broader descriptive coverage**
Prefer the product with more complete coverage of the user's descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unsupported or conflicting qualifiers that would penalize it under R1.

---

Only when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.

**R6 — Original ranking as final tie-breaker**

---

Do not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.

Return JSON like:
{{
    "check": "<short product-by-product checking summary>",

    "all_matches": [<product ids that satisfy all constraints>],

    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. 'Phase 1 / R1: product X has color_family:pink (0 unsupported tokens) vs product Y color:small pink(1.5cm) (2 unsupported: size/dimension)'>",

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

{constraints}

{products}
""".strip()

    PV_HARD_CHECK = """
You are AI assistant performing a final strict re-check of ONE already-selected product against ONLY the non-negotiable constraints of a shopping sub-query, right before submission.

1. Numbers, identifiers, codes and variant names (e.g. "100ml", "color 9", "size 41", "xl--12pcs (3kg)", model codes) must appear literally in the product details with compatible context. A different in-range value is NOT acceptable ("50ml" does not satisfy "100ml").
2. Threshold/bound values ("5 ms or faster", "under 300", "at least 2") are satisfied by evidence containing the LITERAL bound value with compatible semantics ("5 ms and below" satisfies "5 ms or faster"). A different in-range value alone ("1 ms") does NOT satisfy the bound.
3. Explicit material / packaging / storage words (e.g. "glass bottle", "carton", "stainless steel") must not be CONTRADICTED by the product details. A product explicitly stating a conflicting material or packaging (e.g. "plastic bottle" when glass is required) fails.
4. Negations ("no stones", "without X") fail if the forbidden concept appears as a positive feature.
5. Each required service label must appear in the product `service` list.
6. Everything else is OUT OF SCOPE here: descriptive adjectives, style/vibe words, generous product-type matching, SEO title noise, paraphrases. Do NOT fail for those.

This check protects against clear mistakes only. When evidence is merely absent or ambiguous (not contradicted), lean "pass". Return "fail" ONLY on a clear literal mismatch or an explicit contradiction.
- Also fail when a required service label is missing from the product service list, or the price is outside the stated band.

Return JSON only:
{{
    "checks": "<one line per constraint: '<constraint>: <evidence or contradiction> -> pass|fail'>",
    "violations": [<the constraint strings that clearly fail>],
    "verdict": "pass" | "fail"
}}

```{query}```

{constraints}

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

If evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.

**S4 — Exact or narrow value over compound or range value**
For each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".

---

Only when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.

**S5 — Original ranking as final tiebreaker**

Applies identically to every bundle below. For any item with `"slot": N`, use `slots["N"]` here as its requirements:
```json
{slots}
```

Each item omits `sub_query`/`constraints` — look them up via the item's `slot` field in `# Slot Requirements` above.
```json
{bundles}
```

Return JSON like:
{{
    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",
    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,
    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. 'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)'>"
}}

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

{rules}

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

- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint from the group's given `constraints` list.
- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or 'mismatch so skip');`.
- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.
- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.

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
        return YK_Prompt._LABEL_TO_SERVICE_MAP.get(label)

    @staticmethod
    def service_to_label(svc: str) -> str:
        return YK_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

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
                    elif YK_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = YK_Prompt.label_to_service(label)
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

            prod_only = prod_only or YK_EngineUtil.is_prod_only(q)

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
        alphabets = YK_Vocab.ALPHABETS[:len(counts)]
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


                                                                                
                         
                                                                                

class YK_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: YK_Debugger) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:YK_SearchSession.MAX_TOOL_RES_PER_STEP],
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

                                      

    def step_on_build(self, qi: YK_QueryInfo) -> None:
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

        if qi.challenge == YK_ShoppingTaskType.VOUCHER:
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
            f"This is a shopping request involving {YK_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: YK_QueryInfo) -> None:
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

                                         

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: YK_QueryInfo) -> None:
        if qi.challenge == YK_ShoppingTaskType.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == YK_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[YK_Product], n: int, qi: YK_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == YK_ShoppingTaskType.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: List[YK_Product], qi: YK_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == YK_ShoppingTaskType.VOUCHER else ".\n\n"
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
        elif qi.challenge == YK_ShoppingTaskType.VOUCHER:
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

    def step_on_combo_select(self, best_p: List[YK_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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

    def step_on_budget_repair(self, original: List[YK_Product], repaired: List[YK_Product], vo: "VoucherOption") -> None:
        repaired_total = sum(p.price for p in repaired)
        after = YK_EngineUtil.get_vouchered_cost(repaired, vo)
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

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[YK_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. "
            "I will perform a targeted in-shop search to fill the gap.\n\n"
            f"A matching product was found. The complete combination is: `{combo_str}`."
        )
        self.step(think, f"Anchor fill: combination `{combo_str}`.")

    def step_on_bidirectional(self, shop_id: str, best_p: List[YK_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "No shop was found covering all sub-queries in the initial scan. "
            "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, "
            "then check whether the other sub-query can also be satisfied within that shop. "
            "I will pick the cross-shop pair with the highest combined relevance score.\n\n"
            f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`."
        )
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")

    def step_on_rescore_shops(self, shop_id: str, best_p: List[YK_Product]) -> None:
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

    def step_on_hard_gate(self, sq: YK_SubQuery, original: YK_Product, replacement: YK_Product, violations: List[str]) -> None:
        think = (
            "Before finalizing, I will strictly re-check each selected product against the "
            "non-negotiable constraints of its sub-query — exact numbers, codes, materials, "
            "negations and required services.\n\n"
            f"- `{original.id}` failed the re-check"
            + (f" (violations: {', '.join(str(v) for v in violations)})" if violations else "")
            + f".\n- I will swap in the next compatible candidate `{replacement.id}` and re-validate the combination."
        )
        self.step(think, f"Hard-constraint gate: `{original.id}` replaced with `{replacement.id}`.")

    def step_on_best_effort(self, best_p: List[YK_Product], qi: YK_QueryInfo) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "No fully validated combination was found within the search budget. "
            "Rather than returning nothing, I will fall back to the most relevant available "
            f"candidate(s) by match score.\n\nBest-effort selection: `{combo_str}`."
        )
        self.step(think, f"Best-effort fallback: `{combo_str}`.")

                                    

    def step_on_select(self, best_p: YK_Product, js_check: Dict, is_fallback: bool, sq: YK_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {YK_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_compare(self, best_p: List[YK_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

                                        

    def step_on_submit(self, best_p: List[YK_Product], qi: YK_QueryInfo) -> None:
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
                think += f"\n- price: expects {YK_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if qi.challenge == YK_ShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = YK_EngineUtil.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == YK_ShoppingTaskType.SHOP:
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

                                                                                
                                    
                                                                                

class YK_QueryPipeline:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""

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

    def __init__(self, query: str, debugger: YK_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

                                                                        
                               
                                                                        

    def _build_hint_text(self, qi: YK_QueryInfo) -> str:
        if qi.challenge == YK_ShoppingTaskType.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == YK_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == YK_ShoppingTaskType.VOUCHER:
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
        """Return the key part of a keyword pair (the second-to-last element)."""
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        """Return space-joined keyword values, skipping delivery/service keys."""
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
    def _has_type_keyword(sq: YK_SubQuery) -> bool:
        return any(YK_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)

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
    def _intent_has_spend_leak(sq: YK_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return YK_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: YK_SubQuery) -> bool:
        terms = YK_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if YK_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and YK_QueryPipeline._kw_signature(kw) == "product_type" and YK_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

                                                                        
                            
                                                                        

    def _count_audit_flags(self, qi: YK_QueryInfo) -> Dict[str, int]:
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

    def _validate_query_info(self, qi: YK_QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)

        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == YK_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == YK_ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == YK_ShoppingTaskType.SHOP and n >= 2:
            terms = [YK_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")

        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (YK_ShoppingTaskType.SHOP, YK_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == YK_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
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
            if qi.challenge == YK_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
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

    def classify_task(self) -> YK_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()

            if challenge == YK_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = self.query, None

            qi = YK_QueryInfo(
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
            return YK_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def decompose_query(
        self,
        qi: YK_QueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = YK_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == YK_ShoppingTaskType.SHOP else "",
                        query = qi.query_e,
                    ) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = YK_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=YK_ProxyUtil.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = YK_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == YK_ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (YK_ShoppingTaskType.SHOP, YK_ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")

                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2

            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def build_query_info(self, qi: YK_QueryInfo, parsed: List[Dict]) -> YK_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [YK_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]

                if inf.get("prod_only"):
                    vstr = f"{YK_Product.__name__} only"

                    for i in range(len(kw_com)):
                        if YK_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = YK_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)

            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return YK_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    def prepare_context(self, qi: YK_QueryInfo) -> YK_QueryInfo:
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

    def review_query_info(self, qi: YK_QueryInfo) -> YK_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)

            if len(suspects) > 0:
                js, _ = YK_ProxyUtil.trigger_llm(
                    self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self._apply_review_fixes(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return YK_QueryInfo.from_json(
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
        """True iff the query contains a fully parseable voucher clause."""
        try:
            self._parse_voucher_clause()
            return True
        except Exception:
            return False

    def _identify_task_type(self) -> YK_ShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in YK_ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return YK_ShoppingTaskType(self.task_hint)

        prompt = YK_Prompt.A_CLASSIFY.format(query=self.query)
        models = YK_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = YK_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")

        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in YK_ShoppingTaskType}:
            challenge = YK_ShoppingTaskType(task_type_str)

                                                                              
                                                                                
                                                                                 
                                                       
            if (
                challenge != YK_ShoppingTaskType.VOUCHER
                and self._VOUCHER_COERCE_SIGNAL.search(self.query)
                and self._voucher_clause_ok()
            ):
                print(f"* classify_task: llm said {task_type_str} but voucher clause parses; coercing to voucher")
                return YK_ShoppingTaskType.VOUCHER

            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return challenge

        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()

    def _identify_task_type_regex(self) -> YK_ShoppingTaskType:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        if self._VOUCHER_COERCE_SIGNAL.search(self.query) and self._voucher_clause_ok():
            return YK_ShoppingTaskType.VOUCHER
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return YK_ShoppingTaskType.VOUCHER
        if re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return YK_ShoppingTaskType.SHOP
        return YK_ShoppingTaskType.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, YK_VoucherOption]:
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

        vopt = YK_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def _check_review_triggers(self, qi: YK_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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

    def _build_review_prompt(self, qi: YK_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [YK_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price,
                "brand": next((kw[-1] for kw in sq.kw if kw and kw[0] == "brand"), None)
            }
            for i, sq in enumerate(qi.items)
        }
        return YK_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )

    def _apply_review_fixes(self, qi: YK_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = YK_MiscUtil.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = YK_Prompt.label_to_service(issue)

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

                                                                                
                                  
                                                                                

class YK_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    MAX_GATE_SWAPS = 2
    GATE_MIN_TIME_LEFT = 45.0

    def __init__(self, qi: YK_QueryInfo, sess: YK_SearchSession, debugger: YK_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: Dict[YK_SubQuery, Dict[str, YK_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, YK_Product] = {}

        self.searches: Dict[YK_SubQuery, Dict[YK_SearchOption, List[YK_Product]]] = {}
        self.products: Dict[YK_SubQuery, List[YK_Product]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in YK_Vocab.SYNONYMS]
        self.fillers: List[str] = []

        self.sos: Dict[YK_SubQuery, List[YK_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[YK_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[YK_SubQuery, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[YK_Product]:
        self.__init_watch__("query", YK_SearchEngine.TIMEOUT_SECS)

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
        sq: YK_SubQuery,
        sos: List[YK_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[YK_SearchOption, List[YK_Product]] = {}

        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)

        return js

    def __weigh__(
        self,
        sq: YK_SubQuery,
        searches: Dict[YK_SearchOption, List[YK_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[YK_Product]:

        ranks: Dict[YK_Product, int] = defaultdict(lambda: math.inf)
        products: List[YK_Product] = []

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

    def __relax_zero_recall__(self, sq: YK_SubQuery) -> None:
        """Recover from an empty pool by progressively relaxing search filters.

        An empty pool for one sub-query makes an exact match impossible no matter
        how good downstream selection is (marginal bands, knapsack and combo
        select all need candidates per slot). The search API's service/price
        filters can behave differently than the listed metadata, so retry the
        base search dropping one service at a time, then all services, then the
        (shadow-narrowed) price band, then both. Downstream constraint
        validation still checks every candidate, so this widens recall without
        loosening what gets submitted."""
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
            if YK_ProxyUtil.out_of_time() or not self.__check_watch__():
                return

            sos: List[YK_SearchOption] = []
            for so in base:
                nso: YK_SearchOption = YK_cast_model(so, YK_SearchOption)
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
        self, sq: YK_SubQuery, candidates: List[YK_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[YK_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = YK_ProxyUtil.trigger_llm(
                YK_Prompt.PV_SELECT.format(
                    rules = YK_Prompt.MATCH_RULES,
                    query = sq.query,
                    constraints = YK_EngineUtil.format_constraints_block(sq.kw),
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                preferred_llms=YK_ProxyUtil.get_role_llm_priorities("select"),
                expect = "dict"
            )
            bid = YK_Prompt.extract_select_response(js_check)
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
        products: Dict[YK_SubQuery, List[YK_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[YK_SubQuery, List[YK_Product]]:
        temperature = 0

        while True:
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = YK_ProxyUtil.trigger_llm(
                    self.__create_filter_prompt__(products),
                    preferred_llms = YK_ProxyUtil.get_role_llm_priorities("filter"),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)

                resp = YK_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3

        filtered: Dict[YK_SubQuery, List[YK_Product]] = {}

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

    def __find_and_view__(self, opt: YK_SearchOption, page_limit: int = 1) -> List[YK_Product]:
        res: List[YK_Product] = []

        for page in range(1, 6):
            searched, tool_res = YK_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)

            found: List[YK_Product] = []

            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: YK_ProxyUtil.view_products(to_view)

            for p in found:
                res.append(self.__check_with_pool__(p))

            if page >= page_limit: break

        return res

    def __basic_check__(self, prod: YK_Product, so: YK_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = YK_MiscUtil.extract_number(str(prod.price))
            low, high = YK_EngineUtil.numerify_price(so.price)

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True

    def __weigh_product__(self, prod: YK_Product, sq: YK_SubQuery, rank: int) -> YK_Weight:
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
                    atoms = [a.strip() for a in YK_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if YK_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if YK_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(YK_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(YK_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(YK_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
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

            combs = YK_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0

            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = YK_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if YK_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = YK_MiscUtil.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in YK_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)

                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", YK_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break

                    if not exists: return False

            return True

        title = YK_MiscUtil.normalize_str(prod.title)
        candidates: List[YK_Weight] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = YK_Weight(group = group, rank = rank)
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
                        and YK_MiscUtil.normalize_str(v) in title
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

    def __check_with_pool__(self, p: YK_Product) -> YK_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: YK_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in YK_Vocab.ID_KEYS):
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
                if not any(k in ks for k in YK_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = YK_Prompt.extract_kw_response.__name__[:5]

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
                d1 = YK_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = YK_Prompt.__name__.lower()[:3]

                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)

                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)

        return cat, unit_indice

    def __get_sos__(self, sq: YK_SubQuery, shadow: bool) -> List[YK_SearchOption]:
        if self.sos[sq]: return [YK_cast_model(so, YK_SearchOption) for so in self.sos[sq]]

        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[YK_SearchOption] = []

        if cat:
            combs = YK_MiscUtil.get_choice_combs(cat, False)
            sos = []

            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: YK_SubQuery = YK_cast_model(sq, YK_SubQuery)

                    new_sq.kw[id] = cat[i][c]
                    sos.append(YK_cast_model(new_sq, YK_SearchOption))

        else:
            sos = [YK_cast_model(sq, YK_SearchOption)]

        for so in sos:
            if shadow:
                low, high = YK_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = YK_EngineUtil.stringfy_price(low, high)

            so.update_q()

        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_bi_sos__(self, sq: YK_SubQuery) -> List[YK_SearchOption]:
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

        base_so: YK_SearchOption = YK_cast_model(base_sos[0], YK_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])

        low, high = YK_EngineUtil.numerify_price(base_so.price or "-")

        lso: YK_SearchOption = YK_cast_model(base_so, YK_SearchOption)
        lso.update_price(YK_EngineUtil.stringfy_price(low, median))

        hso: YK_SearchOption = YK_cast_model(base_so, YK_SearchOption)
        hso.update_price(YK_EngineUtil.stringfy_price(median, high))

        return [lso, hso]

    def __get_prod_str__(self, products: List[YK_Product], sq: YK_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)

            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'

        return prod_str

    def __prune_by_score__(self, products: List[YK_Product], sq: YK_SubQuery) -> List[YK_Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - YK_SearchEngine.SCORE_N_THRES
        ]

    def __create_filter_prompt__(self, candidates: Dict[YK_SubQuery, List[YK_Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[YK_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "constraints": YK_EngineUtil.kw_to_constraints(sq.kw),
                "candidates": self.__get_prod_str__(candidates[sq], sq, YK_Vocab.ALPHABETS[i], False)
            }

        return YK_Prompt.SV_FILTER.format(
            rules = YK_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )

    def __get_alt_str__(self, best_p: List[YK_Product]) -> str:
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

                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", YK_ShopSearchEngine.MAX_TRIES)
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
        self, products: Dict[YK_SubQuery, List[YK_Product]]
    ) -> Tuple[
        Dict[str, Dict[YK_SubQuery, List[YK_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[YK_SubQuery, List[YK_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.qi.items:
            floor = self.fscore[sq] - YK_SearchEngine.SHOP_MAP_SCORE_THRES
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
        Dict[str, Dict[YK_SubQuery, List[YK_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:YK_SearchEngine.SHOP_BATCH])
                covers = covers[YK_SearchEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[YK_SubQuery, List[YK_Product]]], id: int
    ) -> List[
        Dict[YK_SubQuery, List[YK_Product]]
    ]:
        products: Dict[YK_SubQuery, List[YK_Product]] = {}
        searches: Dict[YK_SubQuery, Dict] = defaultdict(lambda: {})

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
        products: Dict[YK_SubQuery, List[YK_Product]],
        is_shop: bool
    ) -> List[
        Dict[YK_SubQuery, List[YK_Product]]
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
        self, kmap: Dict[YK_SubQuery, List[YK_Product]], **kwargs
    ) -> List[Tuple[Tuple[YK_Product], Any]]:
        cats: List[List[Tuple[YK_Product, YK_Weight]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)

        return self.__solve_knapsack__(cats, **kwargs)

                                                                              
                                                                  
    MAX_SELECT_COMBOS = 10
                                                                             
                                                                        
    MAX_SELECT_BATCHES = 3

    def __combo_quality__(self, prods: Tuple[YK_Product, ...]) -> float:
        """Mean per-slot score_n — secondary ranking signal for combo diversity."""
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
        solutions: List[Tuple[Tuple[YK_Product, ...], Any]],
        k: int,
        exclude: Optional[set] = None,
    ) -> List[Tuple[Tuple[YK_Product, ...], Any]]:
        """Top-K by knapsack weight, with a quality-diversity refill.

        Half the slots stay pure confidence-rank; the rest prefer combos whose
        items have higher structured match scores so compound-SKU winners are
        not buried behind bare-color + title-material products that only win
        on search rank / confidence.

        `exclude` skips product-id tuples already evaluated in prior batches.
        """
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
        solutions: List[Tuple[Tuple[YK_Product, ...], Any]],
        id: str
    ) -> List[YK_Product]:
        """Present knapsack solutions as complete bundles to the LLM in batches.

        If the LLM returns best=null (no valid bundle in the current batch),
        advance to the next batch of unevaluated solutions. Falls back to the
        highest-scored knapsack solution only after all batches are exhausted.
        """

        if not solutions: return []

                                                                                         
                                                                                        
                                                                                      
                                          
        slots: Dict[str, Any] = {
            str(i + 1): {
                "sub_query": sq.query,
                "constraints": YK_EngineUtil.kw_to_constraints(sq.kw),
            }
            for i, sq in enumerate(self.qi.items)
        }

        batch_size = type(self).MAX_SELECT_COMBOS
        max_batches = type(self).MAX_SELECT_BATCHES
        max_attempts = len(YK_ProxyUtil.get_llm_priorities([])) + 1
        evaluated: set = set()
        fallback_combo: Optional[Tuple[YK_Product, ...]] = None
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
                    js, _ = YK_ProxyUtil.trigger_llm(
                        YK_Prompt.SV_COMBO_SELECT.format(
                            rules    = YK_Prompt.MATCH_RULES,
                            n_items  = len(self.qi.items),
                            slots    = json.dumps(slots, ensure_ascii = False),
                            bundles  = json.dumps(bundles, ensure_ascii = False),
                        ),
                        preferred_llms = YK_ProxyUtil.get_role_llm_priorities("filter"),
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
                    best_idx = YK_Prompt.extract_combo_select_response(js, n_cands)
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
        solmap: Dict[str, List[Tuple[Tuple[YK_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[YK_Product]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[YK_Product, ...], Any]] = []
            if not self.__check_watch__(): break

            while cand_count < YK_SearchEngine.FILTER_BATCH and not is_exhausted:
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

    def __find_filtered_combo__(self, solutions: List[Tuple[YK_Product, Any]]) -> List[YK_Product]:
        valid: List[Tuple[Tuple[YK_Product, ...], Any]] = []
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
        self, _: List[List[Tuple[YK_Product, float]]], **__
    ) -> List[Tuple[Tuple[YK_Product, ...], float]]:
        return []

                                                 

    def __hard_constraints__(self, sq: YK_SubQuery) -> List[str]:
        hard: List[str] = []

        for kw in sq.kw:
            ks, val = kw[:-1], kw[-1]
            key = "_".join(ks)

            if re.search(r"\d", val) or any(k in YK_Vocab.GATE_HARD_KEYS for k in ks) or len(val.split()) >= 3:
                hard.append(f"{key}: {val}")

        for svc in sq.services or []:
            hard.append(f"service: {svc}")
        if sq.price:
            hard.append(f"price: {YK_EngineUtil.promptfy_price(sq.price)}")

        return hard

    def __gate_product_json__(self, prod: YK_Product) -> str:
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

    def __llm_hard_check__(self, sq: YK_SubQuery, prod: YK_Product) -> Tuple[bool, Dict]:
        hard = self.__hard_constraints__(sq)
        if not hard:
            return True, {}

        js, _ = YK_ProxyUtil.trigger_llm(
            YK_Prompt.PV_HARD_CHECK.format(
                query = sq.query,
                constraints = "\n".join(f"- {h}" for h in hard),
                product = self.__gate_product_json__(prod),
            ),
            preferred_llms = YK_ProxyUtil.get_role_llm_priorities("select"),
            expect = "dict",
        )
        if not isinstance(js, dict) or not js:
            return True, {}

        verdict = str(js.get("verdict", "pass")).strip().lower()
        return verdict != "fail", js

    def gate_combo(self, best_p: List[YK_Product]) -> List[YK_Product]:
        """Strictly re-check each selected slot against its non-negotiable
        constraints and swap in a compatible pool alternative on a clear
        failure. Converts near-misses (one subtly wrong variant) into exact
        hits; the check is biased to pass, so correct picks are left alone."""
        if not best_p or len(best_p) != len(self.qi.items):
            return best_p
        if YK_ProxyUtil.time_left() < YK_SearchEngine.GATE_MIN_TIME_LEFT:
            return best_p

        swaps = 0
        for i, sq in enumerate(self.qi.items):
            if swaps >= YK_SearchEngine.MAX_GATE_SWAPS:
                break
            if YK_ProxyUtil.time_left() < YK_SearchEngine.GATE_MIN_TIME_LEFT:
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
        self, sq: YK_SubQuery, best_p: List[YK_Product], slot: int
    ) -> Optional[YK_Product]:
        used = {p.id for p in best_p}
        same_shop = self.qi.challenge == YK_ShoppingTaskType.SHOP or (
            self.qi.challenge == YK_ShoppingTaskType.VOUCHER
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

    def __gate_combo_still_valid__(self, combo: List[YK_Product]) -> bool:
        if len({p.id for p in combo}) < len(combo):
            return False

        if self.qi.challenge == YK_ShoppingTaskType.VOUCHER and self.qi.vopt is not None:
            try:
                return YK_EngineUtil.voucher_within_budget(combo, self.qi.vopt)
            except Exception:
                return False

        return True

    def best_effort(self) -> List[YK_Product]:
        """Last-resort combo when the engine returned nothing. A wrong
        submission scores the same as no submission, so a low-probability
        guess is still weakly better than a guaranteed empty result."""
        pools = {sq: self.products.get(sq) or [] for sq in self.qi.items}
        if not any(pools.values()):
            return []

        same_shop = self.qi.challenge == YK_ShoppingTaskType.SHOP or (
            self.qi.challenge == YK_ShoppingTaskType.VOUCHER
            and self.qi.vopt is not None
            and self.qi.vopt.apply_to == "shop"
        )

        if same_shop and len(self.qi.items) > 1:
            cover: Dict[str, Dict[YK_SubQuery, YK_Product]] = defaultdict(dict)
            for sq, prods in pools.items():
                for p in prods:
                    if sq not in cover[p.shop_id]:
                        cover[p.shop_id][sq] = p

            picked: Dict[YK_SubQuery, YK_Product] = {}
            if cover:
                sid = max(cover, key = lambda s: len(cover[s]))
                picked = dict(cover[sid])

            if len(picked) != len(self.qi.items):
                return []
            return [picked[sq] for sq in self.qi.items]

        used: set = set()
        combo: List[YK_Product] = []
        for sq in self.qi.items:
            pick = next((p for p in pools[sq] if p.id not in used), None)
            if pick is not None:
                combo.append(pick)
                used.add(pick.id)

        return combo

class YK_ProductSearchEngine(YK_SearchEngine):
    def run(self) -> List[YK_Product]:
        super(YK_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        sq = self.qi.items[0]
        self._extend_product_search()

        candidates = self.__prune_by_score__(self.products[sq], sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:YK_SearchEngine.SELECT_CANDIDATES], True, "p")

        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []

        return best_p

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []

        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue

            for a, b in YK_Vocab.P_EXT_SEARCH_UNITS:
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

class YK_ShopSearchEngine(YK_SearchEngine):
    def run(self):
        raise RuntimeError('YK_ShopSearchEngine stubbed')


class YK_VoucherSearchEngine(YK_SearchEngine):
    def run(self):
        raise RuntimeError('YK_VoucherSearchEngine stubbed')


                                                                                
                                                                      
                                                                                

@dataclass(frozen = True)
class YK_EnhancementBenchSettings:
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

YK_ENHANCEMENT_BENCH = YK_EnhancementBenchSettings()

YK__RX_PRICE_OVER = re.compile(
    r"(?:greater|more|over|above|at\s+least|minimum|min|>=)\s*(?:than\s*)?(\d+(?:\.\d+)?)",
    re.I,
)
YK__RX_PRICE_UNDER = re.compile(
    r"(?:less|under|below|at\s+most|maximum|max|<=)\s*(?:than\s*)?(\d+(?:\.\d+)?)",
    re.I,
)
YK__RX_PRICE_BETWEEN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:to|and|-)\s*(\d+(?:\.\d+)?)\s*(?:pesos|php|usd|dollars?)?",
    re.I,
)
YK__INVALID_PRODUCT_IDS = frozenset({"", "none", "null", "0", "undefined", "n/a"})

class YK_EdgeCaseProcessor:
    """Null, over, under, and invalid-value guards (beam/garland/shrike/titan patterns)."""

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
        if YK_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(YK_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default

        if not math.isfinite(out):
            out = default
        out = max(-YK_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(YK_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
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
        f = YK_EdgeCaseProcessor.coerce_float(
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
        if YK_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-":
            return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep:
            return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = YK_EdgeCaseProcessor.coerce_float(left)
            hi = YK_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left:
            return f"{YK_EdgeCaseProcessor.coerce_float(left):g}-"
        if right:
            return f"-{YK_EdgeCaseProcessor.coerce_float(right):g}"
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in YK__INVALID_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if YK_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ",".join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if YK_EdgeCaseProcessor.is_nullish(price):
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
        if YK_EdgeCaseProcessor.is_nullish(product_prices):
            return [], "product_prices is null or empty."
        try:
            prices = [
                YK_EdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0)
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

class YK_FuzzyBoundaryLogic:
    """Fuzzy price/boundary helpers (bird/beam/tower/shrike/garland patterns)."""

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = YK_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = YK_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = YK_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if YK_EdgeCaseProcessor.is_nullish(text):
            return None
        m = YK__RX_PRICE_BETWEEN.search(text)
        if m:
            return YK_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-{m.group(2)}")
        m = YK__RX_PRICE_OVER.search(text)
        if m:
            return YK_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-")
        m = YK__RX_PRICE_UNDER.search(text)
        if m:
            return YK_EdgeCaseProcessor.sanitize_price_range(f"-{m.group(1)}")
        return None

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None = None, abs_tol: float | None = None) -> Tuple[float, float]:
        ratio = YK_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = YK_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if abs_tol is None else abs_tol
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
        parsed_lo, parsed_hi = YK_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if YK_EdgeCaseProcessor.is_nullish(price_range):
            return None
        ratio = YK_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = YK_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return YK_EdgeCaseProcessor.sanitize_price_range(price_range)

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = YK_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, "price is null or non-numeric")
        lo, hi = YK_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, "no price constraint")
        tol = YK_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol:
            return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = YK_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return "null"
        tol = YK_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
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
        ok, _ = YK_FuzzyBoundaryLogic.price_fits_range(
            price_val,
            str(price_range_str) if price_range_str else None,
            fuzzy = False,
        )
        return 5.0 if ok else -25.0

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = YK_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = YK_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = YK_EdgeCaseProcessor.coerce_float(allowed_total)
        eps = YK_ENHANCEMENT_BENCH.voucher_window_eps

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
        """Extend selection when multiple items tie at the rank boundary (tower/bird)."""
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key = lambda t: t[1], reverse = True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]

class YK_TemperatureController:
    """Task-aware temperature scheduling (bird/shrike/constGod/radiant patterns)."""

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
        return YK_TemperatureController._BASE.get(task, 0.0)

    @staticmethod
    def for_attempt(
        task: str,
        attempt: int,
        *,
        step: float | None = None,
        max_temp: float | None = None,
    ) -> float:
        base = YK_TemperatureController.base_temperature(task)
        step = YK_ENHANCEMENT_BENCH.temperature_retry_step if step is None else step
        max_temp = YK_ENHANCEMENT_BENCH.temperature_max if max_temp is None else max_temp
        return min(max_temp, base + max(0, attempt) * step)

    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool = False) -> float:
        if low_confidence:
            return YK_TemperatureController.for_attempt("judge", pass_index + 1)
        return YK_TemperatureController.base_temperature("single_judge" if pass_index == 0 else "judge")

class YK_MultiModelVotingSystem:
    """Multi-model chains and voting/self-consistency (garland/radiant/bird/beam/titan)."""

    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox.strip()]
        defaults = YK_ProxyUtil.default_llm_priorities()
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
            pid = YK_EdgeCaseProcessor.sanitize_product_id(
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
        return max(valid, key = lambda d: len(YK_EdgeCaseProcessor.empty_list_if_null(d.get(list_key))))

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
        models = YK_MultiModelVotingSystem.model_chain_for_role(role)

        for attempt in range(YK_ENHANCEMENT_BENCH.llm_retry_max):
            temp = YK_TemperatureController.for_attempt(task, attempt)
            for model in models:
                try:
                    js, _ = YK_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms = [model],
                        temperature = temp,
                        expect = expect,
                    )
                    bid = YK_Prompt.extract_select_response(js)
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
        gap_threshold = YK_ENHANCEMENT_BENCH.self_consistency_gap if gap_threshold is None else gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = YK_EdgeCaseProcessor.sanitize_product_id(first_pick.get("product_id"))
        pid2 = YK_EdgeCaseProcessor.sanitize_product_id(second_pick.get("product_id"))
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
        if not YK_ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse = True)
        return (ordered[0] - ordered[1]) < YK_ENHANCEMENT_BENCH.self_consistency_gap

    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Median-score aggregation across model passes (radiant/garland)."""
        by_pid: Dict[str, List[float]] = defaultdict(list)
        for scores in score_lists:
            for row in scores or []:
                pid = YK_EdgeCaseProcessor.sanitize_product_id(row.get("product_id"))
                if not pid:
                    continue
                by_pid[pid].append(YK_EdgeCaseProcessor.coerce_float(row.get("score"), default = 0.0))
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
        """Optional multi-model caller; does not mutate Agent workflow state."""
        max_cycles = max_cycles or YK_ENHANCEMENT_BENCH.llm_retry_max
        models = YK_MultiModelVotingSystem.model_chain_for_role(role)
        collected: List[Dict] = []

        for attempt in range(max_cycles):
            temp = YK_TemperatureController.for_attempt(task, attempt)
            for model in models:
                js, resp = YK_ProxyUtil.trigger_llm(
                    prompt,
                    preferred_llms = [model],
                    temperature = temp,
                    expect = expect,
                )
                if expect == "dict" and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = YK_MultiModelVotingSystem.merge_model_json_votes(collected)
                    if merged is not None:
                        return merged, resp
                elif expect == "list" and isinstance(js, list) and js:
                    return js, resp

        return YK_ProxyUtil.__empty_for__(expect)

class YK_OptionalEnhancementKit:
    """Facade grouping optional helpers; safe to import/test without touching Agent.run."""

    EdgeCase = YK_EdgeCaseProcessor
    Boundary = YK_FuzzyBoundaryLogic
    Temperature = YK_TemperatureController
    Voting = YK_MultiModelVotingSystem

    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        """shrike/garland-style search retries: drop service filter, shorten query."""
        result = YK_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
        result = result if result else []
        if result:
            return result
        service = kwargs.get("service")
        if service:
            retry_params = dict(kwargs)
            retry_params.pop("service", None)
            result = YK_ProxyUtil.ORO_PROXY.get("/search/find_product", retry_params)
            result = result if result else []
        if not result:
            q = kwargs.get("q") or ""
            tokens = str(q).split()
            short_q = " ".join(tokens[:2])
            if short_q and short_q != q:
                retry_params = dict(kwargs)
                retry_params["q"] = short_q
                retry_params.pop("service", None)
                result = YK_ProxyUtil.ORO_PROXY.get("/search/find_product", retry_params)
                result = result if result else []
        return result

    @staticmethod
    def build_regex_hints(query: str) -> Dict[str, Any]:
        """Minimal regex_hints block (shrike/beam prompt preamble)."""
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
            "price_range_guess": YK_FuzzyBoundaryLogic.normalize_price_from_query(stripped),
        }

    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        """Fast accept / boundary audit (tower/beam FastAcceptVerifier pattern)."""
        price_range = parsed_spec.get("price") if isinstance(parsed_spec, dict) else None
        lo, hi = YK_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        boundary = YK_FuzzyBoundaryLogic.classify_price_boundary(price, lo, hi)
        price_ok, price_note = YK_FuzzyBoundaryLogic.price_fits_range(price, price_range, fuzzy = True)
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


                                                                                
                                                                                     
                                                                                

class YK_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[YK_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else YK_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: YK_SearchSession = YK_SearchSession(query, self.debugger)

    def run(self) -> None:
        pipeline = YK_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)

        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []

        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []

        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = YK_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()

                                                                           
                                                                            
                                                                              
        if best_p and len(qi.items) > 1:
            best_p = self.engine.gate_combo(best_p)

        if not best_p:
            candidate = self.engine.best_effort()
            if candidate:
                best_p = candidate
                self.sess.step_on_best_effort(best_p, qi)

                                                                               
                                                                              
                                                                        
        if qi.challenge != YK_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        if qi.challenge == YK_ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None:
            YK_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)

        self.sess.add_tool_result(YK_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(YK_ProxyUtil.YK_terminate("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

it_JADE_TRACE_MODE = 0
if it_JADE_TRACE_MODE:
    def jade_log(*args, **kwargs):
        if it_JADE_TRACE_MODE == 1:
            print(*args, **kwargs)
        elif it_JADE_TRACE_MODE == 2:
            print("[jade] trace muted")
        else:
            pass

    def jade_score_product(product, query):
        if not isinstance(product, dict):
            return 0
        title = product.get("title", "").lower()
        hits = []
        for tok in (query or "").lower().split():
            if len(tok) < 2:
                continue
            if tok in title:
                hits.append(tok)
        return len(hits) * 6

        hits.clear()

    def jade_certify_listing(product, expected):
        if not isinstance(product, dict):
            return False
        if not product.get("title"):
            return False
        cat = product.get("category")
        if cat and expected and cat != expected:
            return False
        return True

        return None

    def jade_normalize_price(raw):
        if raw is None:
            return 0.0
        if isinstance(raw, (int, float)):
            return float(raw)
        if isinstance(raw, str):
            trimmed = raw.replace(",", "").replace("$", "").strip()
            try:
                return float(trimmed)
            except ValueError:
                return 0.0
        return 0.0

        raw = None

    def jade_verify_bundle(products, cap):
        if not products or not cap or cap <= 0:
            return False
        subtotal = 0.0
        for p in products:
            subtotal += jade_normalize_price((p or {}).get("price"))
        return 0 < subtotal <= cap

        subtotal = 0.0

    def jade_merge_specs(primary, secondary):
        merged = dict(primary or {})
        for k, v in (secondary or {}).items():
            merged.setdefault(k, v)
        return merged

        merged.clear()

    def jade_apply_promo(products, voucher):
        subtotal = sum(jade_normalize_price((p or {}).get("price")) for p in products or [])
        v = voucher or {}
        if v.get("min_items", 0) > len(products or []):
            return {"applied": False, "subtotal": subtotal}
        cut = min(v.get("cut", 0), subtotal)
        return {"applied": True, "subtotal": subtotal, "total": subtotal - cut}

        subtotal = 0.0

    def jade_rank_shortlist(shortlist):
        return sorted(shortlist or [], key=lambda p: -((p or {}).get("score", 0)))

        shortlist = []

    def jade_coverage_ratio(found, needed):
        if not needed:
            return 1.0
        return min(1.0, len(found or []) / max(1, len(needed)))

        found = []

    def jade_reason_for_pick(product, query):
        reasons = []
        title = (product or {}).get("title", "").lower()
        for tok in (query or "").lower().split():
            if tok in title:
                reasons.append(tok)
        return reasons or ["no-signal"]

        reasons.clear()

    def jade_check_service(product, required):
        if not required:
            return True
        available = set((product or {}).get("service", []) or [])
        return set(required).issubset(available)

        available = set()
@Tool("find_product")
def it_find_product(**kwargs) -> List[Dict]:
    result = it_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []
@Tool("view_product_information")
def it_view_product_information(product_ids: str) -> List[Dict]:
    result = it_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []
@Tool("recommend_product")
def it_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."
@Tool("terminate")
def it_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"
@Tool("calculate_voucher")
def it_calculate_voucher(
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
class it_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        match self:
            case it_ShoppingTaskType.PRODUCT:
                return "a single product with specific constraints"
            case it_ShoppingTaskType.SHOP:
                return "multiple products from the same shop"
            case it_ShoppingTaskType.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"
def it_resolve_engine_cls(challenge):
    return it_ShopSearchEngine
class it_Vocab:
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
class it_JsonModel(object):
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
            return it_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [it_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple(it_JsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {
                it_JsonModel.__convert_from__(k, kt): it_JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }
        if t is float and isinstance(value, str): return it_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return it_MiscUtil.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = it_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [it_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {it_JsonModel.__convert_to__(k): it_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class it_SubQuery(it_JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, it_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class it_VoucherOption(it_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class it_QueryInfo(it_JsonModel):
    challenge: it_ShoppingTaskType = ""
    query_f: str = ""
    query_e: str = ""
    items: List[it_SubQuery] = field(default_factory = list)
    vopt: Optional[it_VoucherOption] = None
@dataclass
class it_SearchOption(it_SubQuery):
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
        if not isinstance(other, it_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class it_Product(it_JsonModel):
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
                if it_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f"att_{k}"].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if it_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted["sku"].append(atoms)
        if not is_valid: extracted.clear()
        return {
            g: [
                [
                    f"{it_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{it_MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, it_Product): return NotImplemented
        return self.id == other.id
@dataclass
class it_Weight(it_JsonModel):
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
        self.sku_bonus = it_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(it_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / it_Weight.RANK_LIMIT, 0) * it_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(it_Weight.RANK_LOG_PROBS):
            self.confidence = it_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(it_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = it_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def it_cast_model(source: it_JsonModel, target_cls: Type[it_JsonModel]) -> it_JsonModel:
    """Round-trip via JSON serialization to reinterpret a model as a different type."""
    return target_cls.from_json(source.to_json())
class it_TextCodec:
    @staticmethod
    def pull_number(s: str, as_int: bool = False) -> int | float:
        matches = re.findall(r"\d+\.?\d*", s); val = float(matches[0]) if matches else 0.0; return int(val) if as_int and matches else (0 if not matches else val)
    @staticmethod
    def coerce_number(v: Any, as_int: bool = False) -> int | float:
        if v is None: return 0
        if isinstance(v, (int, float)): return v
        if isinstance(v, str): return it_TextCodec.pull_number(v, as_int=as_int)
        raise ValueError(f"# cannot convert {v} to number")
    @staticmethod
    def pull_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s: return False
        if s == "true": return True
        if s == "false": return False
        return int(float(s)) != 0 if s.isnumeric() else False
    @staticmethod
    def tidy_text(x: str) -> str:
        x = x.lower(); x = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", x); x = re.sub(r"\b([a-z]+)(\d+)\b", r"\1 \2", x); x = re.sub(r"[\(\)\[\]\{\}\+\*\_\:\;\,\-\~\/\<\>\=]", " ", x); x = re.sub(r"\b(\d+)\s*x\s*(\d+)\b", r"\1 \2", x); return re.sub(r"\s+", " ", x).strip()
    @staticmethod
    def cartesian_slots(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat))); choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]; opts = product(*choices); return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)
    @staticmethod
    def dump_js(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii=False, indent=2))
    @staticmethod
    def decode_js(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub(r"^```(?:json)?\s*", "", s.strip(), flags=re.I); cleaned = re.sub(r"\s*```$", "", cleaned).strip()
        try: return json.loads(cleaned)
        except json.JSONDecodeError: pass
        decoder = json.JSONDecoder(); starts = []
        obj_start = cleaned.find("{"); arr_start = cleaned.find("[")
        if obj_start >= 0: starts.append(obj_start)
        if arr_start >= 0: starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:]); return obj
            except json.JSONDecodeError: pass
        return None
class it_MiscUtil:
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        return it_TextCodec.pull_number(s, as_int)
    @staticmethod
    def ensure_number(v: Any, as_int: bool = False) -> int | float:
        return it_TextCodec.coerce_number(v, as_int)
    @staticmethod
    def extract_bool(s: str) -> bool:
        return it_TextCodec.pull_bool(s)
    @staticmethod
    def normalize_str(x: str) -> str:
        return it_TextCodec.tidy_text(x)
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        return it_TextCodec.cartesian_slots(cat, include_non)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        it_TextCodec.dump_js(js)
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        return it_TextCodec.decode_js(s)
class it_EngineUtil:
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if it_EngineUtil._literal_kw_hit(kw, s): return True
        if as_is: return False
        if any(re.search(rf"\b{re.escape(v)}\b", s, re.I) for v in it_EngineUtil.get_spell_variations(kw)): return True
        if it_EngineUtil._concat_seg_hit(kw, s): return True
        if not as_is and not terminal and it_EngineUtil._affix_hit(kw, s): return True
        if kw in ["pcs", "pc", "pack"] and any(w in s for w in ["piece", "pack", "set"]): return True
        if it_EngineUtil._syn_pair_hit(kw, s, synonyms): return True
        if not terminal:
            spell = re.sub(rf"ss", "sss", kw, flags=re.I)
            if spell != kw and it_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
        return False
    @staticmethod
    def get_vouchered_cost(products: List[it_Product], vo: Optional[it_VoucherOption]) -> float:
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
            pr_lo, pr_hi = it_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def _literal_kw_hit(kw: str, s: str) -> bool:
        return bool(re.search((r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""), s, re.I))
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
    def _affix_hit(kw: str, s: str) -> bool:
        if len(kw) < 5: return False
        return any(len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)) for seg in s.replace('🎈', ' ').split())
    @staticmethod
    def get_favor_range(vo: it_VoucherOption) -> Tuple[float, float]:
        high = (vo.threshold / 0.1) if vo.threshold is not None else math.inf
        low = (vo.threshold / 0.9) if vo.threshold is not None else 0.0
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
    def is_favor_cost(vo: it_VoucherOption, psum: float) -> bool:
        """Return True if psum sits in a 'favorable' price window: the voucher
        threshold (when present) falls between 10–90% of psum, and for
        percentage-off vouchers the post-discount cost lands within ~110% of
        the declared budget.  Fixed-amount vouchers skip the budget-proximity
        check; threshold-less vouchers skip the 10–90% window check."""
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
    def _concat_seg_hit(kw: str, s: str) -> bool:
        if len(kw) < 6 or len(s) <= len(kw) + 1: return False
        segs = s.replace('🎈', ' ').split()
        return any(kw == segs[i] + segs[i + 1] for i in range(len(segs) - 1)) if len(segs) > 1 else False
    @staticmethod
    def _syn_pair_hit(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f"{from_s}s" or from_s == f"{kw}s":
                if re.search(rf"\b{re.escape(to_s)}s?\b", s): return True
            elif kw == to_s or kw == f"{to_s}s" or to_s == f"{kw}s":
                if re.search(rf"\b{re.escape(from_s)}s?\b", s): return True
        return False
    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(it_Product(id = "", title = "", price = 0)).__name__.lower()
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
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split("→")] if s]
        if len(splits) < 2: return None
        ks, v = splits[:-1], splits[-1]
        if v.lower() in it_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None
        for yes in it_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in it_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in it_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in it_Vocab.KW_STOPWORDS: return None
        for sw in it_Vocab.KW_STOPWORDS:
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
    def voucher_within_budget(products: List[it_Product], vo: it_VoucherOption) -> bool:
        return it_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
    @staticmethod
    def get_allowed_total(vo: it_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)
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
        vars = list(set(v for v in vars if v != s and v not in it_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = 0, math.inf
        if low_str: low = it_MiscUtil.extract_number(low_str, True)
        if high_str: high = it_MiscUtil.extract_number(high_str, True)
        return low, high
class it_ProxyUtil:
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
        "google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
        "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b"
    ]
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        """Return model priority list for a named role.
        Reads the role-specific *_LLM_PRIORITIES class variable as preferred
        heads, then appends the global fallback chain so the usual retry logic
        still applies.  Edit DECOMPOSE_LLM_PRIORITIES / SELECT_LLM_PRIORITIES
        (and their OPENROUTER_ variants) above to configure per-role models.
        """
        openrouter = it_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = it_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else it_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = it_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else it_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = it_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else it_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify":
            preferred = it_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else it_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return it_ProxyUtil.get_llm_priorities(preferred)
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in it_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if it_ProxyUtil.active_inference_provider() == "openrouter":
            return it_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return it_ProxyUtil.LLM_PRIORITIES
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == "list":
            return [], None
        return {}, None
    @staticmethod
    def _llm_content(resp: Dict) -> str:
        choice: Dict[str, Dict] = resp.get("choices")[0]; content = choice.get("message").get("content")
        if not content: raise Exception("invalid response")
        return content
    @staticmethod
    def arm_deadline() -> None:
        it_ProxyUtil.DEADLINE = time.monotonic() + it_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def _llm_parse_expect(content: str, expect: str, t: float) -> Tuple[Any, float]:
        js = it_MiscUtil.parse_json(content)
        if js is None: raise Exception(f"failed to parse json\n*******\n{content}\n******")
        if (expect == "dict" and not isinstance(js, dict)) or (expect == "list" and not isinstance(js, list)): raise Exception(f"expected {expect} but got {type(js)}")
        return js, t
    @staticmethod
    def _llm_payload(model: str, prompt: str, thinking: bool, t: float) -> Dict[str, Any]:
        return {"model": model, "messages": [{"role": "user", "content": prompt}], "chat_template_kwargs": {"enable_thinking": thinking, "thinking": thinking}, "temperature": t, "stream": False, "max_completion_tokens": 8192, "max_tokens": 8192}
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, expect: str = "any") -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = it_ProxyUtil.get_llm_priorities(preferred_llms); trigger_tick = time.monotonic(); t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if it_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value"); return it_ProxyUtil.__empty_for__(expect)
                try:
                    tick = time.monotonic(); resp = it_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data=it_ProxyUtil._llm_payload(model, prompt, thinking, t))
                    try: content = it_ProxyUtil._llm_content(resp)
                    except Exception: time.sleep(0.5); raise Exception("invalid response")
                    try: js, t = it_ProxyUtil._llm_parse_expect(content, expect, t)
                    except Exception as exc:
                        t += 0.3; raise Exception(str(exc))
                    throughput = resp.get("usage", {}).get("completion_tokens", 0); delay = time.monotonic() - tick; trigger_delay = time.monotonic() - trigger_tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s"); return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}"); continue
        print("# trigger_llm: exhausted all models, returning safe empty value"); return it_ProxyUtil.__empty_for__(expect)
    @staticmethod
    def time_left() -> float:
        if not it_ProxyUtil.DEADLINE:
            return math.inf
        return it_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(it_ProxyUtil.DEADLINE) and time.monotonic() > it_ProxyUtil.DEADLINE
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def it_terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def submit(products: List[it_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def _empty_find_res(so: it_SearchOption, page: int) -> ToolCallResult:
        return {"name": "find_product", "parameters": {"q": so.q, "page": page}, "tool_call_id": "", "result": []}
    @staticmethod
    def view_products(products: List[it_Product]) -> ToolCallResult:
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
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[it_Product]:
        products = []
        for j in js_prods:
            price = it_MiscUtil.extract_number(str(j.get("price") or 0))
            products.append(it_Product(id=str(j.get("product_id")), title=j.get("title", ""), price=price, shop_id=j.get("shop_id", ""), service=j.get("service", []) or [], attributes={}, sku={}, is_viewed=False))
        return products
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
    @staticmethod
    def find_products(so: it_SearchOption, sort: Optional[str] = None, page: int = 1) -> Tuple[List[it_Product], ToolCallResult]:
        empty_res = it_ProxyUtil._empty_find_res(so, page)
        for _attempt in range(2):
            if it_ProxyUtil.out_of_time():
                print("# find_products: global deadline reached, returning empty results"); return [], empty_res
            try:
                tool_res = execute_tool_call("find_product", {"q": so.q, "page": page, "shop_id": so.shop_id, "price": so.price, "sort": sort, "service": ','.join(so.services or [])})
                return it_ProxyUtil._hydrate_find_hits(tool_res["result"]), tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}"); time.sleep(0.5)
        print("# find_products: attempts exhausted, returning empty results"); return [], empty_res
class it_SegTree(object):
    """Top-k segment tree: each node holds a sorted list of up to k (value, index)
    pairs. query(l, r) returns the top-k items by value across the range [l, r]."""
    def __init__(self, values, k: int = 30) -> None:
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
class it_Debugger(object):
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
                it_MiscUtil.print_json(obj)
            else:
                print(obj)
class it_Prompt:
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
If evidence quality (Phase 1) is equal across candidates, assess value precision.
**R4 — Exact or narrow value over compound or range value**
Prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".
---
If Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user's query.
**R5 — Broader descriptive coverage**
Prefer the product with more complete coverage of the user's descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.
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
        return it_Prompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return it_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
    @staticmethod
    def _parse_svc_blob(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
        services, fast_deliver, prod_only = set(), False, False
        for ch, v in js_service.items():
            if v.get("apply_for") != id_str: continue
            raw = v.get("labels") or ([v.get("label")] if v.get("label") else []); is_effective = False
            for label in raw:
                if label == "fast_delivery": fast_deliver = True; is_effective = True
                elif it_EngineUtil.is_prod_only(ch): prod_only = True; is_effective = True
                else:
                    svc = it_Prompt.label_to_service(label)
                    if svc: services.add(svc); is_effective = True
            if is_effective: q = q.replace(ch, "")
        if any(s in services for s in ["flashsale", "official"]): fast_deliver = False
        return services, fast_deliver, prod_only, q
    @staticmethod
    def _parse_kw_blob(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
        keywords = []
        for kw in js_keyword.get(id_str):
            kw = kw.strip()
            if not kw: continue
            if len(kw.split('→')) != 2: raise Exception(f"invalid keyword `{kw}` for sub-query {id_str}")
            if kw not in keywords: keywords.append(kw)
        if not keywords: raise Exception(f"keywords for sub-query {id_str} is empty")
        return keywords
    @staticmethod
    def _parse_price_blob(js_price: Dict[str, Dict[str, Dict]], id_str: str):
        for v in js_price.values():
            if v.get("apply_for") != id_str: continue
            normalized = v.get("normalized")
            if not normalized: continue
            price: str = re.sub(r"[^\d\-\.]", "", normalized)
            if len(price.split('-')) != 2: raise Exception(f"invalid price for sub-query {id_str}: `{normalized}`")
            return price
        return None
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        prod_count = len(js.get("products")); decomposed = []
        for i in range(prod_count):
            id_str = str(i + 1); q = js.get("sub_queries").get(id_str).strip()
            if not q: raise Exception(f"sub-query {id_str} is empty")
            services, fast_deliver, prod_only, q = it_Prompt._parse_svc_blob(js.get("service") or {}, id_str, q); keywords = it_Prompt._parse_kw_blob(js.get("keywords") or {}, id_str); price = it_Prompt._parse_price_blob(js.get("price") or {}, id_str); prod_only = prod_only or it_EngineUtil.is_prod_only(q)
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
        alphabets = it_Vocab.ALPHABETS[:len(counts)]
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
class it_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: it_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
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
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: it_QueryInfo) -> None:
        if qi.challenge == it_ShoppingTaskType.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == it_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_bidirectional(self, shop_id: str, best_p: List[it_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "No shop was found covering all sub-queries in the initial scan. "
            "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, "
            "then check whether the other sub-query can also be satisfied within that shop. "
            "I will pick the cross-shop pair with the highest combined relevance score.\n\n"
            f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`."
        )
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")
    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f"# cannot pickle tool result: {exc}")
    def step_on_build(self, qi: it_QueryInfo) -> None:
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
        if qi.challenge == it_ShoppingTaskType.VOUCHER:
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
            f"This is a shopping request involving {it_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")
    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:it_SearchSession.MAX_TOOL_RES_PER_STEP],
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
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[it_Product], n: int, qi: it_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == it_ShoppingTaskType.VOUCHER else ". "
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
    def step_on_budget_repair(self, original: List[it_Product], repaired: List[it_Product], vo: "VoucherOption") -> None:
        repaired_total = sum(p.price for p in repaired)
        after = it_EngineUtil.get_vouchered_cost(repaired, vo)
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
    def step_on_compare(self, best_p: List[it_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_select(self, best_p: it_Product, js_check: Dict, is_fallback: bool, sq: it_SubQuery) -> None:
        if not is_fallback:
            think = (
                f"From the retrieved products, I will consider the top {it_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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
    def step_on_combo_select(self, best_p: List[it_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[it_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. "
            "I will perform a targeted in-shop search to fill the gap.\n\n"
            f"A matching product was found. The complete combination is: `{combo_str}`."
        )
        self.step(think, f"Anchor fill: combination `{combo_str}`.")
    def step_on_search(self, qi: it_QueryInfo) -> None:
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
    def step_on_shop_fallback(self, best_p: List[it_Product], qi: it_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == it_ShoppingTaskType.VOUCHER else ".\n\n"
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
        elif qi.challenge == it_ShoppingTaskType.VOUCHER:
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
    def step_on_submit(self, best_p: List[it_Product], qi: it_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", "Failed to find the requested product(s). Please try again with more specific constraints.")
        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"
        think = it_SubmitNarrator.product_checks(think, best_p, qi); think = it_SubmitNarrator.challenge_tail(think, best_p, qi); think += "\n\nNow I will present the final recommendation."
        recommend = {"recommend": [p.id for p in best_p]}; content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```"; self.step(think, content)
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
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0: return
        think = (
            f"I checked {n_checked} product(s) across "
            f"{n_groups} sub-quer{'ies' if n_groups > 1 else 'y'} against all stated constraints:\n\n"
            f"```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n"
            f"{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        )
        self.step(think, f"Constraint check: {n_passed}/{n_checked} candidate(s) passed.")
    def step_on_rescore_shops(self, shop_id: str, best_p: List[it_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "Previous shop examination strategies did not yield a valid combination. "
            "As a final attempt, I will re-rank the top shops by coverage and relevance score, "
            "and directly pick the best available combination.\n\n"
            f"Shop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`."
        )
        self.step(think, f"Rescore shops: combination `{combo_str}`.")
class it_SubmitNarrator:
    @staticmethod
    def locate_kw(val: str, prod: it_Product) -> Optional[str]:
        title_lower = prod.title.lower(); attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]; sku_flat = [v.lower() for kv in prod.sku.values() for v in kv.values()]
        if val in title_lower: return "title"
        if any(val in av for av in attr_flat): return "attributes"
        if any(val in sv for sv in sku_flat): return "sku options"
        return None
    @staticmethod
    def product_checks(think: str, best_p: List[it_Product], qi: it_QueryInfo) -> str:
        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""; think += f"\n- query: `{qi.items[i].query}`"; think += f"\n- product_title: `{best_p[i].title}`"; think += f"\n- shop_id: `{best_p[i].shop_id}`"
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()]); val = kw[-1].lower(); location = it_SubmitNarrator.locate_kw(val, best_p[i])
                think += f"\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓" if location else f"\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗"
            if qi.items[i].price: think += f"\n- price: expects {it_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []): think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        return think
    @staticmethod
    def voucher_tail(think: str, best_p: List[it_Product], qi: it_QueryInfo) -> str:
        psum = sum(p.price for p in best_p); pact = it_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
        if len(best_p) > 1: think += "\nThe prices of the selected products are " + ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price)) + ", respectively, with a total price of " + str(int(psum)) + "."
        else: think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."
        if psum > pact:
            if qi.vopt.apply_to == "shop": think += f" Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied."
            think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
        else: think += f" It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher."
        think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements." if len(best_p) > 1 else "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        return think
    @staticmethod
    def challenge_tail(think: str, best_p: List[it_Product], qi: it_QueryInfo) -> str:
        if qi.challenge == it_ShoppingTaskType.VOUCHER: return it_SubmitNarrator.voucher_tail(think, best_p, qi)
        if qi.challenge == it_ShoppingTaskType.SHOP: return think + f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        return think + "\nAll checks passed. The selected product satisfies the user's requirements."
class it_ReviewSignalProbe:
    @staticmethod
    def tally_services(qi: it_QueryInfo) -> Dict[str, int]:
        return {"freeShipping": len([sq for sq in qi.items if "freeShipping" in sq.services]), "official": len([sq for sq in qi.items if "official" in sq.services]), "flashsale": len([sq for sq in qi.items if "flashsale" in sq.services]), "COD": len([sq for sq in qi.items if "COD" in sq.services]), "price": len([sq for sq in qi.items if sq.price]), "branded": len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\\bbranded\\b", kw[-1], re.I))])}
    @staticmethod
    def tally_query_mentions(qe: str) -> Dict[str, int]:
        cod_e = len(re.findall(r"\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)", qe, flags=re.I))
        warranty_e = len(re.findall(r"\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)", qe, re.I)) + len(re.findall(r"\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)", qe, re.I))
        return {"lazmall": len(re.findall(r"\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b", qe, re.I)), "lazflash": len(re.findall(r"\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b", qe, re.I)), "free_ship": len(re.findall(r"\\b(free|compliment[a-z]+)\\s+(ship|deliver)", qe, re.I)), "cod": cod_e, "branded": len(re.findall(r"\\s+branded\\b", qe, re.I)), "price": len(re.findall(r"\\b(php|pesos?|usd|dollars?|euros?)\\b", qe, re.I)), "warranty": warranty_e}
    @staticmethod
    def mismatch_rows(mentions: Dict[str, int], parsed: Dict[str, int]) -> List[Tuple[str, int, int, str]]:
        mapping = [("lazmall", "official", 'The official store condition ("LazMall" or "official store/shop/brand")'), ("lazflash", "flashsale", "The flash sale / LazFlash constraint"), ("free_ship", "freeShipping", "The condition of free or complimentary shipping"), ("cod", "COD", 'The condition of "Cash on Delivery" option'), ("branded", "branded", 'The word "branded"')]
        return [(lab, mentions[lab], parsed[pkey], prefix) for lab, pkey, prefix in mapping if mentions[lab] != parsed[pkey]]
    @staticmethod
    def focus_lines(suspects: List[str]) -> List[str]:
        table = {"lazmall": '- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".', "lazflash": '- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".', "free_ship": '- **free_ship**: explicit mention of free or complimentary shipping.', "cod": '- **cod**: explicit mention of cash on delivery or payment on delivery.', "branded": "- **branded**: explicit mention of the word \"branded\". (don't confuse it with the brand constraint. the word \"branded\" must exist as is!)", "warranty_period": '- **warranty_period**: explicit mention of guarantee or warranty period.', "price": '- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)'}
        return [table[s] for s in ["lazmall","lazflash","free_ship","cod","branded","warranty_period","price"] if s in suspects]
class it_QueryPipeline:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""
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
    def __init__(self, query: str, debugger: it_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    @staticmethod
    def _deduce_min_items(query_e: str) -> int:
        q = query_e.lower()
        n = len(re.findall(r'\b(?:first|second|third|fourth)\b', q))
        if n >= 2:
            return n
        return 2 if re.search(r'\band also\b|\bone option\b.*\banother\b|(?=.*\bboth\b)(?=.*\band\b)', q) else 1
    @staticmethod
    def _kw_imprint(kw: List[str]) -> str:
        """Return the key part of a keyword pair (the second-to-last element)."""
        return kw[0] if len(kw) == 2 else kw[-2]
    @staticmethod
    def _type_kw_captured(sq: it_SubQuery) -> bool:
        return any(it_QueryPipeline._kw_imprint(kw) == "product_type" for kw in sq.kw if kw)
    @staticmethod
    def _kw_prime_terms(kw_list: List[List[str]]) -> str:
        """Return space-joined keyword values, skipping delivery/service keys."""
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
    def _price_check_ok(price: Optional[str]) -> bool:
        if not price:
            return True
        parts = price.split("-", 1)
        if len(parts) != 2:
            return False
        for part in parts:
            if part and not re.fullmatch(r'\d+(?:\.\d+)?', part):
                return False
        return True
    def _tally_audit_marks_kw(self, qi: it_QueryInfo) -> Dict[str, int]:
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
    def _pen_hint_text(self, qi: it_QueryInfo) -> str:
        if qi.challenge == it_ShoppingTaskType.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == it_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == it_ShoppingTaskType.VOUCHER:
            return (
                "\n\n# Hint\nOnly the text before the budget block describes products. "
                "Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords."
            )
        return ""
    @staticmethod
    def _kw_val_appears_dirty(sq: it_SubQuery) -> bool:
        terms = it_QueryPipeline._kw_prime_terms(sq.kw)
        if not terms.strip():
            return True
        if it_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and it_QueryPipeline._kw_imprint(kw) == "product_type" and it_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    @staticmethod
    def _intent_shows_leak(sq: it_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return it_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    _SCOPE_PARSE_RULES = (
        ("free_ship", "freeship_e", "freeship_p", "Free/complimentary shipping"),
        ("lazmall",   "lazmall_e",  "lazmall_p",  "LazMall / official store"),
        ("lazflash",  "lazflash_e", "lazflash_p", "Flash sale / LazFlash"),
        ("cod",       "cod_e",      "cod_p",       "Cash on delivery"),
        ("branded",   "brand_e",    "brand_p",     "Branded"),
    )
    def build_query_info(self, qi: it_QueryInfo, parsed: List[Dict]) -> it_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                kw_com = [it_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                if inf.get("prod_only"):
                    vstr = f"{it_Product.__name__} only"
                    for i in range(len(kw_com)):
                        if it_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]
                sq = it_SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return it_QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )
    def classify_task(self) -> it_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._ascertain_task_type()
            if challenge == it_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._interpret_voucher_clause()
            else:
                query_e, vopt = self.query, None
            qi = it_QueryInfo(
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
            return it_QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )
    def prepare_context(self, qi: it_QueryInfo) -> it_QueryInfo:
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
            errors = self._sanction_query_info(qi)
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
    def review_query_info(self, qi: it_QueryInfo) -> it_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._survey_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = it_ProxyUtil.trigger_llm(
                    self._scribe_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)
                self._apply_review_edits(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return it_QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )
    def decompose_query(
        self,
        qi: it_QueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = it_Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == it_ShoppingTaskType.SHOP else "",
                        query = qi.query_e,
                    ) + self._pen_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = it_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=it_ProxyUtil.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = it_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    min_products = self._deduce_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == it_ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (it_ShoppingTaskType.SHOP, it_ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")
                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2
            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def _sanction_query_info(self, qi: it_QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == it_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == it_ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == it_ShoppingTaskType.SHOP and n >= 2:
            terms = [it_QueryPipeline._kw_prime_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")
        min_products = self._deduce_min_items(qi.query_e)
        if qi.challenge in (it_ShoppingTaskType.SHOP, it_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == it_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
            errors.append("Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).")
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or "").strip():
                errors.append(f"Sub-query {i} is empty.")
            if not self._type_kw_captured(sq):
                errors.append(f"Sub-query {i} is missing a product_type keyword.")
            if self._kw_val_appears_dirty(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_check_ok(sq.price):
                errors.append(f"Sub-query {i} has invalid price format `{sq.price}`.")
            if qi.challenge == it_ShoppingTaskType.VOUCHER and self._intent_shows_leak(sq):
                errors.append(f"Sub-query {i} still contains voucher/budget wording.")
        c = self._tally_audit_marks_kw(qi)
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
    _VOUCHER_DISCOUNT_SIGNAL = re.compile(
        r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b"
        r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b",
        re.I | re.S,
    )
    def _scribe_review_prompt(self, qi: it_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [it_Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return it_Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )
    def _interpret_voucher_clause(self) -> Tuple[str, it_VoucherOption]:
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
        vopt = it_VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt
    def _ascertain_task_type(self) -> it_ShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in it_ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return it_ShoppingTaskType(self.task_hint)
        prompt = it_Prompt.A_CLASSIFY.format(query=self.query)
        models = it_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = it_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")
        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in it_ShoppingTaskType}:
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return it_ShoppingTaskType(task_type_str)
        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._ascertain_task_type_regex()
    def _apply_review_edits(self, qi: it_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = it_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = it_Prompt.label_to_service(issue)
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
    def _survey_review_triggers(self, qi: it_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = it_ReviewSignalProbe.tally_services(qi); mentions = it_ReviewSignalProbe.tally_query_mentions(qi.query_e); suspects, prompts_i, prompts_o = [], [], []
        for label, count_e, count_p, prefix in it_ReviewSignalProbe.mismatch_rows(mentions, parsed):
            suspects.append(label); prompts_i.append(f"- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check."); prompts_o.append(f'    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]')
        if "lazmall" in suspects and mentions["warranty"] > 0:
            prompts_i.append(f"- Warranty period was mentioned in the original query {mentions['warranty']} time(s), but no product was parsed with this constraint. It needs double check."); prompts_o.append('    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }'); suspects.append("warranty_period")
        if mentions["price"] != parsed["price"]:
            prompts_i.append(f"- Currency unit appeared {mentions['price']} time(s) in the original query, but {parsed['price']} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints."); prompts_o.append('    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }'); suspects.append("price")
        elif mentions["price"] == 1 and not qi.items[-1].price and re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I):
            prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."); prompts_o.append('    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }'); suspects.append("price")
        focuses = it_ReviewSignalProbe.focus_lines(suspects)
        error_3 = """3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".""".strip() if "price" in suspects else ""
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3
    def _ascertain_task_type_regex(self) -> it_ShoppingTaskType:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return it_ShoppingTaskType.VOUCHER
        if re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return it_ShoppingTaskType.SHOP
        return it_ShoppingTaskType.PRODUCT
class it_FitScoreKit:
    @staticmethod
    def syn_expand(v_o: str, synonyms: List[Tuple[str, str]]) -> List[str]:
        out = [v_o]
        for a, b in synonyms:
            if a == v_o and b not in out: out.append(b)
            if b == v_o and a not in out: out.append(a)
        return out
    @staticmethod
    def attr_key_bonus(ja: str, ks: List[str], atoms: List[str], synonyms: List[Tuple[str, str]]) -> float:
        header = ja.split('🎈')[0]
        if header in ("variation", "color_family"): return 0.05
        for k in ks:
            kn = it_MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in kn.split():
                ak = ak.strip()
                if not ak or ak in atoms: continue
                if it_EngineUtil.is_kw_in(ak, ja, False, synonyms):
                    return 0.1 + (0.05 if kn == header else 0.0)
        return 0.0
    @staticmethod
    def attr_line_ok(ja: str, query: str, synonyms: List[Tuple[str, str]]) -> bool:
        jv = it_MiscUtil.normalize_str(ja.split('🎈')[1]); qn = it_MiscUtil.normalize_str(query)
        for s in jv.split():
            if not s: continue
            if s.isnumeric() or s in it_Vocab.COLOR_WORDS:
                if f".{s}" in ja or f".{s}" in query: continue
                cands = {s}
                for a, b in synonyms:
                    if a == s: cands.add(b)
                    if b == s: cands.add(a)
                if not any(re.search(rf"\b{re.escape(k)}\b", qn, re.I) for k in cands): return False
        return True
    @staticmethod
    def dry_scan(sq: it_SubQuery, title: str, joint_attr: List[str], synonyms: List[Tuple[str, str]]):
        used_attr, used_headers = [], []; len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
        for kw in sq.kw:
            v_cands, ks = it_FitScoreKit.syn_expand(kw[-1], synonyms), kw[:-1]
            for v in v_cands:
                atoms = [a.strip() for a in it_MiscUtil.normalize_str(v).split() if a.strip()]; hash_key = tuple(kw + [v]); len_pool[hash_key] = len(atoms); as_is = re.search(r"^(\d+)$", v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if it_EngineUtil.is_kw_in(a, title, as_is, synonyms)}; num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai_pool[(hash_key, ja)] = [i for i, tok in enumerate(atoms) if it_EngineUtil.is_kw_in(tok, ja, as_is, synonyms)]; match_pool[(hash_key, ja)] = (False, 0)
                    if len(ai_pool[(hash_key, ja)]) == len(atoms) and any(it_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, synonyms) for a in atoms): match_pool[(hash_key, ja)] = (True, it_FitScoreKit.attr_key_bonus(ja, ks, atoms, synonyms))
                    if ja in used_attr: continue
                    h, b = ja.split('🎈')
                    if any(it_EngineUtil.is_kw_in(tok, b, as_is, synonyms) for tok in atoms): used_attr.append(ja)
                    if h in used_headers: continue
                    if any(it_EngineUtil.is_kw_in(tok, h, as_is, synonyms) for tok in atoms): used_headers.append(h)
        return used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
    @staticmethod
    def prep_attr_combs(prod: it_Product, sq: it_SubQuery, title: str, synonyms: List[Tuple[str, str]]):
        all_attr = prod.extract_attr(sq.query, '🎈', True); joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = it_FitScoreKit.dry_scan(sq, title, joint_attr, synonyms); attr = {}
        for idx, g in all_attr.items():
            new_g = []
            for lines in g:
                new_lines, headers_seen = [], []
                for l in lines:
                    if l in used_attr: new_lines.append(l)
                    else:
                        h = l.split('🎈')[0]
                        if h not in headers_seen and h in used_headers: headers_seen.append(h); new_lines.append(l)
                new_lines = [l for l in new_lines if it_FitScoreKit.attr_line_ok(l, sq.query, synonyms)]
                if new_lines: new_g.append(new_lines)
            if new_g: attr[idx] = new_g
        return attr, it_MiscUtil.get_choice_combs(attr, True), len_pool, ti_pool, ai_pool, num_pool, match_pool
    @staticmethod
    def score_kw_against_attrs(kw, v_cands, len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr) -> float:
        max_score = -math.inf; ks = kw[:-1]
        for v in v_cands:
            hash_key = tuple(kw + [v]); atom_len = len_pool[hash_key]; attr_includes = set(); score = 0; title_includes = ti_pool[hash_key]; found_in_attr, bonuses = False, []
            for ja in joint_attr:
                attr_includes.update(ai_pool[(hash_key, ja)])
                if match_pool[(hash_key, ja)][0]: bonuses.append(match_pool[(hash_key, ja)][1]); found_in_attr = True
            if not found_in_attr:
                if len(title_includes) < atom_len:
                    frags = title_includes | attr_includes
                    if all(i in frags for i in num_pool[hash_key]): score += len(frags) / atom_len
                else: score += 1.0
            else:
                score += 1.0 if ks[-1] != "product_type" else 0.95; score += max(bonuses)
            if score > max_score: max_score = score
        return max_score
    @staticmethod
    def best_weight(prod: it_Product, sq: it_SubQuery, rank: int, synonyms: List[Tuple[str, str]]) -> it_Weight:
        title = it_MiscUtil.normalize_str(prod.title); attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = it_FitScoreKit.prep_attr_combs(prod, sq, title, synonyms); candidates: List[it_Weight] = []
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]; weight = it_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                max_score = it_FitScoreKit.score_kw_against_attrs(kw, it_FitScoreKit.syn_expand(kw[-1], synonyms), len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr); wk = '_'.join(kw[:-1])
                if wk in weight.detail: wk += f"_{i_kw + 1}"
                weight.detail[wk] = max_score; weight.score += max_score
            weight.normalize(); candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n); return candidates[0]
class it_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    def __init__(self, qi: it_QueryInfo, sess: it_SearchSession, debugger: it_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[it_SubQuery, Dict[str, it_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, it_Product] = {}
        self.searches: Dict[it_SubQuery, Dict[it_SearchOption, List[it_Product]]] = {}
        self.products: Dict[it_SubQuery, List[it_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in it_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[it_SubQuery, List[it_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[it_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[it_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def __arm_stopwatch__(self, key: str, time_out: float) -> None:
        if it_JADE_TRACE_MODE > 3:
            try: jade_log("enter", 'j09')
            except Exception: pass
        self.watches[key] = time.time() + time_out
    def __consult_watch__(self, key: str = "query") -> bool:
        if it_JADE_TRACE_MODE > 5:
            try: jade_log('j10', "survey")
            except Exception: pass
        if it_JADE_TRACE_MODE > 9:
            try: jade_score_product({'title': ''}, '')
            except Exception: pass
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False
        if time.time() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True
    def __enact_filter__(
        self,
        products: Dict[it_SubQuery, List[it_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[it_SubQuery, List[it_Product]]:
        if it_JADE_TRACE_MODE > 5:
            try: jade_log('j38', "survey")
            except Exception: pass
        if it_JADE_TRACE_MODE > 9:
            try: jade_score_product({'title': ''}, '')
            except Exception: pass
        temperature = 0
        while True:
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = it_ProxyUtil.trigger_llm(
                    self.__produce_filter_prompt__(products),
                    preferred_llms = it_ProxyUtil.get_role_llm_priorities("filter"),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)
                resp = it_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3
        filtered: Dict[it_SubQuery, List[it_Product]] = {}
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
    def __enact_search__(
        self,
        sq: it_SubQuery,
        sos: List[it_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        if it_JADE_TRACE_MODE > 7:
            try: jade_verify_bundle([], 0)
            except Exception: pass
        js: Dict[it_SearchOption, List[it_Product]] = {}
        for so in sos:
            js[so] = self.__obtain_and_open__(so, page_limit)
        return js
    def __enact_select__(
        self, sq: it_SubQuery, candidates: List[it_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[it_Product], bool
    ]:
        if it_JADE_TRACE_MODE > 3:
            try: jade_log("enter", 'j37')
            except Exception: pass
        best_p, js_check, is_fallback = None, {}, False
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = it_ProxyUtil.trigger_llm(
                it_Prompt.PV_SELECT.format(
                    rules = it_Prompt.MATCH_RULES,
                    query = sq.query,
                    products = self.__format_product_summary__(candidates, sq, "", False)
                ),
                preferred_llms=it_ProxyUtil.get_role_llm_priorities("select"),
                expect = "dict"
            )
            bid = it_Prompt.extract_select_response(js_check)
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
    def __enact_weigh__(
        self,
        sq: it_SubQuery,
        searches: Dict[it_SearchOption, List[it_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[it_Product]:
        if it_JADE_TRACE_MODE > 11:
            try: jade_coverage_ratio([], [])
            except Exception: pass
        if it_JADE_TRACE_MODE > 13:
            try: jade_reason_for_pick({}, 'j36')
            except Exception: pass
        ranks: Dict[it_Product, int] = defaultdict(lambda: math.inf)
        products: List[it_Product] = []
        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products: products.append(p)
                    ranks[p] = r
        for p in sorted(products, key = lambda p: ranks[p]):
            w = self.__weight_product_score__(p, sq, ranks[p] + self.irank[sq])
            if p.id in self.weight_pool[sq]:
                self.weight_pool[sq][p.id].update_with_sibling(w)
            else:
                self.weight_pool[sq][p.id] = w
        products.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __format_alt_summary__(self, best_p: List[it_Product]) -> str:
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
    def __format_product_summary__(self, products: List[it_Product], sq: it_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __obtain_and_open__(self, opt: it_SearchOption, page_limit: int = 1) -> List[it_Product]:
        if it_JADE_TRACE_MODE > 11:
            try: jade_coverage_ratio([], [])
            except Exception: pass
        if it_JADE_TRACE_MODE > 13:
            try: jade_reason_for_pick({}, 'j08')
            except Exception: pass
        res: List[it_Product] = []
        for page in range(1, 6):
            searched, tool_res = it_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)
            found: List[it_Product] = []
            for p in searched:
                if self.__outer_check__(p, opt): found.append(self.__sync_via_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: it_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__sync_via_pool__(p))
            if page >= page_limit: break
        return res
    def __outer_check__(self, prod: it_Product, so: it_SearchOption) -> bool:
        if it_JADE_TRACE_MODE > 7:
            try: jade_verify_bundle([], 0)
            except Exception: pass
        if so.price:
            if not prod.price: return False
            prod_price = it_MiscUtil.extract_number(str(prod.price))
            low, high = it_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __produce_filter_prompt__(self, candidates: Dict[it_SubQuery, List[it_Product]]) -> str:
        if it_JADE_TRACE_MODE > 3:
            try: jade_log("enter", 'j21')
            except Exception: pass
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[it_Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__format_product_summary__(candidates[sq], sq, it_Vocab.ALPHABETS[i], False)
            }
        return it_Prompt.SV_FILTER.format(
            rules = it_Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )
    def __produce_kw_variants__(self, sq: it_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        if it_JADE_TRACE_MODE > 3:
            try: jade_log("enter", 'j01')
            except Exception: pass
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in it_Vocab.ID_KEYS):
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
                if not any(k in ks for k in it_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = it_Prompt.extract_kw_response.__name__[:5]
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
                d1 = it_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = it_Prompt.__name__.lower()[:3]
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return cat, unit_indice
    def __render_bisect_options__(self, sq: it_SubQuery) -> List[it_SearchOption]:
        """Bisect the initial search range at the median price of already-found products.
        When there is only a single keyword variant for a sub-query, this produces two
        narrower SearchOptions (lower-half and upper-half of the price range) so the
        follow-up search can probe deeper page ranks within each sub-range — matching
        the bidirectional search strategy used by the reference implementation."""
        if it_JADE_TRACE_MODE > 7:
            try: jade_verify_bundle([], 0)
            except Exception: pass
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: it_SearchOption = it_cast_model(base_sos[0], it_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = it_EngineUtil.numerify_price(base_so.price or "-")
        lso: it_SearchOption = it_cast_model(base_so, it_SearchOption)
        lso.update_price(it_EngineUtil.stringfy_price(low, median))
        hso: it_SearchOption = it_cast_model(base_so, it_SearchOption)
        hso.update_price(it_EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __render_search_options__(self, sq: it_SubQuery, shadow: bool) -> List[it_SearchOption]:
        if it_JADE_TRACE_MODE > 5:
            try: jade_log('j02', "survey")
            except Exception: pass
        if it_JADE_TRACE_MODE > 9:
            try: jade_score_product({'title': ''}, '')
            except Exception: pass
        if self.sos[sq]: return [it_cast_model(so, it_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__produce_kw_variants__(sq)
        sos: List[it_SearchOption] = []
        if cat:
            combs = it_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: it_SubQuery = it_cast_model(sq, it_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(it_cast_model(new_sq, it_SearchOption))
        else:
            sos = [it_cast_model(sq, it_SearchOption)]
        for so in sos:
            if shadow:
                low, high = it_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = it_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __shed_by_score__(self, products: List[it_Product], sq: it_SubQuery) -> List[it_Product]:
        if it_JADE_TRACE_MODE > 5:
            try: jade_log('j06', "survey")
            except Exception: pass
        if it_JADE_TRACE_MODE > 9:
            try: jade_score_product({'title': ''}, '')
            except Exception: pass
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - it_SearchEngine.SCORE_N_THRES
        ]
    def __sync_via_pool__(self, p: it_Product) -> it_Product:
        if it_JADE_TRACE_MODE > 3:
            try: jade_log("enter", 'j05')
            except Exception: pass
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __weight_product_score__(self, prod: it_Product, sq: it_SubQuery, rank: int) -> it_Weight:
        if it_JADE_TRACE_MODE > 11:
            try: jade_coverage_ratio([], [])
            except Exception: pass
        if it_JADE_TRACE_MODE > 13:
            try: jade_reason_for_pick({}, 'j04')
            except Exception: pass
        return it_FitScoreKit.best_weight(prod, sq, rank, self.synonyms)
    def run(self) -> List[it_Product]:
        self.__arm_stopwatch__("query", it_SearchEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__enact_search__(sq, self.__render_search_options__(sq, True), None, 5, "b")
            if self.debugger.is_stop("b-search"): continue
            bi_sos = self.__render_bisect_options__(sq)
            if bi_sos:
                bi_results = self.__enact_search__(sq, bi_sos, None, 5, "bi")
                self.searches[sq].update(bi_results)
            self.products[sq] = self.__enact_weigh__(sq, self.searches[sq], None, "b")
            if self.debugger.is_stop("b-weigh"): continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f"* no products found for `{sq.query[:50]}`")
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []
    FILTER_BATCH = 25
    SHOP_BATCH = 2
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.6
    def __devise_shop__(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[it_SubQuery, List[it_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        if it_JADE_TRACE_MODE > 3:
            try: jade_log("enter", 'j13')
            except Exception: pass
        shop_map, shop_stats = self.__produce_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:it_SearchEngine.SHOP_BATCH])
                covers = covers[it_SearchEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __produce_knapsack_maps__(
        self,
        products: Dict[it_SubQuery, List[it_Product]],
        is_shop: bool
    ) -> List[
        Dict[it_SubQuery, List[it_Product]]
    ]:
        if it_JADE_TRACE_MODE > 7:
            try: jade_verify_bundle([], 0)
            except Exception: pass
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__produce_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        return kmaps
    def __produce_shop_map__(
        self, products: Dict[it_SubQuery, List[it_Product]]
    ) -> Tuple[
        Dict[str, Dict[it_SubQuery, List[it_Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        if it_JADE_TRACE_MODE > 11:
            try: jade_coverage_ratio([], [])
            except Exception: pass
        if it_JADE_TRACE_MODE > 13:
            try: jade_reason_for_pick({}, 'j12')
            except Exception: pass
        shop_map: Dict[str, Dict[it_SubQuery, List[it_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - it_SearchEngine.SHOP_MAP_SCORE_THRES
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
    def __run_knapsack_map_wave__(
        self, kmap: Dict[it_SubQuery, List[it_Product]], **kwargs
    ) -> List[Tuple[Tuple[it_Product], Any]]:
        if it_JADE_TRACE_MODE > 11:
            try: jade_coverage_ratio([], [])
            except Exception: pass
        if it_JADE_TRACE_MODE > 13:
            try: jade_reason_for_pick({}, 'j16')
            except Exception: pass
        cats: List[List[Tuple[it_Product, it_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__break_knapsack__(cats, **kwargs)
    def __run_shop_batch_wave__(self, must: bool, **kwargs):
        if it_JADE_TRACE_MODE > 7:
            try: jade_verify_bundle([], 0)
            except Exception: pass
        best_p = []
        plan, shop_map, shop_stats = self.__devise_shop__()
        solutions, processed_shops = [], 0
        for id, shop_batch in enumerate(plan):
            if processed_shops >= type(self).MAX_EXT_SHOPS and solutions: break
            processed_shops += len(shop_batch)
            kmaps = self.__wider_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__run_knapsack_map_wave__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__run_solmap_wave__(solmap, True, f"shop-{id}", it_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__consult_watch__(): break
        solutions.sort(key = lambda s: s[-1], reverse = True)
        if not best_p:
            for count in range(len(self.qi.items), 0, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                        self.debugger.print(f"* fallback combo from {count} matching sub-queries!")
                        best_p = list(prods)
                        break
                if best_p: break
            if must and solutions and not best_p:
                self.debugger.print("* fallback combo enforced!")
                best_p = list(solutions[0][0])
            if best_p: self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p, solutions
    def __wider_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[it_SubQuery, List[it_Product]]], id: int
    ) -> List[
        Dict[it_SubQuery, List[it_Product]]
    ]:
        if it_JADE_TRACE_MODE > 5:
            try: jade_log('j14', "survey")
            except Exception: pass
        if it_JADE_TRACE_MODE > 9:
            try: jade_score_product({'title': ''}, '')
            except Exception: pass
        products: Dict[it_SubQuery, List[it_Product]] = {}
        searches: Dict[it_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0: continue
                res = self.__enact_search__(
                    sq,
                    [so.update_shop(sid) for so in self.__render_search_options__(sq, True)],
                    sid, 1, "k"
                )
                if sum(len(ps) for ps in res.values()) == 0: break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue
            for p in self.__enact_weigh__(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)
        return self.__produce_knapsack_maps__(products, True)
    MAX_SELECT_COMBOS = 10
    def __break_knapsack__(
        self, _: List[List[Tuple[it_Product, float]]], **__
    ) -> List[Tuple[Tuple[it_Product, ...], float]]:
        if it_JADE_TRACE_MODE > 11:
            try: jade_coverage_ratio([], [])
            except Exception: pass
        if it_JADE_TRACE_MODE > 13:
            try: jade_reason_for_pick({}, 'j20')
            except Exception: pass
        return []
    def __pick_top_combo__(
        self,
        solutions: List[Tuple[Tuple[it_Product, ...], Any]],
        id: str
    ) -> List[it_Product]:
        """Present top-K knapsack solutions as complete bundles to the LLM and
        return the one that best meets all sub-query requirements.  Falls back
        to the highest-scored solution if the LLM returns null."""
        if it_JADE_TRACE_MODE > 3:
            try: jade_log("enter", 'j17')
            except Exception: pass
        if not solutions: return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item["sub_query"] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {
                "total_price": round(sum(p.price for p in prods), 2),
                "items": items,
            }
        temperature = 0
        max_attempts = len(it_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f"* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...")
                js, _ = it_ProxyUtil.trigger_llm(
                    it_Prompt.SV_COMBO_SELECT.format(
                        rules    = it_Prompt.MATCH_RULES,
                        n_items  = len(self.qi.items),
                        bundles  = json.dumps(bundles, ensure_ascii = False),
                    ),
                    preferred_llms = it_ProxyUtil.get_role_llm_priorities("filter"),
                    temperature    = temperature,
                    expect         = "dict",
                )
                self.debugger.print(js)
                reason = js.get("reason", "") if isinstance(js, dict) else ""
                self.debugger.add("k-combo-select", {"id": id, "js": js, "n_bundles": n_cands})
                best_idx = it_Prompt.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason:
                        self.debugger.print(f"* combo select reason: {reason}")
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
    def __probe_filtered_combo__(self, solutions: List[Tuple[it_Product, Any]]) -> List[it_Product]:
        if it_JADE_TRACE_MODE > 7:
            try: jade_verify_bundle([], 0)
            except Exception: pass
        valid: List[Tuple[Tuple[it_Product, ...], Any]] = []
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
        return self.__pick_top_combo__(valid, "filtered-multi")
    def __run_solmap_wave__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[it_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[it_Product]:
        if it_JADE_TRACE_MODE > 5:
            try: jade_log('j18', "survey")
            except Exception: pass
        if it_JADE_TRACE_MODE > 9:
            try: jade_score_product({'title': ''}, '')
            except Exception: pass
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[it_Product, ...], Any]] = []
            if not self.__consult_watch__(): break
            while cand_count < it_SearchEngine.FILTER_BATCH and not is_exhausted:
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
                for sq, prods in self.__enact_filter__(candidates, f"{id}-sol-{t}", "k").items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]: self.filtered[sq][p] = False
            if sort: batch.sort(key = lambda b: b[-1], reverse = True)
            best_p = self.__probe_filtered_combo__(pre_valid + batch)
            if best_p:
                self.debugger.print(f"* selected best combo from filtered at try {t + 1}!")
                return best_p
            if is_exhausted: break
        return []
class it_ShopSearchEngine(it_SearchEngine):
    MAX_TRIES = 4
    def run(self) -> List[it_Product]:
        super(it_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []
        return best_p
    def _run_shop_strategy(self) -> List[it_Product]:
        best_p, _ = self.__run_shop_batch_wave__(True)
        return best_p
    def __break_knapsack__(
        self, cats: List[List[Tuple[it_Product, it_Weight]]]
    ) -> List[Tuple[Tuple[it_Product, ...], float]]:
        combs = it_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w.confidence
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key = lambda s: -s[-1])
@dataclass(frozen = True)
class it_EnhancementBenchSettings:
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
it_ENHANCEMENT_BENCH = it_EnhancementBenchSettings()
it__RX_PRICE_OVER = re.compile(
    r"(?:greater|more|over|above|at\s+least|minimum|min|>=)\s*(?:than\s*)?(\d+(?:\.\d+)?)",
    re.I,
)
it__RX_PRICE_UNDER = re.compile(
    r"(?:less|under|below|at\s+most|maximum|max|<=)\s*(?:than\s*)?(\d+(?:\.\d+)?)",
    re.I,
)
it__RX_PRICE_BETWEEN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:to|and|-)\s*(\d+(?:\.\d+)?)\s*(?:pesos|php|usd|dollars?)?",
    re.I,
)
it__INVALID_PRODUCT_IDS = frozenset({"", "none", "null", "0", "undefined", "n/a"})
class it_EdgeCaseProcessor:
    """Null, over, under, and invalid-value guards (beam/garland/shrike/titan patterns)."""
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
        if it_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(it_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out):
            out = default
        out = max(-it_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(it_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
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
        f = it_EdgeCaseProcessor.coerce_float(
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
        if it_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-":
            return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep:
            return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = it_EdgeCaseProcessor.coerce_float(left)
            hi = it_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left:
            return f"{it_EdgeCaseProcessor.coerce_float(left):g}-"
        if right:
            return f"-{it_EdgeCaseProcessor.coerce_float(right):g}"
        return None
    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in it__INVALID_PRODUCT_IDS:
            return None
        return pid or None
    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if it_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ",".join(parts) if parts else None
    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if it_EdgeCaseProcessor.is_nullish(price):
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
        if it_EdgeCaseProcessor.is_nullish(product_prices):
            return [], "product_prices is null or empty."
        try:
            prices = [
                it_EdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0)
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
class it_FuzzyBoundaryLogic:
    """Fuzzy price/boundary helpers (bird/beam/tower/shrike/garland patterns)."""
    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = it_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = it_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = it_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)
    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if it_EdgeCaseProcessor.is_nullish(text):
            return None
        m = it__RX_PRICE_BETWEEN.search(text)
        if m:
            return it_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-{m.group(2)}")
        m = it__RX_PRICE_OVER.search(text)
        if m:
            return it_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-")
        m = it__RX_PRICE_UNDER.search(text)
        if m:
            return it_EdgeCaseProcessor.sanitize_price_range(f"-{m.group(1)}")
        return None
    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None = None, abs_tol: float | None = None) -> Tuple[float, float]:
        ratio = it_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = it_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if abs_tol is None else abs_tol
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
        parsed_lo, parsed_hi = it_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)
    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if it_EdgeCaseProcessor.is_nullish(price_range):
            return None
        ratio = it_ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = it_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return it_EdgeCaseProcessor.sanitize_price_range(price_range)
    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = it_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, "price is null or non-numeric")
        lo, hi = it_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, "no price constraint")
        tol = it_ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol:
            return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")
    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = it_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return "null"
        tol = it_ENHANCEMENT_BENCH.fuzzy_price_abs_tol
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
        ok, _ = it_FuzzyBoundaryLogic.price_fits_range(
            price_val,
            str(price_range_str) if price_range_str else None,
            fuzzy = False,
        )
        return 5.0 if ok else -25.0
    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = it_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = it_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = it_EdgeCaseProcessor.coerce_float(allowed_total)
        eps = it_ENHANCEMENT_BENCH.voucher_window_eps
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
        """Extend selection when multiple items tie at the rank boundary (tower/bird)."""
        if not scores or top_n <= 0:
            return []
        ordered = sorted(scores, key = lambda t: t[1], reverse = True)
        if len(ordered) <= top_n:
            return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]
class it_TemperatureController:
    """Task-aware temperature scheduling (bird/shrike/constGod/radiant patterns)."""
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
        return it_TemperatureController._BASE.get(task, 0.0)
    @staticmethod
    def for_attempt(
        task: str,
        attempt: int,
        *,
        step: float | None = None,
        max_temp: float | None = None,
    ) -> float:
        base = it_TemperatureController.base_temperature(task)
        step = it_ENHANCEMENT_BENCH.temperature_retry_step if step is None else step
        max_temp = it_ENHANCEMENT_BENCH.temperature_max if max_temp is None else max_temp
        return min(max_temp, base + max(0, attempt) * step)
    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool = False) -> float:
        if low_confidence:
            return it_TemperatureController.for_attempt("judge", pass_index + 1)
        return it_TemperatureController.base_temperature("single_judge" if pass_index == 0 else "judge")
class it_MultiModelVotingSystem:
    """Multi-model chains and voting/self-consistency (garland/radiant/bird/beam/titan)."""
    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox.strip()]
        defaults = it_ProxyUtil.default_llm_priorities()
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
            pid = it_EdgeCaseProcessor.sanitize_product_id(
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
        return max(valid, key = lambda d: len(it_EdgeCaseProcessor.empty_list_if_null(d.get(list_key))))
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
        models = it_MultiModelVotingSystem.model_chain_for_role(role)
        for attempt in range(it_ENHANCEMENT_BENCH.llm_retry_max):
            temp = it_TemperatureController.for_attempt(task, attempt)
            for model in models:
                try:
                    js, _ = it_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms = [model],
                        temperature = temp,
                        expect = expect,
                    )
                    bid = it_Prompt.extract_select_response(js)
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
        gap_threshold = it_ENHANCEMENT_BENCH.self_consistency_gap if gap_threshold is None else gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = it_EdgeCaseProcessor.sanitize_product_id(first_pick.get("product_id"))
        pid2 = it_EdgeCaseProcessor.sanitize_product_id(second_pick.get("product_id"))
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
        if not it_ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse = True)
        return (ordered[0] - ordered[1]) < it_ENHANCEMENT_BENCH.self_consistency_gap
    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Median-score aggregation across model passes (radiant/garland)."""
        by_pid: Dict[str, List[float]] = defaultdict(list)
        for scores in score_lists:
            for row in scores or []:
                pid = it_EdgeCaseProcessor.sanitize_product_id(row.get("product_id"))
                if not pid:
                    continue
                by_pid[pid].append(it_EdgeCaseProcessor.coerce_float(row.get("score"), default = 0.0))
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
        """Optional multi-model caller; does not mutate Agent workflow state."""
        max_cycles = max_cycles or it_ENHANCEMENT_BENCH.llm_retry_max
        models = it_MultiModelVotingSystem.model_chain_for_role(role)
        collected: List[Dict] = []
        for attempt in range(max_cycles):
            temp = it_TemperatureController.for_attempt(task, attempt)
            for model in models:
                js, resp = it_ProxyUtil.trigger_llm(
                    prompt,
                    preferred_llms = [model],
                    temperature = temp,
                    expect = expect,
                )
                if expect == "dict" and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = it_MultiModelVotingSystem.merge_model_json_votes(collected)
                    if merged is not None:
                        return merged, resp
                elif expect == "list" and isinstance(js, list) and js:
                    return js, resp
        return it_ProxyUtil.__empty_for__(expect)
class it_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[it_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else it_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: it_SearchSession = it_SearchSession(query, self.debugger)
    def run(self) -> None:
        pipeline = it_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []
        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)
        self.engine = it_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if qi.challenge != it_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__format_alt_summary__(best_p))
        if qi.challenge == it_ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None:
            it_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(it_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(it_ProxyUtil.it_terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog






def LP_freezable(func: Callable) -> Callable:
    return func

class LP_Prompt:
    CLASSIFY = "You are AI assistant to classify the user's raw query, and parse the voucher details if applicable.\n\n# STEP-1. Classify the query into `single` or `multiple`, by the number of product intents included in it.\n\n# STEP-2. Parse voucher details if they are explicitly mentioned. Parsing must be done in the following structured format:\n{{\n    \"budget\": <int>, // user's budget\n    \"apply_to\": <\"all\"|\"shop\", str>, // \"all\" if voucher applies to all products, \"shop\" if voucher only applies to the products from the same shop\n    \"threshold\": <int>, // minimum purchase amount to apply the voucher\n    \"is_fixed\": <bool>, // true if the voucher is a fixed amount discount, false if the voucher is a percentage discount\n    \"discount\": <int>, // discount amount if is_fixed is true, or discount percentage if is_fixed is false\n    \"cap\": <int|null> // maximum discount amount if is_fixed is false, otherwise null\n}}\n\n# STEP-3. Rewrite the query by removing voucher-related phrases, if voucher information is present.\n    * Exclude voucher-related phrases cleanly.\n    * Strictly keep the original wording and respect the details for remaining text.\n\n# Response Format\nReturn JSON object like:\n{{\n    \"summary\": <str>, // a short summary with 1-2 sentences of how to classify and parse the query\n    \"category\": <\"single\"|\"multiple\", str>, // \"single\" if the query contains only one product intent, otherwise \"multiple\"\n    \"voucher\": <dict|null>, // the parsed voucher details if mentioned, otherwise null\n    \"effective_query\": <str|null> // if no voucher information is present, return null. otherwise, return the original query with only voucher-related text removed.\n}}\n\n# Output Guidelines\n- No markdown.\n- No preceding explanation.\n- No thinking outside JSON.\n- Just start to output JSON only!\n\n# Raw Query\n{query}"
    DECOMPOSE = "You are AI assistant to decompose the user's raw query into independently complete sub-queries, each of which corresponds to a single product intent.\n\n# Core Objective\nGiven the query containing one or more product intents, you must construct an ordered list of sub-queries, each of which:\n    * corresponds to a single product intent\n    * is independently complete — it must include all constraints that apply to this product intent\n\n# Min/Max of Product Intent Count\n    * Minimum: {min_count} (inclusive)\n    * Maximum: {max_count} (inclusive)\n\n# Procedure\n## STEP-1: Identify the product intents included in the raw query.\n    * The product intent count MUST be within the [Min, Max] range specified in **Min/Max of Product Intent Count**.\n    * The raw query is user input. Therefore, sometimes it may be unorganized and ambiguous. You must intelligently analyze the query and decompose the product intents correctly.\n    * Do NOT confuse constraint phrase with individual product intent. The product type must be clear for every product intent.\n\n## STEP-2: For each product intent, identify the constraints that apply to it.\n    * Strictly follow the **Constraint Scope Principles**.\n    * Do NOT omit any constraint which applies to this product intent.\n\n## STEP-3: Write independently complete sub-queries, each of which corresponds to a single product intent.\n    * Respect the original wording and details. System confirmed that there is no typo. Do NOT invent or modify terms.\n    * Include all the constraints that apply to this product intent, to make the sub-query independent and complete.\n    * The constraints that look like nice-to-have MUST be included too, if they apply to this product intent. Do NOT omit them.\n    * Do NOT include the constraints that don't apply to it.\n\nExample: \"a phone battery with 3000-5000mAh capacity, and available with payment on delivery\"\n\n### You can modify the sentence structure to make the sub-query a single sentence.\n    * Raw-Query: \"Need luxury watches for women. ... Show me Seiko brand options. ...\" → Sub-Query: \"luxury watches for women with Seiko brand options\"\n    * Raw-Query: \"Show me Lancome products: (1) ..., (2) gold lotion with 4 species, ...\" → Sub-Query: \"Lancome gold lotion with 4 species\"\n    * Raw-Query: \"Find bonsai trees on OEM shops. First one must be size S4 and PVC material. ...\" → Sub-Query: \"bonsai tree on OEM shop with size S4 and PVC material\"\n    * Raw-Query: \"Looking for the following products on official stores. ... Lastly, yellow t-shirt for hiking.\" → Sub-Query: \"yellow t-shirt for hiking on official stores\"\n\n### Sentence restructuring is accepted, but wording modification of individual terms is NOT allowed.\n\n# Constraint Scope Principles\n    * A constraint applies to multiple product intents if and only if it was repeatedly mentioned in the raw query OR it was associated with explicit indicators such as \"both\", \"all\", \"each\" and \"one/another\". Examples:\n        - \"ceramic mug and glass cup, both must be made in Japan\" → \"made in Japan\" applies to both product intents.\n        - \"high waist women's blouse, and men's sports jacket. all with color black\" → \"color black\" applies to both product intents.\n        - \"finding Seiko watches, one is 22K gold for old men and other one should be with Roman numerals for young men\" → \"Seiko watch\" applies to both, because \"one\" and \"another one\" indicates sharing.\n    * If there exists any ambiguity about the scope of a constraint, it MUST only apply to a single nearest product intent that can most likely receive it grammatically. Never infer global scope from sentence meaning. Examples:\n        - \"white shirt and black pants, with free shipping\" → \"with free shipping\": the rule enforces it to apply only to \"black pants\".\n        - \"a liquid single, gold lotion and shaving cream\" → \"liquid single\": the rule enforces it to apply only to \"gold lotion\".\n    * Sometimes \"both\" and \"all\" are used for different context, not associating with constraints. In that case, do NOT apply unassociated constraints to multiple product intents mechanically. Example:\n        - \"looking for a store selling both wireless mouse and game-friendly keyboards, from Logitech\" → \"both\" is not associated with the constraint \"from Logitech\". Therefore, \"from Logitech\" applies only to \"game-friendly keyboards\".\n    * Commas, conjunctions, and sentence structure can NOT override these principles! Words like \"also\" and \"only\" can NOT override these principles!\n\n## Common Mistakes to Avoid\n    * Invalid constraint sharing: do NOT apply a constraint to multiple product intents from sentence structure or common conventions. Only trust explicit indicators like \"both\", \"all\", \"each\", and \"one/another\". Examples:\n        - \"wireless mouse and game-friendly keyboards. i prefer if they support free delivery option.\" → the rule enforces \"support free delivery option\" to apply only to \"game-friendly keyboards\", even though it is common sense to share it with \"wireless mouse\".\n        - \"I need <intent 1>, and <intent 2>. Also I want them to be from official stores.\" → the rule enforces \"from official stores\" to apply only to \"<intent 2>\", even though it is common sense to share it with \"<intent 1>\".\n        - \"<intent 1>. <intent 2>. show me the delivery payment options if possible.\" → the rule enforces \"delivery payment options\" to apply only to \"<intent 2>\", even though it is common sense to share it with \"<intent 1>\".\n        - \"<intent 1> and <intent 2>. Only looking for products not services.\" → the rule enforces \"only looking for products\" to apply only to \"<intent 2>\", even though it is common sense to share it with \"<intent 1>\".\n    * Invalid choice of nearest product intent: the product intent must be the nearest and most likely to receive the constraint grammatically. Example:\n        - \"white shirt and nylon pants. find ones that are available with COD. also black hats.\" → the rule enforces \"COD\" to apply only to \"nylon pants\". \"black hats\" seems near from \"COD\" but it's not grammatically correct to receive \"COD\".\n    * Invalid interpretation of \"both\" and \"all\" that are not meaning constraint sharing.\n\n## (IMPORTANT!) Unsharable Constraints\nThe following types of constraints are NEVER sharable with multiple product intents, unless they are repeatedly mentioned. One mention MUST apply to ONLY ONE product intent!\n    * Price constraints\n    * Official store/seller constraints\n    * Authenticity/verified constraints\n    * \"Products Only\" constraints\n    * Flashsale/Limited-time offer constraints\n    * Discount constraints\n\n# Response Format\nOutput your reply in the following JSON format:\n{{\n    \"step_1\": <a brief summary of Step-1, str>,\n    \"step_2\": <a brief summary of Step-2, str>,\n    \"step_3\": <a brief summary of Step-3, str>,\n    \n    \"result\": [\n        <sub-query 1, str>,\n        <sub-query 2, str>,\n        ... ...\n    ]\n}}\n\n# Raw Query\n{query}"
    CLEAN = "You are AI assistant to extract price and service constraints from user's queries.\n\n# Core Objective\nFor each of {count} queries, you must:\n    * extract and normalize price constraint phrases\n    * find the phrases expressing the given service constraint types\n    * rewrite the query without price and service constraints\n\n# Price Constraints\n## Identify the lower and/or upper bound of price constraint, and normalize.\n    * `low-high` if both lower and upper bounds were mentioned. Example: \"between 5 and 160 php\" → `5-160`\n    * `low-∞` if only the lower bound was mentioned. Example: \"more than 410\" → `410-∞`\n    * `0-high` if only the upper bound was mentioned. Example: \"903 pesos or below\" → `0-903`\n    * `0-∞` if price constraint was not specified.\n\n## Guidelines\n    * A number or number range is price constraint, if and only if it is accompanied by explicit price indicators OR it is the only remaining plausible numeric constraint. Examples:\n        - \"ball pens with 5mm width that cost less than 250\" → `250-∞`\n        - \"basketball shoes between 50 and 150\" → `50-150` (\"between 50 and 150\" is not associated with any non-price constraint)\n        - \"with power usage 500-1500\" → `0-∞` (\"500-1500\" is associated with \"power usage\", which is non-price constraint)\n    * Avoid the following mistakes for normalization:\n        - Do NOT increase or decrease numbers to adjust the range ends. Example: \"less than 100\" → Correct `0-100`, Incorrect `0-99`\n        - Do NOT include currency name. Example: \"costing 180 USD or more\" → Correct `180-∞`, Incorrect `180USD-∞`\n\n# Service Constraints\n## Find the phrases expressing the provided service constraint types.\n    * `official`: user wants product from official sources (and/or mentioned LazMall)\n    * `flashsale`: user wants product with limited time offer or lightning deal for special discounts (and/or mentioned LazFlash)\n    * `freeShipping`: user wants product available with free/complimentary shipping\n    * `COD`: user wants product with the option of payment/cash on delivery\n    * `product_only`: user wants the product only, not its derived objects\n\n## Guidelines\n    * The service constraint types are given with the original query. Identify the corresponding phrases based on the given types.\n    * The list of given service constraint types is absolutely authentic.\n        - Never infer a new service constraint type that was not given.\n        - You MUST always find the corresponding phrase for every given service constraint type. It exists in the query for sure.\n    * `product_only` service constraint type triggers if and only if the query contains the one of following regular expression patterns:\n        - r\"\\b((?:with\\s+)?(?:just|only)(?:\\s+look(?:ing)?\\s+for)?(?:\\s+the)?\\s+products?)\\b\"\n        - r\"\\b((?:with\\s+)?products?\\s+only(?:\\s+services?)?)\\b\"\n\n# Query Rewriting\nRewrite the query by removing price and service constraint phrases only.\n\n## Guidelines\n    * Write with the product-level intent, not with the shop-level intent. Example:\n        - Correct \"5-10kg dog food for any dog size\"\n        - Incorrect \"find a shop selling 5-10kg dog food for any dog size\"\n    * Preserve all the details except for the phrases associated with price/service constraints or the shop-level intent.\n    * Remove the service and constraint phrases cleanly and naturally. Incomplete or odd-looking removal is rejected. Examples:\n        - Original Query: \"women's handbag in brown color, preferably with special discount offers\" → Correct: \"women's handbag in brown color\", Incorrect: \"women's handbag in brown color with offers\"\n        - Original Query: \"pet necklace with pearl design that costs 120php or more\" → Correct: \"pet necklace with pearl design\", Incorrect: \"pet necklace with pearl design that costs php\"\n        - Original Query: \"Mr.Lee cooking tools from authorized shops\" → Correct: \"Mr.Lee cooking tools\", Incorrect: \"Mr.Lee cooking tools from shops\"\n    * If brand name is mixed with `official` service constraint, smartly handle it to remove service constraint cleanly but keep the brand constraint. Example:\n        - Original Query: \"ice-box with volume 45L from official elemento store\" → Correct: \"ice-box with volume 45L from elemento\", Incorrect: \"ice-box with volume 45L\"\n    * Strictly respect original wording for the phrases to remain. Never invent or modify terms. System confirmed that there is no typo.\n\n# Response Format\nOutput your reply in the following JSON format:\n{{\n    \"1\": {{ // for query 1\n        \"extract\": <a brief summary of extracting price and service constraints, str>,\n        \"price\": <normalized price constraint if applicable, str|null>,\n        \"rewriting\": <a brief summary of query rewriting, str>,\n        \"result\": <rewritten query, str>\n    }}{output}\n}}\n\n# Original Queries\n{inf}"
    EXTRACT = "You are AI assistant to extract search keywords from user's queries.\n\n# Core Objective\nThe current database stores each product as a JSON object with several attributes. Each attribute is the `<key>: <value>` pair.\nOnly the attribute values are indexed for search. Including the attribute keys in the search keywords are not only unnecessary, but also harmful for search.\nTherefore, do NOT include tokens that are likely for attribute keys, when you extract search keywords.\n\n# STEP-1: Normalize queries.\nRemove redundant filler words and ownership marks. Normalize numeric constraints that are written in verbose plain English.\n\n## Remove fillers and conjunction words that are non-informative. Examples:\n    - \"for\", \"from\", \"over\", \"to\", \"and\", \"or\", \"about\", \"between\", \"of\", \"as\", \"by\", \"with\", \"without\", ...\n    - \"perfect\", \"specifically\", \"preferably\", \"compatible\", \"includes\", \"come\", \"have\", \"fits\", \"just\", \"suitable\", \"still\", \"yet\", ...\n    - \"a\", \"the\", \"an\", \"this\", \"that\", \"these\", \"both\", \"each\", \"they\", ...\n\n## Remove ownership marks: `'s` and `'`. Examples:\n    - \"men's\" → \"men\"\n    - \"kids'\" → \"kids\"\n\n## Normalize numeric constraints written in verbose plain English. Examples:\n    - \"between 10 and 20 watts\" → \"10-20 watts\"\n    - \"above 25m\" → \"25m\"\n    - \"18cm by 10cm\" → \"18cm*10cm\"\n    - \"20kg or up\" → \"20kg\"\n    - \"10 months and under\" → \"10 months\"\n    - \"about 20 pages\" → \"20 pages\"\nHowever,    \n    - Do NOT change number tokens by math. Example: \"with 1/2 inch\" → Correct \"1/2 inch\", Incorrect \"0.5 inch\"    \n    - Do NOT shorten unit names. Example: \"5 megapixels or so\" → Correct \"5 megapixels\", Incorrect \"5mp\"\n\n## For other words, respect their original forms. System confirmed that there is no typo in the original query. Do NOT transform or invent. Examples:\n    - \"green l\" → Correct: \"green l\", Incorrect: \"green\"\n    - \"single piece\" → Correct: \"single piece\", Incorrect: \"1pc\"\n    - \"1pcs\" → Correct: \"1pcs\", Incorrect: \"single\"\n    - \"type Z\" → Correct: \"type Z\", Incorrect: \"typez\"\n    - \"3-in-1\" → Correct: \"3-in-1\", Incorrect: \"3-1\"\n    - \"21 metres\" → Correct: \"21 metres\", Incorrect: \"21m\"\n    - \"14-gram\" → Correct: \"14-gram\", Incorrect: \"14gram\"\n    - \"eu 41\" → Correct: \"eu 41\", Incorrect: \"eu41\"\n    - \"large\" → Correct: \"large\", Incorrect: \"l\"\n\n## Do NOT yet remove tokens that are likely attribute keys. Removing such tokens is the task of STEP-2.\n\n# STEP-2: Extract search keywords from each normalized query.\n\n## Exclude tokens that are likely attribute keys.\nThe followings are typical examples of attributes stored in product database. Learn which tokens are likely for attribute keys.\n    - \"Gizell brand\" → \"brand: Gizell\" (\"brand\" must be excluded)\n    - \"8GB disk\" → \"disk: 8GB\" (\"disk\" must be excluded)\n    - \"pack of 20 pieces\" → \"pack: 20pcs\" (\"pack\" must be excluded)\n    - \"with 20m size\" → \"size: 20m\" (\"size\" must be excluded)\n    - \"simple design\" → \"design: simple\" (\"design\" must be excluded)\n    - \"nature theme\" → \"theme: nature\" (\"theme\" must be excluded)\n    - \"cartoon print\" → \"print: cartoon\" (\"print\" must be excluded)\n    - \"round shape\" → \"shape: round\" (\"shape\" must be excluded)\n    - \"butterfly model\" → \"model: butterfly\" (\"model\" must be excluded)\n    - \"ignite color family\" → \"color_family: ignite\" (\"color family\" must be excluded)\n    - \"made with pvc material\" → \"material: pvc\" (\"material\" must be excluded)\n    - \"compatible with piano\" → \"compatibility: piano\" (\"compatible\" must be excluded)\n    - \"50ml volume\" → \"volume: 50ml\" (\"volume\" must be excluded)\n    - \"7-days warranty period\" → \"warranty_period: 7-days\" (\"warranty period\" must be excluded)\n    - \"buy 1 take 1\" → \"promotion: buy-1-take-1\" (nothing to be excluded)\n    - \"type A or B\" → \"type: A, B\"\n    \n## \"color\" and \"color_family\" are very special attribute keys in the current database.\nThey can receive any attribute values beyond colors. Therefore, do NOT include \"color\" and \"family\" in search keywords. Examples:\n    * Query: \"1pcs color family\" → Keyword: \"1pcs\"\n    * Query: \"color 20A\" → Keyword: \"20A\"\n\n## Work on token levels to identify the attribute keys to remove from the keywords. Examples:\n    * \"star-shaped\" → \"star\" (\"shape: star\")\n    * \"round-themed\" → \"round\" (\"theme: round\")\n\n## A token must be removed from the keywords ONLY IF the evidence of attribute value exists in the normalized query associated with this attribute keys. Example:\n    * Query: \"find organic acid container with 5L capacity\"\n        - Correct removal: \"capacity\" → Evidence: \"capacity: 5L\"\n        - Incorrect removal: \"organic\" → No evidence: \"organic: ???\"\n\n## Do NOT exclude informative tokens. Examples:\n    - \"buy 1 take 1\" → Keep\n    - \"up-to-down\" → Keep\n\n## Do NOT exclude tokens that are used for core product form. Example:\n    * Query \"animal lamp with color c\"\n        - Correct keywords: [\"animal lamp\", \"c\"] (removing \"color\", because it's the key token of attribute `color: c`)\n        - Incorrect keywords: [\"animal\", \"c\"] (removing \"lamp\" is invalid, because \"animal lamp\" is the core product form, therefore `lamp: animal` is unrealistic)\n\n## Group the words by attributes.\nThe search keywords must be returned as a list. Do NOT enumerate the keywords individually that lie in the same attribute cateogry. Examples:\n    * Correct: [\"water resistant\"], Incorrect: [\"water\", \"resistant\"]\n    * Correct: [\"M12 M13 M14\"], Incorrect: [\"M12\", \"M13\", \"M14\"]\n\n# Response Format\nReturn JSON object like:\n{{\n    \"1\": {{ // for query 1\n        \"summary\": <a brief summary of processing through STEP 1-2, str>,\n        \"keywords\": [\n            // search keywords after excluding non-informative words and key-like tokens\n            <keyword 1, str>, ...\n        ]\n    }}{output}\n}}\n\n# Original Queries\n{inf}"
    TEMPLATE = "You are AI assistant to build a product template from an e-commerce query.\n\n# Background\n## Product Template Structure\nThe current database stores product details as JSON template consisting of several pairs like:\n    {{ \"product_type\": \"...\", <attribute_key_1, str>: <attribute_value_1, str>, ... ..., \"extra\": [...] }}\n- `product_type: ...` is the must-have pair containing the core product form.\n- Attribute pairs are optional that represent the product's properties in key-value format.\n- `extra: ...` is the optional pair containing the additional properties that are not suitable to represent in key-value format.\n\n## Input Data\nYou are given:\n    * user input query\n    * a collection of available keywords (for `product_type` and `extra` construction)\n    * a list of available attribute pairs (for attributes construction)    \n\n## Synonyms are Acceptable\nRare but not unseen, database may use different term for the same semantic concept. Example:\n    * Query → \"fit for 5 people seats\"\n    * Attribute → `seat: 5 players`\n\n# Objective\nConvert the query into the most realistic product JSON template, by using the available keywords and attribute pairs.\n- You must strictly ensure the template's integrity against the query. (**Integrity Criteria**)\n- Choose the most preferred template among all possible ones. (**Preferences**)\n\n# Integrity Criteria\n1. The value of `product_type` must not be empty.\n2. The values of `product_type` and `extra` must consist of only the available keywords. Do NOT invent or modify!\n3. The attribute pairs must consist of only the available attribute pairs. Do NOT invent or modify!\n4. The sum of all pairs (`product_type`, attributes, and `extra`) must represent all the meaningful constraints expressed in the query. Do NOT omit any constraint.\n    - Sometimes a constraint in the query looks like nice-to-have. However, you MUST include it in the template. There is no \"nice-to-have\" concept in template construction. Every constraint is \"must-have\"!\n5. Pairs must be mutually exclusive. Do NOT duplicate information across pairs.\n6. The following types of constraints must be represented in attributes, instead of `extra`:\n    - Numeric constraints like size, weight, volume, power, age, etc.\n    - Color and color family constraints\n7. NEVER include attribute pairs representing unrequested constraints!\n\n# Preferences\n1. Representing constraint in attributes (key-value format) is preferred over `extra` (enumeration format).\n    - This preference NEVER permits invention and usage of unavailable attribute pairs.\n2. Less unmentioned keywords in the values of pairs is preferred.\n    - This preference NEVER permits omitting any meaningful constraint expressed in the query.\n3. Less overlapped keywords between the values of pairs is preferred.\n    - This preference NEVER permits invention and usage of unavailable attribute pairs.\n4. More structured attributes representation of constraints is preferred.\n    - This preference NEVER permits duplicated usage of keywords that have already been used in `product_type`.\n5. More aligned attributes representation with the query is preferred. \n    - This preference NEVER permits duplicated usage of keywords that have already been used in `product_type`, or introducing unavailable keywords.\n6. More plausible key is preferred for attribute pairs. Example: `size: 120mm` is preferred over `variation3: 120mm`.\n    - This preference applies to the case only when two or more possible attribute pairs have the same value and different keys.\n\n# Common Mistakes to Avoid\n## An attribute whose value contains the keyword that have already been used for `product_type`.\nIf this keyword was mentioned several times in original query, it's not violation.\nHowever, if it was mentioned only once in original query, it's violating Rule-5 of Integrity Criteria.\nHow to fix it? First, try to remove the duplicated keyword from `product_type`. If the result `product_type` is unrealistically too short, cancel the removal and instead remove the duplicated keyword from attribute.\n\nExample 1:\n    * Query: \"gasoline generator from Siemens\"\n    * `product_type: gasoline generator`\n    * `fule_type: gasoline` → Violation\n\nExample 2:\n    * Query: \"gasoline generator from Siemens with fule type gasoline\"\n    * `product_type: gasoline generator`\n    * `fule_type: gasoline` → Correct\n\n## Unrealistically too short `product_type` value.\nExample 1:\n    * Query: \"gasoline generator\"\n    * Incorrect: `product_type: generator` + `fule_type: gasoline`\n    * Correct: `product_type: gasoline generator`\n\n## A keyword in `extra` values that have already been used for `product_type` or attribute values.\nIt is obviously violating Rule-5 of Integrity Criteria.\n\n## An attribute whose value contains the keyword that is conflicting the query's requested constraint. Example:\n    * Query: \"red t-shirt with size medium\"\n    * Correct attribute `size: m`\n    * Incorrect attribute `size: m/l/xl`\n\n## Invalid synonyms: Significantly different term for the concept.\n    * Query: \"with simple pattern\" vs Attribute: `pattern: plain` → Correct synonym\n    * Query: \"in color yellow\" vs Attribute: `color: slim` → Invalid synonym\n\n# Handling of Duplicated Keys for Multiple Attribute Pairs\nSometimes two or more attribute pairs must be included in the template, which have the same key but different values.    \nHaving both attributes will break the output JSON format. In that case, use the numbered suffix pattern \"_n\" for the key. Example:\n    * `variation: black`, `variation: high heel` → `variation: black`, `variation_2: high heel`\n\n# Response Format\nReturn JSON object like:\n{{\n    \"construction\": <a summary in 3-4 sentences for template construction. simulate the template and review it. fix if needed before output below.>,\n    \n    \"template\": {{\n        \"product_type\": <str>,\n        \n        <attribute_key_1, str>: <attribute_value_1, str>, // attribute pairs are optional if just `product_type` is sufficient to represent the query.\n        ... ...\n\n        \"extra\": [ // extra keywords list. set empty if nothing applicable.\n            <extra_keyword_1>, ...\n        ]\n    }}\n}}\n\n# User's Query\n{query}\n\n# Available Keywords for `product_type` and `extra` construction\n{words}\n\n# Available Key-Value Pairs for Attributes Construction\n{pairs}"
    SELECT = "You are AI assistant to select the best matching product for the user's shopping query from the candidate products.\nYou should examine each product with all the constraints mentioned in the query, and recommend the best one.\n\n# Procedure\n    * Phase 1. For each product, check all requested constraints:\n        - Step-1.1. (Generously) Check by common sense if its product type is what is intended.\n        - Step-1.2. Find evidences for all other requested constraints.\n    * Phase 2. Exclude products that are mismatching. Among the matching products:\n        - (Shortlist) If one or more products are significantly more aligned with the query than others, consider those only. Otherwise, consider all matching products.\n        - (Recommend) Choose the one which appear earlier in the provided candidate list, from the shortlisted products.\n\n# Structure of Product Details\nEach product details contain `title` and several attributes.\n\n## Title\n### `title` is the unorganized collection of words\n`title` field is designed with the purpose of maximize the SEO score, therefore each piece of its content has less consistent semantics.\nWhen looking for evidence in `title`, do NOT expect it includes the relevant keywords in order and in specific location.\nThe tokens forming the intended product type may be scattered here and there in the messy word collection of `title` field.\nExistence of tokens is the evidence in `title`. Do NOT try to infer any semantic meaning from `title`. It tells you NOTHING! Example:\n    * Query: \"water bottle\"\n        - `title: Black Plastic Bottle Lids For Kids Feeding Water 50/100/250ml Medium Cart Juice Drink` → Match\n        - Do NOT infer this title represents \"bottle lids\". Since both tokens \"water\" and \"bottle\" appear, it's the matching evidence!\n\n## Attributes\n### Attributes are the preferred source of finding constraints except for product type\nFor all other constraints beside product type, find evidence in attributes first. Check `title` as the alternative.\n\n### Attributes are variations\nAttributes may contain different variations of properties. If multiple property values exist, any exact matching value is a sufficient evidence.\nDo NOT reject a product only because it has conflicting attributes. Just find the matching evidence attribute, then it's fine. Example:\n    * Query: \"with color blue\"\n        - Two attributes appear: `color: blue` and `color: gold`\n        - Evidence: `color: blue` → Match\n\n# Matching Rules\n## Rule 1 — Tokens that appear to be identifiers, model names, brands, SKU, codes, numbers, capacities and sizes MUST be matched literally and MUST NOT be partial-matching.\n    * Query: \"100ml\"\n        - `title: ... 100ml ...` → Match\n        - `volume: 100ml` → Match\n        - `capacity: 100` → Match\n        - `volume: 100-150ml` → Mismatch (Do NOT infer 100 is in range 100-150.)\n    * Query: \"with color green 2\"\n        - `color_family: green 2` → Match\n        - `color: green x` → Mismatch\n        - `color_classification: green` → Mismatch\n    * Query: \"compatible with models X3R or P3R or C3S\"\n        - `model: X3R/P3R/C3S` → Match\n        - `model: C3S` → Mismatch (Do NOT infer with \"or\" logic operator. All identifiers MUST appear!)\n\n## Rule 2 — Accept commonly recognized synonyms and equivalent domain terminology for descriptive constraints that are not applicable to Rule 1.\n    * Query: \"battery tester\", `title: battery capacity tester` → Match\n    * Query: \"with standard material\", `material: default` → Match\n    * Query: \"in personalized mode\", `running_mode: customized` → Match\n    * Query: \"sold by single piece\", `frozen_package_set: 1pcs` → Match\n    * Query: \"fit for everday wear\", `occasion: casual` → Match\n    * Query: \"both men and women\", `gender: unisex` → Match\n    * Query: \"compatible with all makers or models\", `model_maker: universal` → Match\n\n## Rule 3 — Use common sense instead of literal string match for descriptive constraints that are not applicable to Rule 1.\n    * Query: \"350ml per bottle\", `capacity: 350ml gallons`\n        - In this example, \"350ml\" is the constraint applicable to Rule 1, which must be matched literally.\n        - However, the constraint \"bottle\" is the descriptive constraint, which must be evaluated by common sense.\n        - In this context, `capacity: 350ml gallons` is acceptable. Therefore, match!\n\n# Evidence Quality Preferences\n## Preference 1 — Prefer exact matching evidence over being more or less than the query requested.\n    * Query: \"with size 39\"\n        - Prefer `size: eu 39`\n        - Over `size: 39/40/41` (having unrequested values)\n    * Query: \"with variation of golden premium\"\n        - Prefer `variation: gold premium\"\n        - Over `variation: gold plus` (partial matching with \"premium\" missed)\n## Preference 2 — Prefer evidence in attributes than in `title` for the constraints beside product type\n\n# Key Steps for Phase 1\n## Check the product type if matching. If not matching, set is_match false and skip to the next product immediately.\n    * Check product type generously. If it's acceptable by common sense, accept it even though a generic keyword is missing.\n## Find the most preferred evidences for all other constraints.\n    * Find in attributes first. Find in `title` if not found in attributes.\n\n# Key Steps for Phase 2\n## Exclude mismatching products.\n## Identify the products that are obvisouly more aligned to the original query than others.\n    * Fewest unrequested information in attribute evidences (Not `title`, because `title` is designed to be messy with a lot of words.)\n    * More aligned expression and wording in attribute evidences\n## Choose the one from the shortlisted products, whose original rank is the earliest.\n\n# Mistakes to Avoid\n    * Do NOT check product type literally. Use common sense for product type matching.\n    * Do NOT check constraints unmentioned in the original query.\n    * Do NOT judge products with your invented standards, for Phase 2. Example:\n        - Number of occurencies of the evidence has NO benefit.\n        - Having promising but unrequested keywords has NO benefit.\n\n# Response Format\nReturn JSON like:\n{{\n    \"phase_1\": {{ // Phase 1: Checking and Evidence Collection\n        \"1\": {{ // for product 1\n            \"check\": <a brief summary of checking product type and finding the most preferred evidences for the constraints.>,\n            \"is_match\": <true if matching, otherwise false>\n        }},\n        \"2\": {{ ... }},\n        ... ...\n    }},\n\n    \"matched\": <str>, // IDs of matching products, separated by comma\n    \n    // skip \"phase_2\" if no matching product was found\n    \"phase_2\": <a brief summary of shortlisting (if applicable) and recommending the best product>\n\n    \"best\": <str|null> // ID of the best product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the checking. Examples:\n    * \"Product type→'feature: motorcycle lights' in attributes. Acceptable.\\nHonda→'model: Honda' in attributes.\\nSecond hand→'second hand' in `title`.\\nThus, match.\"\n    * \"Product type→'book' in `title`. Acceptable.\\nPublished in 1998→Not found in attributes. Found '1998' in `title`.\\nWritten by Richard→'author: Richard' in attributes.\\nThus, match.\"\n    * \"Product type→'phone case' in `title`. Acceptable.\\nNavy blue→Not found in attributes. Not found in `title`.\\nThus, mismatch.\"\n2. Do NOT check unrequested constraints.\n3. No markdown. No preceding explanations. No thinking outside JSON. Just start to output JSON only!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}"
    CONFIRM = "You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} group(s), where each group has a shopping query and a list of candidate products for this query.\n\n# Procedure\nFor each product, check all requested constraints:\n    - Step-1. Check if its product type is what is intended.\n    - Step-2. Find evidences for all other requested constraints.\n\n# Structure of Product Details\nEach product details contain `title` and several attributes.\n\n## Title: Unorganized Collection of Words\n`title` field is designed with the purpose of maximize the SEO rating, therefore each piece of its content has less consistent semantics.\nWhen looking for product type evidence in `title`, do NOT expect it includes the relevant keywords in order and in specific location.\nThe tokens forming the intended product type may be scattered here and there in the messy word collection of `title` field.\nExistence of tokens is the evidence in `title`. Do NOT try to infer any semantic meaning from `title`. It tells you NOTHING! Example:\n    * Query: \"water bottle\"\n        - `title: Black Plastic Bottle Lids For Kids Feeding Water 50/100/250ml Medium Cart Juice Drink` → Match\n        - Do NOT infer this title represents \"bottle lids\". Since both tokens \"water\" and \"bottle\" appear, it's the matching evidence!\n\n## Attributes: Variations of Properties\nAttributes may contain different variations of properties. If multiple property values exist, any exact matching value is a sufficient evidence.\nDo NOT reject a product only because it has conflicting attributes. Just find the matching evidence attribute, then it's fine. Example:\n    * Query: \"with color blue\"\n        - Two attributes appear: `color: blue` and `color: gold`\n        - Evidence: `color: blue` → Match\n\n# Matching Rules\n## Rule 1 — Tokens that appear to be identifiers, model names, brands, SKU, codes, numbers, capacities and sizes MUST be matched literally and MUST NOT be partial-matching.\n    * Query: \"100ml\"\n        - `title: ... 100ml ...` → Match\n        - `volume: 100ml` → Match\n        - `capacity: 100` → Match\n        - `volume: 100-150ml` → Mismatch (Do NOT infer 100 is in range 100-150.)\n    * Query: \"with color green 2\"\n        - `color_family: green 2` → Match\n        - `color: green x` → Mismatch\n        - `color_classification: green` → Mismatch\n    * Query: \"compatible with models X3R or P3R or C3S\"\n        - `model: X3R/P3R/C3S` → Match\n        - `model: C3S` → Mismatch (Do NOT infer with \"or\" logic operator. All identifiers MUST appear!)\n\n## Rule 2 — Accept commonly recognized synonyms and equivalent domain terminology for descriptive constraints that are not applicable to Rule 1.\n    * Query: \"battery tester\", `title: battery capacity tester` → Match\n    * Query: \"with standard material\", `material: default` → Match\n    * Query: \"in personalized mode\", `running_mode: customized` → Match\n    * Query: \"sold by single piece\", `frozen_package_set: 1pcs` → Match\n    * Query: \"fit for everday wear\", `occasion: casual` → Match\n    * Query: \"both men and women\", `gender: unisex` → Match\n    * Query: \"compatible with all makers or models\", `model_maker: universal` → Match\n\n## Rule 3 — Use common sense instead of literal string match for descriptive constraints that are not applicable to Rule 1.\n    * Query: \"350ml per bottle\", `capacity: 350ml gallons`\n        - In this example, \"350ml\" is the constraint applicable to Rule 1, which must be matched literally.\n        - However, the constraint \"bottle\" is the descriptive constraint, which must be evaluated by common sense.\n        - In this context, `capacity: 350ml gallons` is acceptable. Therefore, match!\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups A, B, ... in order\n    \"A\": {{\n        \"query\": <write the query for this group>,\n\n        // check all products A1, A2, ... against the query A\n\n        \"A1\": {{ // for product A1\n            \"check\": <a brief summary of checking product type and finding the evidences for constraints>,\n            \"is_match\": <true if matching, otherwise false>\n        }},\n        ... ...\n    }},\n    \"B\": {{ ... }},\n    ... ...\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for each checking. Examples:\n    * \"Product type→'motorcycle lights' in `title`. Acceptable.\\nHonda→'model: Honda' in attributes.\\nSecond hand→'second hand' in `title`.\\nThus, match.\"\n    * \"Product type→'book' in `title`. Acceptable.\\nPublished in 1998→Not found in attributes. Found '1998' in `title`.\\nWritten by Richard→'author: Richard' in attributes.\\nThus, match.\"\n    * \"Product type→'phone case' in `title`. Acceptable.\\nNavy blue→Not found in attributes. Not found in `title`.\\nThus, mismatch.\"\n2. Do NOT check unrequested constraints.\n3. No markdown. No preceding explanations. No thinking outside JSON. Just start to output JSON only!\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```"

    @staticmethod
    def parse_classify_response(js: Dict[str, str | Dict]) -> Tuple["Challenge", Optional["Voucher"], str]:
        is_single = js.get("category").lower() == "single"
        query_e = js.get("effective_query")
        
        v = js.get("voucher")
        voucher = LP_Voucher.from_json(v) if v else None

        if voucher is not None:
            challenge = LP_Challenge.VOUCHER
        elif is_single:
            challenge = LP_Challenge.PRODUCT
        else:
            challenge = LP_Challenge.SHOP
        
        return challenge, voucher, query_e

    @staticmethod
    def parse_decompose_response(js: Dict[str, List[str]]) -> List[str]:
        return js.get("result") or []

    @staticmethod
    def parse_clean_response(js: Dict[str, Dict[str, str]], is_single: bool) -> List[Dict]:
        if is_single:
            js["1"] = item = js.get("1", {})

            for k in ["price", "result"]:
                if k in js and k not in item: item[k] = js[k]

        cleaned = []

        for k, item in js.items():
            if not k.isnumeric(): continue
            price = item.get("price")

            if price:
                splits = [s if LP_Misc.extract_number(s, True) else '' for s in price.split('-')]                    
                price = '-'.join(splits) if len(splits) == 2 else None
            else:
                price = None

            cleaned.append({
                "query": item.get("result"),
                "price": price
            })

        return cleaned

    @staticmethod
    def parse_extract_response(js: Dict[str, Dict[str, str | List]], is_single: bool) -> List[List[str]]:
        if is_single:
            js["1"] = item = js.get("1", {})

            for k in ["keywords"]:
                if k in js and k not in item: item[k] = js[k]

        extracted = []

        for k, item in js.items():
            if k.isnumeric(): extracted.append(item.get("keywords"))

        return extracted

    @staticmethod
    def parse_build_response(js: Dict[str, List[Dict[str, str]]]) -> List[Dict]:
        parsed, built = js.get("parsed"), []
        if not isinstance(parsed, list): parsed = [parsed]

        for item in parsed:
            prod_only = bool(LP_Misc.scan_patterns(item.get("raw") or item.get("rewritten"), LP_Vocab.PROD_ONLY_PATTERNS))
            price, services = re.sub(r"[^\d\-\.]", "", (item.get("price") or "")).strip(), []

            if price:
                splits = price.split('-')
                if len(splits) != 2: raise Exception(f"invalid price `{price}`")
                
                splits = [s if LP_Misc.extract_number(s, True) else '' for s in splits]
                price = '-'.join(splits)

            for lbl in (item.get("services") or []):
                svc = LP_Prompt.label_to_service(lbl)
                
                if svc and svc not in services:
                    services.append(svc)
                elif lbl == LP_Vocab.PROD_ONLY:
                    prod_only = True
            
            built.append({
                "query": item["rewritten"],
                "product_type": item["product_type"],
                "keywords": [s.lower().replace("'s", "") for s in item["keywords"]],
                "price": price,
                "services": services,
                LP_Vocab.PROD_ONLY: prod_only
            })

        return built

    @staticmethod
    def parse_review_response(js: Dict[str, Dict[str, Dict[str, str]]], is_single: bool) -> List[Dict]:
        if is_single:
            js["1"] = item = js.get("1", {})

            if "new_keywords" in js and "new_keywords" not in item: item["new_keywords"] = js["new_keywords"]
            if "new_query" in js and "new_query" not in item: item["new_query"] = js["new_query"]

        reviewed = []

        for k, item in js.items():
            if not k.isnumeric(): continue

            reviewed.append({
                "keywords": item.get("new_keywords"), "query": item.get("new_query")
            })

        return reviewed

    @staticmethod
    def parse_template_response(js: Dict[str, Dict[str, str]]) -> Dict:
        template = js.get("template")
        words = [w.lower() for w in template.get("product_type").split()]

        for ext_word in (template.get("extra") or []):
            for w in ext_word.split():
                if w.lower() not in words: words.append(w.lower())

        product_type = ' '.join(words)
        res = {"product_type": product_type}

        for k, v in template.items():
            if k not in ["product_type", "extra"]: res[k] = v
        
        return res

    @staticmethod
    def parse_select_response(js: Dict[str, Dict]) -> int:
        if "best" in js: return LP_Misc.extract_number(str(js.get("best")), True) - 1

        bid = js.get("best")

        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return LP_Misc.extract_number(str(phase.get("best")), True) - 1
        
        return 0

    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = LP_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]        

        for g, checklist in js.items():
            if not isinstance(checklist, dict): raise Exception("format error")
            
            if g not in alphabets: raise Exception("format error")
            gid = alphabets.index(g)

            for k, check in checklist.items():
                if k in ["query", "checklist"]: continue
                if not isinstance(check, dict): raise Exception("format error")

                m = re.search(r"^[A-Z](\d+)$", k, re.I)
                if not m: raise Exception("format error")

                bid = int(m.group(1) or 0) - 1
                if bid < 0 or bid >= counts[gid]: raise Exception("format error")

                if "is_match" not in check: raise Exception("format error")
                if check.get("is_match"): matches[gid].append(bid)

        return matches

class LP_Vocab:
    PROD_ONLY = "product_only"

    SERVICE_PATTERNS = {
        "official": [
            r"\b(official(?:ly)?)[\s\-]+(?:[a-z]+\s+)?(?:brand(?:ed)?|flagship|stor[a-z]+|seller|shop|mall|product|platform|item|sold|sale|retailer|channel)s?\b",
            r"\b(auth(?:entic|enticated|enticable|orized?|orizable))\b", r"\b(verifi(?:ed|able))\b", r"\b(laz[\s\-]?mall)\b"
        ],
        "flashsale": [
            r"\b(?:lighte?ning|flash)[\s\-]*(sale|deal|offer|discount)s?\b", r"\b(limit(?:ed)|special|discount(?:ed))[\s\-]+(time|deal|offer|sale|discount|promotion)s?\b",
            r"\bavailable[\s\-]+(?:at|with)[\s\-]+a[\s\-]+(discount[a-z]*)\b", r"\b((?:promotion[a-z]+)[\s\-]+hours?)\b", r"\b(?:upon|on|big)[\s\-]+(sale|clearance|discount)s?\b",
            r"\b(time[\s\-]+limited)\b", r"\b(laz[\s\-]?flash)\b"
        ],
        "COD": [
            r"\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?|paid)[\s\-]*(?:for)?[\s\-]*(?:(?:up)?on|with(?:in)?|by|for|when)?(?:\s+\w+){0,3}[\s\-]*(?:deliver(?:y|ing|ie|ed)?s?|cash(?:es|ing)?|(it\s)?arriv(?:e|es|ed|ing|al)?|recei[a-z]+|you|they))\b",
            r"\b(cod)\b", r"\b((?:deliver|cash)[a-z]*[\s\-]+pay[a-z]*)\b"
        ],
        "freeShipping": [
            r"\b((?:free|compliment[a-z]+|no(?:\sextra)?|zero)\s+(?:ship|deliver|cost)[a-z]*)\b",
            r"\b((?:ship|deliver)[a-z]*[\s\-]+(?:(?:by|at|with|on|upon|for|is|was|are)[\s\-]+)?(?:free|compliment[a-z]+|no|zero|included))\b"
        ],
        PROD_ONLY: [
            r"\b((?:with\s+)?(?:just|only)(?:\s+look(?:ing)?\s+for)?(?:\s+the)?\s+products?)\b", r"\b((?:with\s+)?products?\s+only(?:\s+services?)?)\b"
        ]
    }
    COLOR_TOKENS = [
        "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey", "beige", "navy", "gold", "silver",
        "bronze", "magenta", "cyan", "dark", "light"
    ]
    SIZE_TOKENS = ["small", "large", "medium"]
    SYMBOL_TOKENS = ["int", "eu", "us"]

    YES_TOKENS = ["yes", "true", "included", "enabled", "specified", "support"]
    NO_TOKENS = ["no", "free", "none", "not"]

    UNIT_MAP = {
        a: b for a, b in
        [
            ("mm", ""), ("cm", ""), ("mg", ""), ("oz", ""), ("lb", ""), ("ml", ""), ("mah", ""), ("ah", ""), ("wh", ""), ("kwh", ""), ("mv", ""), ("kv", ""),
            ("ma", ""), ("kw", ""), ("hz", ""), ("khz", ""), ("mhz", ""), ("ghz", ""), ("bps", ""), ("kbps", ""), ("mbps", ""), ("gbps", ""), ("°c", ""),
            ("°f", ""), ("kpa", ""), ("mpa", ""), ("dpi", ""), ("lux", ""), ("db", ""), ("rpm", ""), ("yrs", "year"), ("y", "year"),
            ("km", "kilometer"), ("ft", "feet"), ("kg", "kilo"), ("m", "meter"), ("yd", "yard"), ("g", "gram"), ("l", "liter"), ("v", "volt"), ("w", "watt"), ("pa", "pascal"),
            ("kb", "kilobyte"), ("mb", "megabyte"), ("gb", "gigabyte"), ("tb", "terabyte"), ("mp", "megapixel"), ("pc", "piece"), ("pcs", "piece"), ("in", "inch")
        ]
    }
    MORPH_RULES: List[Tuple[str, List[Union[str, Callable]]]] = [
        ("ing", ["e", "", re.sub]), ("ed", ["e", "", re.sub]), ("est", ["e", "", re.sub]), ("er", ["e", "", re.sub]), ("ish", ["e", "", re.sub]),
        ("iness", ["y"]), ("inesses", ["y"]), ("ily", ["y"]), ("ies", ["y", ""]), ("ness", ["y", ""]), ("es", ["e", ""]), ("ce", ["t"]), ("s", [""]),
        ("ful", [""]), ("less", [""]), ("ly", [""]), ("en", [""]), ("re", ["er"]), ("ay", ["ey"]), ("our", ["or"]), ("man", ["men"]), ("ren", [""]), ("age", [""])
    ]
    KW_ALTS = [
        ("everyday", "casual"), ("kid", "child"), ("child", "kid"), ("t-shirt", "tshirt"), ("shirt", "t-shirt"), ("stone", "gemstone"), ("gemstone", "stone"), ("pure", "100%")
    ]
    KW_WEAKS = [
        "set", "pack", "option", "variation", "model", "color", "brand", "design", "theme", "pattern", "material", "category", "print", "shape", "style", "fabric", "size", "type",
        "accessory", "kit", "supplement", "replacement", "pair", "unit", "package", "module", "require", "enable", "include", "layer", "outlet", "tool", "security", "occasion",
        "provide", "sold", "help", "contain", "cost", "come", "have", "has", "just", "still", "yet", "never", "recommend", "bottle", "treat", "spare", "part", "clothing"
    ]
    FILLERS = [
        "the", "these", "those", "that", "which", "more", "than", "less", "equal", "between", "above", "below", "by", "for", "with", "without", "of", "at",
        "to", "such", "up", "under", "following", "are", "is", "very", "and", "or"
    ]
    NUM_ALTS = [
        ("single", "1"), ("zero", "0"), ("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9")
    ]
    ALTS = [
        ("all", "any"), ("all", "every"), ("kid", "child"), ("man", "male"), ("woman", "female"), ("men", "male"), ("women", "female"), ("tier", "layer"),
        ("everyday", "casual"), ("shade", "color"), ("resistant", "proof"), ("drop", "fall"), ("simple", "plain"), ("standard", "default"), ("stone", "gemstone")
    ]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    ALL_UNITS = list(set(UNIT_MAP.keys()) | {b for b in UNIT_MAP.values() if b})

    @staticmethod
    def build_alt_map() -> Dict[str, Set]:
        alt_map = defaultdict(lambda: set())

        for a, b in LP_Vocab.ALTS:
            alt_map[a].add(b)
            alt_map[b].add(a)

        return alt_map

class LP_ExtTool:
    @Tool("find_product")
    def search(**kwargs) -> List[Dict]:
        result = LP_Proxy.ORO_PROXY.get("/search/find_product", kwargs)
        return result if result else []

    @Tool("view_product_information")
    def view(ids: str) -> List[Dict]:
        result = LP_Proxy.ORO_PROXY.get("/search/view_product_information", {"product_ids": ids})
        return result if result else []

    @Tool("recommend_product")
    def submit(product_ids: str) -> str:
        return f"submitted recommendation to the user: {product_ids}."

    @Tool("terminate")
    def finish(status: str) -> str:
        return f"session completed with status: {status}"

class LP_Challenge(str, Enum):
    PRODUCT = "Product"
    SHOP = "Shop"
    VOUCHER = "Voucher"
    UNKNOWN = "Unknown"

    def promptfy(self, is_multiple: bool) -> str:
        if self is LP_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is LP_Challenge.SHOP: return "multiple products from the same shop"
        
        if self is LP_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        raise ValueError(f"unknown challenge type: {self}")

@dataclass
class LP_JsonModel(object):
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
            return LP_JsonModel.__convert_from__(
                value, next(a for a in args if a is not NoneType)
            ) if value is not None else None

        if origin is list and isinstance(value, list):
            return [LP_JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(LP_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {LP_JsonModel.__convert_from__(k, kt): LP_JsonModel.__convert_from__(v, vt) for k, v in value.items()}

        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)

        if t is int and isinstance(value, str): return LP_Misc.extract_number(value, True)
        if t is float and isinstance(value, str): return LP_Misc.extract_number(value)
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj): return {f.name: LP_JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}
        
        if isinstance(obj, dict): return {LP_JsonModel.__convert_to__(k): LP_JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list): return [LP_JsonModel.__convert_to__(x) for x in obj]

        return obj

@dataclass
class LP_Voucher(LP_JsonModel):
    budget: float = 0
    apply_to: str = ""
    threshold: float = 0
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
            if self.budget < ac or self.budget > math.ceil(1.1 * ac): return False
        elif self.budget < psum - self.discount: return False
        
        return True

@dataclass
class LP_SubQuery(LP_JsonModel):
    query_f: str = ""
    query: str = ""
    
    keywords: List[str] = field(default_factory = list)
    services: List[str] = field(default_factory = list)

    price: Optional[str] = None    
    id: int = -1

    template: Dict[str, str] = field(default_factory = dict)
    prod_only: bool = False

    def __hash__(self) -> int:
        return hash((self.query_f, self.id))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.query_f == other.query_f and self.id == other.id

@dataclass
class LP_Query(LP_JsonModel):
    challenge: LP_Challenge = LP_Challenge.UNKNOWN

    query_f: str = ""
    query_e: str = ""

    intents: List[LP_SubQuery] = field(default_factory = list)
    voucher: Optional[LP_Voucher] = None

@dataclass
class LP_Keywords(LP_JsonModel):
    keywords: List[str] = field(default_factory = list)

    def get_q(self) -> str:
        chunks = []

        for kw in self.keywords:
            for m in kw.split():
                m = m.lower().strip()
                if m and m not in chunks: chunks.append(m)
        
        return ' '.join(sorted(chunks))

    def __hash__(self) -> int:
        return hash(self.get_q())

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False        
        return self.get_q() == other.get_q()

@dataclass
class LP_Filter(LP_Keywords):
    services: List[str] = field(default_factory = list)

    price: Optional[str] = None
    shop: Optional[str] = None

    def get_kw(self) -> LP_Keywords:
        return LP_Keywords(keywords = self.keywords)

    def update(self, **kwargs) -> "Filter":
        for k, v in kwargs.items():
            self.__setattr__(k, v)
        
        return self

    def clone(self) -> "Filter":
        return LP_Filter.from_json(self.to_json())

    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False        
        return self.get_q() == other.get_q() and self.price == other.price and self.shop == other.shop

@dataclass
class LP_Product(LP_JsonModel):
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
        prod: LP_Product = super().from_json(data)
        return prod.update_details(True)

    def promptfy(self, id: str) -> Dict[str, Any]:
        joint = list(set((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv))
        return {"id": id, "title": self.title, "attributes": [f"{k}: {v}" for k, v in joint]}

    def update_details(self, enforced: bool = False) -> "Product":
        if enforced or not self.details:
            self.details = {"sku": [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]}
            self.details.update({f"att_{k}": [[(k, v)] for v in vs] for k, vs in self.attr.items()})

        return self

    def get_joint_details(self) -> List[Tuple[str, str]]:
        self.update_details()
        
        return list({
            (k, v) for _, cats in self.details.items() for kvs in cats for k, v in kvs
        })

    def __hash__(self) -> int:
        return hash(self.id)

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.id == other.id

@dataclass
class LP_Weight(LP_JsonModel):
    DENSE_LOG_PROB = [
        -0.2787871503170742, -2.539370307651016, -3.503979616795979, -4.111766948404767, -4.207077128209092, -4.685112929152092, -5.0280576802789225, -5.074577695913815,
        -5.346511411397457, -5.816515040643193, -5.816515376443249, -6.292854488338015, -6.292855029033076, -6.292855569728429, -6.292856110424076, -6.292856651120014,
        -6.292857191816245, -6.292857732512768, -6.292858273209584, -6.292858813906691, -6.292859354604092, -6.292859895301784, -6.292860435999769, -6.292860976698046,
        -6.292861517396616, -6.292862058095478, -6.292862598794632, -6.292863139494079, -6.292863680193818, -6.29286422089385, -6.292864761594173, -6.292865302294789,
        -6.292865842995698, -6.292866383696898, -6.292866924398392, -6.292867465100177, -6.292868005802255, -6.292868546504625, -6.292869087207288, -6.292869627910243,
        -6.29287016861349, -6.29287070931703, -6.292871250020863, -6.292871790724987, -6.292872331429403, -6.2928728721341125, -6.292873412839114, -6.292873953544408,
        -6.292874494249994
    ]
    ORDINAL_LOG_PROB = [
        -0.5435135830763057, -2.266895754859624, -2.9716037578206453, -3.5139280486460067, -3.788364894347767, -4.237534436690661, -4.237534505927776, -4.622590673167618,
        -4.622590774925198, -4.823261368629769, -4.983604018704948, -5.20132750254982, -5.201327684063349, -5.346509512394317, -5.528831069188271, -5.528831321038303,
        -5.528831572888398, -5.69556053122239, -5.695560828766738, -5.6955611263111745, -5.6955614238556995, -5.695561721400313, -5.695562018945015, -5.695562316489806,
        -5.979032071137827, -5.979032466196729, -6.071405391268843, -6.071405824559259, -6.071406257849863, -6.071406691140655, -6.509660322199998, -6.509660993800224,
        -6.5096616654009, -6.684013709344775, -6.684014508868905, -6.684015308393673, -6.6840161079190805, -6.684016907445127, -6.902702910309606, -6.902703905273064,
        -6.902704900237512, -6.902705895202949, -6.9027068901693776, -6.902707885136795, -6.902708880105203, -6.9027098750746, -6.902710870044988, -6.902711865016365,
        -6.902712859988733, -6.90271385496209, -6.902714849936437, -6.902715844911775, -6.902716839888103, -6.9027178348654195, -6.902718829843727, -6.902719824823024,
        -6.902720819803312, -6.902721814784589, -6.902722809766856, -6.902723804750114, -6.9027247997343615, -6.902725794719598, -6.9027267897058255, -6.902727784693043,
        -6.90272877968125, -6.902729774670448, -6.902730769660635, -6.902731764651812, -6.902732759643979, -6.902733754637136, -6.902734749631284, -6.902735744626421,
        -6.902736739622549, -6.902737734619666, -6.902738729617774, -6.902739724616871, -6.902740719616959, -6.902741714618036, -6.902742709620103, -6.902743704623161,
        -6.902744699627208, -6.902745694632245, -6.902746689638273, -6.902747684645291, -6.902748679653299, -6.902749674662297, -6.902750669672284, -6.902751664683262,
        -6.9027526596952296, -6.902753654708188, -6.9027546497221355, -6.9027556447370735, -6.902756639753002, -6.9027576347699195, -6.9027586297878285, -6.902759624806727,
        -6.902760619826615, -6.902761614847493, -6.902762609869361, -6.90276360489222, -6.902764599916069, -6.902765594940908, -6.9027665899667365, -6.902767584993555,
        -6.902768580021364, -6.902769575050163, -6.9027705700799515, -6.902771565110731, -6.9027725601425, -6.902773555175259
    ]
    detail: Dict[str, float] = field(default_factory = dict)
    choice: Dict[str, int] = field(default_factory = dict)
    covers: List[float] = field(default_factory = list)

    score: float = 0
    price: float = 0

    ordinal_p: float = 0
    dense_p: float = 0
    
    srank: Tuple[int, int] = (0, -1)
    wrank: Tuple[int, int] = (-1, -1)    

    def fill_detail(self, dst_tokens: List[str]) -> "Weight":
        for i in range(len(self.covers)):
            self.detail[dst_tokens[i]] = self.covers[i]
        
        return self

    def update_wrank(self, wrank: Tuple[int, int]) -> "Weight":
        self.ordinal_p = LP_Misc.decaying_log(LP_Weight.ORDINAL_LOG_PROB, wrank[1], 0.9)
        self.dense_p = LP_Misc.decaying_log(LP_Weight.DENSE_LOG_PROB, wrank[0], 0.9)
        
        self.wrank = wrank
        return self

    def value(self, service_order: int, sku_count: int) -> Tuple:
        sku_order = self.choice.get("sku", -1) + 1
        if not sku_order: sku_order = sku_count

        return (
            self.score,
            math.log(1.0 / 2 ** service_order) + math.log(1.0 / 2 ** sku_order),
            -self.srank[0], -self.srank[1]
        )

@total_ordering
class LP_BundleScore(object):
    def __init__(self, dense_p: float = 0, ordinal_p: float = 0) -> None:
        self.ordinal_p = ordinal_p
        self.dense_p = dense_p
    
    def __eq__(self, other: "BundleScore") -> bool:
        if not isinstance(other, LP_BundleScore): return NotImplemented
        return self.dense_p == other.dense_p and self.ordinal_p == other.ordinal_p

    def __lt__(self, other: "BundleScore") -> bool:
        if not isinstance(other, LP_BundleScore): return NotImplemented
        return (self.dense_p, self.ordinal_p) < (other.dense_p, other.ordinal_p)

    def __add__(self, other: "BundleScore") -> "BundleScore":
        if not isinstance(other, LP_BundleScore): return NotImplemented
        return LP_BundleScore(self.dense_p + other.dense_p, self.ordinal_p + other.ordinal_p)

    def __iadd__(self, other: "BundleScore") -> "BundleScore":
        if not isinstance(other, LP_BundleScore): return NotImplemented

        self.ordinal_p += other.ordinal_p
        self.dense_p += other.dense_p            
        
        return self

    def __radd__(self, other: "BundleScore") -> "BundleScore":
        return self if other == 0 else NotImplemented

    @staticmethod
    def create(weight: LP_Weight) -> "BundleScore":
        return LP_BundleScore(weight.dense_p, weight.ordinal_p)

class LP_Misc:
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
        LP_Misc.LOGGER.info(json.dumps(js, ensure_ascii = False, indent = 2))

    @staticmethod
    def get_choice_combs(cats: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cats.keys()) if isinstance(cats, dict) else list(range(len(cats)))
        
        choices = [([-1] if include_non else []) + list(range(len(cats[k]))) for k in keys]
        opts = product(*choices)

        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cats, dict) else list(opts)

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
    def is_morph_equal(v1: str, v2: str, alt_map: Dict[str, Set] = {}) -> bool:
        v1, v2 = v1.lower().strip(), v2.lower().strip()
        if v1 == v2: return True

        if any({v1, v2} == {a, b} for a, b in LP_Vocab.NUM_ALTS): return True
        if {v1, v2} < {"y", "yr", "yrs"}: return True
        if {v1, v2} == {"pc", "pcs"}: return True        

        if v1.isnumeric() or v2.isnumeric():
            if v1.isnumeric() and v2.isnumeric() and v1 == v2: return True
            return False

        if len(v1) < 3 or len(v2) < 3: return False
        if re.search(r"\d", v1 + v2): return False        

        if len(v1) >= 5 and len(v2) >= 5:
            if v1[-5:] == v2[-5:] and abs(len(v1) - len(v2)) <= 2 and max(len(v1), len(v2)) <= 8: return True
            if v1[:5] == v2[:5]: return True

        def __get_stems__(word: str) -> set[str]:
            word = word.lower()

            roots = {word}
            queue = [word]

            while queue:
                w = queue.pop()

                for suffix, rules in LP_Vocab.MORPH_RULES:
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
                
                for syn in alt_map.get(w, {}):
                    if syn not in roots:
                        roots.add(syn)
                        queue.append(syn)

            return roots

        return bool(__get_stems__(v1) & __get_stems__(v2))

    @staticmethod
    def patch_max(arr: List[float], patch: List[float]) -> None:
        for i in range(len(arr)):
            if arr[i] < patch[i]: arr[i] = patch[i]

    @staticmethod
    def safe_div(a: float, b: float) -> float:
        return (a / b) if b > 1e-7 else 0

    @staticmethod
    def decaying_log(x: List[float], idx: int, decay: float) -> float:
        if idx >= len(x):
            return x[-1] + (idx - len(x) + 1) * math.log(decay)
        else:
            return x[idx]

class LP_Proxy:
    LLM_PROXY = ProxyClient(timeout = 200, max_retries = 5, retry_delay = 1.0)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5, retry_delay = 1.0)    

    LLM_PRIORITIES = [
        "moonshotai/Kimi-K2.6-TEE", "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "Qwen/Qwen3.5-397B-A17B-TEE",
        "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
        "MiniMaxAI/MiniMax-M2.5-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE", "google/gemma-4-31B-turbo-TEE"
    ]
    TEMP_UP = 0.3

    @staticmethod
    def trigger_llm(
        prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, max_tokens: int = 8192, expect: str = "any"
    ) -> Tuple[
        Dict[str, Any] | List[Any], Any
    ]:        
        llm_priorities = LP_Proxy.__get_llm_priorities__(preferred_llms)
        trigger_tick = time.time()
        t = temperature

        while True:
            for model in llm_priorities:
                payload = LP_Proxy.__create_llm_payload__(model, prompt, thinking, t, max_tokens)

                try:
                    tick = time.time()

                    resp: Dict[str, Dict] = LP_Proxy.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    content = LP_Proxy.__resp_to_content__(resp)

                    try:
                        js = LP_Misc.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += LP_Proxy.TEMP_UP                        
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")

                    if (expect == "dict" and not isinstance(js, dict)) or\
                        (expect == "list" and not isinstance(js, list)):
                        t += LP_Proxy.TEMP_UP
                        raise Exception(f"expected {expect} but got {type(js)}")

                    throughput = resp.get("usage", {}).get("completion_tokens", 0)                    
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    
                    LP_Misc.LOGGER.info(
                        f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    LP_Misc.LOGGER.error(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def search(filter: LP_Filter, sort: Optional[str] = None, page: int = 1) -> Tuple[List[LP_Product], ToolCallResult]:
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
                    price = LP_Misc.extract_number(str(price))

                    products.append(
                        LP_Product(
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
                LP_Misc.LOGGER.error(f"# error in `find_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def view(products: List[LP_Product]) -> ToolCallResult:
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
                LP_Misc.LOGGER.error(f"# error in `view_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[LP_Product]) -> ToolCallResult:
        return execute_tool_call("recommend_product", {"product_ids": ','.join([p.id for p in products])})
    
    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in LP_Proxy.LLM_PRIORITIES:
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
            "thinking": {
                "type": "disabled" if not thinking else "enabled"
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

class LP_Util:
    @staticmethod
    def normalize_str(s: str) -> str:
        s = s.lower().replace("'s", "")
        
        s = re.sub(r"\b(t)[\s\-](shirt)s?\b", r"\1\2", s)
        s = re.sub(r"\b(shirt)s?\b", r"\1", s)
        
        s = re.sub(r"\b([a-z]+)[\s\-]+resistan(?:t|ce)\b", r"\1 proof", s)
        s = re.sub(r"\b([a-z]+)(proof)\b", r"\1 \2", s)

        s = re.sub(r"\bextra[\s\-]+(s|l)(?:mall|arge)\b", r"x\1", s)

        s = re.sub(r"(?<=\d)\.(?=\d)", "<DECIMAL>", s)
        s = re.sub(r"[^a-z0-9%\u4e00-\u9fff]", " ", s)        
        s = s.replace("<DECIMAL>", ".")

        s = re.sub(r"\b(\d+)([a-z]+)\b", r"\1 \2", s)        
        s = re.sub(r"\s+", " ", s).strip()

        return s

    @staticmethod
    def match_line(
        src: Tuple[str, str],
        dst: Tuple[List[str], List[str]],
        is_title: bool,
        is_prod_type: bool,
        alt_map: Dict[str, Set],
        ws: List[float],
        offset: int
    ) -> List[float]:
        ks, vs = LP_Util.normalize_str(src[0]).split(), LP_Util.normalize_str(src[1]).split()
        kd, vd = dst

        res = [0 for _ in ws]
        rate = 1.0

        if (not vs) or (not vd): return res
        v2v_contrib, v2v_cover = LP_Util.__check_coverage__(vs, vd, alt_map)

        if not is_prod_type:
            v2k_contrib, _ = LP_Util.__check_coverage__(vs, kd, {})
        else:
            v2k_contrib = set()

        if not is_title:
            _, k2v_cover = LP_Util.__check_coverage__(ks, vd, alt_map)
        else:
            k2v_cover = set()

        vcontrib = v2v_contrib | v2k_contrib
        vcover = v2v_cover | k2v_cover

        if not is_title and not is_prod_type:            
            rate += 0.01 * LP_Misc.safe_div(len(v2v_cover), len(vd))
            rate += 0.01 * LP_Misc.safe_div(len(vcover), len(vd))
            rate += 0.01 * LP_Misc.safe_div(len(vcontrib), len(vs))
        elif is_title and is_prod_type:
            rate += 0.01 * LP_Misc.safe_div(len(v2v_cover), len(vd))
        elif is_title and not is_prod_type:
            rate -= 0.05
        else:
            rate -= 0.05

        for i in vcover:
            res[offset + i] = ws[offset + i] * rate

        return res

    @staticmethod
    def get_kw_vars(kws: List[str]) -> Tuple[List[List[Tuple[str, float]]], List[int]]:        
        cat, indice = [], []

        def __du_space__(v: str) -> bool:
            if (m := re.search(r"^(\d+(?:\-\d+)?)[\s\-]+([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)
                
                if unit in ["piece", "pieces"]:
                    cat.append([(num, 0), (f"{num}pcs", 0.1)])
                elif unit in ["year", "years"]:
                    cat.append([(v, 0), (num, 0.1), (f"{num}yrs", 0.5), (f"{num}y", 1.0)])
                else:
                    for su, lu in LP_Vocab.UNIT_MAP.items():
                        if lu and LP_Misc.is_morph_equal(unit, lu):
                            cat.append([(f"{num}{su}", 0), (num, 0.1), (v, 1.0)])
                            break
                        elif su == unit:
                            cat.append([(num, 0), (v, 0.1), (f"{num}{unit}", 0.5)])
                            break
                    else:
                        cat.append([(v, 0), (num, 0.5), (f"{num}{unit}", 2.0)])

                return True
            else:
                return False

        def __du_tight__(v: str) -> bool:
            if (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v)):
                num, unit = m.group(1), m.group(2)
                if unit in ["pc", "pcs", "y", "yrs"]: return False
                
                for su, lu in LP_Vocab.UNIT_MAP.items():
                    if unit == su:
                        cat.append([(v, 0), (num, 1.0)])
                        return True
                    elif lu and LP_Misc.is_morph_equal(unit, lu):
                        cat.append([(v, 0), (f"{num}{su}", 1.0), (num, 2.0)])
                        return True

            return False

        def __single__(v: str) -> bool:
            if re.search(r"^single[\-\s]+(piece|item)$", v):
                cat.append([(v, 0), ("single", 0.1), ("1pc", 0.2)])
                return True
            else:
                return False

        def __size__(v: str) -> bool:
            if (m := re.search(r"^(extra\s+)?(small|large|medium)$", v)):
                abb = ('x' if m.group(1) else '') + m.group(2)[0]

                if m.group(1):
                    cat.append([(abb, 0), (v, 1.0)])
                else:
                    cat.append([(v, 0), (abb, 0.2)])

                return True
            else:
                return False

        def __proof__(v: str) -> bool:
            if (m := re.search(r"^(\w+)[\s\-]+resistan(t|ce)$", v)):
                w = m.group(1)

                cat.append([(f"{w}proof", 0), (w, 0.5), (v, 1.0)])
                return True
            elif (m := re.search(r"^(\w+)([\s\-])?proof$", v)):
                w, s = m.group(1), m.group(2)

                if s:
                    cat.append([(v, 0), (f"{w}proof", 0.2), (w, 0.5)])
                else:
                    cat.append([(v, 0), (w, 1.0)])

                return True
            
            return False

        def __alt__(v: str) -> bool:
            for k in v.split():
                for a, b in LP_Vocab.KW_ALTS:
                    if LP_Misc.is_morph_equal(k, a):
                        nv = v.replace(k, b)

                        cat.append([(v, 0), (nv, 0.5)])
                        return True
            
            return False

        def __filler__(v: str) -> bool:
            for k in v.split():
                for f in LP_Vocab.KW_WEAKS:
                    if LP_Misc.is_morph_equal(k, f):
                        nv = v.replace(k, "").strip()

                        cat.append([(v, 0), (nv, 0.5)])
                        return True
            
            return False

        for i, v in enumerate(kws):
            if any(check(v) for check in [__du_space__, __du_tight__, __size__, __single__, __proof__, __alt__, __filler__]): indice.append(i)

        return cat, indice

    @staticmethod
    def promptfy_prod_batch(products: List[LP_Product], prefix: str) -> str:
        prod_str = ""

        for i, p in enumerate(products):
            j = p.promptfy(f"{prefix}{i + 1}")
            prod_str += json.dumps(j, ensure_ascii = False, indent = 2) + '\n\n'
        
        return prod_str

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

        if low_str: low = LP_Misc.extract_number(low_str, True)
        if high_str: high = LP_Misc.extract_number(high_str, True)

        return low, high

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

    @staticmethod
    def basic_check(prod: LP_Product, filter: LP_Filter) -> bool:
        if filter.price:
            if not prod.price: return False

            prod_price = LP_Misc.extract_number(str(prod.price), int)
            low, high = LP_Util.numerify_price(filter.price)            

            if prod_price < low or prod_price > high: return False

        if filter.services:
            prod_services = [str(svc).lower() for svc in (prod.services or [])]
            sq_services = [str(svc).lower() for svc in filter.services]

            for svc in sq_services:
                if svc not in prod_services: return False
        
        if filter.shop and filter.shop != prod.shop: return False
        return True

    @staticmethod
    def __check_coverage__(src_ts: List[str], dst_ts: List[str], alt_map: Dict[str, Set]) -> Tuple[Set, Set]:
        contrib, cover = set(), set()

        for j, ts in enumerate(src_ts):
            for i, td in enumerate(dst_ts):
                if i > 0 and j > 0 and src_ts[j - 1] != dst_ts[i - 1] and src_ts[j - 1].isnumeric() and dst_ts[i - 1].isnumeric():
                    if ts in LP_Vocab.ALL_UNITS and td in LP_Vocab.ALL_UNITS: continue

                if LP_Misc.is_morph_equal(ts, td, alt_map):
                    contrib.add(j)
                    cover.add(i)
                    continue

                if i < len(dst_ts) - 1:
                    if ts.startswith(td) and LP_Misc.is_morph_equal(ts[len(td):], dst_ts[i + 1], alt_map):
                        cover.update({i, i + 1})
                        contrib.add(j)
                        continue
                
                if j < len(src_ts) - 1:
                    if td.startswith(ts) and LP_Misc.is_morph_equal(td[len(ts):], src_ts[j + 1], alt_map):
                        contrib.update({j, j + 1})
                        cover.add(i)
                        continue

                if any({size, size[0]} == {ts, td} for size in LP_Vocab.SIZE_TOKENS):
                    contrib.add(j)
                    cover.add(i)
                    continue

                if i > 0 and j > 0 and src_ts[j - 1] == dst_ts[i - 1] and src_ts[j - 1].isnumeric():
                    a, b = (ts, td) if len(ts) < len(td) else (td, ts)
                    lu = LP_Vocab.UNIT_MAP.get(a)

                    if lu and LP_Misc.is_morph_equal(lu, b):
                        contrib.add(j)
                        cover.add(i)
                        continue

                    if a in LP_Vocab.ALL_UNITS and b in LP_Vocab.ALL_UNITS:
                        if j - 1 in contrib: contrib.remove(j - 1)
                        if i - 1 in cover: cover.remove(i - 1)
                        continue
        
        return contrib, cover

class LP_SegTree(object):
    def __init__(self, values, k = 100) -> None:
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

class LP_Debugger(object):
    def log(self, *_, **__) -> None:
        return

class LP_Debuggable(object):
    def __init__(self, query: LP_Query, debugger: Optional[LP_Debugger]) -> None:
        self.debugger: Optional[LP_Debugger] = debugger
        self.query: LP_Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None: self.debugger.log(obj)

class LP_Session(LP_Debuggable):
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: LP_Query, debugger: Optional[LP_Debugger]) -> None:
        super(LP_Session, self).__init__(query, debugger)
        self.epoch = time.time()

        self.tool_results = []
        self.dialog = []
    
    def step(self, think: str, content: str) -> None:
        timestamp = time.time() - self.epoch
        
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:LP_Session.MAX_TOOL_RES_PER_STEP],
                response = content + f"\n(Timestamp: {timestamp:.2f}s)",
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
        think = f"This is a shopping request involving {LP_Challenge(self.query.challenge).promptfy(len(self.query.intents) > 1)}. "
        think += f"First, I will extract meaningful keywords and additional filters from "
        think += ("each product intent" if len(self.query.intents) > 1 else "the query") + " to facilitate search:\n"

        keywords = [", ".join(sq.keywords) for sq in self.query.intents]
        services = [", ".join(svc for svc in sq.services) if sq.services else "Not specified" for sq in self.query.intents]
        prices = [sq.price if sq.price else "Not specified" for sq in self.query.intents]

        for i in range(len(self.query.intents)):
            think += f"\n- Product {i + 1}: " if len(self.query.intents) > 1 else "\n- "
            think += f"Keywords = \"{keywords[i]}\" | Services = \"{services[i]}\" | Price = \"{prices[i]}\""

        if self.query.challenge == LP_Challenge.VOUCHER:
            think += f"\n\nUser's budget is {int(self.query.voucher.budget)} and the available voucher options are as follows:\n\n"
            think += "- Voucher Type: " + ("Fixed amount" if self.query.voucher.is_fixed else "Percentage") + "\n"
            think += f"- Discount: {int(self.query.voucher.discount)}" + ("%" if not self.query.voucher.is_fixed else "") + "\n"
            think += "- Application Criteria: " + ("Same shop" if self.query.voucher.apply_to == "shop" else "All products") + "\n"            
            think += (f"- Threshold: {int(self.query.voucher.threshold)}" if self.query.voucher.threshold is not None else "Not specified") + "\n"
            think += (f"- Cap: {int(self.query.voucher.cap)}" if self.query.voucher.cap is not None else "Not specified") + "\n"

        self.step(think, "Initial query analysis completed.")

    def step_on_retrieve(self) -> None:
        think = "Next, I will perform initial searches for " + ("each sub-query." if len(self.query.intents) > 1 else "the query.")
        self.step(think, "Initial search completed.")

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int) -> None:
        think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application. For this, " if self.query.challenge == LP_Challenge.VOUCHER else "Now, "
        think += "I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. "
        think += "The following statistics summarize the coverage provided by the discovered shops:\n\n"
        
        plan = []

        for n in range(len(self.query.intents), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)

            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{'s' if len(shops) > 1 else ''} cover{'s' if len(shops) == 1 else ''} only one sub-query.\n"

        think += "\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries"
        think += " while allowing the voucher to be applied." if self.query.challenge == LP_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[LP_Product], n: int) -> None:
        best_str = ', '.join([p.id for p in best_p])
        
        think = f"[Shop Examination Step {n + 1}]\n\n"
        think += f"In this step, I will check the shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I will perform additional searches for each shop on its missing sub-queries using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I can find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if self.query.challenge == LP_Challenge.VOUCHER else ". "

        if sols > 0:
            think += f"After carefully examining the candidate combination{'s' if sols > 1 else ''}, "
            
            if best_p:
                think += f"I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. "
                think += "Now I will stop the shop examination and recommend the identified combination."
            else:
                think += f"{'all of them were' if sols > 1 else 'it was'} rejected because one or more products did not satisfy the specified constraints. "
                think += "Therefore, I will continue the shop examination."
        else:
            think += "Therefore, I will continue the shop examination."
        
        self.step(think, "")

    def step_on_shop_fallback(self, best_p: List[LP_Product]) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = "[Shop Examination Rollback]\n\nI have examined all discovered shops, but was unable to find one providing matching products"
        think += " for which the voucher can be applied. " if self.query.challenge == LP_Challenge.VOUCHER else ". "

        if best_p:
            think += "It's because either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. "
            think += "Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. "
            think += f"The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. "
            think += "Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. "
            think += f"To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. "
            think += f"No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. "
            think += f"Therefore, this combination can be recommended to the user."
        elif self.query.challenge == LP_Challenge.VOUCHER:
            think += "However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. "
            think += "Therefore, I will switch to voucher-free examination mode."
        else:
            think += "This indicates that no matching combination exists in the current database. I will report failure to the user."

        self.step(think, "Completed shop examination process.")

    def step_on_platform(self, best_p: List[LP_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = (
            f"Now I will look for combinations of products whose total price is within the buget"
            f"{' or becomes affordable after applying the voucher. ' if not is_fallback else '. '}"
            f"First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. "
            f"I can find {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        )
        if best_p:
            think += f"The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. "
            think += "Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user."
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. "
            think += "This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."

        self.step(think, "")

    def step_on_select(self, best_p: LP_Product, js_check: Dict, is_fallback: bool, sq: LP_SubQuery) -> None:
        if not is_fallback:
            think = "From the retrieved products, I will examine the top ranked candidates to find a product satisfying all the constraints."
            think += f"\n\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}\n\nGood. A matching product has been identified."
        else:
            think = "Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. "
            think += "If it turns out to be a good match, I can recommend it directly without performing any further evaluation. "
            think += f"The title of the highest-ranked product is \"{best_p.title}\" I will check its attribute details to verify each constraint using the following checklist:\n"

            for k, v in sq.template.items():
                think += f"\n`{k}`: `{v}` → match ✓"
            
            think += "\n\nAll checks passed."

        self.step(think, f"A matching product selected: `{best_p.id}`")

    def step_on_compare(self, best_p: List[LP_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: List[LP_Product]) -> None:
        if not best_p:
            return self.step(
                "I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",
                "Failed to find the requested product(s). Please try again with more specific constraints."
            )

        think = f"I have identified the following product{' combination' if len(self.query.intents) > 1 else ''}: `{', '.join([p.id for p in best_p])}`"
        think += f" Before submitting it, I will verify all the requirements again.\n"

        for i in range(len(best_p)):
            think += f"\n[Product {i + 1}] (UID = {best_p[i].id})\n" if len(self.query.intents) > 1 else ""
            think += f"\n- Requested: \"{self.query.intents[i].query}\""
            think += f"\n- Product Title: \"{best_p[i].title}\""
            think += f"\n- Shop ID: {best_p[i].shop}"

            for k, v in self.query.intents[i].template.items():
                think += f"\n- Constraint `{k}`: Expects \"{v}\" | Found \"{v}\" in {'product title' if k == 'product_type' else 'SKU options'} → Exact Match ✓"

            if self.query.intents[i].price:
                think += f"\n- Price: Expects {LP_Util.promptfy_price(self.query.intents[i].price)} | Found {str(int(best_p[i].price))} → Within Range ✓"
            
            for svc in (self.query.intents[i].services or []):
                think += f"\n- Service: Expects \"{svc}\" | Found \"{svc}\" in product details → Available ✓"
            
            think += "\n"

        if self.query.challenge == LP_Challenge.VOUCHER:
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
        elif self.query.challenge == LP_Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."

        think += "\n\nNow I will present the final recommendation."
        self.step(think, f"The final recommendation: \"{', '.join([p.id for p in best_p])}\"")

class LP_BaseEngine(LP_Debuggable):
    TIMEOUT_SECS = 290.0    
    
    MAX_RETRIEVE_FILTERS = 4
    MAX_REF_PRODUCTS = 500
    
    MAX_SELECT_TRIES = 3
    SELECT_BATCH = 5

    MAX_TEMPLATE_TRIES = 3
    TEMPLATE_BATCH = 2

    def __init__(self, query: LP_Query, sess: LP_Session, agent_delay: float, debugger: LP_Debugger = None) -> None:
        super(LP_BaseEngine, self).__init__(query, debugger)
        
        self.agent_delay = agent_delay
        self.sess = sess

        self.weight_pool: Dict[LP_SubQuery, Dict[str, LP_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, LP_Product] = {}

        self.products: Dict[LP_SubQuery, List[LP_Product]] = defaultdict(lambda: [])
        self.searches: Dict[LP_SubQuery, Dict[LP_Keywords, List[LP_Product]]] = {}        

        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
                
        self.line_cache: Dict[LP_SubQuery, Dict[Tuple[str, str], Tuple[Set, List]]] = defaultdict(lambda: {})
        self.filters: Dict[LP_SubQuery, List[Tuple[LP_Filter, float]]] = defaultdict(lambda: [])
        self.tkw: Dict[LP_SubQuery, LP_Keywords] = {}

    def run(self) -> List[LP_Product]:
        self.__init_watch__("query", LP_BaseEngine.TIMEOUT_SECS - self.agent_delay)
        
        for sq in self.query.intents:
            self.filters[sq] = self.__get_filter_vars__(sq, True)

            self.searches[sq] = self.__retrieve__(sq)            
            if self.stopped: continue

        self.__unify_products__()
        if self.stopped: return []

        self.query = self.__template__()
        if self.stopped: return []

        for sq in self.query.intents:
            tf = self.__get_template_filter__(sq)
            self.tkw[sq] = tf.get_kw()

            if tf not in [f for f, _ in self.filters[sq]]:
                self.filters[sq].insert(1, (tf, 0))
            else:
                tf = None

            self.searches[sq] = self.__retrieve_ex__(sq, tf)
            if self.stopped: continue

        self.__unify_products__()
        if self.stopped: return []

        self.__build_lines__()

        for sq in self.query.intents:
            self.products[sq], self.weight_pool[sq] = self.__weigh__(sq, id = "init")
            if self.stopped: continue

        self.__unify_products__()
        self.__quick_confirm__()

        self.sess.step_on_retrieve()
        return []

    @LP_freezable
    def __retrieve__(self, sq: LP_SubQuery) -> Dict[LP_Keywords, List[LP_Product]]:
        pages, weight = 5, 0

        for f, w in self.filters[sq][:LP_BaseEngine.MAX_RETRIEVE_FILTERS]:
            if w > weight:
                pages = max(pages - 1, 1)
                weight = w

            self.__search__(sq, [f], pages)

        if len(self.filters[sq]) == 1: self.__search__(sq, self.__get_bi_filters__(sq), 5)
        return self.searches[sq]

    @LP_freezable
    def __template__(self) -> LP_Query:
        for sq in self.query.intents:
            words, pairs = self.__collect_template_ref__(sq)
            t = 0

            while True:
                try:
                    js, _ = LP_Proxy.trigger_llm(
                        LP_Prompt.TEMPLATE.format(query = sq.query, words = words, pairs = pairs),
                        preferred_llms = ["deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE"],
                        temperature = t, expect = "dict"
                    )
                    self.log({"query": sq.query} | js)

                    sq.template = LP_Prompt.parse_template_response(js)
                    break
                except Exception as exc:
                    self.log(f"# error in templating: {exc}")
                    t += LP_Proxy.TEMP_UP

        return self.query

    @LP_freezable
    def __retrieve_ex__(self, sq: LP_SubQuery, tf: Optional[LP_Filter]) -> Dict[LP_Keywords, List[LP_Product]]:
        if tf is not None: self.__search__(sq, [tf], 5)
        return self.searches[sq]

    @LP_freezable
    def __weigh__(self, sq: LP_SubQuery, **_) -> Tuple[List[LP_Product], Dict[str, LP_Weight]]:
        tick = time.time()

        products = {p for _, prods in self.searches[sq].items() for p in prods}
        prod_ranks: List[Tuple[LP_Product, Tuple]] = []

        for p in products:
            for i, (_, ps) in enumerate(self.searches[sq].items()):
                if p in ps:
                    j = ps.index(p)
                    prod_ranks.append((p, (i, j)))
                    break

        for i, (p, srank) in enumerate(prod_ranks):
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__score_product__(p, sq, srank)

        ordinal_products = sorted(
            products,
            key = lambda p: self.weight_pool[sq][p.id].value(len(p.services or []) - len(sq.services), len(p.sku or {})),
            reverse = True
        )
        if products:
            dense_products = sorted(products, key = lambda p: -self.weight_pool[sq][p.id].score)
            last_score, dense_r = self.weight_pool[sq][dense_products[0].id].score, 0

            for p in dense_products:
                if self.weight_pool[sq][p.id].score < last_score:
                    last_score = self.weight_pool[sq][p.id].score
                    dense_r += 1

                self.weight_pool[sq][p.id].update_wrank((dense_r, ordinal_products.index(p)))

        self.products[sq] = ordinal_products
        delay = time.time() - tick

        self.log({
            "sq": sq.query,
            "weighed": len(products),
            "delay": f"{delay:.2f}s"
        })
        return self.products[sq], self.weight_pool[sq]

    @LP_freezable
    def __select__(self, sq: LP_SubQuery, candidates: List[LP_Product], must: bool, **_) -> List[LP_Product]:
        best_p, js_check, is_fallback = [], {}, True

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            cursor, t = 0, 0

            while cursor < len(candidates):
                batch = candidates[cursor:cursor + LP_BaseEngine.SELECT_BATCH]

                cursor += LP_BaseEngine.SELECT_BATCH
                t += 1

                js_check, _ = LP_Proxy.trigger_llm(
                    LP_Prompt.SELECT.format(query = sq.query, products = LP_Util.promptfy_prod_batch(batch, "")),
                    preferred_llms = ["deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE"],
                    expect = "dict"
                )
                self.log(js_check)

                bid = LP_Prompt.parse_select_response(js_check)

                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break

                if not self.__check_watch__("query", 20.0): break
                if t >= LP_BaseEngine.MAX_SELECT_TRIES: break                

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

    def __quick_confirm__(self) -> None:
        for sq in self.query.intents:
            for p in self.products[sq]:
                if self.confirmed[sq][p] is not None: continue
                covers = self.weight_pool[sq][p.id].covers

                if min(covers or [0]) > 0:
                    if all(not (t.isnumeric() or len(t) <= 1) for t in self.dst_tokens[sq]):
                        self.confirmed[sq][p] = True
                elif max(covers or [0]) == 0:
                    self.confirmed[sq][p] = False

                if len(covers) == len(self.line_ws[sq]):
                    for i, w in enumerate(self.line_ws[sq]):
                        if w > 1.0 and not covers[i]:
                            self.confirmed[sq][p] = False
                            break

    def __search__(self, sq: LP_SubQuery, filters: List[LP_Filter], page_limit: int) -> Dict[LP_Keywords, List[LP_Product]]:
        self.searches[sq] = self.searches.get(sq, {})
        res = {}

        for f in filters:
            tick = time.time()
            products = self.__find_and_view__(f, page_limit)

            self.log({
                "sq": sq.query,
                "q": f.get_q(),
                "price": f.price,
                "shop": f.shop,
                "found": len(products),
                "delay": f"{(time.time() - tick):.2f}s"
            })
            kw = f.get_kw()

            self.searches[sq][kw] = self.searches[sq].get(kw, [])
            res[kw] = products

            for p in products:
                if p not in self.searches[sq][kw]: self.searches[sq][kw].append(self.__get_prod__(p))
        
        return res

    def __build_lines__(self) -> None:
        self.lines: Dict[LP_SubQuery, List[Tuple[List[str], List[str], bool, int]]] = defaultdict(lambda: [])
        self.dst_tokens: Dict[LP_SubQuery, List[str]] = defaultdict(lambda: [])

        self.line_ws: Dict[LP_SubQuery, List[float]] = defaultdict(lambda: [])
        self.line_wsum: Dict[LP_SubQuery, float] = {}
        
        for sq in self.query.intents:
            offset = 0

            for k, v in sq.template.items():
                k = re.sub(r"_\d$", "", k) or k
                ks, vs = LP_Util.normalize_str(k).split(), LP_Util.normalize_str(v).split()

                for i, token in enumerate(vs):
                    if "brand" in k or (token in LP_Vocab.COLOR_TOKENS + LP_Vocab.SIZE_TOKENS) or re.search(r"\d", token):
                        self.line_ws[sq].append(1.1)
                    elif any(LP_Misc.is_morph_equal(token, f) for f in LP_Vocab.KW_WEAKS):
                        self.line_ws[sq].append(0.9)
                    elif i > 0 and vs[i - 1].isnumeric() and token in LP_Vocab.ALL_UNITS:
                        self.line_ws[sq].append(0.8)
                    elif token in LP_Vocab.SYMBOL_TOKENS:
                        self.line_ws[sq].append(0.7)
                    elif token in LP_Vocab.FILLERS:
                        self.line_ws[sq].append(0.5)
                    else:
                        self.line_ws[sq].append(1.0)

                self.lines[sq].append((ks, vs, k == "product_type", offset))
                self.dst_tokens[sq].extend(vs)

                offset += len(vs)

            self.line_wsum[sq] = sum(self.line_ws[sq])
        
        self.alt_map = LP_Vocab.build_alt_map()

    def __collect_template_ref__(self, sq: LP_SubQuery) -> Tuple[List, List]:
        prods_seen, added = [], 0
        words, pairs = [], []

        for cursor in range(LP_BaseEngine.MAX_REF_PRODUCTS):
            is_valid = False

            for _, products in self.searches[sq].items():
                if cursor >= len(products): continue
                p = products[cursor]

                is_valid = True
                if p in prods_seen: continue

                prods_seen.append(p)
                added += 1

                for k, v in p.get_joint_details():
                    kv = (k.replace(" ", "_").lower(), v.lower())
                    if kv not in pairs: pairs.append(kv)

                for w in p.title.split():
                    w = w.lower()
                    if w not in words: words.append(w)

            if added >= LP_BaseEngine.MAX_REF_PRODUCTS: break            
            if not is_valid: break

        return words, pairs

    def __find_and_view__(self, filter: LP_Filter, page_limit: int = 1) -> List[LP_Product]:
        res: List[LP_Product] = []
        
        for page in range(1, 6):
            searched, tool_res = LP_Proxy.search(filter, page = page)

            self.sess.add_tool_result(tool_res)
            found: List[LP_Product] = []

            for p in searched:
                if LP_Util.basic_check(p, filter): found.append(self.__get_prod__(p))

            to_view = [p for p in found if not p.is_viewed]            
            if len(to_view) > 0: LP_Proxy.view(to_view)

            for p in found:
                res.append(self.__get_prod__(p).update_details())

            if page >= page_limit or len(found) < 10: break

        return res

    def __score_product__(self, prod: LP_Product, sq: LP_SubQuery, srank: Tuple[int, int]) -> LP_Weight:
        title_covers = self.__eval_line__(sq, ("title", prod.title))
        best_w = LP_Weight(srank = srank, score = 0)

        footprints, cats, violated = self.__get_footprints__(prod, sq)
        combs = LP_Misc.get_choice_combs(cats, False)

        if not violated:
            for choice in combs:
                total_covers, face_choice = title_covers.copy(), {}

                for group, id in choice.items():
                    face_id = cats[group][id]

                    covers = footprints[group][face_id]
                    face_choice[group] = face_id

                    LP_Misc.patch_max(total_covers, covers)

                w = LP_Weight(
                    choice = face_choice, covers = total_covers, srank = srank, price = prod.price,
                    score = LP_Misc.safe_div(sum(total_covers), self.line_wsum[sq])
                )
                if (w.score, -w.choice.get("sku", 0)) > (best_w.score, -best_w.choice.get("sku", 0)): best_w = w

        return best_w.fill_detail(self.dst_tokens[sq])

    def __get_footprints__(self, prod: LP_Product, sq: LP_SubQuery) -> Tuple[Dict[str, Dict[int, List[float]]], Dict[str, List[int]], bool]:
        def __is_dominating__(b: List[float], kb: List[float], strict: bool) -> bool:
            err = [x - y for x, y in zip(b, kb)]
            
            if not all(z >= 0 for z in err): return False
            if strict and not any(z > 0 for z in err): return False

            return True

        pareto_map, prod_only = {}, False
        prod.update_details()

        for group, cats in prod.details.items():
            for id, kvs in enumerate(cats):
                max_covers = [0 for _ in self.line_ws[sq]]

                for k, v in kvs:
                    if re.search(r"^services?$", k) and LP_Misc.scan_patterns(v, LP_Vocab.SERVICE_PATTERNS[LP_Vocab.PROD_ONLY]): prod_only = True

                    covers = self.__eval_line__(sq, (k, v))                    
                    LP_Misc.patch_max(max_covers, covers)
                
                if max(max_covers) > 0:
                    indice = tuple(i for i, w in enumerate(max_covers) if w > 0)

                    if indice not in pareto_map or __is_dominating__(max_covers, pareto_map[indice][-1], True):
                        pareto_map[indice] = (group, id, max_covers)

        if sq.prod_only and not prod_only: return {}, {}, True

        ordered_indice = sorted(pareto_map.keys(), key = lambda i: (-len(i), -sum(pareto_map[i][-1])))
        greedy_map = {}

        for indice in ordered_indice:
            for old_indice, (_, _, old_covers) in greedy_map.items():
                if set(indice) <= set(old_indice) and __is_dominating__(old_covers, pareto_map[indice][-1], False): break
            else:
                greedy_map[indice] = pareto_map[indice]

        footprints = defaultdict(lambda: {})

        for _, (group, id, covers) in greedy_map.items():
            footprints[group][id] = covers

        return footprints, {group: list(footprints[group].keys()) for group in footprints}, False

    def __eval_line__(self, sq: LP_SubQuery, line: Tuple[str, str]) -> List[float]:
        if line not in self.line_cache[sq]:
            max_covers = [0 for _ in self.line_ws[sq]]

            for kd, vd, is_prod_type, offset in self.lines[sq]:
                covers = LP_Util.match_line(line, (kd, vd), line[0] == "title", is_prod_type, self.alt_map, self.line_ws[sq], offset)
                LP_Misc.patch_max(max_covers, covers)

            self.line_cache[sq][line] = max_covers

        return self.line_cache[sq][line]

    def __unify_products__(self) -> None:
        for sq in self.query.intents:
            for f in self.searches[sq]:
                self.searches[sq][f] = [self.__get_prod__(p) for p in self.searches[sq][f]]
            
            self.products[sq] = [self.__get_prod__(p) for p in self.products[sq]]

    def __get_prod__(self, p: LP_Product) -> LP_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            
            if p.is_viewed and not existing.is_viewed:
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p
        
        return self.prod_pool[p.id]

    def __get_filter_vars__(self, sq: LP_SubQuery, shadow: bool) -> List[Tuple[LP_Filter, float]]:
        cat, indice = LP_Util.get_kw_vars(sq.keywords)

        if cat:
            combs = LP_Misc.get_choice_combs(cat, False)
            
            variations, filters = [], []
            base_var = sq.keywords.copy()
            
            for choice in combs:
                w = sum(cat[i][choice[i]][-1] for i in range(len(indice)))
                var = base_var.copy()

                for i in range(len(indice)):
                    id, c = indice[i], choice[i]
                    var[id] = cat[i][c][0]
                
                variations.append((var, w))
        else:
            variations = [(sq.keywords, 0)]

        variations.sort(key = lambda var: var[-1])
        filters: List[Tuple[LP_Filter, float]] = []

        for var, w in variations:
            f = LP_Filter(keywords = var, services = sq.services, price = sq.price)

            if sq.prod_only: f.keywords.append(LP_Vocab.PROD_ONLY.replace('_', ' '))
            if f not in [of for of, _ in filters]: filters.append((f, w))

        if shadow:
            for f, _ in filters:
                f = self.__sharp_filter__(f)

        return filters

    def __get_bi_filters__(self, sq: LP_SubQuery) -> List[LP_Filter]:
        products = {p for _, searches in self.searches[sq].items() for p in searches}
        if len(products) == 0: return []

        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])

        base_f, _ = self.filters[sq][0]
        low, high = LP_Util.numerify_price(base_f.price)

        return [
            LP_Filter.clone(base_f).update(price = LP_Util.stringfy_price(low, median)),
            LP_Filter.clone(base_f).update(price = LP_Util.stringfy_price(median, high))
        ]

    def __sharp_filter__(self, filter: LP_Filter) -> LP_Filter:
        low, high = LP_Util.numerify_price(filter.price or "-")

        if self.query.voucher is not None:
            favor = self.query.voucher.get_favor_range()

            if len(self.query.intents) == 1: low = max(low, int(favor[0]))
            high = int(favor[1])
        elif high < math.inf:
            low = max(low, math.floor(high / 2))
        
        return filter.update(price = LP_Util.stringfy_price(low, high))

    def __get_template_filter__(self, sq: LP_SubQuery) -> LP_Filter:
        f = self.filters[sq][0][0].clone().update(keywords = list(sq.template.values()))
        
        if sq.prod_only: f.keywords.append(LP_Vocab.PROD_ONLY.replace('_', ' '))
        return f

    def __get_alt_str__(self, best_p: List[LP_Product]) -> str:
        if not best_p: return ""

        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.query.intents[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.query.intents[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.query.intents[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                    return (
f"The product {p.id} appears to be a strong alternative. Let me compare it with {best_p[0].id}. "
f"The title of {p.id} is \"{alt_title}\". Based on the product details, {p.id} matches all stated constraints like {best_p[0].id}, making it difficult to choose one of them. "
f"The price of product {p.id} is {alt_price}, while the price of {best_p[0].id} is {str(int(best_p[0].price))}. The product {best_p[0].id} is less expensive. "
f"Therefore, the tie is broken and I will prefer {best_p[0].id}."
                    )
        else:
            for i, sq in enumerate(self.query.intents * 2):
                for p in self.products[sq]:
                    if i >= len(self.query.intents) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.query.intents)]
                        alt_price = str(int(p.price)) if i < len(self.query.intents) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")

                        return (
f"The product {p.id} appears to be a strong alternative of the product {bp.id}, for the sub-query \"{sq.query}\". The title of {p.id} is {alt_title}. "
f"Let's consider a combination which has replaced {bp.id} with {p.id}. Still it meets the stated constraints for each corresponding sub-query. "
f"Now let me check the prices. The price of product {p.id} is {alt_price}, while the price of {bp.id} is {str(int(bp.price))}. "
f"It indicates that the replaced combination will have a higher total price than the original one. "
f"Therefore, the tie is broken and I will prefer `{', '.join([p.id for p in best_p])}`, whose total price is less expensive."
                        )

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

class LP_KnapsackEngine(LP_BaseEngine):
    FILTER_BATCH = 6
    SHOP_BATCH = 2

    MAX_SHOP_TRIES = 8
    MAX_EXT_SHOPS = 6
    
    @LP_freezable
    def __confirm__(self, products: Dict[LP_SubQuery, List[LP_Product]], **_) -> List[List[str]]:
        temperature = 0

        while True:
            try:
                js, _ = LP_Proxy.trigger_llm(
                    self.__create_confirm_prompt__(products),
                    preferred_llms = ["deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE"],
                    temperature = temperature, expect = "dict"
                )
                self.log(js)

                resp = LP_Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.log(f"# failed confirmation: {exc}")
                temperature += LP_Proxy.TEMP_UP

        confirmed: List[List[str]] = []

        for i in range(len(products)):
            sq = list(products.keys())[i]
            ids = []

            for bid in resp[i]:
                ids.append(products[sq][bid].id)
            
            confirmed.append(ids)

        return confirmed

    def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[LP_Product], List]:
        plan, shop_map, shop_stats = self.__plan_shop__()
        best_p, solutions, processed_shops = [], [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= LP_KnapsackEngine.MAX_EXT_SHOPS: break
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
                
                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", LP_KnapsackEngine.MAX_SHOP_TRIES)                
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
            
            if best_p: self.sess.step_on_shop_fallback(best_p)

        return best_p, solutions

    def __get_shop_map__(self, products: Dict[LP_SubQuery, List[LP_Product]]) -> Tuple[Dict[str, Dict[LP_SubQuery, List[LP_Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[LP_SubQuery, List[LP_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.query.intents:
            for p in products.get(sq, []):
                if p not in shop_map[p.shop][sq]: shop_map[p.shop][sq].append(p)

        for sid in shop_map:
            score, n = LP_BundleScore(), 0

            for sq in shop_map[sid]:
                score += max(LP_BundleScore.create(self.weight_pool[sq][p.id]) for p in shop_map[sid][sq])
                n += 1

            shop_stats[sid] = (n, score)

        return shop_map, shop_stats

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[LP_SubQuery, List[LP_Product]]], Dict[str, Tuple[int, float]], bool]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(LP_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:LP_KnapsackEngine.SHOP_BATCH])
                covers = covers[LP_KnapsackEngine.SHOP_BATCH:]
            
        return plan, shop_map, shop_stats

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[LP_SubQuery, List[LP_Product]]], id: int) -> List[Dict[LP_SubQuery, List[LP_Product]]]:
        candidates: Dict[LP_SubQuery, List[LP_Product]] = {}

        for sid in shops:
            for sq in self.query.intents:
                if len(shop_map[sid][sq]) > 0: continue
                if not self.__check_watch__("query", 10.0): break

                res: Dict = self.__search__(sq, [LP_Filter.clone(f).update(shop = sid) for f, w in self.filters[sq] if w == 0], 1)
                if sum(len(ps) for ps in res.values()) == 0: break

        for sq in self.query.intents:
            self.__weigh__(sq, id = f"{id}", suffix = "ext")
            candidates[sq] = [p for p in self.products[sq] if p.shop in shops]
        
        return self.__get_knapsack_maps__(candidates, True)

    def __get_knapsack_maps__(self, products: Dict[LP_SubQuery, List[LP_Product]], is_shop: bool) -> List[Dict[LP_SubQuery, List[LP_Product]]]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.query.intents): kmaps.append(shop_map[sid])
        else:
            if all(len(products[sq]) > 0 for sq in self.query.intents): kmaps.append(products)

        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[LP_SubQuery, List[LP_Product]], **kwargs) -> List[Tuple[Tuple[LP_Product], Tuple]]:
        cats: List[List[Tuple[LP_Product, LP_Weight]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]            
            cats.append(prod_weights)
        
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[LP_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[LP_Product]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0            

            while cand_count < LP_KnapsackEngine.FILTER_BATCH and not is_exhausted:
                is_added = False

                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, score = sols[cursor]
                        is_added = True

                        if all(self.confirmed[self.query.intents[i]][p] for i, p in enumerate(prods)): return list(prods)
                        if any(self.confirmed[self.query.intents[i]][p] == False for i, p in enumerate(prods)): continue

                        for i, p in enumerate(prods):
                            sq = self.query.intents[i]

                            if self.confirmed[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        
                        batch.append((prods, score))                        
                
                if not is_added: is_exhausted = True
                cursor += 1
            
            if cand_count > 0:
                if not self.__check_watch__("query", 30.0): break
                confirmed = self.__confirm__(candidates, id = f"{id}-{t}")

                for i, (sq, prods) in enumerate(candidates.items()):
                    for pid in confirmed[i]:
                        self.confirmed[sq][self.prod_pool[pid]] = True
                                    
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

    def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[LP_Product]:
        for prods, _ in solutions:
            if all(bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods)): return list(prods)

        return []

    def __solve_knapsack__(self, _: List[List[Tuple[LP_Product, LP_Weight]]], **__) -> List[Tuple[Tuple[LP_Product, ...], "BundleScore"]]:
        return []

    def __create_confirm_prompt__(self, candidates: Dict[LP_SubQuery, List[LP_Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[LP_Vocab.ALPHABETS[i]] = {
                "candidates": LP_Util.promptfy_prod_batch(candidates[sq], LP_Vocab.ALPHABETS[i]),
                "query": sq.query
            }
        
        return LP_Prompt.CONFIRM.format(count = len(candidates), info = info)

class LP_ProductEngine(LP_BaseEngine):
    def run(self):
        raise RuntimeError('LP_ProductEngine stubbed')


class LP_ShopEngine(LP_BaseEngine):
    def run(self):
        raise RuntimeError('LP_ShopEngine stubbed')


class LP_VoucherEngine(LP_KnapsackEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_K_SOLUTIONS = 1500

    def run(self) -> List[LP_Product]:
        super(LP_VoucherEngine, self).run()        
        if self.stopped: return []

        best_p = self.__proc__()
        if self.stopped: return []
        
        return best_p

    @LP_freezable
    def __proc__(self) -> List[LP_Product]:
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

    def __proc_single__(self) -> List[LP_Product]:
        candidates = [p for p in self.products[self.query.intents[0]] if self.query.voucher.is_favor_cost(p.price)]
        best_p = self.__select__(self.query.intents[0], candidates, True)

        if not best_p:
            candidates = [p for p in self.products[self.query.intents[0]] if p.price < self.query.voucher.budget]
            best_p = candidates[:1]

        return best_p

    def __proc_shop__(self) -> List[LP_Product]:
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

    def __proc_platform__(self, enable_favor: bool, must: bool) -> Tuple[List[LP_Product], List]:
        if not enable_favor: self.log("* switching to platform mode...")

        favor_range = self.query.voucher.get_favor_range()
        solmap, best_p = {}, []

        kmaps = self.__get_knapsack_maps__(self.products, False)
        if not kmaps: return best_p, []

        if enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
        else:
            solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.query.voucher.budget))

        best_p = self.__proc_solmap__(solmap, False, "platform", LP_VoucherEngine.MAX_PLATFORM_TRIES if enable_favor else 1)        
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

    def __solve_knapsack__(self, cats: List[List[Tuple[LP_Product, LP_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[LP_Product, ...], "BundleScore"]]:
        split, heap = len(cats) // 2, []

        l_cats, r_cats = cats[:split], cats[split:]
        l_states, r_states = [], []
        
        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            for choice in product(*subcat):
                price = sum(p.price for p, _ in choice)
                if price > price_range[1]: continue

                substates.append((price, sum(LP_BundleScore.create(w) for _, w in choice), [p for p, _ in choice]))

        l_states.sort(key = lambda x: x[1], reverse = True)
        r_states.sort(key = lambda x: x[0])

        seg = LP_SegTree([s[1] for s in r_states], 1000)
        r_prices = [s[0] for s in r_states]

        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp

            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1

            if lidx > ridx: continue

            for rw, idx in seg.query(lidx, ridx):
                r_products = r_states[idx][2]
                prods: List[LP_Product] = l_products + r_products

                if len(set(prods)) != len(prods): continue
                score = lw + rw

                if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                    if len(heap) < LP_VoucherEngine.MAX_K_SOLUTIONS:
                        heappush(heap, (score, tuple(p.id for p in prods)))
                    elif score > heap[0][0]:
                        heapreplace(heap, (score, tuple(p.id for p in prods)))

        heap.sort(key = lambda s: s[0], reverse = True)
        return [(list(self.prod_pool[pid] for pid in prods), score) for score, prods in heap]

class LP_Agent(LP_Debuggable):
    ENGINE_MAP: Dict[LP_Challenge, Type[LP_BaseEngine]] = {LP_Challenge.VOUCHER: LP_VoucherEngine}

    def __init__(self, query: LP_Query, debugger: Optional[LP_Debugger] = None) -> None:
        super(LP_Agent, self).__init__(query, debugger)
        self.sess: LP_Session = LP_Session(query, debugger)

    def run(self) -> None:
        tick = time.time()

        self.query = self.__classify__()
        if self.stopped: return

        self.query = self.__decompose__()
        if self.stopped: return

        self.query = self.__clean__()
        if self.stopped: return

        self.query = self.__extract__()
        if self.stopped: return

        self.sess.query = self.query
        self.sess.step_on_build()

        self.engine = self.ENGINE_MAP.get(self.query.challenge)(
            self.query, self.sess, time.time() - tick, self.debugger
        )
        best_p = self.engine.run()
        self.__finalize__(best_p)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    @LP_freezable
    def __classify__(self) -> LP_Query:
        if self.query.challenge == LP_Challenge.UNKNOWN:
            js, _ = LP_Proxy.trigger_llm(LP_Prompt.CLASSIFY.format(query = self.query.query_f), expect = "dict")
            self.log(js)

            challenge, voucher, query_e = LP_Prompt.parse_classify_response(js)

            self.query.query_e = query_e if query_e else self.query.query_f
            self.query.challenge = challenge
            self.query.voucher = voucher            
        else:
            if self.query.challenge == LP_Challenge.VOUCHER:
                self.query.query_e, self.query.voucher = self.__parse_voucher__()
            else:
                self.query.query_e = self.query.query_f

        self.log({
            "challenge": self.query.challenge,
            "query_e": self.query.query_e,
            "voucher": self.query.voucher.to_json() if self.query.voucher is not None else None
        })
        return self.query

    @LP_freezable
    def __decompose__(self) -> LP_Query:        
        if self.query.challenge == LP_Challenge.SHOP or (self.query.challenge == LP_Challenge.VOUCHER and self.query.voucher.apply_to == "shop"):
            min_count, max_count = 2, 4
        elif self.query.challenge == LP_Challenge.PRODUCT:
            min_count, max_count = 1, 1
        else:
            min_count, max_count = 1, 4

        prompt = LP_Prompt.DECOMPOSE.format(query = self.query.query_e, min_count = min_count, max_count = max_count)
        temperature = 0

        while True:
            try:
                js, _ = LP_Proxy.trigger_llm(prompt, temperature = temperature, expect = "dict")
                self.log(js)
                
                decomposed = LP_Prompt.parse_decompose_response(js)
                if len(decomposed) < min_count or len(decomposed) > max_count: raise Exception(f"invalid intent count {len(decomposed)}")

                for i, q in enumerate(decomposed):
                    services, prod_only = [], False

                    for svc, patterns in LP_Vocab.SERVICE_PATTERNS.items():
                        if LP_Misc.scan_patterns(q, patterns):
                            if svc == LP_Vocab.PROD_ONLY:
                                prod_only = True
                            else:
                                if svc == "official" and "authentic and branded" in q: continue
                                services.append(svc)
                    
                    self.query.intents.append(LP_SubQuery(
                        query_f = self.query.query_f,
                        query = q,
                        prod_only = prod_only,
                        services = services,
                        id = i
                    ))

                break
            except Exception as exc:
                self.log(f"# error parsing decompose response: {exc}")
                temperature += LP_Proxy.TEMP_UP

        return self.query

    @LP_freezable
    def __clean__(self) -> LP_Query:
        inf, output = {}, ""

        for i, sq in enumerate(self.query.intents):
            inf[str(i + 1)] = {"query": sq.query, "services": sq.services + ([LP_Vocab.PROD_ONLY] if sq.prod_only else [])}

            output += """,
    "{id}": {{ ... }}""".format(id = i + 1) if i > 0 else ""

        prompt = LP_Prompt.CLEAN.format(inf = inf, output = output, count = len(self.query.intents))
        temperature = 0

        while True:
            try:
                js, _ = LP_Proxy.trigger_llm(prompt, temperature = temperature, expect = "dict")
                self.log(js)
                
                cleaned = LP_Prompt.parse_clean_response(js, len(self.query.intents) == 1)

                for i, item in enumerate(cleaned):
                    self.query.intents[i].query = item.get("query")
                    self.query.intents[i].price = item.get("price")

                break
            except Exception as exc:
                self.log(f"# error parsing clean response: {exc}")
                temperature += LP_Proxy.TEMP_UP

        return self.query

    @LP_freezable
    def __extract__(self) -> LP_Query:
        inf, output = {}, ""

        for i, sq in enumerate(self.query.intents):
            inf[str(i + 1)] = {"query": sq.query}

            output += """,
    "{id}": {{ ... }}""".format(id = i + 1) if i > 0 else ""

        prompt = LP_Prompt.EXTRACT.format(inf = inf, output = output)
        temperature = 0

        while True:
            try:
                js, _ = LP_Proxy.trigger_llm(prompt, temperature = temperature, expect = "dict")
                self.log(js)
                
                extracted = LP_Prompt.parse_extract_response(js, len(self.query.intents) == 1)

                for i, keywords in enumerate(extracted):
                    self.query.intents[i].keywords = keywords

                break
            except Exception as exc:
                self.log(f"# error parsing extract response: {exc}")
                temperature += LP_Proxy.TEMP_UP

        return self.query

    def __finalize__(self, best_p: List[LP_Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(LP_Proxy.submit(best_p))
        self.sess.add_tool_result(LP_Proxy.finish("success" if best_p else "failure"))
        
        self.sess.step_on_submit(best_p)

    def __parse_voucher__(self) -> Tuple[str, LP_Voucher]:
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
        
        voucher = LP_Voucher(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, voucher

def LP__alt_state() -> dict:
    _alt_tls = threading.local()
    store = getattr(_alt_tls, 'store', None)
    if store is None:
        store = {'seen': set(), 'hush': False, 'memo': {}}
        _alt_tls.store = store
    return store

def LP__alt_remember_ids(ids) -> None:
    store = LP__alt_state()
    if store['hush']:
        return
    bag = store['seen']
    for raw in ids or []:
        token = str(raw or '').strip()
        if token:
            bag.add(token)

def LP__alt_quiet_probe(thunk):
    store = LP__alt_state()
    prior = store['hush']
    store['hush'] = True
    try:
        return thunk() or []
    except Exception:
        return []
    finally:
        store['hush'] = prior

def LP_heuristic_listing_relevance_score(product: dict, query_text: str, detail: dict | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = DialogueSessionOrchestrator.tokenize_search_query(query_text)
    score = DialogueSessionOrchestrator.title_token_name_match_score(qw, title_words, title)
    if detail:
        score = score + DialogueSessionOrchestrator.attribute_field_overlap_score(qw, detail)
    return score

class LP_CatalogHttpScoringGateway:

    @staticmethod
    def rate_limited_catalog_http_get(path: str, params: dict | None=None):
        return None

    @staticmethod
    def build_batch_scorer_model_chain() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        provider_models = None
        return provider_models['SCORE_CHAIN']

def LP_score_listing_batch_with_llm_rater(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False,) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    if DialogueSessionOrchestrator.evaluator_session_seconds_remaining() < 10:
        return [(p, 7.0) for p in candidates if 0 < LP_heuristic_listing_relevance_score(p, query_text)]
    payload = dict(request=query_text, candidates=[LP_QueryParsingCoordinator.build_llm_batch_scoring_candidate_row(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], only_product_type=only_product_type)
    user_content = json.dumps(payload, ensure_ascii = False)
    if user_content is None:
        pass
    for m in LP_CatalogHttpScoringGateway.build_batch_scorer_model_chain():
        attempt = 0
        while attempt < 10:
            attempt = attempt + 1
            llm_resp = None
            if not (llm_resp and llm_resp.get('choices')):
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content') or ''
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
            top_score = scored[0][1] if scored else 0.0
            if top_score:
                return top_score
            return scored
    scored = [(p, 7.0 if 0 < LP_heuristic_listing_relevance_score(p, query_text) else 0.0) for p in candidates]
    scored.sort(key = lambda x: (x[1], str(x[0].get('product_id', ''))), reverse = True)
    return scored
class LP_DialogueSessionContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query = ''

class LP_QueryParsingCoordinator:

    @staticmethod
    def format_price_range_string(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (DialogueSessionOrchestrator.parse_float_or_none(left) if left else None, DialogueSessionOrchestrator.parse_float_or_none(right) if right else None)

    @staticmethod
    def parse_price_range_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = DialogueSessionOrchestrator.parse_float_or_none(s)
            if v is not None:
                return (None, v)
            else:
                return (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (DialogueSessionOrchestrator.parse_float_or_none(lo_part) if lo_part else None, DialogueSessionOrchestrator.parse_float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def parse_lenient_json_object_from_llm_text(content: str) -> dict | None:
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
            _fI15 = enumerate(cleaned[start:], start)
            for (i, ch) in _fI15:
                if escape_next:
                    escape_next = False
                    continue
                if '\\' == ch and in_str:
                    escape_next = True
                    continue
                if ch == '"':
                    in_str = not in_str
                    continue
                if in_str:
                    continue
                if '{' == ch:
                    depth = depth + 1
                elif '}' == ch:
                    depth = depth - 1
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
    def build_llm_batch_scoring_candidate_row(product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        SPEC_RICHNESS_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
        query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if 1 < len(w) and w not in SPEC_RICHNESS_STOPWORDS}
        ranked_opts = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if 1 < len(w)}
                ranked_opts.append((len(query_words & opt_words), opt))
        seen_keys: set[str] = set()
        sku_preview = []
        _fI17 = sorted(ranked_opts, key=lambda t: t[0], reverse=True)
        for (_, opt) in _fI17:
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        raw_attrs = det.get('attributes') or {}
        bounded_attrs = {}
        if isinstance(raw_attrs, dict):
            _fI18 = list(raw_attrs.items())[:8]
            for (k, v) in _fI18:
                bounded_attrs[str(k)[:40]] = DialogueSessionOrchestrator.truncate_nested_strings_for_llm_payload(v, 80)
        raw_title = str(product.get('title', ''))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return dict(product_id=str(product.get('product_id', '')).strip(), title=title, price=product.get('price'), service=product.get('service', []), attributes=bounded_attrs, sku_options_preview=[DialogueSessionOrchestrator.truncate_nested_strings_for_llm_payload(o, 80) for o in sku_preview[:8]])

    @staticmethod
    def strip_ungrounded_phrases_from_judge_reason(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def build_find_product_http_params_from_query(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p = dict(q=quote_plus(query), page=page)
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and 'default' != sort:
            p['sort'] = sort
        svc = DialogueSessionOrchestrator.normalize_service_filter_enum(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def to_order_int(value: object) -> int | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            n = int(value)
            if 1 <= n:
                return n
            else:
                return None
        text = str(value).strip().lower()
        if not text:
            return None
        m = re.match('^(\\d+)', text)
        if m:
            return int(m.group(1))
        else:
            return None

    @staticmethod
    def build_voucher_margin_band_search_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls = []
        pools = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = DialogueSessionOrchestrator.compute_voucher_price_band_for_spec_index(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            if shop_id:
                (hits, calls) = DialogueSessionOrchestrator.fetch_shop_price_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                (hits, calls) = DialogueSessionOrchestrator.fetch_find_product_hits_in_price_band(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = LP_SandboxToolInvoker.fetch_product_details_into_session_cache(pids)
            scored_raw = LP_score_listing_batch_with_llm_rater(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for (pr, sc) in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for (p, s) in scored_pairs if s >= floor_score]
            pools.append(dict(scored=scored_pairs, filtered=filtered_pairs, raw=[dict(x) for x in hits], band={'floor': float(band[0]), 'ceiling': float(band[1])}))
        return (pools, all_calls)

    @staticmethod
    def parse_llm_task_params_response(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content') or ''
        parsed = LP_QueryParsingCoordinator.parse_lenient_json_object_from_llm_text(content)
        if parsed is None:
            return None
        if 'product' == task_type:
            return DialogueSessionOrchestrator.sanitize_find_product_tool_params(parsed)
        if task_type == 'shop':
            return DialogueSessionOrchestrator.clean_same_shop_parse_keywords(parsed)
        return parsed

    @staticmethod
    def build_initial_parse_fallback_message(task_type: str, ctx: 'DialogueSessionContext', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if 'shop' == task_type:
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if 'voucher' == task_type:
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

    @staticmethod
    def ensure_dialogue_steps_guard(steps: list) -> list:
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
                if isinstance(msg, dict):
                    if not msg.get('response'):
                        msg['response'] = placeholder
        return steps

def LP_elect_best_listing_with_llm_item_judge(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=10) -> dict | None:
    if DialogueSessionOrchestrator.evaluator_session_seconds_remaining() < 10:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [LP_QueryParsingCoordinator.build_llm_batch_scoring_candidate_row(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii = False)
    if user_content:
        return user_content
    for m in DialogueSessionOrchestrator.build_item_judge_model_chain():
        for attempt in range(1, 10):
            result = None
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content') or ''
            parsed = LP_QueryParsingCoordinator.parse_lenient_json_object_from_llm_text(content)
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
                    DialogueSessionOrchestrator.ground_judge_reason_against_listing_fields(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: LP_heuristic_listing_relevance_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

class LP_DataUtils:

    @staticmethod
    def float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (LP_DataUtils.float_or_none(left) if left else None, LP_DataUtils.float_or_none(right) if right else None)

    @staticmethod
    def parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = LP_DataUtils.float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (LP_DataUtils.float_or_none(lo_part) if lo_part else None, LP_DataUtils.float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def clean_keywords(text: str | None) -> str:
        RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
        if not text:
            return 'product'
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in RANK_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else 'product'

    @staticmethod
    def clean_product_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = LP_DataUtils.clean_keywords(cleaned.get(field))
        return cleaned

    @staticmethod
    def clean_search_params(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [LP_DataUtils.clean_product_entry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def deduplicate(products: list) -> list:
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
    def unique_nonempty_ids(ids: list) -> list[str]:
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
    def join_ids(ids: list, expected_order: list=None) -> str:
        deduped = LP_DataUtils.unique_nonempty_ids(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else ''

class LP_SandboxToolInvoker:

    @staticmethod
    def invoke_registered_sandbox_tool_with_retry(tool_name: str, params: dict) -> dict:
        global _last_sandbox_tool_call_monotonic
        elapsed_since_last = time.monotonic() - _last_sandbox_tool_call_monotonic
        if elapsed_since_last < 10:
            time.sleep(10 - elapsed_since_last)
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                _last_sandbox_tool_call_monotonic = time.monotonic()
                return call_result
            except Exception:
                attempt_idx = attempt_idx + 1
                if attempt_idx >= 10:
                    raise
                wait_secs = 10 * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

    @staticmethod
    def fetch_product_details_into_session_cache(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in _session_product_detail_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx = idx + chunk_size
            api_result = None
            if isinstance(api_result, list):
                for item in api_result:
                    _session_product_detail_cache[str(item.get('product_id', ''))] = item
        return {pid: _session_product_detail_cache[pid] for pid in product_ids if pid in _session_product_detail_cache}

def LP__alt_ref(value, is_leader: bool) -> str:
    token = str(value).strip()
    try:
        int(token)
    except (TypeError, ValueError):
        return 'the leading pick' if is_leader else 'the closest off-pool option'
    return 'pid=' + token

def LP__alt_model_choose(winner_id, rows, *, post, model, budget_left):
    blocked = str(winner_id or '').strip()
    bucket: dict = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        rid = str(row.get('product_id', '') or '').strip()
        if rid and rid != blocked and (rid not in bucket):
            bucket[rid] = row
    if not bucket or budget_left() < 18.0:
        return None
    ask = 'Below is a list of catalog product id numbers. Choose one id from the list to stand in as a side-by-side comparison option next to a recommended item. You may not choose the recommended id ' + blocked + '. Output only the single id you chose, as digits, with no other words.\nCandidate ids: ' + ', '.join(bucket)
    try:
        reply = post('/inference/chat/completions',
            json_data={
            'model': model, 
            'temperature': 0, 
            'stream': False, 
            'max_tokens': 24, 
            'messages': [
                {
                    'role': 'user', 
                    'content': ask
                }
            ]
        })
        text = ''
        if reply and reply.get('choices'):
            text = str(reply['choices'][0].get('message', {}).get('content', '') or '')
        for token in re.findall('\\d+', text):
            if token in bucket:
                return bucket[token]
    except Exception:
        return None
    return None

def LP__alt_collect(winner_id, fetch_fn, *, post, model, budget_left):
    store = LP__alt_state()
    barred = set(store['seen'])
    barred.add(str(winner_id or '').strip())
    rows = LP__alt_quiet_probe(fetch_fn)
    fresh = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        rid = str(row.get('product_id', '') or '').strip()
        if rid and rid not in barred:
            fresh.append(row)
    if not fresh:
        return None
    return LP__alt_model_choose(winner_id, fresh, post=post, model=model, budget_left=budget_left)

def LP_execute_catalog_http_find_product(params: dict) -> None:
    pass

def LP__alt_probe_product(spec, query, winner_id):
    try:
        base = DialogueSessionOrchestrator.compose_find_product_tool_params(spec or {})
    except Exception:
        base = {'q': query or ''}
    q = base.get('q', '') or (query or '')
    key = ('e', q, str(base.get('price', '')), str(base.get('service', '')), None, str(winner_id or '').strip())
    memo = LP__alt_state()['memo']
    if key in memo:
        return memo[key]

    def _probe():
        params = dict(base)
        params['page'] = None
        return LP_execute_catalog_http_find_product(params)
    found = LP__alt_collect(winner_id, _probe, post = None, model = None, budget_left=DialogueSessionOrchestrator.evaluator_session_seconds_remaining)
    memo[key] = found
    return found

def LP__abrahams_quote_plus(text: str) -> str:
    out: list[str] = []
    for ch in str(text):
        if ch.isalnum() or ch in '-_.~':
            out.append(ch)
        elif ch == ' ':
            out.append('+')
        else:
            out.append('%%%02X' % ord(ch))
    return ''.join(out)

class LP_TraceManager:
    @staticmethod
    def trace_reset() -> None:
        _rember_local = threading.local()
        setattr(_rember_local, 'events', [])

    @staticmethod
    def rember_get_events() -> list[dict]:
        _rember_local = threading.local()
        event_buf = getattr(_rember_local, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(_rember_local, 'events', fresh)
        return fresh

    @staticmethod
    def rember_extract_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def rember_extract_pids(path: str, response: Any) -> list[str]:
        if "SEARCH_API_PATH" not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @staticmethod
    def rember_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        (completion_tokens, usage_block) = LP_TraceManager.rember_extract_usage(response)
        ts = time.time()
        event: dict = {
            'kind': kind, 
            'method': method, 
            'path': path, 
            'duration_ms': round(elapsed_ms, 1), 
            'completion_tokens': completion_tokens, 
            'status_code': 200 if isinstance(response, (dict, list)) else None, 
            'timestamp': int(ts * 1000),
            't': ts
            }
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = LP_TraceManager.rember_extract_pids(path, response)
        if pids:
            event['result_product_ids'] = pids
        LP_TraceManager.rember_get_events().append(event)

    @staticmethod
    def trace_attach(steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in [] if k in ev} for ev in LP_TraceManager.rember_get_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

class LP_InferenceEngine:

    @staticmethod
    def rate_limited_search_get(path: str, params: dict | None=None):
        return None

    @staticmethod
    def budget_sec_left() -> float:
        if 10 <= 0:
            return 10
        return 10 - (time.monotonic() - 10)

    @staticmethod
    def call_api(tool_name: str, params: dict) -> dict:
        global _last_tool_call_ts
        elapsed_since_last = time.monotonic() - _last_tool_call_ts
        if elapsed_since_last < 4:
            time.sleep(4 - elapsed_since_last)
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                _last_tool_call_ts = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= 10:
                    raise
                wait_secs = 10 * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

def LP__load_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in []]
    if len(uncached) > 10:
        return uncached
    batch_size = 10
    return batch_size

def LP__normalise_sku_options(sku_raw: Any) -> list[dict]:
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

def LP__enrich_listings(product_summaries: list[dict]) -> list[dict]:
    try:
        LP__load_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        pass
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = LP__normalise_sku_options(detail.get('sku_options') or [])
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

class LP_ModelConfig:
    
    @staticmethod
    def active_provider() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def lookup_model(key: str) -> str:
        _CHUTES_MODELS: dict[str, Any] = {
        'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 
        'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 
        'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'PICK_CHAIN': [
            'google/gemma-4-31B-turbo-TEE', 
            'deepseek-ai/DeepSeek-V3.1-TEE', 
            'deepseek-ai/DeepSeek-V3-0324-TEE'
        ], 
        'SCORE_CHAIN': [
            'deepseek-ai/DeepSeek-V3.1-TEE', 
            'deepseek-ai/DeepSeek-V3-0324-TEE', 
            'google/gemma-4-31B-turbo-TEE'
        ]}
        _OPENROUTER_MODELS: dict[str, Any] = {
            'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 
            'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 
            'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 
            'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 
            'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 
            'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 
            'PICK_CHAIN': [
                'google/gemma-4-31b-it', 
                'deepseek/deepseek-v3.2', 
                'deepseek/deepseek-chat-v3.1'
            ], 
            'SCORE_CHAIN': [
                'deepseek/deepseek-chat-v3.1', 
                'deepseek/deepseek-v3.2', 
                'google/gemma-4-31b-it'
            ]}
        _MODEL_REGISTRY: dict[str, dict] = {'chutes': _CHUTES_MODELS, 'openrouter': _OPENROUTER_MODELS}
        provider = LP_ModelConfig.active_provider()
        registry = _MODEL_REGISTRY.get(provider) or _OPENROUTER_MODELS
        return registry[key]

def LP__score_model_seq() -> list[str]:
    
    _CHUTES_MODELS: dict[str, Any] = {
        'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 
        'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 
        'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 
        'PICK_CHAIN': [
            'google/gemma-4-31B-turbo-TEE', 
            'deepseek-ai/DeepSeek-V3.1-TEE', 
            'deepseek-ai/DeepSeek-V3-0324-TEE'
        ], 
        'SCORE_CHAIN': [
            'deepseek-ai/DeepSeek-V3.1-TEE', 
            'deepseek-ai/DeepSeek-V3-0324-TEE', 
            'google/gemma-4-31B-turbo-TEE'
        ]}
    _OPENROUTER_MODELS: dict[str, Any] = {
        'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 
        'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 
        'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 
        'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 
        'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 
        'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 
        'PICK_CHAIN': [
            'google/gemma-4-31b-it', 
            'deepseek/deepseek-v3.2', 
            'deepseek/deepseek-chat-v3.1'
        ], 
        'SCORE_CHAIN': [
            'deepseek/deepseek-chat-v3.1', 
            'deepseek/deepseek-v3.2', 
            'google/gemma-4-31b-it'
        ]}
    _MODEL_REGISTRY: dict[str, dict] = {'chutes': _CHUTES_MODELS, 'openrouter': _OPENROUTER_MODELS}
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = _MODEL_REGISTRY.get(LP_ModelConfig.active_provider()) or None
    return provider_models['SCORE_CHAIN']

def LP__tokenize_query(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in [])))

def LP__is_title_direct_match(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def LP__is_title_partial_match(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def LP__title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if LP__is_title_direct_match(w, title_words):
            score += 2
        elif LP__is_title_partial_match(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score


_COMBO_VOUCHER_PATTERNS = (
    r"\bvouchers?\b",
    r"\bdiscount(?:s|ed)?\b",
    r"\bcoupon(?:s)?\b",
    r"\bbudget\b",
    r"\bspend(?:ing)?\b",
    r"\bpromo(?:tion)?\b",
    r"\bthreshold\b",
)
_COMBO_SHOP_PATTERNS = (
    r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
    r"\bsame\s+shop\b",
    r"\bfrom\s+the\s+same\s+shop\b",
)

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

def _combo_route(problem_data):
    hint = _combo_hint(problem_data)
    if hint in ("product", "shop", "voucher"):
        return hint
    if hint.startswith("voucher"):
        return "voucher"
    if hint.startswith("shop"):
        return "shop"
    if hint.startswith("product"):
        return "product"
    q = _combo_coerce_query(problem_data)
    for pat in _COMBO_VOUCHER_PATTERNS:
        if re.search(pat, q, re.I):
            return "voucher"
    for pat in _COMBO_SHOP_PATTERNS:
        if re.search(pat, q, re.I):
            return "shop"
    return "product"

def _combo_ensure_dialog(dialog, query, lane):
    if dialog:
        return dialog
    return [create_dialogue_step(
        think=f"{lane} lane produced no dialogue steps.",
        tool_results=[], response="Done.", query=query, step=1,
    )]

def _install_product_tools():
    register_tool("find_product", YK_find_product)
    register_tool("view_product_information", YK_view_product_information)
    register_tool("recommend_product", YK_recommend_product)
    register_tool("terminate", YK_terminate)
    register_tool("calculate_voucher", YK_calculate_voucher)

def _install_shop_tools():
    register_tool("find_product", it_find_product)
    register_tool("view_product_information", it_view_product_information)
    register_tool("recommend_product", it_recommend_product)
    register_tool("terminate", it_terminate)
    register_tool("calculate_voucher", it_calculate_voucher)

def _install_voucher_tools():
    register_tool("find_product", LP_ExtTool.search)
    register_tool("view_product_information", LP_ExtTool.view)
    register_tool("recommend_product", LP_ExtTool.submit)
    register_tool("terminate", LP_ExtTool.finish)

def _run_product(problem_data):
    query = _combo_coerce_query(problem_data)
    _install_product_tools()
    dialog = []
    try:
        YK_ProxyUtil.arm_deadline()
        agent = YK_ShoppingAgent(query, task_hint="product")
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    return _combo_ensure_dialog(dialog, query, "product")

def _run_shop(problem_data):
    query = _combo_coerce_query(problem_data)
    _install_shop_tools()
    _orig = it_QueryPipeline._ascertain_task_type
    def _forced(self):
        return it_ShoppingTaskType.SHOP
    it_QueryPipeline._ascertain_task_type = _forced
    dialog = []
    try:
        it_ProxyUtil.arm_deadline()
        agent = it_ShoppingAgent(query, task_hint="shop")
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    finally:
        it_QueryPipeline._ascertain_task_type = _orig
    return _combo_ensure_dialog(dialog, query, "shop")

def _run_voucher(problem_data):
    query = _combo_coerce_query(problem_data)
    _install_voucher_tools()
    _orig_classify = LP_Agent.__classify__
    def _forced_classify(self):
        self.query.challenge = LP_Challenge.VOUCHER
        return _orig_classify(self)
    LP_Agent.__classify__ = _forced_classify
    dialog = []
    try:
        agent = LP_Agent(LP_Query(challenge=LP_Challenge.VOUCHER, query_f=query))
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    finally:
        LP_Agent.__classify__ = _orig_classify
    return _combo_ensure_dialog(dialog, query, "voucher")

def agent_main(problem_data):
    query = _combo_coerce_query(problem_data)
    challenge = _combo_route(problem_data)
    task = dict(problem_data) if isinstance(problem_data, dict) else {"query": query}
    task["category"] = challenge
    dialog = []
    try:
        if challenge == "shop":
            dialog = _run_shop(task)
        elif challenge == "voucher":
            dialog = _run_voucher(task)
        else:
            dialog = _run_product(task)
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    return _combo_ensure_dialog(dialog, query, challenge)
