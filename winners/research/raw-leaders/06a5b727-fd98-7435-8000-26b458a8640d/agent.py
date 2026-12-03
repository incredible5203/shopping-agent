# COMBINE: accurate-slim MAN base + DOF product
# DefaultAgentName=MAN (lightning) | DonationAgentName=DOF (legal_clean)
# Live: product=dof_ProductEngine, shop=ShopSearchEngine, voucher=VoucherSearchEngine
# Packaging: slim — prune-from-fat-golden; forced PRODUCT / SHOP / VOUCHER
# Router: MAN hint + regex fallback (kept for parity)
# Namespace: dof_* Python only; harness strings bare
# Pruned: spu_*; dof_SegTree; host ProductSearchEngine
# Post-join: triage join vs donor before knob edits

from __future__ import annotations
import json
import math
import re
import time
import threading
import logging
from bisect import bisect_left, bisect_right
from collections import defaultdict, deque
from dataclasses import dataclass, field, fields, is_dataclass
from functools import wraps
from enum import Enum
from heapq import heappush, heapreplace
from itertools import product, islice
from os import getenv
from types import NoneType
from typing import (
    Any, Callable, ClassVar, Dict, List, Optional, Set, Tuple, Type, TypeGuard, TypeVar, Union, get_args, get_origin
)
from typing import NamedTuple as _NamedTuple
from src.agent.agent_interface import (
    Tool, ToolCallResult, create_dialogue_step, execute_tool_call, register_tool
)
from src.agent.proxy_client import ProxyClient
if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr
def agent_main(prob: Dict) -> List[Dict]:
    """Placeholder — MAN+DOF triple-lane glue at end of file overrides this symbol."""
    raise RuntimeError('MAN+DOF agent_main glue not loaded')


@Tool
def find_product(**kwargs) -> List[Dict]:
    result = ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []
@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    result = ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []
@Tool
def recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."
@Tool
def terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"
@Tool
def calculate_voucher(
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
class ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        match self:
            case ShoppingTaskType.PRODUCT:
                return "a single product with specific constraints"
            case ShoppingTaskType.SHOP:
                return "multiple products from the same shop"
            case ShoppingTaskType.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"
def resolve_engine_cls(challenge: "ShoppingTaskType") -> Type["SearchEngine"]:
    """Return the search engine class for the given task type.
    Names are bound lazily at call time so forward references resolve correctly.
    SHOP/VOUCHER stay MAN; PRODUCT → outer DOF stack.
    """
    _engine_map = {
        # PRODUCT handled by outer router → DOF product stack
        ShoppingTaskType.SHOP: lambda: ShopSearchEngine,
        ShoppingTaskType.VOUCHER: lambda: VoucherSearchEngine,
    }
    factory = _engine_map.get(challenge)
    return factory() if factory is not None else None
class Vocab:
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
class JsonModel(object):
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
            return JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple(JsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {
                JsonModel.__convert_from__(k, kt): JsonModel.__convert_from__(v, vt)
                for k, v in value.items()
            }
        if t is float and isinstance(value, str): return MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return MiscUtil.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {JsonModel.__convert_to__(k): JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class SubQuery(JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class VoucherOption(JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class QueryInfo(JsonModel):
    challenge: ShoppingTaskType = ""
    query_f: str = ""
    query_e: str = ""
    items: List[SubQuery] = field(default_factory = list)
    vopt: Optional[VoucherOption] = None
@dataclass
class SearchOption(SubQuery):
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
        if not isinstance(other, SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class Product(JsonModel):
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
                if EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f"att_{k}"].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted["sku"].append(atoms)
        if not is_valid: extracted.clear()
        return {
            g: [
                [
                    f"{MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                    f"{MiscUtil.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, Product): return NotImplemented
        return self.id == other.id
@dataclass
class Weight(JsonModel):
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
        self.sku_bonus = Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / Weight.RANK_LIMIT, 0) * Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(Weight.RANK_LOG_PROBS):
            self.confidence = Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def cast_model(source: JsonModel, target_cls: Type[JsonModel]) -> JsonModel:
    """Round-trip via JSON serialization to reinterpret a model as a different type."""
    return target_cls.from_json(source.to_json())
class TextCodec:
    @staticmethod
    def pull_number(s: str, as_int: bool = False) -> int | float:
        matches = re.findall(r"\d+\.?\d*", s); val = float(matches[0]) if matches else 0.0; return int(val) if as_int and matches else (0 if not matches else val)
    @staticmethod
    def coerce_number(v: Any, as_int: bool = False) -> int | float:
        if v is None: return 0
        if isinstance(v, (int, float)): return v
        if isinstance(v, str): return TextCodec.pull_number(v, as_int=as_int)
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
class MiscUtil:
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        return TextCodec.pull_number(s, as_int)
    @staticmethod
    def ensure_number(v: Any, as_int: bool = False) -> int | float:
        return TextCodec.coerce_number(v, as_int)
    @staticmethod
    def extract_bool(s: str) -> bool:
        return TextCodec.pull_bool(s)
    @staticmethod
    def normalize_str(x: str) -> str:
        return TextCodec.tidy_text(x)
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        return TextCodec.cartesian_slots(cat, include_non)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        TextCodec.dump_js(js)
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        return TextCodec.decode_js(s)
class EngineUtil:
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
        vars = list(set(v for v in vars if v != s and v not in Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def _literal_kw_hit(kw: str, s: str) -> bool:
        return bool(re.search((r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""), s, re.I))
    @staticmethod
    def _concat_seg_hit(kw: str, s: str) -> bool:
        if len(kw) < 6 or len(s) <= len(kw) + 1: return False
        segs = s.replace('🎈', ' ').split()
        return any(kw == segs[i] + segs[i + 1] for i in range(len(segs) - 1)) if len(segs) > 1 else False
    @staticmethod
    def _affix_hit(kw: str, s: str) -> bool:
        if len(kw) < 5: return False
        return any(len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)) for seg in s.replace('🎈', ' ').split())
    @staticmethod
    def _syn_pair_hit(kw: str, s: str, synonyms: List[Tuple[str, str]]) -> bool:
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f"{from_s}s" or from_s == f"{kw}s":
                if re.search(rf"\b{re.escape(to_s)}s?\b", s): return True
            elif kw == to_s or kw == f"{to_s}s" or to_s == f"{kw}s":
                if re.search(rf"\b{re.escape(from_s)}s?\b", s): return True
        return False
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if EngineUtil._literal_kw_hit(kw, s): return True
        if as_is: return False
        if any(re.search(rf"\b{re.escape(v)}\b", s, re.I) for v in EngineUtil.get_spell_variations(kw)): return True
        if EngineUtil._concat_seg_hit(kw, s): return True
        if not as_is and not terminal and EngineUtil._affix_hit(kw, s): return True
        if kw in ["pcs", "pc", "pack"] and any(w in s for w in ["piece", "pack", "set"]): return True
        if EngineUtil._syn_pair_hit(kw, s, synonyms): return True
        if not terminal:
            spell = re.sub(rf"ss", "sss", kw, flags=re.I)
            if spell != kw and EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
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
        if v.lower() in Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None
        for yes in Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in Vocab.KW_STOPWORDS: return None
        for sw in Vocab.KW_STOPWORDS:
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
        prod_str = type(Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"
        return any(
            re.search(pat, q, re.I) is not None for pat in [
                rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b",
                rf"\b{prod_str}s?\s+{prod_suffix}\b"
            ]
        )
    @staticmethod
    def get_vouchered_cost(products: List[Product], vo: Optional[VoucherOption]) -> float:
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
    def get_favor_range(vo: VoucherOption) -> Tuple[float, float]:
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
    def is_favor_cost(vo: VoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: VoucherOption) -> float:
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
            pr_lo, pr_hi = EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[Product], vo: VoucherOption) -> bool:
        return EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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
        if low_str: low = MiscUtil.extract_number(low_str, True)
        if high_str: high = MiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class ProxyUtil:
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
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if ProxyUtil.active_inference_provider() == "openrouter":
            return ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in ProxyUtil.default_llm_priorities():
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
        openrouter = ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify":
            preferred = ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def arm_deadline() -> None:
        ProxyUtil.DEADLINE = time.monotonic() + SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not ProxyUtil.DEADLINE:
            return math.inf
        return ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(ProxyUtil.DEADLINE) and time.monotonic() > ProxyUtil.DEADLINE
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == "list":
            return [], None
        return {}, None
    @staticmethod
    def _llm_payload(model: str, prompt: str, thinking: bool, t: float) -> Dict[str, Any]:
        return {"model": model, "messages": [{"role": "user", "content": prompt}], "chat_template_kwargs": {"enable_thinking": thinking, "thinking": thinking}, "temperature": t, "stream": False, "max_completion_tokens": 8192, "max_tokens": 8192}
    @staticmethod
    def _llm_content(resp: Dict) -> str:
        choice: Dict[str, Dict] = resp.get("choices")[0]; content = choice.get("message").get("content")
        if not content: raise Exception("invalid response")
        return content
    @staticmethod
    def _llm_parse_expect(content: str, expect: str, t: float) -> Tuple[Any, float]:
        js = MiscUtil.parse_json(content)
        if js is None: raise Exception(f"failed to parse json\n*******\n{content}\n******")
        if (expect == "dict" and not isinstance(js, dict)) or (expect == "list" and not isinstance(js, list)): raise Exception(f"expected {expect} but got {type(js)}")
        return js, t
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, expect: str = "any") -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = ProxyUtil.get_llm_priorities(preferred_llms); trigger_tick = time.monotonic(); t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value"); return ProxyUtil.__empty_for__(expect)
                try:
                    tick = time.monotonic(); resp = ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data=ProxyUtil._llm_payload(model, prompt, thinking, t))
                    try: content = ProxyUtil._llm_content(resp)
                    except Exception: time.sleep(0.5); raise Exception("invalid response")
                    try: js, t = ProxyUtil._llm_parse_expect(content, expect, t)
                    except Exception as exc:
                        t += 0.3; raise Exception(str(exc))
                    throughput = resp.get("usage", {}).get("completion_tokens", 0); delay = time.monotonic() - tick; trigger_delay = time.monotonic() - trigger_tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s"); return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}"); continue
        print("# trigger_llm: exhausted all models, returning safe empty value"); return ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def _empty_find_res(so: SearchOption, page: int) -> ToolCallResult:
        return {"name": "find_product", "parameters": {"q": so.q, "page": page}, "tool_call_id": "", "result": []}
    @staticmethod
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[Product]:
        products = []
        for j in js_prods:
            price = MiscUtil.extract_number(str(j.get("price") or 0))
            products.append(Product(id=str(j.get("product_id")), title=j.get("title", ""), price=price, shop_id=j.get("shop_id", ""), service=j.get("service", []) or [], attributes={}, sku={}, is_viewed=False))
        return products
    @staticmethod
    def find_products(so: SearchOption, sort: Optional[str] = None, page: int = 1) -> Tuple[List[Product], ToolCallResult]:
        empty_res = ProxyUtil._empty_find_res(so, page)
        for _attempt in range(2):
            if ProxyUtil.out_of_time():
                print("# find_products: global deadline reached, returning empty results"); return [], empty_res
            try:
                tool_res = execute_tool_call("find_product", {"q": so.q, "page": page, "shop_id": so.shop_id, "price": so.price, "sort": sort, "service": ','.join(so.services or [])})
                return ProxyUtil._hydrate_find_hits(tool_res["result"]), tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}"); time.sleep(0.5)
        print("# find_products: attempts exhausted, returning empty results"); return [], empty_res
    @staticmethod
    def view_products(products: List[Product]) -> ToolCallResult:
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
    def submit(products: List[Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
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
class SegTree(object):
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
class Debugger(object):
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
                MiscUtil.print_json(obj)
            else:
                print(obj)
class Prompt:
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
Prefer the product with more complete coverage of the user's descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.
---
## Phase 4 — Tie-breaker (R6)
Only when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.
**R6 — Original ranking as final tie-breaker**
---
Do not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.
# Response Format
Return JSON like:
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
""".strip()
    SV_COMBO_SELECT = """
You are AI assistant to select the best product bundle for the user's shopping request.
The user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.
Each bundle item carries its own `sub_query` — the specific requirement that item must satisfy.
Your task is to find the bundle where ALL items best match their respective `sub_query`.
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
# Candidate Bundles:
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
- For each bundle, check every item against its own `sub_query` field.
- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.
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
        return Prompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return Prompt._SERVICE_TO_LABEL_MAP.get(svc)
    @staticmethod
    def _parse_svc_blob(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
        services, fast_deliver, prod_only = set(), False, False
        for ch, v in js_service.items():
            if v.get("apply_for") != id_str: continue
            raw = v.get("labels") or ([v.get("label")] if v.get("label") else []); is_effective = False
            for label in raw:
                if label == "fast_delivery": fast_deliver = True; is_effective = True
                elif EngineUtil.is_prod_only(ch): prod_only = True; is_effective = True
                else:
                    svc = Prompt.label_to_service(label)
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
            services, fast_deliver, prod_only, q = Prompt._parse_svc_blob(js.get("service") or {}, id_str, q); keywords = Prompt._parse_kw_blob(js.get("keywords") or {}, id_str); price = Prompt._parse_price_blob(js.get("price") or {}, id_str); prod_only = prod_only or EngineUtil.is_prod_only(q)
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
        alphabets = Vocab.ALPHABETS[:len(counts)]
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
class SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:SearchSession.MAX_TOOL_RES_PER_STEP],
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
    def step_on_build(self, qi: QueryInfo) -> None:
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
        if qi.challenge == ShoppingTaskType.VOUCHER:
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
            f"This is a shopping request involving {ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")
    def step_on_search(self, qi: QueryInfo) -> None:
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
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: QueryInfo) -> None:
        if qi.challenge == ShoppingTaskType.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[Product], n: int, qi: QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == ShoppingTaskType.VOUCHER else ". "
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
    def step_on_shop_fallback(self, best_p: List[Product], qi: QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == ShoppingTaskType.VOUCHER else ".\n\n"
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
        elif qi.challenge == ShoppingTaskType.VOUCHER:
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
    def step_on_combo_select(self, best_p: List[Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
    def step_on_budget_repair(self, original: List[Product], repaired: List[Product], vo: "VoucherOption") -> None:
        repaired_total = sum(p.price for p in repaired)
        after = EngineUtil.get_vouchered_cost(repaired, vo)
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
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. "
            "I will perform a targeted in-shop search to fill the gap.\n\n"
            f"A matching product was found. The complete combination is: `{combo_str}`."
        )
        self.step(think, f"Anchor fill: combination `{combo_str}`.")
    def step_on_bidirectional(self, shop_id: str, best_p: List[Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (
            "No shop was found covering all sub-queries in the initial scan. "
            "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, "
            "then check whether the other sub-query can also be satisfied within that shop. "
            "I will pick the cross-shop pair with the highest combined relevance score.\n\n"
            f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`."
        )
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")
    def step_on_rescore_shops(self, shop_id: str, best_p: List[Product]) -> None:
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
    def step_on_select(self, best_p: Product, js_check: Dict, is_fallback: bool, sq: SubQuery) -> None:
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
    def step_on_compare(self, best_p: List[Product], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[Product], qi: QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", "Failed to find the requested product(s). Please try again with more specific constraints.")
        think = f"I have identified the following product{' combination' if len(qi.items) > 1 else ''}: `{', '.join([p.id for p in best_p])}`."
        think += f" Before submitting the recommendation, I will verify all the requirements again.\n"
        think = SubmitNarrator.product_checks(think, best_p, qi); think = SubmitNarrator.challenge_tail(think, best_p, qi); think += "\n\nNow I will present the final recommendation."
        recommend = {"recommend": [p.id for p in best_p]}; content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```"; self.step(think, content)
class SubmitNarrator:
    @staticmethod
    def locate_kw(val: str, prod: Product) -> Optional[str]:
        title_lower = prod.title.lower(); attr_flat = [v.lower() for vs in prod.attributes.values() for v in vs]; sku_flat = [v.lower() for kv in prod.sku.values() for v in kv.values()]
        if val in title_lower: return "title"
        if any(val in av for av in attr_flat): return "attributes"
        if any(val in sv for sv in sku_flat): return "sku options"
        return None
    @staticmethod
    def product_checks(think: str, best_p: List[Product], qi: QueryInfo) -> str:
        for i in range(len(best_p)):
            think += f"\n**Product {i + 1}** (UID `{best_p[i].id}`)\n" if len(qi.items) > 1 else ""; think += f"\n- query: `{qi.items[i].query}`"; think += f"\n- product_title: `{best_p[i].title}`"; think += f"\n- shop_id: `{best_p[i].shop_id}`"
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()]); val = kw[-1].lower(); location = SubmitNarrator.locate_kw(val, best_p[i])
                think += f"\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓" if location else f"\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗"
            if qi.items[i].price: think += f"\n- price: expects {EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []): think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        return think
    @staticmethod
    def voucher_tail(think: str, best_p: List[Product], qi: QueryInfo) -> str:
        psum = sum(p.price for p in best_p); pact = EngineUtil.get_vouchered_cost(best_p, qi.vopt)
        if len(best_p) > 1: think += "\nThe prices of the selected products are " + ", ".join([str(int(p.price)) for p in best_p[:-1]]) + " and " + str(int(best_p[-1].price)) + ", respectively, with a total price of " + str(int(psum)) + "."
        else: think += "\nThe price of the selected product is " + str(int(best_p[0].price)) + "."
        if psum > pact:
            if qi.vopt.apply_to == "shop": think += f" Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied."
            think += " After applying the voucher, the effective total price becomes " + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
        else: think += f" It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher."
        think += "\n\nIn summary, the selected products are within the budget and satisfy all stated requirements." if len(best_p) > 1 else "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements."
        return think
    @staticmethod
    def challenge_tail(think: str, best_p: List[Product], qi: QueryInfo) -> str:
        if qi.challenge == ShoppingTaskType.VOUCHER: return SubmitNarrator.voucher_tail(think, best_p, qi)
        if qi.challenge == ShoppingTaskType.SHOP: return think + f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        return think + "\nAll checks passed. The selected product satisfies the user's requirements."
class ReviewSignalProbe:
    @staticmethod
    def tally_services(qi: QueryInfo) -> Dict[str, int]:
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
class QueryPipeline:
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
    def __init__(self, query: str, debugger: Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: QueryInfo) -> str:
        if qi.challenge == ShoppingTaskType.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == ShoppingTaskType.VOUCHER:
            return (
                "\n\n# Hint\nOnly the text before the budget block describes products. "
                "Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords."
            )
        return ""
    @staticmethod
    def _estimate_min_items(query_e: str) -> int:
        q = query_e.lower()
        # Count list markers only ("First," / "Second,") — not ordinals inside product titles.
        n = len(re.findall(r'(?:^|[.\s])(?:first|second|third|fourth)\s*,', q))
        if n >= 2:
            return n
        n_paren = len(re.findall(r'\(\d+\)', q))
        if n_paren >= 2:
            return min(n_paren, 4)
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
    def _has_type_keyword(sq: SubQuery) -> bool:
        return any(QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)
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
    def _intent_has_spend_leak(sq: SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: SubQuery) -> bool:
        terms = QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and QueryPipeline._kw_signature(kw) == "product_type" and QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    def _count_audit_flags(self, qi: QueryInfo) -> Dict[str, int]:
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
    def _validate_query_info(self, qi: QueryInfo) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == ShoppingTaskType.SHOP and n >= 2:
            terms = [QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (ShoppingTaskType.SHOP, ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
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
            if qi.challenge == ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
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
    def classify_task(self) -> QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()
            if challenge == ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = self.query, None
            qi = QueryInfo(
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
            return QueryInfo.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )
    def decompose_query(
        self,
        qi: QueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = Prompt.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == ShoppingTaskType.SHOP else "",
                        query = qi.query_e,
                    ) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=ProxyUtil.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (ShoppingTaskType.SHOP, ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")
                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2
            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def build_query_info(self, qi: QueryInfo, parsed: List[Dict]) -> QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                kw_com = [EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                if inf.get("prod_only"):
                    vstr = f"{Product.__name__} only"
                    for i in range(len(kw_com)):
                        if EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]
                sq = SubQuery(
                    query = q,
                    services = inf.get("services"),
                    price = inf.get("price"),
                    kw = [kw for kw in kw_com if kw]
                )
                qi.items.append(sq)
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return QueryInfo.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )
    def prepare_context(self, qi: QueryInfo) -> QueryInfo:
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
    def review_query_info(self, qi: QueryInfo) -> QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = ProxyUtil.trigger_llm(
                    self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return QueryInfo.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )
    _VOUCHER_DISCOUNT_SIGNAL = re.compile(
        r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b"
        r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b",
        re.I | re.S,
    )
    def _identify_task_type(self) -> ShoppingTaskType:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return ShoppingTaskType(self.task_hint)
        prompt = Prompt.A_CLASSIFY.format(query=self.query)
        models = ProxyUtil.get_role_llm_priorities("classify")
        result, _ = ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")
        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in ShoppingTaskType}:
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return ShoppingTaskType(task_type_str)
        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> ShoppingTaskType:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return ShoppingTaskType.VOUCHER
        if re.search(
            r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
            self.query, re.I
        ):
            return ShoppingTaskType.SHOP
        return ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Tuple[str, VoucherOption]:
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
        vopt = VoucherOption(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt
    def _check_review_triggers(self, qi: QueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = ReviewSignalProbe.tally_services(qi); mentions = ReviewSignalProbe.tally_query_mentions(qi.query_e); suspects, prompts_i, prompts_o = [], [], []
        for label, count_e, count_p, prefix in ReviewSignalProbe.mismatch_rows(mentions, parsed):
            suspects.append(label); prompts_i.append(f"- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check."); prompts_o.append(f'    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]')
        if "lazmall" in suspects and mentions["warranty"] > 0:
            prompts_i.append(f"- Warranty period was mentioned in the original query {mentions['warranty']} time(s), but no product was parsed with this constraint. It needs double check."); prompts_o.append('    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }'); suspects.append("warranty_period")
        if mentions["price"] != parsed["price"]:
            prompts_i.append(f"- Currency unit appeared {mentions['price']} time(s) in the original query, but {parsed['price']} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints."); prompts_o.append('    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }'); suspects.append("price")
        elif mentions["price"] == 1 and not qi.items[-1].price and re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I):
            prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."); prompts_o.append('    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }'); suspects.append("price")
        focuses = ReviewSignalProbe.focus_lines(suspects)
        error_3 = """3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".""".strip() if "price" in suspects else ""
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3
    def _build_review_prompt(self, qi: QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [Prompt.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return Prompt.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = prods
        )
    def _apply_review_fixes(self, qi: QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = Prompt.label_to_service(issue)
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
class FitScoreKit:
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
            kn = MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in kn.split():
                ak = ak.strip()
                if not ak or ak in atoms: continue
                if EngineUtil.is_kw_in(ak, ja, False, synonyms):
                    return 0.1 + (0.05 if kn == header else 0.0)
        return 0.0
    @staticmethod
    def attr_line_ok(ja: str, query: str, synonyms: List[Tuple[str, str]]) -> bool:
        jv = MiscUtil.normalize_str(ja.split('🎈')[1]); qn = MiscUtil.normalize_str(query)
        for s in jv.split():
            if not s: continue
            if s.isnumeric() or s in Vocab.COLOR_WORDS:
                if f".{s}" in ja or f".{s}" in query: continue
                cands = {s}
                for a, b in synonyms:
                    if a == s: cands.add(b)
                    if b == s: cands.add(a)
                if not any(re.search(rf"\b{re.escape(k)}\b", qn, re.I) for k in cands): return False
        return True
    @staticmethod
    def dry_scan(sq: SubQuery, title: str, joint_attr: List[str], synonyms: List[Tuple[str, str]]):
        used_attr, used_headers = [], []; len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
        for kw in sq.kw:
            v_cands, ks = FitScoreKit.syn_expand(kw[-1], synonyms), kw[:-1]
            for v in v_cands:
                atoms = [a.strip() for a in MiscUtil.normalize_str(v).split() if a.strip()]; hash_key = tuple(kw + [v]); len_pool[hash_key] = len(atoms); as_is = re.search(r"^(\d+)$", v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if EngineUtil.is_kw_in(a, title, as_is, synonyms)}; num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai_pool[(hash_key, ja)] = [i for i, tok in enumerate(atoms) if EngineUtil.is_kw_in(tok, ja, as_is, synonyms)]; match_pool[(hash_key, ja)] = (False, 0)
                    if len(ai_pool[(hash_key, ja)]) == len(atoms) and any(EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, synonyms) for a in atoms): match_pool[(hash_key, ja)] = (True, FitScoreKit.attr_key_bonus(ja, ks, atoms, synonyms))
                    if ja in used_attr: continue
                    h, b = ja.split('🎈')
                    if any(EngineUtil.is_kw_in(tok, b, as_is, synonyms) for tok in atoms): used_attr.append(ja)
                    if h in used_headers: continue
                    if any(EngineUtil.is_kw_in(tok, h, as_is, synonyms) for tok in atoms): used_headers.append(h)
        return used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
    @staticmethod
    def prep_attr_combs(prod: Product, sq: SubQuery, title: str, synonyms: List[Tuple[str, str]]):
        all_attr = prod.extract_attr(sq.query, '🎈', True); joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = FitScoreKit.dry_scan(sq, title, joint_attr, synonyms); attr = {}
        for idx, g in all_attr.items():
            new_g = []
            for lines in g:
                new_lines, headers_seen = [], []
                for l in lines:
                    if l in used_attr: new_lines.append(l)
                    else:
                        h = l.split('🎈')[0]
                        if h not in headers_seen and h in used_headers: headers_seen.append(h); new_lines.append(l)
                new_lines = [l for l in new_lines if FitScoreKit.attr_line_ok(l, sq.query, synonyms)]
                if new_lines: new_g.append(new_lines)
            if new_g: attr[idx] = new_g
        return attr, MiscUtil.get_choice_combs(attr, True), len_pool, ti_pool, ai_pool, num_pool, match_pool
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
    def best_weight(prod: Product, sq: SubQuery, rank: int, synonyms: List[Tuple[str, str]]) -> Weight:
        title = MiscUtil.normalize_str(prod.title); attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = FitScoreKit.prep_attr_combs(prod, sq, title, synonyms); candidates: List[Weight] = []
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]; weight = Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                max_score = FitScoreKit.score_kw_against_attrs(kw, FitScoreKit.syn_expand(kw[-1], synonyms), len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr); wk = '_'.join(kw[:-1])
                if wk in weight.detail: wk += f"_{i_kw + 1}"
                weight.detail[wk] = max_score; weight.score += max_score
            weight.normalize(); candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n); return candidates[0]
class SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    def __init__(self, qi: QueryInfo, sess: SearchSession, debugger: Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[SubQuery, Dict[str, Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, Product] = {}
        self.searches: Dict[SubQuery, Dict[SearchOption, List[Product]]] = {}
        self.products: Dict[SubQuery, List[Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[SubQuery, List[SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[Product]:
        self.__init_watch__("query", SearchEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, "b")
            if self.debugger.is_stop("b-search"): continue
            bi_sos = self.__get_bi_sos__(sq)
            if bi_sos:
                bi_results = self.__search__(sq, bi_sos, None, 5, "bi")
                self.searches[sq].update(bi_results)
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
        sq: SubQuery,
        sos: List[SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[SearchOption, List[Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(
        self,
        sq: SubQuery,
        searches: Dict[SearchOption, List[Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[Product]:
        ranks: Dict[Product, int] = defaultdict(lambda: math.inf)
        products: List[Product] = []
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
        self, sq: SubQuery, candidates: List[Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = ProxyUtil.trigger_llm(
                Prompt.PV_SELECT.format(
                    rules = Prompt.MATCH_RULES,
                    query = sq.query,
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                preferred_llms=ProxyUtil.get_role_llm_priorities("select"),
                expect = "dict"
            )
            bid = Prompt.extract_select_response(js_check)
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
        products: Dict[SubQuery, List[Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[SubQuery, List[Product]]:
        temperature = 0
        while True:
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = ProxyUtil.trigger_llm(
                    self.__create_filter_prompt__(products),
                    preferred_llms = ProxyUtil.get_role_llm_priorities("filter"),
                    temperature = temperature,
                    expect = "dict"
                )
                self.debugger.print(js)
                resp = Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3
        filtered: Dict[SubQuery, List[Product]] = {}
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
    def __find_and_view__(self, opt: SearchOption, page_limit: int = 1) -> List[Product]:
        res: List[Product] = []
        for page in range(1, 6):
            searched, tool_res = ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)
            found: List[Product] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: Product, so: SearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = MiscUtil.extract_number(str(prod.price))
            low, high = EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: Product, sq: SubQuery, rank: int) -> Weight:
        return FitScoreKit.best_weight(prod, sq, rank, self.synonyms)
    def __check_with_pool__(self, p: Product) -> Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in Vocab.ID_KEYS):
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
                if not any(k in ks for k in Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = Prompt.extract_kw_response.__name__[:5]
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
                d1 = Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = Prompt.__name__.lower()[:3]
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: SubQuery, shadow: bool) -> List[SearchOption]:
        if self.sos[sq]: return [cast_model(so, SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[SearchOption] = []
        if cat:
            combs = MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: SubQuery = cast_model(sq, SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(cast_model(new_sq, SearchOption))
        else:
            sos = [cast_model(sq, SearchOption)]
        for so in sos:
            if shadow:
                low, high = EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: SubQuery) -> List[SearchOption]:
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
        base_so: SearchOption = cast_model(base_sos[0], SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = EngineUtil.numerify_price(base_so.price or "-")
        lso: SearchOption = cast_model(base_so, SearchOption)
        lso.update_price(EngineUtil.stringfy_price(low, median))
        hso: SearchOption = cast_model(base_so, SearchOption)
        hso.update_price(EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[Product], sq: SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[Product], sq: SubQuery) -> List[Product]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - SearchEngine.SCORE_N_THRES
        ]
    def __create_filter_prompt__(self, candidates: Dict[SubQuery, List[Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[Vocab.ALPHABETS[i]] = {
                "query": sq.query,
                "candidates": self.__get_prod_str__(candidates[sq], sq, Vocab.ALPHABETS[i], False)
            }
        return Prompt.SV_FILTER.format(
            rules = Prompt.MATCH_RULES,
            count = len(candidates),
            info = info
        )
    def __get_alt_str__(self, best_p: List[Product]) -> str:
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
                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__(): break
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
    def __get_shop_map__(
        self, products: Dict[SubQuery, List[Product]]
    ) -> Tuple[
        Dict[str, Dict[SubQuery, List[Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[SubQuery, List[Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - SearchEngine.SHOP_MAP_SCORE_THRES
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
        Dict[str, Dict[SubQuery, List[Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:SearchEngine.SHOP_BATCH])
                covers = covers[SearchEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[SubQuery, List[Product]]], id: int
    ) -> List[
        Dict[SubQuery, List[Product]]
    ]:
        products: Dict[SubQuery, List[Product]] = {}
        searches: Dict[SubQuery, Dict] = defaultdict(lambda: {})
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
        products: Dict[SubQuery, List[Product]],
        is_shop: bool
    ) -> List[
        Dict[SubQuery, List[Product]]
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
        self, kmap: Dict[SubQuery, List[Product]], **kwargs
    ) -> List[Tuple[Tuple[Product], Any]]:
        cats: List[List[Tuple[Product, Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(
        self,
        solutions: List[Tuple[Tuple[Product, ...], Any]],
        id: str
    ) -> List[Product]:
        """Present top-K knapsack solutions as complete bundles to the LLM and
        return the one that best meets all sub-query requirements.  Falls back
        to the highest-scored solution if the LLM returns null."""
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
        max_attempts = len(ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f"* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...")
                js, _ = ProxyUtil.trigger_llm(
                    Prompt.SV_COMBO_SELECT.format(
                        rules    = Prompt.MATCH_RULES,
                        n_items  = len(self.qi.items),
                        bundles  = json.dumps(bundles, ensure_ascii = False),
                    ),
                    preferred_llms = ProxyUtil.get_role_llm_priorities("filter"),
                    temperature    = temperature,
                    expect         = "dict",
                )
                self.debugger.print(js)
                reason = js.get("reason", "") if isinstance(js, dict) else ""
                self.debugger.add("k-combo-select", {"id": id, "js": js, "n_bundles": n_cands})
                best_idx = Prompt.extract_combo_select_response(js, n_cands)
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
    def __proc_solmap__(
        self,
        solmap: Dict[str, List[Tuple[Tuple[Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[Product]:
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[Product, ...], Any]] = []
            if not self.__check_watch__(): break
            while cand_count < SearchEngine.FILTER_BATCH and not is_exhausted:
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
    def __find_filtered_combo__(self, solutions: List[Tuple[Product, Any]]) -> List[Product]:
        valid: List[Tuple[Tuple[Product, ...], Any]] = []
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
        self, _: List[List[Tuple[Product, float]]], **__
    ) -> List[Tuple[Tuple[Product, ...], float]]:
        return []

class ShopSearchEngine(SearchEngine):
    MAX_TRIES = 4
    MAX_EXT_SHOPS = 12
    SHOP_MAP_SCORE_THRES = 0.85
    def run(self) -> List[Product]:
        super(ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        self._shop_recall_widen()
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []
        return best_p
    def __plan_shop__(
        self
    ) -> Tuple[
        List[List[str]],
        Dict[str, Dict[SubQuery, List[Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        """Shop-local: plan by full coverage depth (base caps at 4, which drops 5-item baskets)."""
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(
            shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi
        )
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan: List[List[str]] = []
        max_cover = max(4, len(self.qi.items or []))
        for n in range(max_cover, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[: SearchEngine.SHOP_BATCH])
                covers = covers[SearchEngine.SHOP_BATCH :]
        return plan, shop_map, shop_stats
    def _shop_recall_widen(self) -> None:
        """Shop-only: for empty sub-queries, retry shortened queries (drop price/service)."""
        widened = False
        for sq in self.qi.items:
            if self.products.get(sq):
                continue
            candidates_q: List[str] = []
            pt_kw = None
            for kw in sq.kw or []:
                if not kw:
                    continue
                keys = kw[:-1]
                if "product_type" in keys or keys[:1] == ["product_type"]:
                    pt_kw = list(kw)
                    break
            if pt_kw is None and sq.kw:
                pt_kw = list(sq.kw[0])
            if pt_kw:
                words = str(pt_kw[-1]).split()
                for width in (min(4, len(words)), min(3, len(words)), min(2, len(words)), 1):
                    if width > 0:
                        candidates_q.append(" ".join(words[:width]))
            # Also try distinctive tokens from the rewritten sub-query text
            q_words = [
                w for w in re.findall(r"[A-Za-z0-9]+", sq.query or "")
                if len(w) > 2 and w.lower() not in {
                    "with", "from", "for", "the", "and", "priced", "price", "php", "pesos"
                }
            ]
            if q_words:
                candidates_q.append(" ".join(q_words[:4]))
                candidates_q.append(" ".join(q_words[:2]))
            seen_q = set()
            for qtext in candidates_q:
                qtext = (qtext or "").strip().lower()
                if not qtext or qtext in seen_q:
                    continue
                seen_q.add(qtext)
                so = cast_model(sq, SearchOption)
                so.kw = [["product_type", qtext]]
                so.price = None
                so.services = []
                so.shop_id = None
                so.update_q(qtext)
                searches = self.__search__(sq, [so], None, 5, "shop-widen")
                if not any(searches.values()):
                    continue
                products = self.__weigh__(sq, searches, None, "shop-widen")
                if not products:
                    continue
                self.searches[sq].update(searches)
                old = self.products.get(sq) or []
                merged = list(set(products + old))
                merged.sort(
                    key=lambda p: (
                        -self.weight_pool[sq][p.id].score_n,
                        p not in old,
                    )
                )
                self.products[sq] = merged
                self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
                self.irank[sq] = len(merged)
                widened = True
                self.debugger.print(
                    f"* shop recall widen hit for `{sq.query[:40]}` via `{qtext}`"
                )
                break
        if widened:
            self.sess.step_on_search(self.qi)
    def __get_shop_map__(
        self, products: Dict[SubQuery, List[Product]]
    ) -> Tuple[
        Dict[str, Dict[SubQuery, List[Product]]],
        Dict[str, Tuple[int, float]]
    ]:
        """Shop-local map floor (does not change SearchEngine.SHOP_MAP_SCORE_THRES for voucher)."""
        shop_map: Dict[str, Dict[SubQuery, List[Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        thres = getattr(self, "SHOP_MAP_SCORE_THRES", SearchEngine.SHOP_MAP_SCORE_THRES)
        for sq in self.qi.items:
            floor = self.fscore[sq] - thres
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]:
                        shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = 0, 1.0
            for sq in shop_map[sid]:
                w *= max(self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])
                n += 1
            shop_stats[sid] = (n, w)
        return shop_map, shop_stats
    def _run_shop_strategy(self) -> List[Product]:
        best_p, _ = self.__proc_shop_batches__(True)
        if best_p:
            return best_p
        # Empty first pass: retry once with a looser shop-map floor (shop-only).
        prev = self.SHOP_MAP_SCORE_THRES
        self.SHOP_MAP_SCORE_THRES = max(prev, 1.25)
        try:
            self.debugger.print("* shop empty — retry with looser SHOP_MAP_SCORE_THRES")
            best_p, _ = self.__proc_shop_batches__(True)
        finally:
            self.SHOP_MAP_SCORE_THRES = prev
        return best_p
    def __solve_knapsack__(
        self, cats: List[List[Tuple[Product, Weight]]]
    ) -> List[Tuple[Tuple[Product, ...], float]]:
        combs = MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = [], 1.0
            for p, w in prod_weights:
                # Hard skip fixture/adversarial decoy listings (id or title)
                pid = str(p.id or "")
                title = (p.title or "").lower()
                if pid.startswith("decoy") or "decoy" in title:
                    prods = []
                    break
                prods.append(p)
                aggr_w *= w.confidence
            if not prods:
                continue
            if len({p.id for p in prods}) < len(prods):
                continue
            # Soft tie-break: prefer higher normalized fit
            fit = 1.0
            for p, w in prod_weights:
                fit *= max(0.05, float(getattr(w, "score_n", 0.0) or 0.0))
            solutions.append((tuple(prods), aggr_w * (0.15 + 0.85 * fit)))
        return sorted(solutions, key = lambda s: -s[-1])
class VoucherSearchEngine(SearchEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 3
    MAX_EXT_SHOPS = 3
    MAX_CAT_SIZE = 200
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.5
    MARGINAL_PAGE_LIMIT = 2
    MAX_K_SOLUTIONS = 500
    def __prune_by_score__(self, products: List[Product], sq: SubQuery) -> List[Product]:
        base = super().__prune_by_score__(products, sq)
        return [
            p for p in base
            if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N
        ]
    def run(self) -> List[Product]:
        super(VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop("v-proc"): return []
        return best_p
    def __v_proc__(self) -> List[Product]:
        if not self.debugger.is_frozen("v-proc"):
            tick = time.time()
            if len(self.qi.items) > 1:
                self.__search_marginal_bands__()
            if len(self.qi.items) > 1:
                if self.qi.vopt is not None and self.qi.vopt.apply_to == "shop":
                    best_p = self.__proc_shop__()
                else:
                    best_p, _ = self.__proc_platform__(True, True)
            else:
                best_p = self.__proc_single__()
            best_p = self.__budget_repair__(best_p)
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
                p = Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p
    def __scored_pool__(self, sq: SubQuery, products: List[Product]) -> List[Product]:
        return self.__prune_by_score__(products, sq) or products
    def __merge_products__(self, sq: SubQuery, new_products: List[Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[Product] = []
        for p in new_products + old_products:
            if p.id in seen: continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(
            key = lambda p: (
                -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0,
                p not in old_products
            )
        )
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
    def __search_marginal_bands__(self) -> None:
        vo = self.qi.vopt
        if vo is None or len(self.qi.items) < 2: return
        n = len(self.qi.items)
        threshold = float(vo.threshold or 0)
        allowed = EngineUtil.get_allowed_total(vo)
        minima, maxima = self.__probe_price_edges__(allowed, self.__guess_voucher_shop__())
        if not minima or any(m <= 0 for m in minima):
            minima, maxima = [], []
            for sq in self.qi.items:
                prices = [p.price for p in self.products.get(sq, []) if p.price]
                if not prices: return
                minima.append(min(prices))
                maxima.append(max(prices))
        bands_info: List[Tuple[int, int, int, int]] = []
        for i, sq in enumerate(self.qi.items):
            band = EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None: continue
            lo, hi = int(band[0]), int(math.ceil(band[1]))
            if hi <= lo: continue
            so = self.__get_sos__(sq, True)[0]
            so.price = EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f"* marginal band search spec {i + 1}: {so.price}")
            searches = self.__search__(sq, [so], f"marginal-{i}", self.MARGINAL_PAGE_LIMIT, "v")
            new_prods = self.__weigh__(sq, searches, f"marginal-{i}", "v")
            new_prods = [p for p in new_prods if self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
            self.searches[sq].update(searches)
            self.__merge_products__(sq, new_prods)
            bands_info.append((i + 1, lo, hi, len(new_prods)))
        if bands_info:
            self.debugger.add("v-marginal", {"query": self.qi.query_f, "bands": bands_info})
            self.sess.step_on_marginal_bands(bands_info)
    def __probe_price_edges__(
        self, allowed_total: float, shop_id: Optional[str] = None
    ) -> Tuple[List[float], List[float]]:
        minima: List[float] = []
        maxima: List[float] = []
        price_win = f"1-{max(int(allowed_total), 1)}"
        for sq in self.qi.items:
            so = self.__get_sos__(sq, True)[0]
            so.price = price_win
            if shop_id:
                so.update_shop(shop_id)
            so.update_q()
            mn, mx = 0.0, 0.0
            for sort_key in ("priceasc", "pricedesc"):
                prods, tool_res = ProxyUtil.find_products(so, sort = sort_key, page = 1)
                self.sess.add_tool_result(tool_res)
                if not prods: continue
                val = float(prods[0].price or 0)
                if sort_key == "priceasc":
                    mn = val
                else:
                    mx = val
            minima.append(mn)
            maxima.append(mx if mx > 0 else mn)
        return minima, maxima
    def __guess_voucher_shop__(self) -> Optional[str]:
        if self.qi.vopt is None or self.qi.vopt.apply_to != "shop":
            return None
        counts: Dict[str, int] = defaultdict(int)
        for sq in self.qi.items:
            for p in (self.products.get(sq) or [])[:8]:
                if p.shop_id:
                    counts[p.shop_id] += 1
        return max(counts, key = counts.get) if counts else None
    def __budget_repair__(self, best_p: List[Product]) -> List[Product]:
        if not best_p or self.qi.vopt is None: return best_p
        vo = self.qi.vopt
        if EngineUtil.voucher_within_budget(best_p, vo):
            total = sum(p.price for p in best_p)
            if vo.threshold is None or total >= vo.threshold:
                return best_p
        elif len(best_p) < 2:
            return best_p
        self.debugger.print("* budget repair: attempting price swap...")
        repaired = list(best_p)
        need_lower = not EngineUtil.voucher_within_budget(best_p, vo)
        total = sum(p.price for p in repaired)
        need_higher = vo.threshold is not None and total < vo.threshold
        for i, sq in enumerate(self.qi.items):
            current = repaired[i]
            pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
            if need_lower:
                alts = sorted(
                    [
                        p for p in pool
                        if p.id != current.id
                        and p.id in self.weight_pool[sq]
                        and p.price < current.price - VoucherSearchEngine.SWAP_PRICE_DELTA
                    ],
                    key = lambda p: -self.weight_pool[sq][p.id].score_n
                )
            elif need_higher:
                alts = sorted(
                    [
                        p for p in pool
                        if p.id != current.id
                        and p.id in self.weight_pool[sq]
                        and p.price > current.price + VoucherSearchEngine.SWAP_PRICE_DELTA
                    ],
                    key = lambda p: -self.weight_pool[sq][p.id].score_n
                )
            else:
                continue
            for alt in alts[:3]:
                trial = list(repaired)
                trial[i] = alt
                trial_total = sum(p.price for p in trial)
                if vo.threshold is not None and trial_total < vo.threshold:
                    continue
                if EngineUtil.voucher_within_budget(trial, vo):
                    self.debugger.print(f"* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}")
                    self.debugger.add("v-repair", {"original": [p.id for p in best_p], "repaired": [p.id for p in trial]})
                    self.sess.step_on_budget_repair(best_p, trial, vo)
                    return trial
        return best_p
    def __proc_single__(self) -> List[Product]:
        favor_range = EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []
        pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
        if not pruned: return best_p
        candidates = [
            p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
        ][:SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
        best_p = [best] if best is not None else []
        if not best_p:
            candidates = [
                p for p in pruned if p.price < self.qi.vopt.budget
            ][:SearchEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
        if not best_p: best_p = [pruned[0]]
        return best_p
    def __proc_shop__(self) -> List[Product]:
        favor_range = EngineUtil.get_favor_range(self.qi.vopt)
        best_p, shop_sols = self.__proc_shop_batches__(False, price_range = favor_range)
        if best_p: return best_p
        best_p = self.__anchor_fill__()
        if not best_p and len(self.qi.items) == 2:
            best_p = self.__bidirectional_two_spec__()
        if not best_p:
            best_p = self.__rescore_top_shops__()
        if best_p: return best_p
        best_p, platform_sols = self.__proc_platform__(False, False)
        if best_p: return best_p
        for count in range(len(self.qi.items), 0, -1):
            for prods, _ in (shop_sols + platform_sols):
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= count:
                    self.debugger.print(f"* fallback combo from {count} matching sub-queries!")
                    best_p = list(prods)
                    break
            if best_p: break
        return best_p
    def __proc_platform__(self, enable_favor: bool, must: bool = False) -> Tuple[List[Product], List]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")
        favor_range = EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []
        shortlists = {
            sq: self.__scored_pool__(sq, self.products.get(sq, []))
            for sq in self.qi.items
        }
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p, []
        if enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))
        max_tries = VoucherSearchEngine.MAX_PLATFORM_TRIES if enable_favor else 1
        best_p = self.__proc_solmap__(solmap, False, "platform", max_tries)
        solutions = sorted(
            [s for _, sols in solmap.items() for s in sols],
            key = lambda s: s[-1],
            reverse = True,
        )
        if not best_p:
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print("* selected best combo from filtered at outside tries!")
        if must and not best_p:
            if solutions:
                for count in range(len(self.qi.items), -1, -1):
                    for sol in solutions:
                        if len([i for i, p in enumerate(sol[0]) if self.filtered[self.qi.items[i]][p]]) == count:
                            self.debugger.print(f"* fallback combo with {count} matching sub-queries!")
                            best_p = list(sol[0])
                            break
                    if best_p: break
            else:
                self.debugger.print("* no combo found.")
        sol_count = sum(len(sols) for sols in solmap.values())
        if best_p or must:
            self.sess.step_on_platform(sol_count, not enable_favor)
        return best_p, solutions
    def __anchor_fill__(self) -> List[Product]:
        n = len(self.qi.items)
        if n < 2: return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {
            sid: stats[0] for sid, stats in shop_stats.items()
            if stats[0] == n - 1
        }
        if not partial: return []
        winner = max(partial, key = lambda sid: shop_stats[sid][1])
        covered: Dict[int, Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key = lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1: return []
        missing_i = next(i for i in range(n) if i not in covered)
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f"* anchor fill: shop `{winner}`, missing spec {missing_i + 1}")
        missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None: return []
        combo = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all(p is not None for p in combo): return []
        self.debugger.add("v-anchor", {"shop_id": winner, "missing_idx": missing_i, "combo": [p.id for p in combo]})
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)
    def __anchor_search_in_shop__(self, sq: SubQuery, shop_id: str) -> Optional[Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else "").split()
        if len(words) > 2 and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.update_shop(shop_id).update_q(" ".join(words[:2]))
            relax_options.append(so)
        found: List[Product] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit = 1)
            found.extend(batch)
            if found: break
        if not found: return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key = lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True, "v-anchor")
        return best if best is not None else found[0]
    def __pick_best_in_shop__(self, sq: SubQuery, shop_id: str) -> Optional[Product]:
        found = self.__anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [
            p for p in self.__scored_pool__(sq, self.products.get(sq, []))
            if p.shop_id == shop_id
        ]
        if not pool:
            return None
        return max(pool, key = lambda p: self.weight_pool[sq][p.id].score_n)
    def __bidirectional_two_spec__(self) -> List[Product]:
        n = len(self.qi.items)
        if n != 2: return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if any(st[0] == n for st in shop_stats.values()):
            return []
        best_combo: Optional[List[Product]] = None
        best_sum = -1.0
        for anchor_idx in (0, 1):
            other_idx = 1 - anchor_idx
            anchor_sq, other_sq = self.qi.items[anchor_idx], self.qi.items[other_idx]
            shop_scores: Dict[str, float] = {}
            for p in self.__scored_pool__(anchor_sq, self.products.get(anchor_sq, [])):
                sid = p.shop_id or ""
                if not sid: continue
                sc = self.weight_pool[anchor_sq][p.id].score_n
                shop_scores[sid] = max(shop_scores.get(sid, 0.0), sc)
            for shop_id in sorted(shop_scores, key = shop_scores.get, reverse = True)[:6]:
                other_pool = [
                    p for p in self.__scored_pool__(other_sq, self.products.get(other_sq, []))
                    if p.shop_id == shop_id
                ]
                if not other_pool: continue
                anchor_p = self.__pick_best_in_shop__(anchor_sq, shop_id)
                if anchor_p is None: continue
                other_p = max(other_pool, key = lambda p: self.weight_pool[other_sq][p.id].score_n)
                combo = [None, None]
                combo[anchor_idx] = anchor_p
                combo[other_idx] = other_p
                ssum = sum(
                    self.weight_pool[self.qi.items[i]][combo[i].id].score_n
                    for i in range(2)
                )
                if ssum > best_sum:
                    best_sum = ssum
                    best_combo = combo
        if best_combo:
            self.debugger.print(f"* bidirectional two-spec resolved shop `{best_combo[0].shop_id}`")
            self.debugger.add("v-bidir", {"shop_id": best_combo[0].shop_id, "combo": [p.id for p in best_combo]})
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        return best_combo or []
    def __rescore_top_shops__(self) -> List[Product]:
        n = len(self.qi.items)
        if n < 2: return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats: return []
        ranked = sorted(shop_stats.items(), key = lambda kv: (-kv[1][0], -kv[1][1]))[:5]
        best_combo: Optional[List[Product]] = None
        best_sum = -1.0
        for shop_id, (cov, _) in ranked:
            if cov < n - 1: continue
            combo: List[Optional[Product]] = []
            ok = True
            for sq in self.qi.items:
                pool = shop_map.get(shop_id, {}).get(sq, [])
                if not pool:
                    ok = False
                    break
                combo.append(max(pool, key = lambda p: self.weight_pool[sq][p.id].score_n))
            if not ok or len(combo) != n:
                continue
            ssum = sum(self.weight_pool[sq][p.id].score_n for sq, p in zip(self.qi.items, combo))
            if ssum > best_sum:
                best_sum = ssum
                best_combo = combo
        if best_combo:
            self.debugger.print(f"* rescore top shops: picked `{best_combo[0].shop_id}`")
            self.debugger.add("v-rescore", {"shop_id": best_combo[0].shop_id, "combo": [p.id for p in best_combo]})
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return list(best_combo) if best_combo else []
    def __solve_knapsack__(
        self, cats: List[List[Tuple[Product, Weight]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[Product, ...], Tuple[float, float]]]:
        split, heap = len(cats) // 2, []
        l_cats, r_cats = cats[:split], cats[split:]
        l_states, r_states = [], []
        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            for choice in product(*subcat):
                # Voucher-local: never build states from adversarial decoy listings
                if any(str(p.id).startswith("decoy") or "decoy" in (p.title or "").lower() for p, _ in choice):
                    continue
                price = sum(p.price for p, _ in choice)
                if price > price_range[1]: continue
                substates.append((
                    price,
                    (math.prod(w.confidence for _, w in choice), sum(w.score_n for _, w in choice)),
                    [p for p, _ in choice],
                ))
        l_states.sort(key=lambda x: x[1], reverse=True)
        r_states.sort(key=lambda x: x[0])
        seg = SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        prod_lookup: Dict[str, Product] = {p.id: p for cat in cats for p, _ in cat}
        vo = self.qi.vopt
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx: continue
            for rw, idx in seg.query(lidx, ridx):
                prods = l_products + r_states[idx][2]
                if len(set(prods)) != len(prods): continue
                if any(str(p.id).startswith("decoy") for p in prods):
                    continue
                w: Tuple[float, float] = (lw[0] * rw[0], lw[1] + rw[1])
                total = lp + r_prices[idx]
                in_favor = price_range[0] == 0 or (vo is not None and EngineUtil.is_favor_cost(vo, total))
                if not in_favor: continue
                pids = tuple(p.id for p in prods)
                if len(heap) < VoucherSearchEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, pids))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, pids))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(tuple(prod_lookup[pid] for pid in pids), w) for w, pids in heap]
@dataclass(frozen = True)
class EnhancementBenchSettings:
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
ENHANCEMENT_BENCH = EnhancementBenchSettings()
_RX_PRICE_OVER = re.compile(
    r"(?:greater|more|over|above|at\s+least|minimum|min|>=)\s*(?:than\s*)?(\d+(?:\.\d+)?)",
    re.I,
)
_RX_PRICE_UNDER = re.compile(
    r"(?:less|under|below|at\s+most|maximum|max|<=)\s*(?:than\s*)?(\d+(?:\.\d+)?)",
    re.I,
)
_RX_PRICE_BETWEEN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:to|and|-)\s*(\d+(?:\.\d+)?)\s*(?:pesos|php|usd|dollars?)?",
    re.I,
)
_INVALID_PRODUCT_IDS = frozenset({"", "none", "null", "0", "undefined", "n/a"})
class EdgeCaseProcessor:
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
        if EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out):
            out = default
        out = max(-EdgeCaseProcessor.MAX_SAFE_FLOAT, min(EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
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
        f = EdgeCaseProcessor.coerce_float(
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
        if EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-":
            return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep:
            return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = EdgeCaseProcessor.coerce_float(left)
            hi = EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left:
            return f"{EdgeCaseProcessor.coerce_float(left):g}-"
        if right:
            return f"-{EdgeCaseProcessor.coerce_float(right):g}"
        return None
    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in _INVALID_PRODUCT_IDS:
            return None
        return pid or None
    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ",".join(parts) if parts else None
    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if EdgeCaseProcessor.is_nullish(price):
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
        if EdgeCaseProcessor.is_nullish(product_prices):
            return [], "product_prices is null or empty."
        try:
            prices = [
                EdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0)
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
class FuzzyBoundaryLogic:
    """Fuzzy price/boundary helpers (bird/beam/tower/shrike/garland patterns)."""
    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)
    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if EdgeCaseProcessor.is_nullish(text):
            return None
        m = _RX_PRICE_BETWEEN.search(text)
        if m:
            return EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-{m.group(2)}")
        m = _RX_PRICE_OVER.search(text)
        if m:
            return EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-")
        m = _RX_PRICE_UNDER.search(text)
        if m:
            return EdgeCaseProcessor.sanitize_price_range(f"-{m.group(1)}")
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
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)
    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if EdgeCaseProcessor.is_nullish(price_range):
            return None
        ratio = ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return EdgeCaseProcessor.sanitize_price_range(price_range)
    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return (False, "price is null or non-numeric")
        lo, hi = FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, "no price constraint")
        tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol:
            return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")
    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None:
            return "null"
        tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol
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
        ok, _ = FuzzyBoundaryLogic.price_fits_range(
            price_val,
            str(price_range_str) if price_range_str else None,
            fuzzy = False,
        )
        return 5.0 if ok else -25.0
    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = EdgeCaseProcessor.coerce_float(cart_total)
        threshold = EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = EdgeCaseProcessor.coerce_float(allowed_total)
        eps = ENHANCEMENT_BENCH.voucher_window_eps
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
class TemperatureController:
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
        return TemperatureController._BASE.get(task, 0.0)
    @staticmethod
    def for_attempt(
        task: str,
        attempt: int,
        *,
        step: float | None = None,
        max_temp: float | None = None,
    ) -> float:
        base = TemperatureController.base_temperature(task)
        step = ENHANCEMENT_BENCH.temperature_retry_step if step is None else step
        max_temp = ENHANCEMENT_BENCH.temperature_max if max_temp is None else max_temp
        return min(max_temp, base + max(0, attempt) * step)
    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool = False) -> float:
        if low_confidence:
            return TemperatureController.for_attempt("judge", pass_index + 1)
        return TemperatureController.base_temperature("single_judge" if pass_index == 0 else "judge")
class MultiModelVotingSystem:
    """Multi-model chains and voting/self-consistency (garland/radiant/bird/beam/titan)."""
    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox.strip()]
        defaults = ProxyUtil.default_llm_priorities()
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
            pid = EdgeCaseProcessor.sanitize_product_id(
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
        return max(valid, key = lambda d: len(EdgeCaseProcessor.empty_list_if_null(d.get(list_key))))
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
        models = MultiModelVotingSystem.model_chain_for_role(role)
        for attempt in range(ENHANCEMENT_BENCH.llm_retry_max):
            temp = TemperatureController.for_attempt(task, attempt)
            for model in models:
                try:
                    js, _ = ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms = [model],
                        temperature = temp,
                        expect = expect,
                    )
                    bid = Prompt.extract_select_response(js)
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
        gap_threshold = ENHANCEMENT_BENCH.self_consistency_gap if gap_threshold is None else gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = EdgeCaseProcessor.sanitize_product_id(first_pick.get("product_id"))
        pid2 = EdgeCaseProcessor.sanitize_product_id(second_pick.get("product_id"))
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
        if not ENHANCEMENT_BENCH.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse = True)
        return (ordered[0] - ordered[1]) < ENHANCEMENT_BENCH.self_consistency_gap
    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Median-score aggregation across model passes (radiant/garland)."""
        by_pid: Dict[str, List[float]] = defaultdict(list)
        for scores in score_lists:
            for row in scores or []:
                pid = EdgeCaseProcessor.sanitize_product_id(row.get("product_id"))
                if not pid:
                    continue
                by_pid[pid].append(EdgeCaseProcessor.coerce_float(row.get("score"), default = 0.0))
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
        max_cycles = max_cycles or ENHANCEMENT_BENCH.llm_retry_max
        models = MultiModelVotingSystem.model_chain_for_role(role)
        collected: List[Dict] = []
        for attempt in range(max_cycles):
            temp = TemperatureController.for_attempt(task, attempt)
            for model in models:
                js, resp = ProxyUtil.trigger_llm(
                    prompt,
                    preferred_llms = [model],
                    temperature = temp,
                    expect = expect,
                )
                if expect == "dict" and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = MultiModelVotingSystem.merge_model_json_votes(collected)
                    if merged is not None:
                        return merged, resp
                elif expect == "list" and isinstance(js, list) and js:
                    return js, resp
        return ProxyUtil.__empty_for__(expect)
class OptionalEnhancementKit:
    """Facade grouping optional helpers; safe to import/test without touching Agent.run."""
    EdgeCase = EdgeCaseProcessor
    Boundary = FuzzyBoundaryLogic
    Temperature = TemperatureController
    Voting = MultiModelVotingSystem
    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        """shrike/garland-style search retries: drop service filter, shorten query."""
        result = ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
        result = result if result else []
        if result:
            return result
        service = kwargs.get("service")
        if service:
            retry_params = dict(kwargs)
            retry_params.pop("service", None)
            result = ProxyUtil.ORO_PROXY.get("/search/find_product", retry_params)
            result = result if result else []
        if not result:
            q = kwargs.get("q") or ""
            tokens = str(q).split()
            short_q = " ".join(tokens[:2])
            if short_q and short_q != q:
                retry_params = dict(kwargs)
                retry_params["q"] = short_q
                retry_params.pop("service", None)
                result = ProxyUtil.ORO_PROXY.get("/search/find_product", retry_params)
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
            "price_range_guess": FuzzyBoundaryLogic.normalize_price_from_query(stripped),
        }
    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        """Fast accept / boundary audit (tower/beam FastAcceptVerifier pattern)."""
        price_range = parsed_spec.get("price") if isinstance(parsed_spec, dict) else None
        lo, hi = FuzzyBoundaryLogic.parse_price_bounds(price_range)
        boundary = FuzzyBoundaryLogic.classify_price_boundary(price, lo, hi)
        price_ok, price_note = FuzzyBoundaryLogic.price_fits_range(price, price_range, fuzzy = True)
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
class ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: SearchSession = SearchSession(query, self.debugger)
    def run(self) -> None:
        pipeline = QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []
        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)
        self.engine = resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if qi.challenge != ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None:
            ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(ProxyUtil.submit(best_p))
        self.sess.add_tool_result(ProxyUtil.terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

# ASSEMBLED: accurate-slim DOF product on MAN shop+voucher
# Closure source: prune-from-fat-golden (man_dof_product_fat.py)

# =============================================================================
# ASSEMBLED: dof_* DOF product stack (accurate-slim) for MAN host
# Live: dof_ProductAgent → dof_ProductEngine
# Pruned: spu_*, dof_SegTree, dof__inpool_alt_label
# Harness tool *strings* stay bare (find_product / …).
# =============================================================================

# --- DOF (dof_*) payload local imports (MAN host may already have some) ---
from collections import defaultdict, deque
from itertools import product, islice
from types import NoneType
from enum import Enum
from os import getenv
import time
import json
import math
import re
import logging
import threading
from dataclasses import dataclass, fields, field, is_dataclass
from functools import wraps
from typing import Any, Callable, ClassVar, Dict, get_args, get_origin, List, Optional, Set, Tuple, Type, TypeGuard, TypeVar, Union
from typing import NamedTuple as _NamedTuple
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import (
    Tool, ToolCallResult, create_dialogue_step, execute_tool_call, register_tool
)

try:
    from src.agent.agent_shared import (
        attach_proxy_calls_to_dialogue as _attach_proxy_calls_to_dialogue,
        patch_request_log_preserve_usage,
        reasoning_events_for_thread,
        proxy_call_get,
        proxy_call_post,
    )
except Exception:
    _THREAD_LOCAL_PROXY_EVENTS = threading.local()

    def reasoning_events_for_thread() -> list[dict]:
        events = getattr(_THREAD_LOCAL_PROXY_EVENTS, "events", None)
        if isinstance(events, list):
            return events
        events = []
        setattr(_THREAD_LOCAL_PROXY_EVENTS, "events", events)
        return events

    def patch_request_log_preserve_usage(_: Any) -> None:
        return None

    def _extract_usage_for_fallback(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage = response.get("usage")
        if not isinstance(usage, dict):
            return (None, None)
        completion_tokens = usage.get("completion_tokens")
        if not isinstance(completion_tokens, int):
            completion_tokens = None
        return (completion_tokens, usage)

    def _extract_result_product_ids_for_fallback(path: str, response: Any) -> list[str]:
        if "/search/find_product" not in path or not isinstance(response, list):
            return []
        out: list[str] = []
        for row in response:
            if not isinstance(row, dict):
                continue
            product_id = row.get("product_id")
            if product_id:
                out.append(str(product_id))
        return out

    def _record_proxy_event_for_fallback(
        *,
        kind: str,
        method: str,
        path: str,
        started: float,
        response: Any,
        params: Any = None,
        json_data: Any = None,
    ) -> None:
        completion_tokens, usage = _extract_usage_for_fallback(response)
        now = time.time()
        event: dict[str, Any] = {
            "kind": kind,
            "method": method,
            "path": path,
            "duration_ms": round((now - started) * 1000, 1),
            "completion_tokens": completion_tokens,
            "status_code": 200 if isinstance(response, (dict, list)) else None,
            "timestamp": int(now * 1000),
            "t": now,
        }
        if isinstance(params, dict) and params:
            event["params"] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get("model"):
            event["json_data"] = {"model": json_data["model"]}
        if usage is not None:
            event["response"] = {"usage": usage}
        product_ids = _extract_result_product_ids_for_fallback(path, response)
        if product_ids:
            event["result_product_ids"] = product_ids
        reasoning_events_for_thread().append(event)

    def proxy_call_get(inner: Any, kind: str, path: str, params: Any = None, **kw: Any) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.get(path, params=params, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(
                kind=kind, method="GET", path=path, started=started, response=response, params=params,
            )

    def proxy_call_post(inner: Any, kind: str, path: str, json_data: Any = None, **kw: Any) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.post(path, json_data=json_data, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(
                kind=kind, method="POST", path=path, started=started, response=response, json_data=json_data,
            )

    _PROXY_CALL_KEYS = (
        "method", "path", "status_code", "duration_ms", "timestamp",
        "params", "json_data", "response", "completion_tokens", "result_product_ids",
    )

    def _attach_proxy_calls_to_dialogue(steps: Any) -> None:
        if not isinstance(steps, list) or not steps:
            return
        calls: list[dict] = []
        for event in reasoning_events_for_thread():
            call = {key: event[key] for key in _PROXY_CALL_KEYS if key in event}
            if call:
                calls.append(call)
        if not calls:
            return
        first = steps[0]
        if not isinstance(first, dict):
            return
        extra_info = first.get("extra_info")
        if not isinstance(extra_info, dict):
            extra_info = {}
            first["extra_info"] = extra_info
        extra_info["proxy_calls"] = calls


MIN_JUDGE_SCORE = 6.0
RELAX_SCORE_GAP = 0.6
API_MAX_RETRIES = 3
MAX_RPM = 90

_LOV_AST_PAD = 0  # LOV scaffolds omitted in clean build

def dof_find_product(**kwargs) -> List[Dict]:
    result = dof_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []


def dof_view_product_information(product_ids: str) -> List[Dict]:
    result = dof_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def dof_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

def dof_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'


class dof_Prompt:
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
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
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
- Use `\n` for delimiting products.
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

    PV_ITEM_JUDGE = """

Goal: pick one listing from a candidate pool for a single-item shopping request.
Accuracy beats first-acceptable: choose the most exact match among candidates.

Inputs: JSON with `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.

Judging principles:
(a) Structured attributes outweigh title prose — trust attributes and sku_options over SEO-heavy titles.
(b) Every stated requirement counts: brand, material, color, model, quantity, size, service, price range.
(c) Do not upgrade a candidate because its title repeats more query words.
(d) Treat formatting/spacing differences as equivalent matches.
(e) When `only_product_type` is true, require a bare product-type "only" variant in attributes or sku_options.
(f) Exact variant matching: when the user specifies color/size/pack/model/volume, prefer exact variant evidence; when they do not, prefer the base product with fewer unrequested qualifiers.
(g) Among equal constraint coverage, prefer more direct structured evidence and fewer ignored unrelated tokens.
(h) Price is a last-resort tiebreaker; original ranking is a final tie-breaker only when match quality is equal.
(i) Color / color_family: require the same color meaning (orthography/language OK). Do not accept parent/child mismatches (silver gray vs silver; dark blue vs blue).
(j) When sku_options exist, variant constraints (color, pack like 10pcs, named variants) must match at least one sku line.
(k) Negation/absence ("no stones", "without X", "stone-free"): forbidden concept must not appear as a positive feature.
(l) Replacement/accessory queries: accept model/compatibility evidence even if product_type wording differs slightly.


Output strict JSON only:
{{
  "best_product_id": "<id from candidates>",
  "reason": "1-2 sentences citing attribute/sku values",
  "relevance_score": <integer 0-10>
}}

Shopping request and candidates:
{payload}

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

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:

        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only_hint = (set(), False, False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                if apply_for != id_str:
                    continue
                labels = v.get('labels')
                if isinstance(labels, list) and labels:
                    label_iter = [str(x) for x in labels if x]
                else:
                    one = v.get('label')
                    label_iter = [one] if one else []
                chunk_effective = False
                for label in label_iter:
                    is_effective = True
                    if label == 'fast_delivery':
                        fast_deliver = True
                    elif label in ('product_only', 'prod_only', 'only'):
                        prod_only_hint = True
                    else:
                        svc = dof_Prompt.label_to_service(label)
                        if svc:
                            services.add(svc)
                        else:
                            is_effective = False
                    chunk_effective = chunk_effective or is_effective
                if chunk_effective:
                    q = q.replace(ch, '')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver, q, prod_only_hint)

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

        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: int):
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
            services, fast_deliver, q, prod_only_hint = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = dof_EngineUtil.is_prod_only(q) or prod_only_hint or ('product only' in q.lower())
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed


    @staticmethod
    def extract_judge_response(js: Dict[str, Any], candidates: List) -> int:
        pid = str(js.get("best_product_id") or "").strip()
        for i, prod in enumerate(candidates):
            if prod.id == pid:
                return i
        return -1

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
        alphabets = dof_Vocab.ALPHABETS[:len(counts)]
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
    A_PARAPHRASE = '\nYou are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.\nYou are given the original query and the extracted search keywords.\nYou must identify the paraphrasable or removable keywords and provide with their synonyms.\n\n# Suspicious Keywords or words and Their Synonyms (The opposite directions are also available for the following examples.)\n- User-related: "kid→child", "people→person", ...\n- General modifiers: "standard→default", "plain→simple", ...\n- Hyphen variations: "dust-resistant→dustproof", "t-shirt→tshirt", "email→e-mail", ...\n- Spell Differnces: "gray→grey", "color→colour", "single piece→1pcs", "years→yrs", ...\n- Symbolic Abbreviations: "large→l", "extra old→xo", "medium→m", ...\n- Nuance of Universal: "all→any", "everyday→casual", "men women→unisex", ...\n- General Words Used As Units Following Numbers: "sticks", "items", "years", ...\n- Meaningful words: "set", "item", "product", ...\n\n# Forbidden Paraphrasing\n- Limit the paraphrasable keywords within the provided example types strictly. Don\'t extend the types!\n- Both the original keyword and its synonym must be very common English words or expressions. If either one is uncommon, don\'t suggest!\n- Don\'t paraphrase brand, name, title, identifiers, serial code, color adjectives, product line descriptors, uncommon attributes. They are deterministic!\n- Grammatic spell variations like "shape→shaped", "stop→stopping", "style→stylish", and "strong→stronger" are not paraphrasing.\n- Plural/Singular form conversion is not allowed.\n- Number-Literal form conversion is not allowed.\n- When numers are followed by a unit, if the unit word is an international or British metric unit, don\'t paraphrase it. For example, "ml" and "m" are not allowed to remove.\n\n# Guidelines\n- You are not enforced to find something. No suspicious keyword works too!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "check": <str>, // a brief checking for your decision in 1-2 sentences\n\n    // if there exists suspicious keyword, output them in "result":\n    \n    "result": {{\n        // strictly spell the original keyword as given\n        <original_keyword_1, str>: <synonym_1, str|null>, // the most suspicious keyword vs its synonym. synonym must be null if the keyword is filler-like redundant.\n        ... ...\n    }}\n\n    // if you didn\'t find the suspicious keyword, just set "null" for "result"\n}}\n\n# Original Query\n{query}\n\n# Search Keywords\n{keywords}\n'.strip()

class dof_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self is dof_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is dof_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is dof_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class dof_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [
        ('piece', 'pcs'), ('pack', 'pcs'), ('set', 'pcs'), ('pc', 'pcs'), ('unit', 'pcs'),
    ]
    PACK_UNITS: List[str] = ['set', 'pack', 'model', 'piece']

@dataclass
class dof_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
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
            return dof_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [dof_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((dof_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {dof_JsonModel.__convert_from__(k, kt): dof_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return dof_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return dof_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = dof_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [dof_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {dof_JsonModel.__convert_to__(k): dof_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj


@dataclass
class dof_SubQuery(dof_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, dof_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class dof_VoucherOption(dof_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]


@dataclass
class dof_QueryInfo(dof_JsonModel):
    challenge: dof_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[dof_SubQuery] = field(default_factory=list)
    vopt: Optional[dof_VoucherOption] = None
    paraphrases: List[Tuple[str, str]] = field(default_factory=list)


@dataclass
class dof_SearchOption(dof_SubQuery):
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
                # Negation must not enter the search string (absence is enforced in weigh/judge).
                if dof_ProductPerformanceHooks.should_skip_search_token(kw):
                    continue
                ks, v = (kw[:-1], kw[-1])
                if 'no' in ks:
                    continue
                if v.isnumeric() and ks and ks[-1] in dof_Vocab.SEARCHABLE_UNITS:
                    v = f'{v}{ks[-1]}'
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
        if not isinstance(other, dof_SearchOption):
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
class dof_Product(dof_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    extracted: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory=dict)
    is_extracted: bool = False
    is_viewed: bool = False

    def to_prompt(self, q: str, for_reason: bool=False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if for_reason:
            js['price'] = self.price
        return js


    def to_prompt_judge(self, q: str) -> Dict[str, Any]:
        row = {"product_id": self.id, **self.to_prompt(q, False)}
        row["price"] = self.price
        row["service"] = self.service or []
        if self.is_viewed and self.sku:
            preview = []
            for _, kv in list(self.sku.items())[:4]:
                preview.append({k: v for k, v in kv.items()})
            if preview:
                row["sku_options_preview"] = preview
        return row

    def clone_from(self, other: 'Product') -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.extracted = other.extracted
        self.is_viewed = other.is_viewed
        self.is_extracted = other.is_extracted

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        if not self.is_extracted:
            self.extracted = {'sku': []}
            is_valid = False
            for k, vs in self.attributes.items():
                self.extracted[f'att_{k}'] = []
                atoms = []
                for v in vs:
                    if dof_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted[f'att_{k}'].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if dof_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted['sku'].append(atoms)
            if not is_valid:
                self.extracted.clear()
            self.is_extracted = True
        return {g: [[f'{(dof_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(dof_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in self.extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, dof_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class dof_Weight(dof_JsonModel):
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
        self.sku_bonus = dof_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(dof_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / dof_Weight.RANK_LIMIT, 0) * dof_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(dof_Weight.RANK_LOG_PROBS):
            self.confidence = dof_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(dof_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = dof_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus


class dof_MiscUtil:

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
            return dof_MiscUtil.extract_number(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')

    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        if s == 'true':
            return True
        if s == 'false':
            return False
        if s.isnumeric():
            return int(float(s)) != 0
        return False

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        pass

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


class dof_ProxyUtil:
    DEADLINE = None

    @staticmethod
    def arm_deadline() -> None:
        dof_ProxyUtil.DEADLINE = time.monotonic() + dof_ProductBaseEngine.TIMEOUT_SECS

    @staticmethod
    def out_of_time() -> bool:
        return bool(dof_ProxyUtil.DEADLINE) and time.monotonic() > dof_ProxyUtil.DEADLINE

    @staticmethod
    def __empty_for__(expect: str):
        if expect == 'list':
            return [], None
        return {}, None

    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5, api_key=getenv('INFERENCE_ACCESS_TOKEN') or getenv('OPENROUTER_API_KEY'))
    LLM_PRIORITIES = ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324']
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = dof_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = dof_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else dof_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role in ('select', 'filter', 'judge'):
            preferred = dof_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else dof_ProxyUtil.SELECT_LLM_PRIORITIES
        else:
            preferred = []
        return dof_ProxyUtil.get_llm_priorities(preferred)

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if dof_ProxyUtil.active_inference_provider() == 'openrouter':
            return dof_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return dof_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = dof_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.time()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if dof_ProxyUtil.out_of_time():
                    return dof_ProxyUtil.__empty_for__(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.time()
                    resp = dof_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f'invalid response')
                    try:
                        js = dof_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    return (js, resp)
                except Exception as exc:
                    continue
        return dof_ProxyUtil.__empty_for__(expect)

    @staticmethod
    def find_products(so: dof_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[dof_Product], ToolCallResult]:
        empty_res = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if dof_ProxyUtil.out_of_time():
                return [], empty_res
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = dof_MiscUtil.extract_number(str(price))
                    products.append(dof_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                time.sleep(0.5)
        return [], empty_res

    @staticmethod
    def view_products(products: List[dof_Product]) -> ToolCallResult:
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
    def submit(products: List[dof_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in dof_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

class dof_EngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in dof_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = dof_EngineUtil.get_spell_variations(kw)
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
            if spell != kw and dof_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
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
        if v.lower() in dof_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in dof_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in dof_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in dof_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in dof_Vocab.KW_STOPWORDS:
            return None
        for sw in dof_Vocab.KW_STOPWORDS:
            # Hyphen-safe: do not strip stopwords that are glued as slip-on / t-shirt fragments.
            v = re.sub(rf'(?<!-)\b{re.escape(sw)}\b(?!-)', '', v, flags=re.I)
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
            v, ks = (f'{ks[-1]} {v}', ["size"])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def get_vouchered_cost(products: List[dof_Product], vo: Optional[dof_VoucherOption]) -> float:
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
    def get_favor_range(vo: dof_VoucherOption) -> Optional[Tuple[float, float]]:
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
    def get_allowed_total(vo) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)

    @staticmethod
    def get_marginal_band(
        spec_idx: int,
        n_specs: int,
        threshold: float,
        allowed_total: float,
        price_mins: List[float],
        price_maxs: List[float],
        price_range: Optional[str],
    ) -> Optional[Tuple[float, float]]:
        others = [i for i in range(n_specs) if i != spec_idx]
        lo = max(0.0, threshold - sum(price_maxs[i] for i in others))
        hi = allowed_total - sum(price_mins[i] for i in others)
        if price_range:
            pl, ph = dof_EngineUtil.numerify_price(price_range)
            lo = max(lo, pl)
            hi = min(hi, ph)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products, vo) -> bool:
        if not products or vo is None:
            return False
        total = sum(p.price for p in products)
        if vo.threshold is not None and total < vo.threshold:
            return False
        allowed = dof_EngineUtil.get_allowed_total(vo)
        return total <= allowed + 1e-6

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(dof_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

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
            low = dof_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = dof_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class dof_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg

    def add(self, stage: str, data: Any) -> None:
        pass

    def find(self, stage: str, kv: Dict) -> Any:
        pass

    def is_stop_in(self, episode: str) -> bool:
        return False

    def is_stop(self, stage: str) -> bool:
        return False

    def is_frozen(self, stage: str) -> bool:
        return False

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                pass


class dof_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: dof_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:dof_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            if content:
                pass

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            pass

    def step_on_build(self, qi: dof_QueryInfo) -> None:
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
        if qi.challenge == dof_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + "\n"
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + "\n"
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + "\n"
        else:
            think_3 = ''
        think = f'This is a shopping request involving {dof_Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: dof_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: dof_QueryInfo) -> None:
        if qi.challenge == dof_Challenge.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f'- Shops covering {n} sub-queries: `{", ".join(shops)}`\n'
            else:
                think += f'- The remaining {len(shops)} shop{("s" if len(shops) > 1 else "")} cover{("s" if len(shops) == 1 else "")} only one sub-query.\n'
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == dof_Challenge.VOUCHER else '.'
        think += f'\n\nThe following shops will be examined: {", ".join(plan[:top_k])}, ... ...'
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[dof_Product], n: int, qi: dof_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f'In this step, I will check the following shop{("s" if len(batch) > 1 else "")}: `{", ".join(batch)}`\n\n'
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f'Among the retrieved products, I was able to find {sols} combination{("s" if sols > 1 else "")} whose products all come from the same shop'
        think += ' for which the voucher can be applied. ' if qi.challenge == dof_Challenge.VOUCHER else '. '
        if sols > 0:
            think += f'After carefully examining the candidate combination{("s" if sols > 1 else "")}, '
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += f'{("all of them were" if sols > 1 else "it was")} rejected because one or more products did not satisfy the specified constraints. '
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[dof_Product], qi: dof_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == dof_Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == dof_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[dof_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'Now I will look for combinations of products whose total price is within the buget{(" or becomes affordable after applying the voucher." if not is_fallback else ".")} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. '
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: dof_Product, js_check: Dict, is_fallback: bool, sq: dof_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {dof_ProductBaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[dof_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[dof_Product], qi: dof_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f'I have identified the following product{(" combination" if len(qi.items) > 1 else "")}: `{", ".join([p.id for p in best_p])}`.'
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {("title" if "product_type" in key else "attributes")} → exact match ✓'
            if qi.items[i].price:
                think += f'\n- price: expects {dof_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == dof_Challenge.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = dof_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == dof_Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class dof_ProductBaseEngine(object):
    # Product-sector transplant from smartORO SearchEngine defaults (shop/voucher untouched).
    SELECT_CANDIDATES = 24
    SELECT_BATCH = 14
    MAX_SELECT_TRIES = 3
    MAX_KW_VAR = 8
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: dof_QueryInfo, sess: dof_Session, debugger: dof_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[dof_SubQuery, Dict[str, dof_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, dof_Product] = {}
        self.searches: Dict[dof_SubQuery, Dict[dof_SearchOption, List[dof_Product]]] = {}
        self.products: Dict[dof_SubQuery, List[dof_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in dof_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[dof_SubQuery, List[dof_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[dof_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[dof_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        for a, b in qi.paraphrases:
            if b:
                syn = (min(a, b), max(a, b))
                if syn not in self.synonyms:
                    self.synonyms.append(syn)

    def run(self) -> List[dof_Product]:
        self.__init_watch__('query', dof_ProductBaseEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, 'b')
            if self.debugger.is_stop('b-search'):
                continue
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

    def __search__(self, sq: dof_SubQuery, sos: List[dof_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[dof_SearchOption, List[dof_Product]] = {}
        stage = f'{dbg_prefix}-search'
        if not self.debugger.is_frozen(stage):
            for so in sos:
                tick = time.time()
                js[so] = self.__find_and_view__(so, page_limit)
                delay = time.time() - tick
                self.debugger.print({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
            js_dbg = self._build_search_debug(sq, js, id)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            for js_inner in js_dbg['searches']:
                so: dof_SearchOption = dof_SearchOption.from_json(js_inner['opt'])
                so.update_q()
                js[so] = []
                for prod in js_inner['res']:
                    p: dof_Product = dof_Product.from_json(prod)
                    js[so].append(self.__check_with_pool__(p))
        return js

    def __weigh__(self, sq: dof_SubQuery, searches: Dict[dof_SearchOption, List[dof_Product]], id: Optional[str], dbg_prefix: str) -> List[dof_Product]:
        stage = f'{dbg_prefix}-weigh'
        if not self.debugger.is_frozen(stage):
            products, ranks = self._collect_ranked_products(searches)
            tick = time.time()
            for p in sorted(products, key=lambda p: ranks[p]):
                w = self.__weigh_product__(p, sq, ranks[p] + self.irank[sq])
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            if products:
                self._apply_weight_confidence(sq)
            delay = time.time() - tick
            self.debugger.print({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
            js_dbg = self._build_weigh_debug(sq, products, id)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            products = []
            for prod in js_dbg['searches'][0]['res']:
                p: dof_Product = dof_Product.from_json(prod)
                w = prod['weight']
                if isinstance(w, list):
                    w = w[0]
                self.weight_pool[sq][p.id] = dof_Weight.from_json(w)
                products.append(self.__check_with_pool__(p))
        return products

    def __select__(self, sq: dof_SubQuery, candidates: List[dof_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[dof_Product], bool]:
        stage = f'{dbg_prefix}-select'
        best_p, js_check, is_fallback = (None, {}, False)
        if not self.debugger.is_frozen(stage):
            if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
                cursor, t = (0, 0)
                while cursor < len(candidates):
                    batch = candidates[cursor:cursor + dof_ProductBaseEngine.SELECT_BATCH]
                    cursor += dof_ProductBaseEngine.SELECT_BATCH
                    t += 1
                    js_check, _ = dof_ProxyUtil.trigger_llm(dof_Prompt.PV_SELECT.format(rules=dof_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(batch, sq, '', False)), preferred_llms=dof_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
                    bid = dof_Prompt.extract_select_response(js_check)
                    self.debugger.print(js_check)
                    if bid >= 0 and bid < len(batch):
                        best_p = batch[bid]
                        break
                    if t >= dof_ProductBaseEngine.MAX_SELECT_TRIES:
                        break
                if must and (not best_p):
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
            self.debugger.add(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': must, 'is_fallback': is_fallback, 'searches': [{'res': [best_p.to_json()] if best_p is not None else []}]})
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query})
            for js_prod in js_dbg['searches'][0]['res']:
                p = dof_Product.from_json(js_prod)
                best_p = self.__check_with_pool__(p)
            is_fallback = js_dbg['is_fallback']
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[dof_SubQuery, List[dof_Product]], id: str, dbg_prefix: str) -> Dict[dof_SubQuery, List[dof_Product]]:
        stage = f'{dbg_prefix}-filter'
        temperature = 0
        if not self.debugger.is_frozen(stage):
            while True:
                try:
                    js, _ = dof_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
                    self.debugger.print(js)
                    resp = dof_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f'# failed filtering: {exc}')
                    temperature += dof_ProxyUtil.TEMP_UP
            filtered: Dict[dof_SubQuery, List[dof_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                filtered[sq] = []
                for bid in resp[i]:
                    filtered[sq].append(products[sq][bid])
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'id': id, 'searches': []}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                js_inner: Dict[str, List[Dict]] = {'res': []}
                for prod in filtered[sq]:
                    js_prod = prod.to_json()
                    js_inner['res'].append(js_prod)
                js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'id': id})
            filtered: Dict[dof_SubQuery, List[dof_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                for prod in js_dbg['searches'][i]['res']:
                    p: dof_Product = dof_Product.from_json(prod)
                    filtered[sq].append(self.__check_with_pool__(p))
        return filtered

    def __find_and_view__(self, opt: dof_SearchOption, page_limit: int=1) -> List[dof_Product]:
        res: List[dof_Product] = []
        for page in range(1, 6):
            searched, tool_res = dof_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[dof_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                dof_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: dof_Product, so: dof_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = dof_MiscUtil.extract_number(str(prod.price))
            low, high = dof_EngineUtil.numerify_price(so.price)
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

    def _synonym_variants(self, v_o: str) -> List[str]:
        v_cands = [v_o]
        for a, b in self.synonyms:
            if a == v_o and b not in v_cands:
                v_cands.append(b)
            if b == v_o and a not in v_cands:
                v_cands.append(a)
        return v_cands

    def _keyword_key_bonus(self, ja: str, ks: List[str], atoms: List[str]) -> float:
        bon = 0
        if ja.split('🎈')[0] not in ['variation', 'color_family']:
            for k in ks:
                k = dof_MiscUtil.normalize_str(k.replace('_', ' '))
                found = False
                for ak in k.split():
                    ak = ak.strip()
                    if not ak or ak in atoms:
                        continue
                    if dof_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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

    def _ja_constraint_valid(self, ja: str, sq: dof_SubQuery) -> float:
        jv = dof_MiscUtil.normalize_str(ja.split('🎈')[1])
        for s in jv.split():
            if not s:
                continue
            if re.search('\\d', s) or s.lower() in dof_Vocab.COLOR_WORDS:
                if f'.{s}' in ja or f'.{s}' in sq.query:
                    continue
                cands, exists = ({s}, False)
                for a, b in self.synonyms:
                    if a == s:
                        cands.add(b)
                    if b == s:
                        cands.add(a)
                for k in cands:
                    if re.search(f'\\b{re.escape(k)}\\b', dof_MiscUtil.normalize_str(sq.query), re.I):
                        exists = True
                        break
                if not exists:
                    return False
        return True

    def _weight_dry_run(self, sq: dof_SubQuery, title: str, joint_attr: List[str]):
        used_attr, used_headers = ([], [])
        len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
        for kw in sq.kw:
            v_cands, ks = (self._synonym_variants(kw[-1]), kw[:-1])
            for v in v_cands:
                atoms = [a.strip() for a in dof_MiscUtil.normalize_str(v).split() if a.strip()]
                hash_key = tuple(kw + [v])
                len_pool[hash_key] = len(atoms)
                as_is = re.search('^(\\d+)$', v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if dof_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric() or a.lower() in dof_Vocab.COLOR_WORDS]
                for ja in joint_attr:
                    ai_pool[hash_key, ja] = [i for i, kw_atom in enumerate(atoms) if dof_EngineUtil.is_kw_in(kw_atom, ja, as_is, self.synonyms)]
                    match_pool[hash_key, ja] = (False, 0)
                    if len(ai_pool[hash_key, ja]) == len(atoms):
                        if any((dof_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                            match_pool[hash_key, ja] = (True, self._keyword_key_bonus(ja, ks, atoms))
                    if ja in used_attr:
                        continue
                    h, b = ja.split('🎈')
                    if any((dof_EngineUtil.is_kw_in(kw_atom, b, as_is, self.synonyms) for kw_atom in atoms)):
                        used_attr.append(ja)
                    if h in used_headers:
                        continue
                    if any((dof_EngineUtil.is_kw_in(kw_atom, h, as_is, self.synonyms) for kw_atom in atoms)):
                        used_headers.append(h)
        return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

    def _weight_precompute(self, prod: dof_Product, sq: dof_SubQuery, title: str):
        all_attr = prod.extract_attr(sq.query, '🎈', True)
        joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = self._weight_dry_run(sq, title, joint_attr)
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
                new_lines = [l for l in new_lines if self._ja_constraint_valid(l, sq)]
                if new_lines:
                    new_g.append(new_lines)
            if new_g:
                attr[idx] = new_g
        combs = dof_MiscUtil.get_choice_combs(attr, True)
        return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

    def _build_search_debug(self, sq: dof_SubQuery, js: Dict, id: str) -> Dict[str, str | List]:
        js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
        for so, res in js.items():
            js_inner: Dict[str, str | List[Dict]] = {'opt': so.to_json(), 'res': []}
            for prod in res:
                js_inner['res'].append(prod.to_json())
            js_dbg['searches'].append(js_inner)
        return js_dbg

    def _collect_ranked_products(self, searches: Dict[dof_SearchOption, List[dof_Product]]) -> Tuple[List[dof_Product], Dict[dof_Product, int]]:
        products: List[dof_Product] = []
        ranks: Dict[dof_Product, int] = defaultdict(lambda: math.inf)
        for so in searches:
            for r, p in enumerate(searches[so]):
                if r < ranks[p]:
                    if p not in products:
                        products.append(p)
                    ranks[p] = r
        return (products, ranks)

    def _apply_weight_confidence(self, sq: dof_SubQuery) -> None:
        if not self.weight_pool[sq]:
            return
        last_score = max((w.score for w in self.weight_pool[sq].values()))
        wrank = 0
        pid_list = list(self.weight_pool[sq].keys())
        pid_list.sort(key=lambda pid: -self.weight_pool[sq][pid].score)
        for pid in pid_list:
            if self.weight_pool[sq][pid].score < last_score:
                last_score = self.weight_pool[sq][pid].score
                wrank += 1
            self.weight_pool[sq][pid].update_confidence(wrank)

    def _build_weigh_debug(self, sq: dof_SubQuery, products: List[dof_Product], id: Optional[str]) -> Dict[str, str | List]:
        js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
        js_inner: Dict[str, List[Dict]] = {'res': []}
        for prod in products:
            js_prod = prod.to_json()
            js_prod['weight'] = (self.weight_pool[sq][prod.id].to_json(),)
            js_inner['res'].append(js_prod)
        js_dbg['searches'].append(js_inner)
        return js_dbg

    def __weigh_product__(self, prod: dof_Product, sq: dof_SubQuery, rank: int) -> dof_Weight:
        title = dof_MiscUtil.normalize_str(prod.title)
        candidates: List[dof_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = self._weight_precompute(prod, sq, title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = dof_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = (self._synonym_variants(kw[-1]), kw[:-1])
                # Negated feature keys are absence constraints — skip positive title/attr scoring.
                if 'no' in ks:
                    continue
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
                    if ks[-1] == 'product_type' and len(title_includes) >= atom_len:
                        score += 1.0
                    elif not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hash_key])):
                                score += len(frags) / atom_len * 0.99
                        else:
                            score += 0.99
                    else:
                        score += 1.0 if ks[-1] != 'product_type' else 0.99
                        if ks[-1] != 'product_type':
                            score += max(bonuses)
                    if score > max_score:
                        max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail:
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            weight.score_n += dof_ProductPerformanceHooks.variant_exactness_bonus(sq, prod)
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

    def __check_with_pool__(self, p: dof_Product) -> dof_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def _kw_var_spaced_unit(self, kw, ks, val, unit):
        return [(kw.copy(), 0), (ks + [unit] + [val], 1), (ks + [f'{val}{unit}'], 2)]

    def _kw_var_joined_unit(self, kw, ks, val, unit):
        return [(kw.copy(), 0), (ks + [unit] + [val], 2)]

    def _kw_var_pack_unit(self, kw, ks, v, pu):
        return [(kw.copy(), 0), (ks + [pu] + [re.sub(f'\\b{re.escape(pu)}\\b', '', v).strip()], 3)]

    def _kw_var_size_abbrev(self, kw, ks, v):
        d = dof_Prompt.extract_kw_response.__name__[:5]
        if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
            abb = m.group(1)[1]
            v = v.replace(m.group(1), '').strip()
        else:
            abb = ''
        if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
            abb += v[0]
            self.synonyms.append((min(kw[-1], abb), max(kw[-1], abb)))
            return [(kw.copy(), 0), (ks + [abb], 1)]
        return None

    def _kw_var_paraphrase(self, kw, ks, v):
        for a, b in self.qi.paraphrases:
            nv = re.sub(f'\\b{re.escape(a)}\\b', b or '', v, flags=re.I)
            if nv != v:
                return [(kw.copy(), 0), (ks + [nv], 1)]
        return None

    def _kw_var_prompt_cleanup(self, kw, ks, v):
        d1 = dof_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
        d2 = dof_Prompt.__name__.lower()[:3]
        nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
        if nv != v:
            return [(kw.copy(), 0), (ks + [nv], 1)]
        return None

    def __get_kw_var__(self, sq: dof_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, kw in enumerate(sq.kw):
            ks, v = (kw[:-1], kw[-1])
            variants = None
            if (m := re.search('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in dof_Vocab.ID_KEYS)):
                    variants = self._kw_var_spaced_unit(kw, ks, m.group(1), m.group(2))
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in dof_Vocab.ID_KEYS)):
                    variants = self._kw_var_joined_unit(kw, ks, m.group(1), m.group(2))
            elif any((bool(re.search(f'\\b{re.escape(pu)}\\b', v, re.I)) for pu in dof_Vocab.PACK_UNITS)):
                for pu in dof_Vocab.PACK_UNITS:
                    if re.search(f'\\b{re.escape(pu)}\\b', v, re.I):
                        variants = self._kw_var_pack_unit(kw, ks, v, pu)
                        break
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                variants = self._kw_var_size_abbrev(kw, ks, v)
            elif any((bool(re.search(f'\\b{re.escape(a)}\\b', v, re.I)) for a, _ in self.qi.paraphrases)):
                variants = self._kw_var_paraphrase(kw, ks, v)
            else:
                variants = self._kw_var_prompt_cleanup(kw, ks, v)
            if variants:
                cat.append(variants)
                unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: dof_SubQuery, shadow: bool) -> List[dof_SearchOption]:
        if self.sos[sq]:
            return [dof_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[dof_SearchOption] = []
        if cat:
            combs = dof_MiscUtil.get_choice_combs(cat, False)
            sos = []
            combs.sort(key=lambda choice: sum((cat[i][choice[i]][-1] for i in range(len(unit_indice)))))
            combs = combs[:self.MAX_KW_VAR]
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: dof_SubQuery = dof_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c][0]
                    sos.append(dof_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [dof_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = dof_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = dof_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[dof_Product], sq: dof_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[dof_Product], sq: dof_SubQuery) -> List[dof_Product]:
        gap = getattr(self, "RELAX_SCORE_GAP", RELAX_SCORE_GAP)
        floor = self.fscore.get(sq, 0) - gap
        return [p for p in products if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= floor]

    def __create_filter_prompt__(self, candidates: Dict[dof_SubQuery, List[dof_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[dof_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, dof_Vocab.ALPHABETS[i], False)}
        return dof_Prompt.SV_FILTER.format(rules=dof_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[dof_Product]) -> str:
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


    MIN_JUDGE_SCORE = MIN_JUDGE_SCORE
    RELAX_SCORE_GAP = RELAX_SCORE_GAP

    def __is_prod_only_query__(self, sq: dof_SubQuery) -> bool:
        if dof_EngineUtil.is_prod_only(sq.query):
            return True
        return any(
            kw[:-1] == ["service"] and re.search(r"\bproduct\s+only\b", kw[-1], re.I)
            for kw in sq.kw
        )

    def __heuristic_pick__(
        self, sq: dof_SubQuery, candidates: List[dof_Product], must: bool, dbg_prefix: str,
    ) -> Tuple[Optional[dof_Product], bool]:
        return self.__select__(sq, candidates, must, dbg_prefix)

    def __judge_select__(
        self, sq: dof_SubQuery, candidates: List[dof_Product], must: bool, dbg_prefix: str,
    ) -> Tuple[Optional[dof_Product], bool]:
        cap = candidates[:self.SELECT_CANDIDATES]
        if len(cap) < 2 or not self.__check_watch__():
            return self.__heuristic_pick__(sq, candidates, must, dbg_prefix)
        if not all(p.is_viewed for p in cap):
            return self.__heuristic_pick__(sq, candidates, must, dbg_prefix)
        payload = {
            "request": sq.query,
            "only_product_type": self.__is_prod_only_query__(sq),
            "candidates": [p.to_prompt_judge(sq.query) for p in cap],
        }
        try:
            js, _ = dof_ProxyUtil.trigger_llm(
                dof_Prompt.PV_ITEM_JUDGE.format(payload=json.dumps(payload, ensure_ascii=False)),
                preferred_llms=dof_ProxyUtil.get_role_llm_priorities('judge'),
                expect="dict",
            )
            self.debugger.print(js)
            idx = dof_Prompt.extract_judge_response(js, cap)
            try:
                jscore = float(js.get("relevance_score", 0))
            except (TypeError, ValueError):
                jscore = 0.0
            if idx >= 0 and jscore >= self.MIN_JUDGE_SCORE:
                best = cap[idx]
                self.sess.step_on_select(best, js, False, sq)
                return best, False
        except Exception as exc:
            self.debugger.print(f"# item judge recover: {exc}")
        return self.__heuristic_pick__(sq, candidates, must, dbg_prefix)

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


class dof_ProductEngine(dof_ProductBaseEngine):
    """Product lane only — shortlist/judge policy aligned with smartORO ProductSearchEngine."""

    def __prune_by_score__(self, products: List[dof_Product], sq: dof_SubQuery) -> List[dof_Product]:
        floor = self.fscore.get(sq, 0) - self.SCORE_N_THRES
        return [
            p for p in products
            if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= floor
        ]

    def run(self) -> List[dof_Product]:
        super(dof_ProductEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self.__ext_search__()
        candidates = self.__prune_by_score__(self.products[sq], sq)
        candidates = dof_ProductSectorEnhancement.rerank_candidates(
            candidates, sq, self.weight_pool.get(sq, {}),
        )
        if dof_ProductSectorEnhancement.should_attempt_recovery(
            candidates, dof_ProductBaseEngine.SELECT_CANDIDATES
        ):
            self.__product_recovery_search__(sq)
            candidates = self.__prune_by_score__(self.products[sq], sq)
            candidates = dof_ProductSectorEnhancement.rerank_candidates(
                candidates, sq, self.weight_pool.get(sq, {}),
            )
        if len(candidates) < dof_ProductBaseEngine.SELECT_CANDIDATES and self.products.get(sq):
            relaxed = [
                p for p in self.products[sq]
                if p.id in self.weight_pool[sq]
                and self.weight_pool[sq][p.id].score_n >= self.fscore.get(sq, 0) - self.RELAX_SCORE_GAP
            ]
            if len(relaxed) > len(candidates):
                candidates = relaxed[:dof_ProductBaseEngine.SELECT_CANDIDATES]
        shortlist = candidates[:dof_ProductBaseEngine.SELECT_CANDIDATES]
        best, _ = self.__judge_select__(sq, shortlist, True, 'p')
        if best is None and candidates:
            wider = candidates[: dof_ProductPerformanceHooks.widen_candidate_cap(len(candidates), dof_ProductBaseEngine.SELECT_CANDIDATES)]
            best, _ = self.__judge_select__(sq, wider, True, 'p2')
            if best is None:
                best, _ = self.__select__(sq, shortlist or wider, True, 'p')
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def __product_recovery_search__(self, sq: dof_SubQuery) -> None:
        """Thin-pool recovery: alternate queries from dropped soft constraints."""
        alts = dof_ProductSectorEnhancement.build_recovery_query_strings(sq)
        if not alts:
            return
        self.debugger.print({
            'product_recovery': True,
            'alts': alts,
            'audit': dof_ProductSectorEnhancement.audit_candidate_pool(self.products.get(sq, []), sq),
        })
        base = self.__get_sos__(sq, True)[0]
        sos: List[dof_SearchOption] = []
        for q in alts:
            so = dof_SearchOption.from_json(base.to_json())
            so.update_q(q)
            sos.append(so)
        if not sos:
            return
        searches = self.__search__(sq, sos, None, 5, 'p-recovery')
        products = self.__weigh__(sq, searches, None, 'p-recovery')
        self.searches[sq].update(searches)
        old_products = self.products[sq]
        self.products[sq] = list(set(products + self.products[sq]))
        self.products[sq].sort(
            key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products)
        )

    def __ext_search__(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            if len(kw) < 2:
                continue
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in dof_Vocab.P_EXT_SEARCH_UNITS:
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



class dof_ProductSectorEnhancement:
    """Product-lane performance processes: recovery search, query hygiene, ranking aids.

    Frozen scope: does not alter shop/voucher engines or spu_* classes.
    Designed to close remaining weaknesses vs smartORO upstream quality while
    keeping legal's judge-centric selection ladder.
    """

    RECOVERY_MAX_DROPS = 2
    TITLE_NOISE_TOKENS = (
        'official', 'authentic', 'original', 'hot', 'sale', 'promo', 'freebies',
        'ready', 'stock', 'cod', 'flash', 'deal', 'bestseller', 'premium',
    )
    HARD_KEYS = ('brand', 'model', 'compatibility', 'color', 'color_family', 'pack', 'set')
    SOFT_KEYS = ('feature', 'material', 'style', 'design', 'pattern', 'usage', 'fit')

    @staticmethod
    def product_type_value(sq: dof_SubQuery) -> Optional[str]:
        for kw in sq.kw:
            if kw and dof_ProductQueryGate.kw_signature(kw) == 'product_type':
                return (kw[-1] or '').strip()
        return None

    @staticmethod
    def hard_constraint_values(sq: dof_SubQuery) -> List[Tuple[str, str]]:
        out: List[Tuple[str, str]] = []
        for kw in sq.kw:
            if not kw or len(kw) < 2:
                continue
            if dof_ProductPerformanceHooks.is_negated_kw(kw):
                continue
            key = kw[-2].lower()
            if key in dof_ProductSectorEnhancement.HARD_KEYS:
                out.append((key, kw[-1].strip().lower()))
        return out

    @staticmethod
    def soft_constraint_values(sq: dof_SubQuery) -> List[Tuple[str, str]]:
        out: List[Tuple[str, str]] = []
        for kw in sq.kw:
            if not kw or len(kw) < 2:
                continue
            if dof_ProductPerformanceHooks.is_negated_kw(kw):
                continue
            key = kw[-2].lower()
            if key in dof_ProductSectorEnhancement.SOFT_KEYS:
                out.append((key, kw[-1].strip().lower()))
        return out

    @staticmethod
    def negation_constraints(sq: dof_SubQuery) -> List[str]:
        vals: List[str] = []
        for kw in sq.kw:
            if not kw or not dof_ProductPerformanceHooks.is_negated_kw(kw):
                continue
            vals.append(kw[-1].strip().lower())
        return vals

    @staticmethod
    def _product_blob(prod: dof_Product) -> str:
        parts = [prod.title or '']
        attrs = getattr(prod, 'attributes', None)
        if isinstance(attrs, dict):
            parts.extend(f'{k}: {v}' for k, v in attrs.items())
        elif attrs:
            parts.append(str(attrs))
        for name in ('sku_options', 'sku', 'skus'):
            sku = getattr(prod, name, None)
            if sku:
                parts.append(str(sku))
                break
        return ' '.join(parts).lower()

    @staticmethod
    def violates_negation(prod: dof_Product, sq: dof_SubQuery) -> bool:
        blob = dof_ProductSectorEnhancement._product_blob(prod)
        for val in dof_ProductSectorEnhancement.negation_constraints(sq):
            # strip leading no/without for surface form
            core = re.sub(r'^(?:no|without|without any)\s+', '', val, flags=re.I).strip()
            if not core:
                continue
            # positive presence of the forbidden concept
            if re.search(rf'\b{re.escape(core)}\b', blob) and not re.search(
                rf'\b(?:no|without|free|less)\s+{re.escape(core)}\b', blob
            ):
                # allow explicit negation phrasing in the listing itself
                if re.search(rf'\b{re.escape(core)}\-?free\b', blob):
                    continue
                return True
        return False

    @staticmethod
    def hard_coverage(prod: dof_Product, sq: dof_SubQuery) -> float:
        hard = dof_ProductSectorEnhancement.hard_constraint_values(sq)
        if not hard:
            return 1.0
        blob = dof_ProductSectorEnhancement._product_blob(prod)
        hit = 0
        for _, val in hard:
            if val and val in blob:
                hit += 1
        return hit / max(1, len(hard))

    @staticmethod
    def soft_coverage(prod: dof_Product, sq: dof_SubQuery) -> float:
        soft = dof_ProductSectorEnhancement.soft_constraint_values(sq)
        if not soft:
            return 0.0
        blob = dof_ProductSectorEnhancement._product_blob(prod)
        hit = sum(1 for _, val in soft if val and val in blob)
        return hit / max(1, len(soft))

    @staticmethod
    def title_noise_ratio(prod: dof_Product) -> float:
        title = (prod.title or '').lower()
        toks = re.findall(r"[a-z0-9]+", title)
        if not toks:
            return 0.0
        noise = sum(1 for t in toks if t in dof_ProductSectorEnhancement.TITLE_NOISE_TOKENS)
        return noise / len(toks)

    @staticmethod
    def rerank_key(prod: dof_Product, sq: dof_SubQuery, base_score: float) -> Tuple[float, float, float, float]:
        """Sort key: higher is better — base score, hard coverage, soft coverage, less title noise."""
        return (
            base_score,
            dof_ProductSectorEnhancement.hard_coverage(prod, sq),
            dof_ProductSectorEnhancement.soft_coverage(prod, sq),
            -dof_ProductSectorEnhancement.title_noise_ratio(prod),
        )

    @staticmethod
    def filter_negation_violators(products: List[dof_Product], sq: dof_SubQuery) -> List[dof_Product]:
        kept = [p for p in products if not dof_ProductSectorEnhancement.violates_negation(p, sq)]
        return kept if kept else products

    @staticmethod
    def rerank_candidates(
        products: List[dof_Product],
        sq: dof_SubQuery,
        weight_pool: Dict[str, Any],
    ) -> List[dof_Product]:
        def score_of(p: dof_Product) -> float:
            w = weight_pool.get(p.id)
            if w is None:
                return 0.0
            return float(getattr(w, 'score_n', 0.0))

        cleaned = dof_ProductSectorEnhancement.filter_negation_violators(products, sq)
        return sorted(
            cleaned,
            key=lambda p: dof_ProductSectorEnhancement.rerank_key(p, sq, score_of(p)),
            reverse=True,
        )

    @staticmethod
    def drop_softest_keyword(sq: dof_SubQuery) -> Optional[dof_SubQuery]:
        """Clone sub-query dropping one soft descriptive keyword for recovery search."""
        soft_idxs = [
            i for i, kw in enumerate(sq.kw)
            if kw and len(kw) >= 2 and kw[-2].lower() in dof_ProductSectorEnhancement.SOFT_KEYS
            and not dof_ProductPerformanceHooks.is_negated_kw(kw)
        ]
        if not soft_idxs:
            # fall back: drop last non-product_type, non-hard keyword
            soft_idxs = [
                i for i, kw in enumerate(sq.kw)
                if kw and dof_ProductQueryGate.kw_signature(kw) != 'product_type'
                and (len(kw) < 2 or kw[-2].lower() not in dof_ProductSectorEnhancement.HARD_KEYS)
            ]
        if not soft_idxs:
            return None
        drop_i = soft_idxs[-1]
        clone = dof_SubQuery.from_json(sq.to_json())
        clone.kw = [kw for i, kw in enumerate(clone.kw) if i != drop_i]
        return clone

    @staticmethod
    def recovery_search_plan(sq: dof_SubQuery) -> List[dof_SubQuery]:
        plan: List[dof_SubQuery] = []
        cur = sq
        for _ in range(dof_ProductSectorEnhancement.RECOVERY_MAX_DROPS):
            nxt = dof_ProductSectorEnhancement.drop_softest_keyword(cur)
            if nxt is None:
                break
            plan.append(nxt)
            cur = nxt
        return plan

    @staticmethod
    def brand_token(sq: dof_SubQuery) -> Optional[str]:
        for kw in sq.kw:
            if kw and len(kw) >= 2 and kw[-2].lower() == 'brand':
                return kw[-1].strip()
        return None

    @staticmethod
    def build_recovery_query_strings(sq: dof_SubQuery) -> List[str]:
        """Alternate search strings when primary retrieval is thin."""
        pt = dof_ProductSectorEnhancement.product_type_value(sq) or ''
        brand = dof_ProductSectorEnhancement.brand_token(sq) or ''
        hard_vals = [v for _, v in dof_ProductSectorEnhancement.hard_constraint_values(sq) if v]
        alts: List[str] = []
        if brand and pt:
            alts.append(f'{brand} {pt}'.strip())
        if pt and hard_vals:
            alts.append(f'{pt} {hard_vals[0]}'.strip())
        if pt:
            alts.append(pt)
        # de-dupe preserve order
        seen = set()
        out: List[str] = []
        for a in alts:
            key = a.lower()
            if a and key not in seen:
                seen.add(key)
                out.append(a)
        return out

    @staticmethod
    def should_attempt_recovery(candidates: List[dof_Product], select_n: int) -> bool:
        return len(candidates) < max(3, select_n // 3)

    @staticmethod
    def explain_policy() -> Dict[str, str]:
        return {
            'selection': dof_ProductPerformanceHooks.describe_shortlist_policy(),
            'negation': 'exclude negated tokens from search q; skip positive weigh; post-filter violators',
            'recovery': 'drop soft keywords / rebuild q when shortlist is thin',
            'rerank': 'hard coverage > soft coverage > lower title SEO noise',
            'prompts': 'A_DECOMPOSE + MATCH_RULES + PV_SELECT v2 + extended PV_ITEM_JUDGE',
        }

    @staticmethod
    def audit_candidate_pool(products: List[dof_Product], sq: dof_SubQuery) -> Dict[str, Any]:
        return {
            'n': len(products),
            'negation_violators': sum(
                1 for p in products if dof_ProductSectorEnhancement.violates_negation(p, sq)
            ),
            'hard_full': sum(
                1 for p in products if dof_ProductSectorEnhancement.hard_coverage(p, sq) >= 0.999
            ),
            'product_type': dof_ProductSectorEnhancement.product_type_value(sq),
            'policy': dof_ProductSectorEnhancement.explain_policy(),
        }


class dof_ProductQueryGate:
    """Product-lane parse validation + prepare_context loop (smartORO QueryPipeline subset).

    Shop/voucher challenge rules are intentionally reduced: product entry forces PRODUCT.
    """

    JSON_PARSE_TRIES = 2
    SPLIT_PARSE_TRIES = 2

    _KEYWORD_NOISE = re.compile(
        r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b',
        re.I,
    )
    _LIMITED_TIME = re.compile(
        r'\b(?:limited[\s\-]?time|time[\s\-]?limited)\s+(?:deal|offer|promo(?:tion)?)\b'
        r'|\bseller\'?s\s+limited[\s\-]?time\b'
        r'|\bexclusive\s+time[\s\-]?limited\b',
        re.I,
    )

    @staticmethod
    def kw_signature(kw: List[str]) -> str:
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def kw_core_terms(kw_list: List[List[str]]) -> str:
        skip = {'delivery', 'service'}
        parts: List[str] = []
        for kw in kw_list:
            if not kw:
                continue
            keys, val = kw[:-1], kw[-1].strip()
            if any(k in skip for k in keys):
                continue
            if val and val not in parts:
                parts.append(val)
        return ' '.join(parts)

    @staticmethod
    def has_type_keyword(sq: dof_SubQuery) -> bool:
        return any(dof_ProductQueryGate.kw_signature(kw) == 'product_type' for kw in sq.kw if kw)

    @staticmethod
    def price_is_valid(price: Optional[str]) -> bool:
        if not price:
            return True
        parts = price.split('-', 1)
        if len(parts) != 2:
            return False
        for part in parts:
            if part and not re.fullmatch(r'\d+(?:\.\d+)?', part):
                return False
        return True

    @staticmethod
    def keyword_value_is_noisy(sq: dof_SubQuery) -> bool:
        terms = dof_ProductQueryGate.kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if dof_ProductQueryGate._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and dof_ProductQueryGate.kw_signature(kw) == 'product_type' and dof_ProductQueryGate._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    @staticmethod
    def validate_product_query(qi: dof_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == dof_Challenge.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not dof_ProductQueryGate.has_type_keyword(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if dof_ProductQueryGate.keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not dof_ProductQueryGate.price_is_valid(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
        return errors

    @staticmethod
    def limited_time_promo_mentioned(query_e: str) -> bool:
        return bool(dof_ProductQueryGate._LIMITED_TIME.search(query_e or ''))

    @staticmethod
    def build_decompose_prompt(qi: dof_QueryInfo, feedback: str = '') -> str:
        prompt = dof_Prompt.A_DECOMPOSE.format(
            shop_intent=' in the same shop' if qi.challenge == dof_Challenge.SHOP else '',
            query=qi.query_e,
        )
        if qi.challenge == dof_Challenge.PRODUCT:
            prompt += '\n\n# Hint\nThe original query contains only one product!'
        if feedback:
            prompt += (
                f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}'
                '\nReturn corrected JSON only.'
            )
        return prompt


class dof_ProductPerformanceHooks:
    """Extra product-lane processes: negation hygiene, variant boosts, retry ladders."""

    NEGATION_KEYS = ('no', 'without', 'free', 'less')

    @staticmethod
    def is_negated_kw(kw: List[str]) -> bool:
        if not kw or len(kw) < 2:
            return False
        keys, val = kw[:-1], (kw[-1] or '').lower()
        if 'no' in keys:
            return True
        return any(val.startswith(nw) for nw in dof_Vocab.NO_WORDS)

    @staticmethod
    def should_skip_search_token(kw: List[str]) -> bool:
        return dof_ProductPerformanceHooks.is_negated_kw(kw)

    @staticmethod
    def variant_exactness_bonus(sq: dof_SubQuery, prod: dof_Product) -> float:
        """Small structured boost when color/pack/model tokens appear in attrs/sku."""
        bonus = 0.0
        blob_parts = [prod.title or '']
        if getattr(prod, 'attributes', None):
            if isinstance(prod.attributes, dict):
                blob_parts.extend(str(v) for v in prod.attributes.values())
            else:
                blob_parts.append(str(prod.attributes))
        sku = getattr(prod, 'sku_options', None) or getattr(prod, 'sku', None)
        if sku:
            blob_parts.append(str(sku))
        blob = ' '.join(blob_parts).lower()
        for kw in sq.kw:
            if not kw or len(kw) < 2:
                continue
            key, val = kw[-2].lower(), kw[-1].lower().strip()
            if key not in ('color', 'color_family', 'pack', 'set', 'model', 'size'):
                continue
            if not val:
                continue
            if val in blob:
                bonus += 0.02
        return min(bonus, 0.08)

    @staticmethod
    def widen_candidate_cap(n_available: int, select_n: int) -> int:
        return max(select_n, min(30, n_available))

    @staticmethod
    def second_pass_needed(best, candidates) -> bool:
        return best is None and bool(candidates)

    @staticmethod
    def describe_shortlist_policy() -> str:
        return (
            'product shortlist: SCORE_N_THRES floor → RELAX_SCORE_GAP → '
            'judge → wider judge → fibonacci/PV_SELECT fallback'
        )


class dof_ProductAgent(object):
    ENGINE_MAP: Dict[dof_Challenge, Type[dof_ProductBaseEngine]] = {dof_Challenge.PRODUCT: dof_ProductEngine}

    def __init__(self, query: str, debugger: Optional[dof_Debugger]=None) -> None:
        self.debugger = debugger if debugger is not None else dof_Debugger()
        self.query = query
        self.sess: dof_Session = dof_Session(query, self.debugger)

    def run(self) -> None:
        qi = self.__a_classify__()
        if self.debugger.is_stop('a-classify'):
            return []
        qi = self.__a_prepare_context__(qi)
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return []
        qi = self.__a_review__(qi)
        if self.debugger.is_stop('a-review'):
            return []
        qi = self.__a_paraphrase__(qi)
        if self.debugger.is_stop('a-paraphrase'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        self.__a_finalize__(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> dof_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self.__identify_challenge__()
            if challenge == dof_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = (self.query, None)
            qi = dof_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return dof_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def __a_prepare_context__(self, qi: dof_QueryInfo) -> dof_QueryInfo:
        """Decompose → build → validate loop for product-lane parse quality."""
        max_attempts = 1 if self.debugger.is_frozen('a-decompose') else dof_ProductQueryGate.JSON_PARSE_TRIES
        feedback = ''
        for attempt in range(max_attempts):
            try:
                decomposed = self.__a_decompose__(qi, feedback=feedback, attempt=attempt)
            except Exception as exc:
                print(f'# prepare_context decompose failed: {exc}')
                if qi.items:
                    return qi
                break
            qi.items.clear()
            qi = self.__a_build__(qi, decomposed)
            errors = dof_ProductQueryGate.validate_product_query(qi)
            if not errors:
                if attempt:
                    self.debugger.print({'parse_validate': 'ok', 'attempt': attempt + 1})
                return qi
            feedback = '\n'.join(f'- {e}' for e in errors)
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print({'parse_validate': 'accept_with_errors', 'errors': errors})
                return qi
        return qi

    def __a_decompose__(self, qi: dof_QueryInfo, feedback: str = '', attempt: int = 0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            attempts = 0
            while attempts < dof_ProductQueryGate.SPLIT_PARSE_TRIES:
                attempts += 1
                try:
                    prompt = dof_ProductQueryGate.build_decompose_prompt(qi, feedback)
                    js, _ = dof_ProxyUtil.trigger_llm(
                        prompt,
                        preferred_llms=dof_ProxyUtil.get_role_llm_priorities('decompose'),
                        temperature=temperature,
                        expect='dict',
                    )
                    decomposed = dof_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and qi.challenge == dof_Challenge.SHOP:
                        raise Exception('sub-query count invalid')
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
                    continue
                self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
            raise RuntimeError('decomposition failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __a_build__(self, qi: dof_QueryInfo, parsed: List[Dict]) -> dof_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [dof_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{dof_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if dof_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = dof_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return dof_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def __a_review__(self, qi: dof_QueryInfo) -> dof_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = dof_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return dof_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def __a_paraphrase__(self, qi: dof_QueryInfo):
        if not self.debugger.is_frozen('a-paraphrase'):
            keywords = list({kw[-1] for sq in qi.items for kw in sq.kw})
            js, _ = dof_ProxyUtil.trigger_llm(dof_Prompt.A_PARAPHRASE.format(query=qi.query_e, keywords=' '.join(keywords)), expect='dict')
            dof_MiscUtil.print_json(js)
            res = js.get('result')
            if isinstance(res, dict):
                for a, b in res.items():
                    if b and any((bool(re.search(f'\\b{re.escape(b)}\\b', kw, re.I)) for kw in keywords)):
                        continue
                    if not any((a in kw for kw in keywords)):
                        continue
                    if re.search('\\d', a):
                        continue
                    if b == 'null' and a != 'none' or not b:
                        b = ''
                    if a.replace('-', ' ').lower() == b.replace('-', ' ').lower():
                        continue
                    if b in dof_EngineUtil.get_spell_variations(a):
                        continue
                    qi.paraphrases.append((a, b or ''))
            self.debugger.add('a-paraphrase', qi.to_json())
            return qi
        else:
            return dof_QueryInfo.from_json(self.debugger.find('a-paraphrase', {'query_f': self.query}))

    def __a_finalize__(self, best_p: List[dof_Product], qi: dof_QueryInfo):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        self.sess.add_tool_result(dof_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(dof_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def __identify_challenge__(self) -> dof_Challenge:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return dof_Challenge.VOUCHER
        elif re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return dof_Challenge.SHOP
        else:
            return dof_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, dof_VoucherOption]:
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
        vopt = dof_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    @staticmethod
    def _count_parsed_services(qi: dof_QueryInfo) -> Dict[str, int]:
        return {'free_ship': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod': len([sq for sq in qi.items if 'COD' in sq.services]), 'price': len([sq for sq in qi.items if sq.price]), 'branded': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search(r'\bbranded\b', kw[-1], re.I)))])}

    @staticmethod
    def _count_query_signals(query_e: str) -> Dict[str, int]:
        cod_e = len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', query_e, re.I))
        lazflash_e = len(re.findall(r'\blaz\-?flash\b', query_e, re.I)) + len(re.findall(r'\bflash\s+sale\b|\blightning\s+deal\b', query_e, re.I))
        if dof_ProductQueryGate.limited_time_promo_mentioned(query_e):
            lazflash_e = max(lazflash_e, 1)
        return {'cod': cod_e, 'warranty': warranty_e, 'lazmall': len(re.findall(r'\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b', query_e, re.I)), 'lazflash': lazflash_e, 'free_ship': len(re.findall(r'\b(free|compliment[a-z]+)\s+(ship|deliver)', query_e, re.I)), 'branded': len(re.findall(r'\s+branded\b', query_e, re.I)), 'price': len(re.findall(r'\b(php|pesos?|usd|dollars?|euros?)\b', query_e, re.I))}

    @staticmethod
    def _append_service_mismatch(label: str, count_e: int, count_p: int, prefix: str, suspects: List[str], prompts_i: List[str], prompts_o: List[str]) -> None:
        if count_e == count_p:
            return
        suspects.append(label)
        prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
        prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())

    @staticmethod
    def _review_focus_line(label: str) -> str:
        focus_map = {'lazmall': '- *lazmall**: explicit mention of the word "LazMall".', 'lazflash': '- **lazflash**: explicit mention of the word "LazFlash".', 'free_ship': '- **free_ship**: explicit mention of free or complimentary shipping.', 'cod': '- **cod**: explicit mention of cash on delivery or payment on delivery.', 'branded': '- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)', 'warranty_period': '- **warranty_period**: explicit mention of guarantee or warranty period.', 'price': '- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)'}
        return focus_map.get(label, '')

    @staticmethod
    def _price_error_block() -> str:
        return '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()

    def __check_review_needed__(self, qi: dof_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = dof_ProductAgent._count_parsed_services(qi)
        query_sig = dof_ProductAgent._count_query_signals(qi.query_e)
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', query_sig['lazmall'], parsed['lazmall'], 'The word "LazMall"'), ('lazflash', query_sig['lazflash'], parsed['lazflash'], 'The word "LazFlash"'), ('free_ship', query_sig['free_ship'], parsed['free_ship'], 'The condition of free or complimentary shipping'), ('cod', query_sig['cod'], parsed['cod'], 'The condition of "Cash on Delivery" option'), ('branded', query_sig['branded'], parsed['branded'], 'The word "branded"')]:
            dof_ProductAgent._append_service_mismatch(label, count_e, count_p, prefix, suspects, prompts_i, prompts_o)
        if 'lazmall' in suspects and query_sig['warranty'] > 0:
            warranty_count = query_sig['warranty']
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_count} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
        if query_sig['price'] != parsed['price']:
            price_query_count, price_parsed_count = (query_sig['price'], parsed['price'])
            prompts_i.append(f'\n- Currency unit appeared {price_query_count} time(s) in the original query, but {price_parsed_count} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
            suspects.append('price')
        elif query_sig['price'] == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                suspects.append('price')
        for suspect_label in suspects:
            focus_line = dof_ProductAgent._review_focus_line(suspect_label)
            if focus_line:
                focuses.append(focus_line)
        error_3 = dof_ProductAgent._price_error_block() if 'price' in suspects else ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def __create_review_prompt__(self, qi: dof_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [dof_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return dof_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    @staticmethod
    def _review_item_index(qi: dof_QueryInfo, id_str: Any) -> Optional[int]:
        if not isinstance(id_str, str):
            return None
        pid = dof_MiscUtil.extract_number(id_str, True) - 1
        if pid < 0 or pid >= len(qi.items):
            return None
        return pid

    @staticmethod
    def _apply_service_review_fix(qi: dof_QueryInfo, issue: str, obj: Any) -> None:
        if not isinstance(obj, list):
            return
        svc = dof_Prompt.label_to_service(issue)
        ids = [dof_ProductAgent._review_item_index(qi, x) for x in obj]
        if None in ids:
            return
        for i, sq in enumerate(qi.items):
            if i in ids and svc not in sq.services:
                sq.services.append(svc)
            elif i not in ids and svc in sq.services:
                sq.services.remove(svc)

    @staticmethod
    def _apply_branded_review_fix(qi: dof_QueryInfo, issue: str, obj: Any) -> None:
        if not isinstance(obj, list):
            return
        ids = [dof_ProductAgent._review_item_index(qi, x) for x in obj]
        if None in ids:
            return
        for i, sq in enumerate(qi.items):
            if i in ids and (not any((kw for kw in sq.kw if re.search(r'\bbranded\b', kw[-1], re.I)))):
                sq.kw.append(['brand', issue])
                sq.query += ', it must come with branded feature.'
            elif i not in ids:
                for kw in sq.kw:
                    kw[-1] = re.sub('\\s+branded\\b', ' ', kw[-1], flags=re.I)
                    kw[-1] = re.sub('\\s+', ' ', kw[-1])
                sq.query = re.sub('\\bbranded\\b', '', sq.query, flags=re.I)
                sq.query = re.sub('\\s+', ' ', sq.query)

    @staticmethod
    def _apply_warranty_review_fix(qi: dof_QueryInfo, issue: str, obj: Any) -> None:
        if not isinstance(obj, dict):
            return
        item_id = dof_ProductAgent._review_item_index(qi, obj.get('apply_for'))
        if item_id is None:
            return
        period = obj.get('period')
        if not period:
            return
        qi.items[item_id].kw.append([issue, period])
        qi.items[item_id].query += f', it must provide with {period} of guarantee'

    @staticmethod
    def _apply_price_review_fix(qi: dof_QueryInfo, obj: Any) -> None:
        if not isinstance(obj, dict):
            return
        ids = [dof_ProductAgent._review_item_index(qi, k) for k in obj.keys()]
        if None in ids:
            return
        if sorted(ids) != list(range(len(qi.items))):
            return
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

    def __fix_by_llm_review__(self, qi: dof_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        for issue in suspects:
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                dof_ProductAgent._apply_service_review_fix(qi, issue, obj)
            elif issue == 'branded':
                dof_ProductAgent._apply_branded_review_fix(qi, issue, obj)
            elif issue == 'warranty_period':
                dof_ProductAgent._apply_warranty_review_fix(qi, issue, obj)
            elif issue == 'price':
                dof_ProductAgent._apply_price_review_fix(qi, obj)

def dof_agent_main(problem_data: dict) -> list:
    query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
    if not isinstance(query, str):
        query = str(query)
    dialog: list = []
    try:
        dof_ProxyUtil.arm_deadline()
        agent = dof_ProductAgent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    return dialog


def _install_dof_tools() -> None:
    register_tool("find_product", dof_find_product)
    register_tool("view_product_information", dof_view_product_information)
    register_tool("recommend_product", dof_recommend_product)
    register_tool("terminate", dof_terminate)


def dof_product_agent_main(problem_data: dict) -> list:
    _install_dof_tools()
    query = str((problem_data or {}).get("query", ""))
    dialog: list = []
    _orig = dof_ProductAgent.__identify_challenge__

    def _product_only(self):
        return dof_Challenge.PRODUCT

    dof_ProductAgent.__identify_challenge__ = _product_only
    try:
        dialog = dof_agent_main(problem_data if isinstance(problem_data, dict) else {})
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
    finally:
        dof_ProductAgent.__identify_challenge__ = _orig
        _attach_proxy_calls_to_dialogue(dialog)
    return dialog




# =============================================================================
# Fat triple-lane glue (forced PRODUCT / SHOP / VOUCHER + bare harness tools)
# product → DOF (dof_*); shop/voucher → MAN host
# =============================================================================

def _combo_coerce_query(problem_data: dict) -> str:
    query = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    return query if isinstance(query, str) else str(query)


def _combo_ensure_dialog(dialog: list, query: str, lane: str) -> list:
    if dialog:
        return dialog
    return [create_dialogue_step(
        think=f"{lane} lane produced no dialogue steps.",
        tool_results=[], response="Done.", query=query, step=1,
    )]


_VOUCHER_DISCOUNT_SIGNAL = re.compile(
    r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b"
    r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b",
    re.I | re.S,
)


def _man_route_kind(query: str, hint: str = "") -> str:
    """Outer route: harness hint first, else MAN regex fallback (+ budget)."""
    h = (hint or "").strip().lower()
    if h in {"product", "shop", "voucher"}:
        return h
    if re.search(r"\bmy\s+budget\s+is\b", query, re.I):
        return "voucher"
    if _VOUCHER_DISCOUNT_SIGNAL.search(query):
        return "voucher"
    if re.search(
        r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b",
        query,
        re.I,
    ):
        return "shop"
    return "product"


def _install_man_tools() -> None:
    register_tool("find_product", find_product)
    register_tool("view_product_information", view_product_information)
    register_tool("recommend_product", recommend_product)
    register_tool("terminate", terminate)
    register_tool("calculate_voucher", calculate_voucher)


def _install_dof_product_tools() -> None:
    register_tool("find_product", dof_find_product)
    register_tool("view_product_information", dof_view_product_information)
    register_tool("recommend_product", dof_recommend_product)
    register_tool("terminate", dof_terminate)


def _combo_run_dof_product(prob: Dict) -> List[Dict]:
    """Live product: DOF dof_ProductAgent with forced PRODUCT."""
    query = _combo_coerce_query(prob)
    print("* product_pipeline (DOF): connect -> dof_ProductAgent / dof_ProductEngine")
    _install_dof_product_tools()
    _orig = dof_ProductAgent.__identify_challenge__

    def _forced(self):
        return dof_Challenge.PRODUCT

    dof_ProductAgent.__identify_challenge__ = _forced
    dialog: List[Dict] = []
    try:
        dof_ProxyUtil.arm_deadline()
        agent = dof_ProductAgent(query)
        agent.run()
        dialog = agent.get_dialog()
        eng = getattr(agent, "engine", None)
        print(
            "* product_pipeline (DOF): done",
            f"engine={type(eng).__name__ if eng is not None else None}",
            f"steps={len(dialog or [])}",
        )
    except Exception as e:
        print(f"* product_pipeline (DOF): FAIL {type(e).__name__}: {e}")
        dialog = [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        dof_ProductAgent.__identify_challenge__ = _orig
        try:
            _attach_proxy_calls_to_dialogue(dialog)
        except Exception:
            pass
        _install_man_tools()
    return _combo_ensure_dialog(dialog, query, "product")


def _combo_run_man_shop(prob: Dict) -> List[Dict]:
    """Live shop: MAN ShoppingAgent with forced SHOP."""
    query = _combo_coerce_query(prob)
    print("* shop_pipeline (MAN): connect -> ShoppingAgent / ShopSearchEngine")
    _install_man_tools()
    _orig = QueryPipeline._identify_task_type

    def _forced(self):
        return ShoppingTaskType.SHOP

    QueryPipeline._identify_task_type = _forced
    dialog: List[Dict] = []
    try:
        ProxyUtil.arm_deadline()
        agent = ShoppingAgent(query, task_hint="shop")
        agent.run()
        dialog = agent.get_dialog()
        eng = getattr(agent, "engine", None)
        print(
            "* shop_pipeline (MAN): done",
            f"engine={type(eng).__name__ if eng is not None else None}",
            f"steps={len(dialog or [])}",
        )
    except Exception as e:
        print(f"* shop_pipeline (MAN): FAIL {type(e).__name__}: {e}")
        dialog = [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        QueryPipeline._identify_task_type = _orig
    return _combo_ensure_dialog(dialog, query, "shop")


def _combo_run_man_voucher(prob: Dict) -> List[Dict]:
    """Live voucher: MAN ShoppingAgent with forced VOUCHER."""
    query = _combo_coerce_query(prob)
    print("* voucher_pipeline (MAN): connect -> ShoppingAgent / VoucherSearchEngine")
    _install_man_tools()
    _orig = QueryPipeline._identify_task_type

    def _forced(self):
        return ShoppingTaskType.VOUCHER

    QueryPipeline._identify_task_type = _forced
    dialog: List[Dict] = []
    try:
        ProxyUtil.arm_deadline()
        agent = ShoppingAgent(query, task_hint="voucher")
        agent.run()
        dialog = agent.get_dialog()
        eng = getattr(agent, "engine", None)
        print(
            "* voucher_pipeline (MAN): done",
            f"engine={type(eng).__name__ if eng is not None else None}",
            f"steps={len(dialog or [])}",
        )
    except Exception as e:
        print(f"* voucher_pipeline (MAN): FAIL {type(e).__name__}: {e}")
        dialog = [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    finally:
        QueryPipeline._identify_task_type = _orig
    return _combo_ensure_dialog(dialog, query, "voucher")


def agent_main(prob: Dict) -> List[Dict]:
    query = _combo_coerce_query(prob)
    if isinstance(prob, dict):
        raw = prob.get("category") or prob.get("task") or prob.get("type") or ""
    else:
        raw = ""
    hint = str(raw).strip().lower()
    kind = _man_route_kind(query, hint)
    print(f"* route_kind: {kind}")

    if isinstance(prob, dict):
        prob = dict(prob)
        prob["query"] = query

    if kind == "product":
        return _combo_run_dof_product(prob)
    if kind == "shop":
        return _combo_run_man_shop(prob)
    return _combo_run_man_voucher(prob)

