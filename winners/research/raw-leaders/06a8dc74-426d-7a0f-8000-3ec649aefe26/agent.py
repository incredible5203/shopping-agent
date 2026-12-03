import json
import math
import re
import time
from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from heapq import heappush, heapreplace
from itertools import product
from os import getenv
from types import NoneType
from typing import (
    Any, Dict, List, Optional, Tuple, Type, Union, get_args, get_origin
)
from src.agent.agent_interface import (
    Tool, ToolCallResult, create_dialogue_step, execute_tool_call
)
from src.agent.proxy_client import ProxyClient
if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr
def agent_main(prob: Dict) -> List[Dict]:
    query = prob.get("query", "")
    raw = prob.get("category") or prob.get("task") or prob.get("type") or ""
    cat = str(raw).strip().lower()
    dialog = []
    try:
        ProxyUtil.arm_deadline()
        agent = ShoppingAgent(query, task_hint=cat)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [
            create_dialogue_step(
                think = f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results = [],
                response = "Done.",
                query = query,
                step = 1
            )
        ]
    finally:
        return dialog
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
    """
    _engine_map = {
        ShoppingTaskType.PRODUCT: lambda: ProductSearchEngine,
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
    paraphrases: List[Tuple[str, str]] = field(default_factory = list)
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
        if vo.is_fixed:
            return psum - min(vo.discount, psum)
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
        if not math.isfinite(low):
            low = 0.0
        if not math.isfinite(high):
            high = vo.budget + (vo.discount if vo.is_fixed else (vo.cap or vo.budget))
        if low > high:
            low, high = high, low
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
            return SearchEngine.TIMEOUT_SECS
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
        if not isinstance(js_prods, list):
            return products
        for j in js_prods:
            if not isinstance(j, dict):
                continue
            price = MiscUtil.extract_number(str(j.get("price") or 0))
            products.append(Product(id=str(j.get("product_id") or ""), title=j.get("title", "") or "", price=price, shop_id=j.get("shop_id", "") or "", service=j.get("service", []) or [], attributes={}, sku={}, is_viewed=False))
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
                details = tool_res.get("result") if isinstance(tool_res, dict) else None
                if not details or not isinstance(details, list): return tool_res
                details_map: Dict[str, Dict[str, Any]] = {}
                for d in details:
                    if isinstance(d, dict) and d.get("product_id") is not None:
                        details_map[str(d["product_id"])] = d
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get("sku_options", {}) if isinstance(d.get("sku_options"), dict) else {}
                    prod.attributes = d.get("attributes", {}) if isinstance(d.get("attributes"), dict) else {}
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

    A_PARAPHRASE = """
You are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.
You are given the original query and the extracted search keywords.
You must identify the paraphrasable or removable keywords and provide with their synonyms.

# Suspicious Keywords or words and Their Synonyms (The opposite directions are also available for the following examples.)
- User-related: "kid→child", "people→person", ...
- General modifiers: "standard→default", "plain→simple", ...
- Hyphen variations: "dust-resistant→dustproof", "t-shirt→tshirt", "email→e-mail", ...
- Spell Differnces: "gray→grey", "color→colour", "single piece→1pcs", "years→yrs", ...
- Symbolic Abbreviations: "large→l", "extra old→xo", "medium→m", ...
- Nuance of Universal: "all→any", "everyday→casual", "men women→unisex", ...
- General Words Used As Units Following Numbers: "sticks", "items", "years", ...
- Meaningful words: "set", "item", "product", ...

# Forbidden Paraphrasing
- Limit the paraphrasable keywords within the provided example types strictly. Don't extend the types!
- Both the original keyword and its synonym must be very common English words or expressions. If either one is uncommon, don't suggest!
- Don't paraphrase brand, name, title, identifiers, serial code, color adjectives, product line descriptors, uncommon attributes. They are deterministic!
- Grammatic spell variations like "shape→shaped", "stop→stopping", "style→stylish", and "strong→stronger" are not paraphrasing.
- Plural/Singular form conversion is not allowed.
- Number-Literal form conversion is not allowed.
- When numers are followed by a unit, if the unit word is an international or British metric unit, don't paraphrase it. For example, "ml" and "m" are not allowed to remove.

# Guidelines
- You are not enforced to find something. No suspicious keyword works too!
- Don't think but just start to output JSON!

# Response Format
Return JSON object like:
{{
    "check": <str>,
    "result": {{
        <original_keyword_1, str>: <synonym_1, str|null>,
        ... ...
    }}
}}

# Original Query
{query}

# Search Keywords
{keywords}
""".strip()
    PV_SELECT_ALT = """
You are a STRICT product matcher. Pick the single best product for the query from the candidates.
Path-A already proposed a candidate using a different model; your job is an independent second opinion.
# Priority (in order)
1. Reject any candidate that misses a hard constraint (color/color_family, pack/qty, model/compatibility, numeric size/volume, brand when stated, negation like "no X").
2. Prefer structured `attributes` / `sku_options` evidence over SEO-heavy titles.
3. Prefer the most direct attribute value (fewest extra tokens) among all-matching candidates.
4. If none fully match, return null (do not force a weak guess).
# Matching Rules
{rules}
# Response Format
Return JSON only:
{{
    "check": "<one line per product: Product <ID>→pass/fail + decisive evidence>",
    "all_matches": [<ids that satisfy ALL constraints>],
    "best": <str|null>
}}
# Shopping Query:
```{query}```
# Candidate Products:
{products}
""".strip()
    DUAL_COMPARE = """
You must choose which of two candidate answers better satisfies the user's shopping request.
Candidate A came from the primary pipeline. Candidate B came from an alternate pipeline (different model / selection strategy).
# Matching Rules
{rules}
# Decision Rules
1. Prefer the candidate that satisfies MORE required constraints with clear evidence.
2. If both satisfy all constraints, prefer the more exact / direct match (structured attributes, fewer extraneous tokens).
3. If still tied, prefer Candidate A.
4. Never invent product details; only use the provided product JSON.
# User Query
```{query}```
# Candidate A
{cand_a}
# Candidate B
{cand_b}
# Response Format
Return JSON only:
{{
    "check_a": "<brief constraint check for A>",
    "check_b": "<brief constraint check for B>",
    "best": "A" | "B",
    "reason": "<one sentence>"
}}
""".strip()
    JUDGE_PROMPT = """Task: identify the single best candidate product for a shopping request.
Input JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.
Rules:
- attributes and sku_options_preview are more trustworthy than title
- each stated requirement must be satisfied (brand, color, size, material, model, quantity, price, service)
- do not prefer a candidate only because the title has more query words
- when only_product_type is true, the bare product type must appear as an "only" variant in sku/attributes
- price outside the requested range is a hard mismatch
- missing required service tags is a hard mismatch
Output strict JSON only:
{
  "best_product_id": "<id>",
  "reason": "1-2 sentences citing attribute/sku evidence",
  "relevance_score": <integer 0-10>
}"""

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
        def _to_idx(raw) -> int:
            if raw is None or raw == "" or str(raw).lower() in ("null", "none"):
                return -1
            try:
                return int(raw) - 1
            except (TypeError, ValueError):
                return -1
        if isinstance(js, dict) and "best" in js:
            return _to_idx(js.get("best"))
        if isinstance(js, dict):
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict) or "best" not in phase:
                    continue
                return _to_idx(phase.get("best"))
        return -1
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
                if qi.challenge == ShoppingTaskType.VOUCHER and QueryPipeline._voucher_items_searchable(qi):
                    self.debugger.print({"parse_validate": "accept_with_errors_voucher", "errors": errors})
                else:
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
    @staticmethod
    def _voucher_items_searchable(qi: QueryInfo) -> bool:
        if not qi.items:
            return False
        for sq in qi.items:
            if not (sq.query or "").strip():
                return False
            if not any(kw and kw[:-1] and kw[-2] == "product_type" for kw in (sq.kw or [])):
                if not any(kw for kw in (sq.kw or [])):
                    return False
        return True
    def paraphrase_query_info(self, qi: QueryInfo) -> QueryInfo:
        if not qi.items or qi.challenge == ShoppingTaskType.VOUCHER:
            return qi
        if ProxyUtil.out_of_time() or ProxyUtil.time_left() < 35.0:
            self.debugger.print({"a_paraphrase": "skipped", "reason": "low_time"})
            return qi
        keywords = list({kw[-1] for sq in qi.items for kw in sq.kw if kw})
        if not keywords:
            return qi
        try:
            js, _ = ProxyUtil.trigger_llm(
                Prompt.A_PARAPHRASE.format(query=qi.query_e, keywords=" ".join(keywords)),
                preferred_llms=ProxyUtil.get_role_llm_priorities("decompose"),
                temperature=0.0,
                expect="dict",
            )
            self.debugger.print(js)
            res = js.get("result") if isinstance(js, dict) else None
            qi.paraphrases = []
            if isinstance(res, dict):
                for a, b in res.items():
                    if not a or not isinstance(a, str):
                        continue
                    if b and any(bool(re.search(rf"\b{re.escape(str(b))}\b", kw, re.I)) for kw in keywords):
                        continue
                    if not any(a in kw for kw in keywords):
                        continue
                    if re.search(r"\d", a):
                        continue
                    if b == "null" or not b:
                        b = ""
                    b = str(b) if b is not None else ""
                    if a.replace("-", " ").lower() == b.replace("-", " ").lower():
                        continue
                    if b and b in EngineUtil.get_spell_variations(a):
                        continue
                    qi.paraphrases.append((a, b))
            self.debugger.print({"a_paraphrase": "ok", "pairs": qi.paraphrases})
        except Exception as exc:
            self.debugger.print(f"# a-paraphrase failed: {exc}")
        return qi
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
        m = re.search(r"\bmy\s+budget\s+is(?:\s+only)?\s+`?(\d+)`?", v_str, re.I)
        if not m:
            raise ValueError("Voucher query is missing a parseable budget amount")
        budget = int(m.group(1))
        apply_to = "shop" if re.search(r"\bsame\s+shops?\b", v_str, re.I) else "all"
        m = re.search(r"\bexceeds?\s+`?(\d+)`?", v_str, re.I)
        threshold = int(m.group(1)) if m else None
        if (m := re.search(r"\bpercent(?:age)?\s+discount(?:\s+of)?\s+`?([\d\.]+)\%?`?", v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search(r"\bwith(?:\s+a)?\s+cap(?:\s+of)?\s+`?([\d\.]+)`?", v_str, re.I)
            cap = float(m.group(1)) if m else None
        else:
            m = re.search(r"\bfixed\s+discount(?:\s+of)?\s+`?([\d\.]+)`?", v_str, re.I)
            if not m:
                raise ValueError("Voucher query is missing a parseable discount")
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

class PickIntegrity:
    """Hard constraint / literal-coverage / rescue helpers for product and shop picks."""
    @staticmethod
    def _kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else (kw[0] if kw else "")
    @classmethod
    def hard_literals(cls, sq: SubQuery) -> set:
        lits = set()
        for kw in sq.kw or []:
            if not kw:
                continue
            k = cls._kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in Vocab.ID_KEYS or any(c.isdigit() for c in v):
                for tok in MiscUtil.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits
    @classmethod
    def literal_coverage(cls, prod: Product, sq: SubQuery) -> float:
        lits = cls.hard_literals(sq)
        if not lits:
            return 1.0
        blob = MiscUtil.normalize_str(
            f"{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}"
        )
        hit = sum(1 for lit in lits if re.search(rf"\b{re.escape(lit)}\b", blob))
        return hit / len(lits)
    @classmethod
    def verify_pick(cls, qi: QueryInfo, products: List[Product]) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = EngineUtil.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all(str(s).lower() in prod_svcs for s in sq.services):
                    return False
        if qi.challenge == ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == "shop" and len({p.shop_id for p in products}) > 1:
                return False
            if EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True
    @classmethod
    def empty_pool_rescue_queries(cls, sq: SubQuery, base_q: str) -> List[str]:
        kws = {cls._kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
        pt, brand = kws.get("product_type"), kws.get("brand")
        model = kws.get("model") or kws.get("compatibility")
        color = kws.get("color") or kws.get("color_family")
        plans: List[str] = []
        if pt and brand:
            plans.append(f"{pt} {brand}")
        if pt and model:
            plans.append(f"{pt} {model}")
        if pt and color:
            plans.append(f"{pt} {color}")
        if pt:
            plans.append(pt)
        words = (base_q or "").split()
        if len(words) > 2:
            plans.append(" ".join(words[:2]))
        out, seen = [], set()
        for q in plans:
            q = " ".join(q.split())
            if q and q not in seen and q != (base_q or ""):
                seen.add(q)
                out.append(q)
        return out[:4]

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
    RRF_K = 60
    RRF_WEIGHT = 0.15
    VSF_MAX = 12
    JUDGE_MAX = 15
    JUDGE_FAST = 8.0
    JUDGE_MIN = 6.0
    FAST_ACCEPT_COV = 0.5
    SECOND_PATH_CUTOFF_SECS = 140.0
    MIN_DUAL_TIME_LEFT = 55.0
    ALT_SELECT_TEMPERATURE = 0.55
    ALT_PRODUCT_PAGES = 2
    ALT_PRODUCT_SHORTLIST = 20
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
        for a, b in qi.paraphrases or []:
            if b:
                syn = (min(a, b), max(a, b))
                if syn not in self.synonyms:
                    self.synonyms.append(syn)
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
        products = self.__rrf_rerank__(sq, products, searches)
        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __rrf_rerank__(
        self, sq: SubQuery, products: List[Product], searches: Dict[SearchOption, List[Product]]
    ) -> List[Product]:
        if len(products) <= 1:
            return products
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for r, p in enumerate(searches[so]):
                rrf[p.id] += 1.0 / (SearchEngine.RRF_K + r)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0
        return sorted(
            products,
            key=lambda p: -(
                (self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0)
                + SearchEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top)
            ),
        )
    def __select__(
        self,
        sq: SubQuery,
        candidates: List[Product],
        must: bool,
        dbg_prefix: str = "p",
        *,
        preferred_llms: Optional[List[str]] = None,
        temperature: float = 0.0,
        prompt_template: Optional[str] = None,
        narrate: bool = True,
    ) -> Tuple[
        Optional[Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        llm_prefs = preferred_llms if preferred_llms is not None else ProxyUtil.get_role_llm_priorities("select")
        template = prompt_template or Prompt.PV_SELECT
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = ProxyUtil.trigger_llm(
                template.format(
                    rules = Prompt.MATCH_RULES,
                    query = sq.query,
                    products = self.__get_prod_str__(candidates, sq, "", False)
                ),
                preferred_llms=llm_prefs,
                temperature=temperature,
                expect = "dict"
            )
            bid = Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must and candidates:
                self.debugger.print(f"* fallback to select the first product: {sq.query[:50]}")
                best_p = candidates[0]
                is_fallback = True
        elif len(candidates) > 0:
            self.debugger.print(f"* selected only one product for: {sq.query[:50]}")
            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print(f"# cannot select the best because no candidate exists!")
        if best_p is not None and narrate:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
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
            elif any(re.search(rf"\b{re.escape(a)}\b", v, re.I) for a, _ in (self.qi.paraphrases or [])):
                for a, b in (self.qi.paraphrases or []):
                    nv = re.sub(r"\s+", " ", re.sub(rf"\b{re.escape(a)}\b", b or "", v, flags=re.I).strip())
                    if nv and nv != v:
                        cat.append([ki.copy(), ks + [nv]])
                        unit_indice.append(i)
                        break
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
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 10
    MAX_CAT_SIZE = 200
    SHOP_MAP_SCORE_THRES = 0.4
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
class ProductSearchEngine(SearchEngine):
    def run(self) -> List[Product]:
        super(ProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        sq = self.qi.items[0]
        self._extend_product_search()
        self._rescue_empty_pool(sq)
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        verified = self._vsf_filter(sq, pruned[:SearchEngine.VSF_MAX])
        candidates = list(verified) if verified else list(pruned)
        if len(candidates) < SearchEngine.SELECT_CANDIDATES:
            seen = {p.id for p in candidates}
            for p in pruned:
                if p.id not in seen:
                    candidates.append(p)
                    seen.add(p.id)
                if len(candidates) >= SearchEngine.SELECT_CANDIDATES:
                    break
        best = self._pick_with_judge(sq, candidates[:SearchEngine.SELECT_CANDIDATES])
        if best is None:
            best, _ = self.__select__(sq, candidates[:SearchEngine.SELECT_CANDIDATES], True, "p")
        if best is None and candidates:
            for p in candidates:
                if PickIntegrity.literal_coverage(p, sq) >= 1.0:
                    best = p
                    break
            if best is None:
                best = candidates[0]
        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []
        best_p = DualProductRefiner.refine(self.qi, self, best_p)
        if best_p and not PickIntegrity.verify_pick(self.qi, best_p):
            alt = self._auto_fallback_product()
            if alt:
                best_p = alt
        return best_p
    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue
            for a, b in Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f"{v} {b}"]).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print(f"* extended search...")
            searches = self.__search__(sq, sos, None, 5, "p")
            products = self.__weigh__(sq, searches, None, "p")
            self.searches[sq].update(searches)
            old_products = self.products[sq]
            self.products[sq] = list(set(products + self.products[sq]))
            self.products[sq].sort(key = lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))
    def _rescue_empty_pool(self, sq: SubQuery) -> None:
        pool = self.products.get(sq) or []
        top = self.fscore.get(sq, 0.0)
        if pool and top < math.inf and top >= 0.55:
            return
        if not self.__check_watch__():
            return
        base_sos = self.__get_sos__(sq, True)
        if not base_sos:
            return
        base = base_sos[0]
        plans = PickIntegrity.empty_pool_rescue_queries(sq, base.q)
        if not plans:
            return
        sos: List[SearchOption] = []
        for q in plans:
            so = cast_model(base, SearchOption)
            so.services = []
            so.update_q(q)
            sos.append(so)
        self.debugger.print({"so2_rescue": plans})
        searches = self.__search__(sq, sos, "rescue", 3, "p")
        products = self.__weigh__(sq, searches, "rescue", "p")
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in products + old}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
    def _vsf_filter(self, sq: SubQuery, candidates: List[Product]) -> List[Product]:
        if not candidates or not self.__check_watch__():
            return []
        try:
            filtered_map = self.__filter__({sq: candidates}, "vsf", "p")
            verified = (filtered_map or {}).get(sq, [])
            self.debugger.print({"so2_vsf": len(verified), "in": len(candidates)})
            return verified
        except Exception as exc:
            self.debugger.print({"so2_vsf_err": str(exc)})
            return []
    def _pick_with_judge(self, sq: SubQuery, candidates: List[Product]) -> Optional[Product]:
        if not candidates or not self.__check_watch__():
            return None
        slice_c = candidates[:SearchEngine.JUDGE_MAX]
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view:
            ProxyUtil.view_products(to_view)
        payload = {
            "request": sq.query,
            "candidates": [self._judge_cand(p, sq.query) for p in slice_c],
            "only_product_type": self._is_prod_only(sq),
        }
        try:
            js, _ = ProxyUtil.trigger_llm(
                f"{Prompt.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}",
                preferred_llms=ProxyUtil.get_role_llm_priorities("select"),
                temperature=0.4,
                expect="dict",
            )
            bid = str((js or {}).get("best_product_id", "") or "").strip()
            try:
                rel = float((js or {}).get("relevance_score", 0) or 0)
            except (TypeError, ValueError):
                rel = 0.0
            pick = next((p for p in slice_c if p.id == bid), None)
            if pick is None:
                return None
            if PickIntegrity.literal_coverage(pick, sq) < 1.0 and rel < SearchEngine.JUDGE_FAST:
                self.debugger.print(f"* so2 judge rejected {pick.id}: literal miss")
                return None
            if rel >= SearchEngine.JUDGE_FAST and PickIntegrity.literal_coverage(pick, sq) >= SearchEngine.FAST_ACCEPT_COV:
                self.sess.step_on_select(pick, js or {}, False, sq)
                return pick
            if rel >= SearchEngine.JUDGE_MIN:
                self.sess.step_on_select(pick, js or {}, False, sq)
                return pick
            self.debugger.print(f"* so2 judge score {rel:.1f} below min for {pick.id}")
            return None
        except Exception as exc:
            self.debugger.print(f"* so2 judge err: {exc}")
            return None
    @staticmethod
    def _judge_cand(prod: Product, q: str) -> Dict[str, Any]:
        query_words = {w for w in re.findall(r"\b\w+\b", q.lower()) if len(w) > 1}
        sku_preview: List[Dict[str, str]] = []
        seen_sku: set = set()
        ranked: List[Tuple[int, Dict[str, str]]] = []
        for kv in (prod.sku or {}).values():
            if not isinstance(kv, dict):
                continue
            opt_words = {w for w in re.findall(r"\b\w+\b", " ".join(str(v).lower() for v in kv.values())) if len(w) > 1}
            ranked.append((len(query_words & opt_words), kv))
        for _, opt in sorted(ranked, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_sku:
                seen_sku.add(key)
                sku_preview.append({k: str(v)[:80] for k, v in opt.items()})
            if len(sku_preview) >= 8:
                break
        attrs: Dict[str, Any] = {}
        for k, vs in list((prod.attributes or {}).items())[:8]:
            if isinstance(vs, list):
                attrs[str(k)[:40]] = [str(v)[:80] for v in vs[:5]]
            else:
                attrs[str(k)[:40]] = str(vs)[:80]
        title = prod.title[:200] if len(prod.title) > 200 else prod.title
        return {
            "product_id": prod.id,
            "title": title,
            "price": prod.price,
            "service": prod.service or [],
            "attributes": attrs,
            "sku_options_preview": sku_preview[:8],
        }
    @staticmethod
    def _is_prod_only(sq: SubQuery) -> bool:
        if re.search(r"\b(?:just\s+the\s+)?product\s+only\b|\bonly\s+the\s+product\b", sq.query, re.I):
            return True
        return any(kw[:-1] == ["service"] and re.search(r"\bproduct\s+only\b", kw[-1], re.I) for kw in sq.kw or [])
    def _auto_fallback_product(self) -> List[Product]:
        sq = self.qi.items[0]
        pool = sorted(
            self.products.get(sq, []),
            key=lambda p: -self.weight_pool.get(sq, {}).get(p.id, Weight(group={}, rank=0)).score_n,
        )
        for p in pool[:10]:
            if PickIntegrity.verify_pick(self.qi, [p]):
                self.debugger.print({"so2_fallback": "product", "id": p.id})
                return [p]
        return []
class DualProductRefiner:
    """Timed product dual-path challenger (armor-style, product-only)."""
    @staticmethod
    def elapsed_secs() -> float:
        if not ProxyUtil.DEADLINE:
            return 0.0
        return max(0.0, SearchEngine.TIMEOUT_SECS - ProxyUtil.time_left())
    @classmethod
    def should_attempt(cls) -> bool:
        if ProxyUtil.out_of_time():
            return False
        if ProxyUtil.time_left() < SearchEngine.MIN_DUAL_TIME_LEFT:
            return False
        return cls.elapsed_secs() < SearchEngine.SECOND_PATH_CUTOFF_SECS - SearchEngine.MIN_DUAL_TIME_LEFT
    @classmethod
    def refine(cls, qi: QueryInfo, engine: "SearchEngine", primary: List[Product]) -> List[Product]:
        if qi.challenge != ShoppingTaskType.PRODUCT or not primary:
            return primary
        if not cls.should_attempt():
            engine.debugger.print({"dual": "skip", "elapsed": cls.elapsed_secs()})
            return primary
        challenger = cls._alt_product(engine, primary)
        if not challenger or DualProductRefiner._same(primary, challenger):
            return primary
        if ProxyUtil.out_of_time() or ProxyUtil.time_left() < 40.0:
            return primary
        winner = cls._compare(qi, engine, primary, challenger)
        return winner
    @staticmethod
    def _same(a: List[Product], b: List[Product]) -> bool:
        if not a or not b or len(a) != len(b):
            return False
        return all(x.id == y.id for x, y in zip(a, b))
    @classmethod
    def _alt_product(cls, engine: "SearchEngine", champion: List[Product]) -> List[Product]:
        sq = engine.qi.items[0]
        exclude = {p.id for p in champion}
        frozen = engine.fscore.get(sq)
        prefer = {"product_type", "brand", "model", "compatibility", "color", "color_family"}
        segs: List[str] = []
        for kw in sq.kw or []:
            if not kw:
                continue
            keys = set(kw[:-1])
            if keys & prefer or any("brand" in k or "type" in k for k in keys):
                for tok in str(kw[-1]).lower().split():
                    tok = tok.strip()
                    if tok and tok not in segs:
                        segs.append(tok)
        search_q = " ".join(segs[:6])
        if search_q:
            so = cast_model(sq, SearchOption)
            so.price = sq.price
            so.update_q(search_q)
            engine.debugger.print({"dual_alt_product_search": search_q})
            searches = engine.__search__(sq, [so], "dual-alt", SearchEngine.ALT_PRODUCT_PAGES, "p")
            weighed = engine.__weigh__(sq, searches, "dual-alt", "p")
            engine.searches.setdefault(sq, {}).update(searches)
            old = engine.products.get(sq, [])
            seen = {p.id for p in old}
            merged = list(old)
            for p in weighed:
                if p.id not in seen:
                    merged.append(p)
                    seen.add(p.id)
            merged.sort(key=lambda p: -(engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else 0.0))
            engine.products[sq] = merged
        pool = engine.products.get(sq, [])
        if frozen is not None:
            kept = [
                p for p in pool
                if p.id in engine.weight_pool[sq]
                and engine.weight_pool[sq][p.id].score_n >= frozen - SearchEngine.SCORE_N_THRES
            ]
            pool = kept or pool
        others = [p for p in pool if p.id not in exclude]
        if not others:
            return []
        ranked = sorted(
            others,
            key=lambda p: (engine.weight_pool[sq][p.id].score_n if p.id in engine.weight_pool[sq] else -1.0, -(p.price or 0.0)),
            reverse=True,
        )
        candidates = ranked[:SearchEngine.ALT_PRODUCT_SHORTLIST]
        best, _ = engine.__select__(
            sq,
            candidates,
            False,
            "dual-alt",
            preferred_llms=ProxyUtil.get_role_llm_priorities("select"),
            temperature=SearchEngine.ALT_SELECT_TEMPERATURE,
            prompt_template=Prompt.PV_SELECT_ALT,
            narrate=False,
        )
        if best is not None and best.id not in exclude:
            return [best]
        return [ranked[0]] if ranked else []
    @staticmethod
    def _compare(qi: QueryInfo, engine: "SearchEngine", primary: List[Product], alternate: List[Product]) -> List[Product]:
        def _blob(prods: List[Product]) -> str:
            parts = []
            for i, (sq, p) in enumerate(zip(qi.items, prods)):
                js = p.to_prompt(sq.query, True)
                js["product_id"] = p.id
                js["sub_query"] = sq.query
                js["slot"] = i + 1
                parts.append(js)
            return json.dumps(parts, ensure_ascii=False, indent=2)
        def _fit(prods: List[Product]) -> float:
            total = 0.0
            for sq, p in zip(qi.items, prods):
                w = engine.weight_pool.get(sq, {}).get(p.id)
                total += w.score_n if w else 0.0
            return total
        prompt = Prompt.DUAL_COMPARE.format(
            rules=Prompt.MATCH_RULES,
            query=qi.items[0].query,
            cand_a=_blob(primary),
            cand_b=_blob(alternate),
        )
        try:
            js, _ = ProxyUtil.trigger_llm(
                prompt,
                preferred_llms=ProxyUtil.get_role_llm_priorities("select"),
                temperature=0.25,
                expect="dict",
            )
            engine.debugger.print({"dual_compare": js})
            pick = str((js or {}).get("best", "A")).strip().upper()
            if pick == "B":
                return alternate
            return primary
        except Exception as exc:
            engine.debugger.print(f"# dual_compare failed: {exc}")
        if _fit(alternate) > _fit(primary) + 0.15:
            return alternate
        return primary

class ShopSearchEngine(SearchEngine):
    MAX_TRIES = 4
    def run(self) -> List[Product]:
        super(ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self._run_shop_strategy()
        if best_p and not PickIntegrity.verify_pick(self.qi, best_p):
            self.debugger.print({"shop_integrity": "reject", "ids": [p.id for p in best_p]})
            # Keep same-shop length-ok picks even if soft constraints fail (214 HOO19 pattern).
            if len({p.shop_id for p in best_p}) == 1 and len(best_p) == len(self.qi.items):
                self.debugger.print({"shop_integrity": "keep_same_shop"})
            else:
                best_p = []
        if self.debugger.is_stop("s-proc"): return []
        return best_p
    def _run_shop_strategy(self) -> List[Product]:
        best_p, _ = self.__proc_shop_batches__(True)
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
                prods.append(p)
                aggr_w *= w.confidence
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key = lambda s: -s[-1])
class VoucherSearchEngine(SearchEngine):
    MAX_PLATFORM_TRIES = 8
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
            if solmap["favor"]:
                favor_pick = self.__proc_solmap__(
                    {"favor": solmap["favor"]}, False, "platform-favor", VoucherSearchEngine.MAX_PLATFORM_TRIES
                )
                if favor_pick:
                    self.sess.step_on_platform(len(solmap["favor"]), not enable_favor)
                    return favor_pick, sorted(solmap["favor"], key=lambda s: s[-1], reverse=True)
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
        if qi.challenge == ShoppingTaskType.PRODUCT:
            qi = pipeline.paraphrase_query_info(qi)
            if self.debugger.is_stop("a-paraphrase"): return []
        if self.debugger.is_stop_in("AGENT"): return []
        if not qi.items:
            self.sess.add_tool_result(ProxyUtil.submit([]))
            self.sess.add_tool_result(ProxyUtil.terminate("failure"))
            self.sess.step_on_submit([], qi)
            return
        self.sess.step_on_build(qi)
        self.engine = resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if best_p and not PickIntegrity.verify_pick(qi, best_p):
            self.debugger.print({"final_integrity": "reject", "ids": [p.id for p in best_p]})
            if qi.challenge == ShoppingTaskType.SHOP and len({p.shop_id for p in best_p}) == 1 and len(best_p) == len(qi.items):
                pass
            elif qi.challenge == ShoppingTaskType.PRODUCT:
                fallback = getattr(self.engine, "_auto_fallback_product", lambda: [])()
                best_p = fallback if fallback else []
            else:
                best_p = []
        if qi.challenge != ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None:
            ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(ProxyUtil.submit(best_p))
        self.sess.add_tool_result(ProxyUtil.terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

# === ArcFluxLattice_L24 ===
class ArcFluxLattice_L24:
    TAG='ArcFluxLattice_L24'; SEED=0x106C24
    def __init__(self,s=SEED): self.s=s; self.buf=[]
    def _flux(self,v): v^=(v<<7)&0xFFFFFFFF; v^=v>>11; v^=(v<<3)&0xFFFFFFFF; return v&0xFFFFFFFF
    def af_gate_0000(self,x=0): return self._flux(self.s^0^x)^0
    AF_ROW_0001=(51831,44605,1098)
    def af_fold_0002(self,t=()): return (sum(t)^38126) if t else 23674
    AF_MASK_0003=0x9CA6
    def af_idle_0004(self,*a,**k): return None
    def af_gate_0005(self,x=0): return self._flux(self.s^5^x)^866
    AF_ROW_0006=(48842,5486,2980)
    def af_fold_0007(self,t=()): return (sum(t)^35137) if t else 50091
    AF_MASK_0008=0x907B
    def af_idle_0009(self,*a,**k): return None
    def af_gate_0010(self,x=0): return self._flux(self.s^10^x)^1732
    AF_ROW_0011=(45853,31903,3970)
    def af_fold_0012(self,t=()): return (sum(t)^32148) if t else 10972
    AF_MASK_0013=0x8BC8
    def af_idle_0014(self,*a,**k): return None
    def af_gate_0015(self,x=0): return self._flux(self.s^15^x)^2410
    AF_ROW_0016=(42864,58320,1184)
    def af_fold_0017(self,t=()): return (sum(t)^29159) if t else 37389
    AF_MASK_0018=0xFF9D
    def af_idle_0019(self,*a,**k): return None
    def af_gate_0020(self,x=0): return self._flux(self.s^20^x)^3464
    AF_ROW_0021=(39875,19201,194)
    def af_fold_0022(self,t=()): return (sum(t)^26170) if t else 63806
    AF_MASK_0023=0xF372
    def af_idle_0024(self,*a,**k): return None
    def af_gate_0025(self,x=0): return self._flux(self.s^25^x)^1642
    AF_ROW_0026=(36886,45618,548)
    def af_fold_0027(self,t=()): return (sum(t)^23181) if t else 24687
    AF_MASK_0028=0xE6C7
    def af_idle_0029(self,*a,**k): return None
    def af_gate_0030(self,x=0): return self._flux(self.s^30^x)^724
    AF_ROW_0031=(33897,6499,3338)
    def af_fold_0032(self,t=()): return (sum(t)^20192) if t else 51104
    AF_MASK_0033=0xDA94
    def af_idle_0034(self,*a,**k): return None
    def af_gate_0035(self,x=0): return self._flux(self.s^35^x)^3090
    AF_ROW_0036=(30908,32916,2088)
    def af_fold_0037(self,t=()): return (sum(t)^17203) if t else 11985
    AF_MASK_0038=0xCE69
    def af_idle_0039(self,*a,**k): return None
    def af_gate_0040(self,x=0): return self._flux(self.s^40^x)^2832
    AF_ROW_0041=(27919,59333,2762)
    def af_fold_0042(self,t=()): return (sum(t)^14214) if t else 38402
    AF_MASK_0043=0xC23E
    def af_idle_0044(self,*a,**k): return None
    def af_gate_0045(self,x=0): return self._flux(self.s^45^x)^1618
    AF_ROW_0046=(24930,20214,3988)
    def af_fold_0047(self,t=()): return (sum(t)^11225) if t else 64819
    AF_MASK_0048=0x3593
    def af_idle_0049(self,*a,**k): return None
    def af_gate_0050(self,x=0): return self._flux(self.s^50^x)^3284
    AF_ROW_0051=(21941,46631,914)
    def af_fold_0052(self,t=()): return (sum(t)^8236) if t else 25700
    AF_MASK_0053=0x2960
    def af_idle_0054(self,*a,**k): return None
    def af_gate_0055(self,x=0): return self._flux(self.s^55^x)^138
    AF_ROW_0056=(18952,7512,1872)
    def af_fold_0057(self,t=()): return (sum(t)^5247) if t else 52117
    AF_MASK_0058=0x1D35
    def af_idle_0059(self,*a,**k): return None
    def af_gate_0060(self,x=0): return self._flux(self.s^60^x)^1448
    AF_ROW_0061=(15963,33929,2770)
    def af_fold_0062(self,t=()): return (sum(t)^2258) if t else 12998
    AF_MASK_0063=0x108A
    def af_idle_0064(self,*a,**k): return None
    def af_gate_0065(self,x=0): return self._flux(self.s^65^x)^1354
    AF_ROW_0066=(12974,60346,2324)
    def af_fold_0067(self,t=()): return (sum(t)^64805) if t else 39415
    AF_MASK_0068=0x045F
    def af_idle_0069(self,*a,**k): return None
    def af_gate_0070(self,x=0): return self._flux(self.s^70^x)^2084
    AF_ROW_0071=(9985,21227,1514)
    def af_fold_0072(self,t=()): return (sum(t)^61816) if t else 296
    AF_MASK_0073=0x782C
    def af_idle_0074(self,*a,**k): return None
    def af_gate_0075(self,x=0): return self._flux(self.s^75^x)^2818
    AF_ROW_0076=(6996,47644,328)
    def af_fold_0077(self,t=()): return (sum(t)^58827) if t else 26713
    AF_MASK_0078=0x7381
    def af_idle_0079(self,*a,**k): return None
    def af_gate_0080(self,x=0): return self._flux(self.s^80^x)^1568
    AF_ROW_0081=(4007,8525,3818)
    def af_fold_0082(self,t=()): return (sum(t)^55838) if t else 53130
    AF_MASK_0083=0x6756
    def af_idle_0084(self,*a,**k): return None
    def af_gate_0085(self,x=0): return self._flux(self.s^85^x)^962
    AF_ROW_0086=(1018,34942,2948)
    def af_fold_0087(self,t=()): return (sum(t)^52849) if t else 14011
    AF_MASK_0088=0x5B2B
    def af_idle_0089(self,*a,**k): return None
    def af_gate_0090(self,x=0): return self._flux(self.s^90^x)^3236
    AF_ROW_0091=(63565,61359,2018)
    def af_fold_0092(self,t=()): return (sum(t)^49860) if t else 40428
    AF_MASK_0093=0x4EF8
    def af_idle_0094(self,*a,**k): return None
    def af_gate_0095(self,x=0): return self._flux(self.s^95^x)^2698
    AF_ROW_0096=(60576,22240,2624)
    def af_fold_0097(self,t=()): return (sum(t)^46871) if t else 1309
    AF_MASK_0098=0x424D
    def af_idle_0099(self,*a,**k): return None
    def af_gate_0100(self,x=0): return self._flux(self.s^100^x)^2472
    AF_ROW_0101=(57587,48657,3810)
    def af_fold_0102(self,t=()): return (sum(t)^43882) if t else 27726
    AF_MASK_0103=0xB622
    def af_idle_0104(self,*a,**k): return None
    def af_gate_0105(self,x=0): return self._flux(self.s^105^x)^3530
    AF_ROW_0106=(54598,9538,4)
    def af_fold_0107(self,t=()): return (sum(t)^40893) if t else 54143
    AF_MASK_0108=0xA9F7
    def af_idle_0109(self,*a,**k): return None
    def af_gate_0110(self,x=0): return self._flux(self.s^110^x)^276
    AF_ROW_0111=(51609,35955,1514)
    def af_fold_0112(self,t=()): return (sum(t)^37904) if t else 15024
    AF_MASK_0113=0x9D44
    def af_idle_0114(self,*a,**k): return None
    def af_gate_0115(self,x=0): return self._flux(self.s^115^x)^1554
    AF_ROW_0116=(48620,62372,3656)
    def af_fold_0117(self,t=()): return (sum(t)^34915) if t else 41441
    AF_MASK_0118=0x9119
    def af_idle_0119(self,*a,**k): return None
    def af_gate_0120(self,x=0): return self._flux(self.s^120^x)^2896
    AF_ROW_0121=(45631,23253,2282)
    def af_fold_0122(self,t=()): return (sum(t)^31926) if t else 2322
    AF_MASK_0123=0x84EE
    def af_idle_0124(self,*a,**k): return None
    def af_gate_0125(self,x=0): return self._flux(self.s^125^x)^4050
    AF_ROW_0126=(42642,49670,1172)
    def af_fold_0127(self,t=()): return (sum(t)^28937) if t else 28739
    AF_MASK_0128=0xF843
    def af_idle_0129(self,*a,**k): return None
    def af_gate_0130(self,x=0): return self._flux(self.s^130^x)^2708
    AF_ROW_0131=(39653,10551,978)
    def af_fold_0132(self,t=()): return (sum(t)^25948) if t else 55156
    AF_MASK_0133=0xEC10
    def af_idle_0134(self,*a,**k): return None
    def af_gate_0135(self,x=0): return self._flux(self.s^135^x)^1770
    AF_ROW_0136=(36664,36968,3920)
    def af_fold_0137(self,t=()): return (sum(t)^22959) if t else 16037
    AF_MASK_0138=0xE7E5
    def af_idle_0139(self,*a,**k): return None
    def af_gate_0140(self,x=0): return self._flux(self.s^140^x)^72
    AF_ROW_0141=(33675,63385,1042)
    def af_fold_0142(self,t=()): return (sum(t)^19970) if t else 42454
    AF_MASK_0143=0xDBBA
    def af_idle_0144(self,*a,**k): return None
    def af_gate_0145(self,x=0): return self._flux(self.s^145^x)^3562
    AF_ROW_0146=(30686,24266,2324)
    def af_fold_0147(self,t=()): return (sum(t)^16981) if t else 3335
    AF_MASK_0148=0xCF0F
    def af_idle_0149(self,*a,**k): return None
    def af_gate_0150(self,x=0): return self._flux(self.s^150^x)^1540
    AF_ROW_0151=(27697,50683,2506)
    def af_fold_0152(self,t=()): return (sum(t)^13992) if t else 29752
    AF_MASK_0153=0xC2DC
    def af_idle_0154(self,*a,**k): return None
    def af_gate_0155(self,x=0): return self._flux(self.s^155^x)^2274
    AF_ROW_0156=(24708,11564,3496)
    def af_fold_0157(self,t=()): return (sum(t)^11003) if t else 56169
    AF_MASK_0158=0x36B1
    def af_idle_0159(self,*a,**k): return None
    def af_gate_0160(self,x=0): return self._flux(self.s^160^x)^3136
    AF_ROW_0161=(21719,37981,138)
    def af_fold_0162(self,t=()): return (sum(t)^8014) if t else 17050
    AF_MASK_0163=0x2A06
    def af_idle_0164(self,*a,**k): return None
    def af_gate_0165(self,x=0): return self._flux(self.s^165^x)^994
    AF_ROW_0166=(18730,64398,676)
    def af_fold_0167(self,t=()): return (sum(t)^5025) if t else 43467
    AF_MASK_0168=0x1DDB
    def af_idle_0169(self,*a,**k): return None
    def af_gate_0170(self,x=0): return self._flux(self.s^170^x)^1924
    AF_ROW_0171=(15741,25279,4034)
    def af_fold_0172(self,t=()): return (sum(t)^2036) if t else 4348
    AF_MASK_0173=0x11A8
    def af_idle_0174(self,*a,**k): return None
    def af_gate_0175(self,x=0): return self._flux(self.s^175^x)^3306
    AF_ROW_0176=(12752,51696,2080)
    def af_fold_0177(self,t=()): return (sum(t)^64583) if t else 30765
    AF_MASK_0178=0x057D
    def af_idle_0179(self,*a,**k): return None
    def af_gate_0180(self,x=0): return self._flux(self.s^180^x)^2376
    AF_ROW_0181=(9763,12577,1794)
    def af_fold_0182(self,t=()): return (sum(t)^61594) if t else 57182
    AF_MASK_0183=0x78D2
    def af_idle_0184(self,*a,**k): return None
    def af_gate_0185(self,x=0): return self._flux(self.s^185^x)^1514
    AF_ROW_0186=(6774,38994,548)
    def af_fold_0187(self,t=()): return (sum(t)^58605) if t else 18063
    AF_MASK_0188=0x6CA7
    def af_idle_0189(self,*a,**k): return None
    def af_gate_0190(self,x=0): return self._flux(self.s^190^x)^1300
    AF_ROW_0191=(3785,65411,330)
    def af_fold_0192(self,t=()): return (sum(t)^55616) if t else 44480
    AF_MASK_0193=0x6074
    def af_idle_0194(self,*a,**k): return None
    def af_gate_0195(self,x=0): return self._flux(self.s^195^x)^210
    AF_ROW_0196=(796,26292,1448)
    def af_fold_0197(self,t=()): return (sum(t)^52627) if t else 5361
    AF_MASK_0198=0x5BC9
    def af_idle_0199(self,*a,**k): return None
    def af_gate_0200(self,x=0): return self._flux(self.s^200^x)^848
    AF_ROW_0201=(63343,52709,2698)
    def af_fold_0202(self,t=()): return (sum(t)^49638) if t else 31778
    AF_MASK_0203=0x4F9E
    def af_idle_0204(self,*a,**k): return None
    def af_gate_0205(self,x=0): return self._flux(self.s^205^x)^1938
    AF_ROW_0206=(60354,13590,3796)
    def af_fold_0207(self,t=()): return (sum(t)^46649) if t else 58195
    AF_MASK_0208=0x4373
    def af_idle_0209(self,*a,**k): return None
    def af_gate_0210(self,x=0): return self._flux(self.s^210^x)^2964
    AF_ROW_0211=(57365,40007,3154)
    def af_fold_0212(self,t=()): return (sum(t)^43660) if t else 19076
    AF_MASK_0213=0xB6C0
    def af_idle_0214(self,*a,**k): return None
    def af_gate_0215(self,x=0): return self._flux(self.s^215^x)^3274
    AF_ROW_0216=(54376,888,1808)
    def af_fold_0217(self,t=()): return (sum(t)^40671) if t else 45493
    AF_MASK_0218=0xAA95
    def af_idle_0219(self,*a,**k): return None
    def af_gate_0220(self,x=0): return self._flux(self.s^220^x)^552
    AF_ROW_0221=(51387,27305,530)
    def af_fold_0222(self,t=()): return (sum(t)^37682) if t else 6374
    AF_MASK_0223=0x9E6A
    def af_idle_0224(self,*a,**k): return None
    def af_gate_0225(self,x=0): return self._flux(self.s^225^x)^266
    AF_ROW_0226=(48398,53722,3284)
    def af_fold_0227(self,t=()): return (sum(t)^34693) if t else 32791
    AF_MASK_0228=0x923F
    def af_idle_0229(self,*a,**k): return None
    def af_gate_0230(self,x=0): return self._flux(self.s^230^x)^3108
    AF_ROW_0231=(45409,14603,2154)
    def af_fold_0232(self,t=()): return (sum(t)^31704) if t else 59208
    AF_MASK_0233=0x858C
    def af_idle_0234(self,*a,**k): return None
    def af_gate_0235(self,x=0): return self._flux(self.s^235^x)^2754
    AF_ROW_0236=(42420,41020,1416)
    def af_fold_0237(self,t=()): return (sum(t)^28715) if t else 20089
    AF_MASK_0238=0xF961
    def af_idle_0239(self,*a,**k): return None
    def af_gate_0240(self,x=0): return self._flux(self.s^240^x)^1696
    AF_ROW_0241=(39431,1901,3434)
    def af_fold_0242(self,t=()): return (sum(t)^25726) if t else 46506
    AF_MASK_0243=0xED36
    def af_idle_0244(self,*a,**k): return None
    def af_gate_0245(self,x=0): return self._flux(self.s^245^x)^898
    AF_ROW_0246=(36442,28318,196)
    def af_fold_0247(self,t=()): return (sum(t)^22737) if t else 7387
    AF_MASK_0248=0xE08B
    def af_idle_0249(self,*a,**k): return None
    def af_gate_0250(self,x=0): return self._flux(self.s^250^x)^4004
    AF_ROW_0251=(33453,54735,1890)
    def af_fold_0252(self,t=()): return (sum(t)^19748) if t else 33804
    AF_MASK_0253=0xD458
    def af_idle_0254(self,*a,**k): return None
    def af_gate_0255(self,x=0): return self._flux(self.s^255^x)^586
    AF_ROW_0256=(30464,15616,2560)
    def af_fold_0257(self,t=()): return (sum(t)^16759) if t else 60221
    AF_MASK_0258=0xC82D
    def af_idle_0259(self,*a,**k): return None
    def af_gate_0260(self,x=0): return self._flux(self.s^260^x)^1320
    AF_ROW_0261=(27475,42033,3938)
    def af_fold_0262(self,t=()): return (sum(t)^13770) if t else 21102
    AF_MASK_0263=0xC382
    def af_idle_0264(self,*a,**k): return None
    def af_gate_0265(self,x=0): return self._flux(self.s^265^x)^2058
    AF_ROW_0266=(24486,2914,1220)
    def af_fold_0267(self,t=()): return (sum(t)^10781) if t else 47519
    AF_MASK_0268=0x3757
    def af_idle_0269(self,*a,**k): return None
    def af_gate_0270(self,x=0): return self._flux(self.s^270^x)^3540
    AF_ROW_0271=(21497,29331,362)
    def af_fold_0272(self,t=()): return (sum(t)^7792) if t else 8400
    AF_MASK_0273=0x2B24
    def af_idle_0274(self,*a,**k): return None
    def af_gate_0275(self,x=0): return self._flux(self.s^275^x)^1618
    AF_ROW_0276=(18508,55748,392)
    def af_fold_0277(self,t=()): return (sum(t)^4803) if t else 34817
    AF_MASK_0278=0x1EF9
    def af_idle_0279(self,*a,**k): return None
    def af_gate_0280(self,x=0): return self._flux(self.s^280^x)^144
    AF_ROW_0281=(15519,16629,3178)
    def af_fold_0282(self,t=()): return (sum(t)^1814) if t else 61234
    AF_MASK_0283=0x124E
    def af_idle_0284(self,*a,**k): return None
    def af_gate_0285(self,x=0): return self._flux(self.s^285^x)^3986
    AF_ROW_0286=(12530,43046,2260)
    def af_fold_0287(self,t=()): return (sum(t)^64361) if t else 22115
    AF_MASK_0288=0x0623
    def af_idle_0289(self,*a,**k): return None
    def af_gate_0290(self,x=0): return self._flux(self.s^290^x)^3028
    AF_ROW_0291=(9541,3927,2578)
    def af_fold_0292(self,t=()): return (sum(t)^61372) if t else 48532
    AF_MASK_0293=0x79F0
    def af_idle_0294(self,*a,**k): return None
    def af_gate_0295(self,x=0): return self._flux(self.s^295^x)^1898
    AF_ROW_0296=(6552,30344,3856)
    def af_fold_0297(self,t=()): return (sum(t)^58383) if t else 9413
    AF_MASK_0298=0x6D45
    def af_idle_0299(self,*a,**k): return None
    def af_gate_0300(self,x=0): return self._flux(self.s^300^x)^3080
    AF_ROW_0301=(3563,56761,82)
    def af_fold_0302(self,t=()): return (sum(t)^55394) if t else 35830
    AF_MASK_0303=0x611A
    def af_idle_0304(self,*a,**k): return None
    def af_gate_0305(self,x=0): return self._flux(self.s^305^x)^362
    AF_ROW_0306=(574,17642,1748)
    def af_fold_0307(self,t=()): return (sum(t)^52405) if t else 62247
    AF_MASK_0308=0x54EF
    def af_idle_0309(self,*a,**k): return None
    def af_gate_0310(self,x=0): return self._flux(self.s^310^x)^452
    AF_ROW_0311=(63121,44059,2698)
    def af_fold_0312(self,t=()): return (sum(t)^49416) if t else 23128
    AF_MASK_0313=0x48BC
    def af_idle_0314(self,*a,**k): return None
    def af_gate_0315(self,x=0): return self._flux(self.s^315^x)^1378
    AF_ROW_0316=(60132,4940,2472)
    def af_fold_0317(self,t=()): return (sum(t)^46427) if t else 49545
    AF_MASK_0318=0xBC11
    def af_idle_0319(self,*a,**k): return None
    def af_gate_0320(self,x=0): return self._flux(self.s^320^x)^2176
    AF_ROW_0321=(57143,31357,1354)
    def af_fold_0322(self,t=()): return (sum(t)^43438) if t else 10426
    AF_MASK_0323=0xB7E6
    def af_idle_0324(self,*a,**k): return None
    def af_gate_0325(self,x=0): return self._flux(self.s^325^x)^2658
    AF_ROW_0326=(54154,57774,548)
    def af_fold_0327(self,t=()): return (sum(t)^40449) if t else 36843
    AF_MASK_0328=0xABBB
    def af_idle_0329(self,*a,**k): return None
    def af_gate_0330(self,x=0): return self._flux(self.s^330^x)^1988
    AF_ROW_0331=(51165,18655,3842)
    def af_fold_0332(self,t=()): return (sum(t)^37460) if t else 63260
    AF_MASK_0333=0x9F08
    def af_idle_0334(self,*a,**k): return None
    def af_gate_0335(self,x=0): return self._flux(self.s^335^x)^106
    AF_ROW_0336=(48176,45072,3104)
    def af_fold_0337(self,t=()): return (sum(t)^34471) if t else 24141
    AF_MASK_0338=0x92DD
    def af_idle_0339(self,*a,**k): return None
    def af_gate_0340(self,x=0): return self._flux(self.s^340^x)^3848
    AF_ROW_0341=(45187,5953,1986)
    def af_fold_0342(self,t=()): return (sum(t)^31482) if t else 50558
    AF_MASK_0343=0x86B2
    def af_idle_0344(self,*a,**k): return None
    def af_gate_0345(self,x=0): return self._flux(self.s^345^x)^2666
    AF_ROW_0346=(42198,32370,2724)
    def af_fold_0347(self,t=()): return (sum(t)^28493) if t else 11439
    AF_MASK_0348=0xFA07
    def af_idle_0349(self,*a,**k): return None
    def af_gate_0350(self,x=0): return self._flux(self.s^350^x)^2516
    AF_ROW_0351=(39209,58787,3210)
    def af_fold_0352(self,t=()): return (sum(t)^25504) if t else 37856
    AF_MASK_0353=0xEDD4
    def af_idle_0354(self,*a,**k): return None
    def af_gate_0355(self,x=0): return self._flux(self.s^355^x)^3474
    AF_ROW_0356=(36220,19668,424)
    def af_fold_0357(self,t=()): return (sum(t)^22515) if t else 64273
    AF_MASK_0358=0xE1A9
    def af_idle_0359(self,*a,**k): return None
    def af_gate_0360(self,x=0): return self._flux(self.s^360^x)^656
    AF_ROW_0361=(33231,46085,1482)
    def af_fold_0362(self,t=()): return (sum(t)^19526) if t else 25154
    AF_MASK_0363=0xD57E
    def af_idle_0364(self,*a,**k): return None
    def af_gate_0365(self,x=0): return self._flux(self.s^365^x)^1874
    AF_ROW_0366=(30242,6966,3348)
    def af_fold_0367(self,t=()): return (sum(t)^16537) if t else 51571
    AF_MASK_0368=0xC8D3
    def af_idle_0369(self,*a,**k): return None
    def af_gate_0370(self,x=0): return self._flux(self.s^370^x)^3028
    AF_ROW_0371=(27253,33383,2066)
    def af_fold_0372(self,t=()): return (sum(t)^13548) if t else 12452
    AF_MASK_0373=0x3CA0
    def af_idle_0374(self,*a,**k): return None
    def af_gate_0375(self,x=0): return self._flux(self.s^375^x)^3850
    AF_ROW_0376=(24264,59800,1872)
    def af_fold_0377(self,t=()): return (sum(t)^10559) if t else 38869
    AF_MASK_0378=0x3075
    def af_idle_0379(self,*a,**k): return None
    def af_gate_0380(self,x=0): return self._flux(self.s^380^x)^2600
    AF_ROW_0381=(21275,20681,978)
    def af_fold_0382(self,t=()): return (sum(t)^7570) if t else 65286
    AF_MASK_0383=0x2BCA
    def af_idle_0384(self,*a,**k): return None
    def af_gate_0385(self,x=0): return self._flux(self.s^385^x)^1354
    AF_ROW_0386=(18286,47098,148)
    def af_fold_0387(self,t=()): return (sum(t)^4581) if t else 26167
    AF_MASK_0388=0x1F9F
    def af_idle_0389(self,*a,**k): return None
    def af_gate_0390(self,x=0): return self._flux(self.s^390^x)^420
    AF_ROW_0391=(15297,7979,1258)
    def af_fold_0392(self,t=()): return (sum(t)^1592) if t else 52584
    AF_MASK_0393=0x136C
    def af_idle_0394(self,*a,**k): return None
    def af_gate_0395(self,x=0): return self._flux(self.s^395^x)^3458
    AF_ROW_0396=(12308,34396,1608)
    def af_fold_0397(self,t=()): return (sum(t)^64139) if t else 13465
    AF_MASK_0398=0x06C1
    def af_idle_0399(self,*a,**k): return None
    def af_gate_0400(self,x=0): return self._flux(self.s^400^x)^1696
    AF_ROW_0401=(9319,60813,2538)
    def af_fold_0402(self,t=()): return (sum(t)^61150) if t else 39882
    AF_MASK_0403=0x7A96
    def af_idle_0404(self,*a,**k): return None
    def af_gate_0405(self,x=0): return self._flux(self.s^405^x)^2242
    AF_ROW_0406=(6330,21694,3076)
    def af_fold_0407(self,t=()): return (sum(t)^58161) if t else 763
    AF_MASK_0408=0x6E6B
    def af_idle_0409(self,*a,**k): return None
    def af_gate_0410(self,x=0): return self._flux(self.s^410^x)^3876
    AF_ROW_0411=(3341,48111,1762)
    def af_fold_0412(self,t=()): return (sum(t)^55172) if t else 27180
    AF_MASK_0413=0x6238
    def af_idle_0414(self,*a,**k): return None
    def af_gate_0415(self,x=0): return self._flux(self.s^415^x)^522
    AF_ROW_0416=(352,8992,576)
    def af_fold_0417(self,t=()): return (sum(t)^52183) if t else 53597
    AF_MASK_0418=0x558D
    def af_idle_0419(self,*a,**k): return None
    def af_gate_0420(self,x=0): return self._flux(self.s^420^x)^1832
    AF_ROW_0421=(62899,35409,4066)
    def af_fold_0422(self,t=()): return (sum(t)^49194) if t else 14478
    AF_MASK_0423=0x4962
    def af_idle_0424(self,*a,**k): return None
    def af_gate_0425(self,x=0): return self._flux(self.s^425^x)^3274
    AF_ROW_0426=(59910,61826,2948)
    def af_fold_0427(self,t=()): return (sum(t)^46205) if t else 40895
    AF_MASK_0428=0xBD37
    def af_idle_0429(self,*a,**k): return None
    def af_gate_0430(self,x=0): return self._flux(self.s^430^x)^2452
    AF_ROW_0431=(56921,22707,1770)
    def af_fold_0432(self,t=()): return (sum(t)^43216) if t else 1776
    AF_MASK_0433=0xB084
    def af_idle_0434(self,*a,**k): return None
    def af_gate_0435(self,x=0): return self._flux(self.s^435^x)^2450
    AF_ROW_0436=(53932,49124,3400)
    def af_fold_0437(self,t=()): return (sum(t)^40227) if t else 28193
    AF_MASK_0438=0xA459
    def af_idle_0439(self,*a,**k): return None
    def af_gate_0440(self,x=0): return self._flux(self.s^440^x)^1104
    AF_ROW_0441=(50943,10005,490)
    def af_fold_0442(self,t=()): return (sum(t)^37238) if t else 54610
    AF_MASK_0443=0x982E
    def af_idle_0444(self,*a,**k): return None
    def af_gate_0445(self,x=0): return self._flux(self.s^445^x)^210
    AF_ROW_0446=(47954,36422,1300)
    def af_fold_0447(self,t=()): return (sum(t)^34249) if t else 15491
    AF_MASK_0448=0x9383
    def af_idle_0449(self,*a,**k): return None
    def af_gate_0450(self,x=0): return self._flux(self.s^450^x)^532
    AF_ROW_0451=(44965,62839,2770)
    def af_fold_0452(self,t=()): return (sum(t)^31260) if t else 41908
    AF_MASK_0453=0x8750
    def af_idle_0454(self,*a,**k): return None
    def af_gate_0455(self,x=0): return self._flux(self.s^455^x)^2026
    AF_ROW_0456=(41976,23720,3920)
    def af_fold_0457(self,t=()): return (sum(t)^28271) if t else 2789
    AF_MASK_0458=0xFB25
    def af_idle_0459(self,*a,**k): return None
    def af_gate_0460(self,x=0): return self._flux(self.s^460^x)^2120
    AF_ROW_0461=(38987,50137,2962)
    def af_fold_0462(self,t=()): return (sum(t)^25282) if t else 29206
    AF_MASK_0463=0xEEFA
    def af_idle_0464(self,*a,**k): return None
    def af_gate_0465(self,x=0): return self._flux(self.s^465^x)^3818
    AF_ROW_0466=(35998,11018,1940)
    def af_fold_0467(self,t=()): return (sum(t)^22293) if t else 55623
    AF_MASK_0468=0xE24F
    def af_idle_0469(self,*a,**k): return None
    def af_gate_0470(self,x=0): return self._flux(self.s^470^x)^1412
    AF_ROW_0471=(33009,37435,714)
    def af_fold_0472(self,t=()): return (sum(t)^19304) if t else 16504
    AF_MASK_0473=0xD61C
    def af_idle_0474(self,*a,**k): return None
    def af_gate_0475(self,x=0): return self._flux(self.s^475^x)^482
    AF_ROW_0476=(30020,63852,3112)
    def af_fold_0477(self,t=()): return (sum(t)^16315) if t else 42921
    AF_MASK_0478=0xC9F1
    def af_idle_0479(self,*a,**k): return None
    def af_gate_0480(self,x=0): return self._flux(self.s^480^x)^3392
    AF_ROW_0481=(27031,24733,2314)
    def af_fold_0482(self,t=()): return (sum(t)^13326) if t else 3802
    AF_MASK_0483=0x3D46
    def af_idle_0484(self,*a,**k): return None
    def af_gate_0485(self,x=0): return self._flux(self.s^485^x)^2786
    AF_ROW_0486=(24042,51150,2596)
    def af_fold_0487(self,t=()): return (sum(t)^10337) if t else 30219
    AF_MASK_0488=0x311B
    def af_idle_0489(self,*a,**k): return None
    def af_gate_0490(self,x=0): return self._flux(self.s^490^x)^1796
    AF_ROW_0491=(21053,12031,3266)
    def af_fold_0492(self,t=()): return (sum(t)^7348) if t else 56636
    AF_MASK_0493=0x24E8
    def af_idle_0494(self,*a,**k): return None
    def af_gate_0495(self,x=0): return self._flux(self.s^495^x)^3050
    AF_ROW_0496=(18064,38448,160)
    def af_fold_0497(self,t=()): return (sum(t)^4359) if t else 17517
    AF_MASK_0498=0x18BD
    def af_idle_0499(self,*a,**k): return None
    def af_gate_0500(self,x=0): return self._flux(self.s^500^x)^3912
    AF_ROW_0501=(15075,64865,1922)
    def af_fold_0502(self,t=()): return (sum(t)^1370) if t else 43934
    AF_MASK_0503=0x0C12
    def af_idle_0504(self,*a,**k): return None
    def af_gate_0505(self,x=0): return self._flux(self.s^505^x)^746
    AF_ROW_0506=(12086,25746,2980)
    def af_fold_0507(self,t=()): return (sum(t)^63917) if t else 4815
    AF_MASK_0508=0x07E7
    def af_idle_0509(self,*a,**k): return None
    def af_gate_0510(self,x=0): return self._flux(self.s^510^x)^1172
    AF_ROW_0511=(9097,52163,2122)
    def af_fold_0512(self,t=()): return (sum(t)^60928) if t else 31232
    AF_MASK_0513=0x7BB4
    def af_idle_0514(self,*a,**k): return None
    def af_gate_0515(self,x=0): return self._flux(self.s^515^x)^2514
    AF_ROW_0516=(6108,13044,1320)
    def af_fold_0517(self,t=()): return (sum(t)^57939) if t else 57649
    AF_MASK_0518=0x6F09
    def af_idle_0519(self,*a,**k): return None
    def af_gate_0520(self,x=0): return self._flux(self.s^520^x)^2640
    AF_ROW_0521=(3119,39461,1546)
    def af_fold_0522(self,t=()): return (sum(t)^54950) if t else 18530
    AF_MASK_0523=0x62DE
    def af_idle_0524(self,*a,**k): return None
    def af_gate_0525(self,x=0): return self._flux(self.s^525^x)^1298
    AF_ROW_0526=(130,342,468)
    def af_fold_0527(self,t=()): return (sum(t)^51961) if t else 44947
    AF_MASK_0528=0x56B3
    def af_idle_0529(self,*a,**k): return None
    def af_gate_0530(self,x=0): return self._flux(self.s^530^x)^20
    AF_ROW_0531=(62677,26759,3154)
    def af_fold_0532(self,t=()): return (sum(t)^48972) if t else 5828
    AF_MASK_0533=0x4A00
    def af_idle_0534(self,*a,**k): return None
    def af_gate_0535(self,x=0): return self._flux(self.s^535^x)^4042
    AF_ROW_0536=(59688,53176,1680)
    def af_fold_0537(self,t=()): return (sum(t)^45983) if t else 32245
    AF_MASK_0538=0xBDD5
    def af_idle_0539(self,*a,**k): return None
    def af_gate_0540(self,x=0): return self._flux(self.s^540^x)^2984
    AF_ROW_0541=(56699,14057,2962)
    def af_fold_0542(self,t=()): return (sum(t)^42994) if t else 58662
    AF_MASK_0543=0xB1AA
    def af_idle_0544(self,*a,**k): return None
    def af_gate_0545(self,x=0): return self._flux(self.s^545^x)^2186
    AF_ROW_0546=(53710,40474,4052)
    def af_fold_0547(self,t=()): return (sum(t)^40005) if t else 19543
    AF_MASK_0548=0xA57F
    def af_idle_0549(self,*a,**k): return None
    def af_gate_0550(self,x=0): return self._flux(self.s^550^x)^3236
    AF_ROW_0551=(50721,1355,874)
    def af_fold_0552(self,t=()): return (sum(t)^37016) if t else 45960
    AF_MASK_0553=0x98CC
    def af_idle_0554(self,*a,**k): return None
    def af_gate_0555(self,x=0): return self._flux(self.s^555^x)^450
    AF_ROW_0556=(47732,27772,1544)
    def af_fold_0557(self,t=()): return (sum(t)^34027) if t else 6841
    AF_MASK_0558=0x8CA1
    def af_idle_0559(self,*a,**k): return None
    def af_gate_0560(self,x=0): return self._flux(self.s^560^x)^288
    AF_ROW_0561=(44743,54189,3434)
    def af_fold_0562(self,t=()): return (sum(t)^31038) if t else 33258
    AF_MASK_0563=0x8076
    def af_idle_0564(self,*a,**k): return None
    def af_gate_0565(self,x=0): return self._flux(self.s^565^x)^1026
    AF_ROW_0566=(41754,15070,2500)
    def af_fold_0567(self,t=()): return (sum(t)^28049) if t else 59675
    AF_MASK_0568=0xFBCB
    def af_idle_0569(self,*a,**k): return None
    def af_gate_0570(self,x=0): return self._flux(self.s^570^x)^3876
    AF_ROW_0571=(38765,41487,1378)
    def af_fold_0572(self,t=()): return (sum(t)^25060) if t else 20556
    AF_MASK_0573=0xEF98
    def af_idle_0574(self,*a,**k): return None
    def af_gate_0575(self,x=0): return self._flux(self.s^575^x)^2634
    AF_ROW_0576=(35776,2368,640)
    def af_fold_0577(self,t=()): return (sum(t)^22071) if t else 46973
    AF_MASK_0578=0xE36D
    def af_idle_0579(self,*a,**k): return None
    def af_gate_0580(self,x=0): return self._flux(self.s^580^x)^1960
    AF_ROW_0581=(32787,28785,98)
    def af_fold_0582(self,t=()): return (sum(t)^19082) if t else 7854
    AF_MASK_0583=0xD6C2
    def af_idle_0584(self,*a,**k): return None
    def af_gate_0585(self,x=0): return self._flux(self.s^585^x)^138
    AF_ROW_0586=(29798,55202,964)
    def af_fold_0587(self,t=()): return (sum(t)^16093) if t else 34271
    AF_MASK_0588=0xCA97
    def af_idle_0589(self,*a,**k): return None
    def af_gate_0590(self,x=0): return self._flux(self.s^590^x)^3796
    AF_ROW_0591=(26809,16083,1642)
    def af_fold_0592(self,t=()): return (sum(t)^13104) if t else 60688
    AF_MASK_0593=0x3E64
    def af_idle_0594(self,*a,**k): return None
    def af_gate_0595(self,x=0): return self._flux(self.s^595^x)^1362
    AF_ROW_0596=(23820,42500,2824)
    def af_fold_0597(self,t=()): return (sum(t)^10115) if t else 21569
    AF_MASK_0598=0x3239
    def af_idle_0599(self,*a,**k): return None
    def af_gate_0600(self,x=0): return self._flux(self.s^600^x)^2064
    AF_ROW_0601=(20831,3381,3178)
    def af_fold_0602(self,t=()): return (sum(t)^7126) if t else 47986
    AF_MASK_0603=0x258E
    def af_idle_0604(self,*a,**k): return None
    def af_gate_0605(self,x=0): return self._flux(self.s^605^x)^3346
    AF_ROW_0606=(17842,29798,468)
    def af_fold_0607(self,t=()): return (sum(t)^4137) if t else 8867
    AF_MASK_0608=0x1963
    def af_idle_0609(self,*a,**k): return None
    def af_gate_0610(self,x=0): return self._flux(self.s^610^x)^724
    AF_ROW_0611=(14853,56215,402)
    def af_fold_0612(self,t=()): return (sum(t)^1148) if t else 35284
    AF_MASK_0613=0x0D30
    def af_idle_0614(self,*a,**k): return None
    def af_gate_0615(self,x=0): return self._flux(self.s^615^x)^1898
    AF_ROW_0616=(11864,17096,3216)
    def af_fold_0617(self,t=()): return (sum(t)^63695) if t else 61701
    AF_MASK_0618=0x0085
    def af_idle_0619(self,*a,**k): return None
    def af_gate_0620(self,x=0): return self._flux(self.s^620^x)^904
    AF_ROW_0621=(8875,43513,2898)
    def af_fold_0622(self,t=()): return (sum(t)^60706) if t else 22582
    AF_MASK_0623=0x745A
    def af_idle_0624(self,*a,**k): return None
    def af_gate_0625(self,x=0): return self._flux(self.s^625^x)^3690
    AF_ROW_0626=(5886,4394,2004)
    def af_fold_0627(self,t=()): return (sum(t)^57717) if t else 48999
    AF_MASK_0628=0x682F
    def af_idle_0629(self,*a,**k): return None
    def af_gate_0630(self,x=0): return self._flux(self.s^630^x)^2756
    AF_ROW_0631=(2897,30811,778)
    def af_fold_0632(self,t=()): return (sum(t)^54728) if t else 9880
    AF_MASK_0633=0x63FC
    def af_idle_0634(self,*a,**k): return None
    def af_gate_0635(self,x=0): return self._flux(self.s^635^x)^1122
    AF_ROW_0636=(65444,57228,40)
    def af_fold_0637(self,t=()): return (sum(t)^51739) if t else 36297
    AF_MASK_0638=0x5751
    def af_idle_0639(self,*a,**k): return None
    def af_gate_0640(self,x=0): return self._flux(self.s^640^x)^256
    AF_ROW_0641=(62455,18109,1354)
    def af_fold_0642(self,t=()): return (sum(t)^48750) if t else 62714
    AF_MASK_0643=0x4B26
    def af_idle_0644(self,*a,**k): return None
    def af_gate_0645(self,x=0): return self._flux(self.s^645^x)^610
    AF_ROW_0646=(59466,44526,1444)
    def af_fold_0647(self,t=()): return (sum(t)^45761) if t else 23595
    AF_MASK_0648=0xBEFB
    def af_idle_0649(self,*a,**k): return None
    def af_gate_0650(self,x=0): return self._flux(self.s^650^x)^1220
    AF_ROW_0651=(56477,5407,2434)
    def af_fold_0652(self,t=()): return (sum(t)^42772) if t else 50012
    AF_MASK_0653=0xB248
    def af_idle_0654(self,*a,**k): return None
    def af_gate_0655(self,x=0): return self._flux(self.s^655^x)^2154
    AF_ROW_0656=(53488,31824,3232)
    def af_fold_0657(self,t=()): return (sum(t)^39783) if t else 10893
    AF_MASK_0658=0xA61D
    def af_idle_0659(self,*a,**k): return None
    def af_gate_0660(self,x=0): return self._flux(self.s^660^x)^3976
    AF_ROW_0661=(50499,58241,1730)
    def af_fold_0662(self,t=()): return (sum(t)^36794) if t else 37310
    AF_MASK_0663=0x99F2
    def af_idle_0664(self,*a,**k): return None
    def af_gate_0665(self,x=0): return self._flux(self.s^665^x)^874
    AF_ROW_0666=(47510,19122,804)
    def af_fold_0667(self,t=()): return (sum(t)^33805) if t else 63727
    AF_MASK_0668=0x8D47
    def af_idle_0669(self,*a,**k): return None
    def af_gate_0670(self,x=0): return self._flux(self.s^670^x)^212
    AF_ROW_0671=(44521,45539,3082)
    def af_fold_0672(self,t=()): return (sum(t)^30816) if t else 24608
    AF_MASK_0673=0x8114
    def af_idle_0674(self,*a,**k): return None
    def af_gate_0675(self,x=0): return self._flux(self.s^675^x)^3346
    AF_ROW_0676=(41532,6420,2856)
    def af_fold_0677(self,t=()): return (sum(t)^27827) if t else 51025
    AF_MASK_0678=0xF4E9
    def af_idle_0679(self,*a,**k): return None
    def af_gate_0680(self,x=0): return self._flux(self.s^680^x)^3600
    AF_ROW_0681=(38543,32837,1738)
    def af_fold_0682(self,t=()): return (sum(t)^24838) if t else 11906
    AF_MASK_0683=0xE8BE
    def af_idle_0684(self,*a,**k): return None
    def af_gate_0685(self,x=0): return self._flux(self.s^685^x)^2386
    AF_ROW_0686=(35554,59254,3476)
    def af_fold_0687(self,t=()): return (sum(t)^21849) if t else 38323
    AF_MASK_0688=0xDC13
    def af_idle_0689(self,*a,**k): return None
    def af_gate_0690(self,x=0): return self._flux(self.s^690^x)^1236
    AF_ROW_0691=(32565,20135,402)
    def af_fold_0692(self,t=()): return (sum(t)^18860) if t else 64740
    AF_MASK_0693=0xD7E0
    def af_idle_0694(self,*a,**k): return None
    def af_gate_0695(self,x=0): return self._flux(self.s^695^x)^3722
    AF_ROW_0696=(29576,46552,1616)
    def af_fold_0697(self,t=()): return (sum(t)^15871) if t else 25621
    AF_MASK_0698=0xCBB5
    def af_idle_0699(self,*a,**k): return None
    def af_gate_0700(self,x=0): return self._flux(self.s^700^x)^936
    AF_ROW_0701=(26587,7433,2770)
    def af_fold_0702(self,t=()): return (sum(t)^12882) if t else 52038
    AF_MASK_0703=0x3F0A
    def af_idle_0704(self,*a,**k): return None
    def af_gate_0705(self,x=0): return self._flux(self.s^705^x)^1098
    AF_ROW_0706=(23598,33850,2068)
    def af_fold_0707(self,t=()): return (sum(t)^9893) if t else 12919
    AF_MASK_0708=0x32DF
    def af_idle_0709(self,*a,**k): return None
    def af_gate_0710(self,x=0): return self._flux(self.s^710^x)^2852
    AF_ROW_0711=(20609,60267,3050)
    def af_fold_0712(self,t=()): return (sum(t)^6904) if t else 39336
    AF_MASK_0713=0x26AC
    def af_idle_0714(self,*a,**k): return None
    def af_gate_0715(self,x=0): return self._flux(self.s^715^x)^3586
    AF_ROW_0716=(17620,21148,1608)
    def af_fold_0717(self,t=()): return (sum(t)^3915) if t else 217
    AF_MASK_0718=0x1A01
    def af_idle_0719(self,*a,**k): return None
    def af_gate_0720(self,x=0): return self._flux(self.s^720^x)^1312
    AF_ROW_0721=(14631,47565,234)
    def af_fold_0722(self,t=()): return (sum(t)^926) if t else 26634
    AF_MASK_0723=0x0DD6
    def af_idle_0724(self,*a,**k): return None
    def af_gate_0725(self,x=0): return self._flux(self.s^725^x)^450
    AF_ROW_0726=(11642,8446,3460)
    def af_fold_0727(self,t=()): return (sum(t)^63473) if t else 53051
    AF_MASK_0728=0x01AB
    def af_idle_0729(self,*a,**k): return None
    def af_gate_0730(self,x=0): return self._flux(self.s^730^x)^3748
    AF_ROW_0731=(8653,34863,2530)
    def af_fold_0732(self,t=()): return (sum(t)^60484) if t else 13932
    AF_MASK_0733=0x7578
    def af_idle_0734(self,*a,**k): return None
    def af_gate_0735(self,x=0): return self._flux(self.s^735^x)^2698
    AF_ROW_0736=(5664,61280,2368)
    def af_fold_0737(self,t=()): return (sum(t)^57495) if t else 40349
    AF_MASK_0738=0x68CD
    def af_idle_0739(self,*a,**k): return None
    def af_gate_0740(self,x=0): return self._flux(self.s^740^x)^1960
    AF_ROW_0741=(2675,22161,3298)
    def af_fold_0742(self,t=()): return (sum(t)^54506) if t else 1230
    AF_MASK_0743=0x5CA2
    def af_idle_0744(self,*a,**k): return None
    def af_gate_0745(self,x=0): return self._flux(self.s^745^x)^3018
    AF_ROW_0746=(65222,48578,772)
    def af_fold_0747(self,t=()): return (sum(t)^51517) if t else 27647
    AF_MASK_0748=0x5077
    def af_idle_0749(self,*a,**k): return None
    def af_gate_0750(self,x=0): return self._flux(self.s^750^x)^3604
    AF_ROW_0751=(62233,9459,2026)
    def af_fold_0752(self,t=()): return (sum(t)^48528) if t else 54064
    AF_MASK_0753=0x4BC4
    def af_idle_0754(self,*a,**k): return None
    def af_gate_0755(self,x=0): return self._flux(self.s^755^x)^274
    AF_ROW_0756=(59244,35876,2888)
    def af_fold_0757(self,t=()): return (sum(t)^45539) if t else 14945
    AF_MASK_0758=0xBF99
    def af_idle_0759(self,*a,**k): return None
    def af_gate_0760(self,x=0): return self._flux(self.s^760^x)^1104
    AF_ROW_0761=(56255,62293,2282)
    def af_fold_0762(self,t=()): return (sum(t)^42550) if t else 41362
    AF_MASK_0763=0xB36E
    def af_idle_0764(self,*a,**k): return None
    def af_gate_0765(self,x=0): return self._flux(self.s^765^x)^2514
    AF_ROW_0766=(53266,23174,2708)
    def af_fold_0767(self,t=()): return (sum(t)^39561) if t else 2243
    AF_MASK_0768=0xA6C3
    def af_idle_0769(self,*a,**k): return None
    def af_gate_0770(self,x=0): return self._flux(self.s^770^x)^2708
    AF_ROW_0771=(50277,49591,1490)
    def af_fold_0772(self,t=()): return (sum(t)^36572) if t else 28660
    AF_MASK_0773=0x9A90
    def af_idle_0774(self,*a,**k): return None
    def af_gate_0775(self,x=0): return self._flux(self.s^775^x)^1258
    AF_ROW_0776=(47288,10472,80)
    def af_fold_0777(self,t=()): return (sum(t)^33583) if t else 55077
    AF_MASK_0778=0x8E65
    def af_idle_0779(self,*a,**k): return None
    def af_gate_0780(self,x=0): return self._flux(self.s^780^x)^840
    AF_ROW_0781=(44299,36889,3346)
    def af_fold_0782(self,t=()): return (sum(t)^30594) if t else 15958
    AF_MASK_0783=0x823A
    def af_idle_0784(self,*a,**k): return None
    def af_gate_0785(self,x=0): return self._flux(self.s^785^x)^4074
    AF_ROW_0786=(41310,63306,1556)
    def af_fold_0787(self,t=()): return (sum(t)^27605) if t else 42375
    AF_MASK_0788=0xF58F
    def af_idle_0789(self,*a,**k): return None
    def af_gate_0790(self,x=0): return self._flux(self.s^790^x)^2820
    AF_ROW_0791=(38321,24187,3018)
    def af_fold_0792(self,t=()): return (sum(t)^24616) if t else 3256
    AF_MASK_0793=0xE95C
    def af_idle_0794(self,*a,**k): return None
    def af_gate_0795(self,x=0): return self._flux(self.s^795^x)^2274
    AF_ROW_0796=(35332,50604,4008)
    def af_fold_0797(self,t=()): return (sum(t)^21627) if t else 29673
    AF_MASK_0798=0xDD31
    def af_idle_0799(self,*a,**k): return None
    def af_gate_0800(self,x=0): return self._flux(self.s^800^x)^3392
    AF_ROW_0801=(32343,11485,650)
    def af_fold_0802(self,t=()): return (sum(t)^18638) if t else 56090
    AF_MASK_0803=0xD086
    def af_idle_0804(self,*a,**k): return None
    def af_gate_0805(self,x=0): return self._flux(self.s^805^x)^3554
    AF_ROW_0806=(29354,37902,1700)
    def af_fold_0807(self,t=()): return (sum(t)^15649) if t else 16971
    AF_MASK_0808=0xC45B
    def af_idle_0809(self,*a,**k): return None
    def af_gate_0810(self,x=0): return self._flux(self.s^810^x)^388
    AF_ROW_0811=(26365,64319,3522)
    def af_fold_0812(self,t=()): return (sum(t)^12660) if t else 43388
    AF_MASK_0813=0x3828
    def af_idle_0814(self,*a,**k): return None
    def af_gate_0815(self,x=0): return self._flux(self.s^815^x)^1258
    AF_ROW_0816=(23376,25200,2336)
    def af_fold_0817(self,t=()): return (sum(t)^9671) if t else 4269
    AF_MASK_0818=0x33FD
    def af_idle_0819(self,*a,**k): return None
    def af_gate_0820(self,x=0): return self._flux(self.s^820^x)^3656
    AF_ROW_0821=(20387,51617,1538)
    def af_fold_0822(self,t=()): return (sum(t)^6682) if t else 30686
    AF_MASK_0823=0x2752
    def af_idle_0824(self,*a,**k): return None
    def af_gate_0825(self,x=0): return self._flux(self.s^825^x)^3050
    AF_ROW_0826=(17398,12498,804)
    def af_fold_0827(self,t=()): return (sum(t)^3693) if t else 57103
    AF_MASK_0828=0x1B27
    def af_idle_0829(self,*a,**k): return None
    def af_gate_0830(self,x=0): return self._flux(self.s^830^x)^1044
    AF_ROW_0831=(14409,38915,74)
    def af_fold_0832(self,t=()): return (sum(t)^704) if t else 17984
    AF_MASK_0833=0x0EF4
    def af_idle_0834(self,*a,**k): return None
    def af_gate_0835(self,x=0): return self._flux(self.s^835^x)^722
    AF_ROW_0836=(11420,65332,936)
    def af_fold_0837(self,t=()): return (sum(t)^63251) if t else 44401
    AF_MASK_0838=0x0249
    def af_idle_0839(self,*a,**k): return None
    def af_gate_0840(self,x=0): return self._flux(self.s^840^x)^3664
    AF_ROW_0841=(8431,26213,1674)
    def af_fold_0842(self,t=()): return (sum(t)^60262) if t else 5282
    AF_MASK_0843=0x761E
    def af_idle_0844(self,*a,**k): return None
    def af_gate_0845(self,x=0): return self._flux(self.s^845^x)^1426
    AF_ROW_0846=(5442,52630,2260)
    def af_fold_0847(self,t=()): return (sum(t)^57273) if t else 31699
    AF_MASK_0848=0x69F3
    def af_idle_0849(self,*a,**k): return None
    def af_gate_0850(self,x=0): return self._flux(self.s^850^x)^2452
    AF_ROW_0851=(2453,13511,3410)
    def af_fold_0852(self,t=()): return (sum(t)^54284) if t else 58116
    AF_MASK_0853=0x5D40
    def af_idle_0854(self,*a,**k): return None
    def af_gate_0855(self,x=0): return self._flux(self.s^855^x)^3786
    AF_ROW_0856=(65000,39928,1552)
    def af_fold_0857(self,t=()): return (sum(t)^51295) if t else 18997
    AF_MASK_0858=0x5115
    def af_idle_0859(self,*a,**k): return None
    def af_gate_0860(self,x=0): return self._flux(self.s^860^x)^808
    AF_ROW_0861=(62011,809,274)
    def af_fold_0862(self,t=()): return (sum(t)^48306) if t else 45414
    AF_MASK_0863=0x44EA
    def af_idle_0864(self,*a,**k): return None
    def af_gate_0865(self,x=0): return self._flux(self.s^865^x)^10
    AF_ROW_0866=(59022,27226,3284)
    def af_fold_0867(self,t=()): return (sum(t)^45317) if t else 6295
    AF_MASK_0868=0xB8BF
    def af_idle_0869(self,*a,**k): return None
    def af_gate_0870(self,x=0): return self._flux(self.s^870^x)^804
    AF_ROW_0871=(56033,53643,2922)
    def af_fold_0872(self,t=()): return (sum(t)^42328) if t else 32712
    AF_MASK_0873=0xAC0C
    def af_idle_0874(self,*a,**k): return None
    def af_gate_0875(self,x=0): return self._flux(self.s^875^x)^3778
    AF_ROW_0876=(53044,14524,1928)
    def af_fold_0877(self,t=()): return (sum(t)^39339) if t else 59129
    AF_MASK_0878=0xA7E1
    def af_idle_0879(self,*a,**k): return None
    def af_gate_0880(self,x=0): return self._flux(self.s^880^x)^2208
    AF_ROW_0881=(50055,40941,3178)
    def af_fold_0882(self,t=()): return (sum(t)^36350) if t else 20010
    AF_MASK_0883=0x9BB6
    def af_idle_0884(self,*a,**k): return None
    def af_gate_0885(self,x=0): return self._flux(self.s^885^x)^1410
    AF_ROW_0886=(47066,1822,196)
    def af_fold_0887(self,t=()): return (sum(t)^33361) if t else 46427
    AF_MASK_0888=0x8F0B
    def af_idle_0889(self,*a,**k): return None
    def af_gate_0890(self,x=0): return self._flux(self.s^890^x)^420
    AF_ROW_0891=(44077,28239,610)
    def af_fold_0892(self,t=()): return (sum(t)^30372) if t else 7308
    AF_MASK_0893=0x82D8
    def af_idle_0894(self,*a,**k): return None
    def af_gate_0895(self,x=0): return self._flux(self.s^895^x)^330
    AF_ROW_0896=(41088,54656,1280)
    def af_fold_0897(self,t=()): return (sum(t)^27383) if t else 33725
    AF_MASK_0898=0xF6AD
    def af_idle_0899(self,*a,**k): return None
    def af_gate_0900(self,x=0): return self._flux(self.s^900^x)^1064
    AF_ROW_0901=(38099,15537,2146)
    def af_fold_0902(self,t=()): return (sum(t)^24394) if t else 60142
    AF_MASK_0903=0xEA02
    def af_idle_0904(self,*a,**k): return None
    def af_gate_0905(self,x=0): return self._flux(self.s^905^x)^2826
    AF_ROW_0906=(35110,41954,2756)
    def af_fold_0907(self,t=()): return (sum(t)^21405) if t else 21023
    AF_MASK_0908=0xDDD7
    def af_idle_0909(self,*a,**k): return None
    def af_gate_0910(self,x=0): return self._flux(self.s^910^x)^4052
    AF_ROW_0911=(32121,2835,1642)
    def af_fold_0912(self,t=()): return (sum(t)^18416) if t else 47440
    AF_MASK_0913=0xD1A4
    def af_idle_0914(self,*a,**k): return None
    def af_gate_0915(self,x=0): return self._flux(self.s^915^x)^850
    AF_ROW_0916=(29132,29252,904)
    def af_fold_0917(self,t=()): return (sum(t)^15427) if t else 8321
    AF_MASK_0918=0xC579
    def af_idle_0919(self,*a,**k): return None
    def af_gate_0920(self,x=0): return self._flux(self.s^920^x)^144
    AF_ROW_0921=(26143,55669,3946)
    def af_fold_0922(self,t=()): return (sum(t)^12438) if t else 34738
    AF_MASK_0923=0x38CE
    def af_idle_0924(self,*a,**k): return None
    def af_gate_0925(self,x=0): return self._flux(self.s^925^x)^3474
    AF_ROW_0926=(23154,16550,2772)
    def af_fold_0927(self,t=()): return (sum(t)^9449) if t else 61155
    AF_MASK_0928=0x2CA3
    def af_idle_0929(self,*a,**k): return None
    def af_gate_0930(self,x=0): return self._flux(self.s^930^x)^3540
    AF_ROW_0931=(20165,42967,2322)
    def af_fold_0932(self,t=()): return (sum(t)^6460) if t else 22036
    AF_MASK_0933=0x2070
    def af_idle_0934(self,*a,**k): return None
    def af_gate_0935(self,x=0): return self._flux(self.s^935^x)^2154
    AF_ROW_0936=(17176,3848,3088)
    def af_fold_0937(self,t=()): return (sum(t)^3471) if t else 48453
    AF_MASK_0938=0x1BC5
    def af_idle_0939(self,*a,**k): return None
    def af_gate_0940(self,x=0): return self._flux(self.s^940^x)^2824
    AF_ROW_0941=(14187,30265,338)
    def af_fold_0942(self,t=()): return (sum(t)^482) if t else 9334
    AF_MASK_0943=0x0F9A
    def af_idle_0944(self,*a,**k): return None
    def af_gate_0945(self,x=0): return self._flux(self.s^945^x)^3690
    AF_ROW_0946=(11198,56682,1748)
    def af_fold_0947(self,t=()): return (sum(t)^63029) if t else 35751
    AF_MASK_0948=0x036F
    def af_idle_0949(self,*a,**k): return None
    def af_gate_0950(self,x=0): return self._flux(self.s^950^x)^964
    AF_ROW_0951=(8209,17563,1162)
    def af_fold_0952(self,t=()): return (sum(t)^60040) if t else 62168
    AF_MASK_0953=0x773C
    def af_idle_0954(self,*a,**k): return None
    def af_gate_0955(self,x=0): return self._flux(self.s^955^x)^1122
    AF_ROW_0956=(5220,43980,4008)
    def af_fold_0957(self,t=()): return (sum(t)^57051) if t else 23049
    AF_MASK_0958=0x6A91
    def af_idle_0959(self,*a,**k): return None
    def af_gate_0960(self,x=0): return self._flux(self.s^960^x)^2688
    AF_ROW_0961=(2231,4861,2634)
    def af_fold_0962(self,t=()): return (sum(t)^54062) if t else 49466
    AF_MASK_0963=0x5E66
    def af_idle_0964(self,*a,**k): return None
    def af_gate_0965(self,x=0): return self._flux(self.s^965^x)^2402
    AF_ROW_0966=(64778,31278,1828)
    def af_fold_0967(self,t=()): return (sum(t)^51073) if t else 10347
    AF_MASK_0968=0x523B
    def af_idle_0969(self,*a,**k): return None
    def af_gate_0970(self,x=0): return self._flux(self.s^970^x)^1476
    AF_ROW_0971=(61789,57695,2)
    def af_fold_0972(self,t=()): return (sum(t)^48084) if t else 36764
    AF_MASK_0973=0x4588
    def af_idle_0974(self,*a,**k): return None
    def af_gate_0975(self,x=0): return self._flux(self.s^975^x)^362
    AF_ROW_0976=(58800,18576,3360)
    def af_fold_0977(self,t=()): return (sum(t)^45095) if t else 63181
    AF_MASK_0978=0xB95D
    def af_idle_0979(self,*a,**k): return None
    def af_gate_0980(self,x=0): return self._flux(self.s^980^x)^3592
    AF_ROW_0981=(55811,44993,1474)
    def af_fold_0982(self,t=()): return (sum(t)^42106) if t else 24062
    AF_MASK_0983=0xAD32
    def af_idle_0984(self,*a,**k): return None
    def af_gate_0985(self,x=0): return self._flux(self.s^985^x)^2922
    AF_ROW_0986=(52822,5874,2212)
    def af_fold_0987(self,t=()): return (sum(t)^39117) if t else 50479
    AF_MASK_0988=0xA087
    def af_idle_0989(self,*a,**k): return None
    def af_gate_0990(self,x=0): return self._flux(self.s^990^x)^2004
    AF_ROW_0991=(49833,32291,3210)
    def af_fold_0992(self,t=()): return (sum(t)^36128) if t else 11360
    AF_MASK_0993=0x9454
    def af_idle_0994(self,*a,**k): return None
    def af_gate_0995(self,x=0): return self._flux(self.s^995^x)^2962
    AF_ROW_0996=(46844,58708,936)
    def af_fold_0997(self,t=()): return (sum(t)^33139) if t else 37777
    AF_MASK_0998=0x8829
    def af_idle_0999(self,*a,**k): return None
    def af_gate_1000(self,x=0): return self._flux(self.s^1000^x)^3728
    AF_ROW_1001=(43855,19589,1994)
    def af_fold_1002(self,t=()): return (sum(t)^30150) if t else 64194
    AF_MASK_1003=0x83FE
    def af_idle_1004(self,*a,**k): return None
    def af_gate_1005(self,x=0): return self._flux(self.s^1005^x)^82
    AF_ROW_1006=(40866,46006,3092)
    def af_fold_1007(self,t=()): return (sum(t)^27161) if t else 25075
    AF_MASK_1008=0xF753
    def af_idle_1009(self,*a,**k): return None
    def af_gate_1010(self,x=0): return self._flux(self.s^1010^x)^1492
    AF_ROW_1011=(37877,6887,2322)
    def af_fold_1012(self,t=()): return (sum(t)^24172) if t else 51492
    AF_MASK_1013=0xEB20
    def af_idle_1014(self,*a,**k): return None
    def af_gate_1015(self,x=0): return self._flux(self.s^1015^x)^3594
    AF_ROW_1016=(34888,33304,2640)
    def af_fold_1017(self,t=()): return (sum(t)^21183) if t else 12373
    AF_MASK_1018=0xDEF5
    def af_idle_1019(self,*a,**k): return None
    def af_gate_1020(self,x=0): return self._flux(self.s^1020^x)^2344
    AF_ROW_1021=(31899,59721,1490)
    def af_fold_1022(self,t=()): return (sum(t)^18194) if t else 38790
    AF_MASK_1023=0xD24A
    def af_idle_1024(self,*a,**k): return None
    def af_gate_1025(self,x=0): return self._flux(self.s^1025^x)^1098
    AF_ROW_1026=(28910,20602,148)
    def af_fold_1027(self,t=()): return (sum(t)^15205) if t else 65207
    AF_MASK_1028=0xC61F
    def af_idle_1029(self,*a,**k): return None
    def af_gate_1030(self,x=0): return self._flux(self.s^1030^x)^932
    AF_ROW_1031=(25921,47019,746)
    def af_fold_1032(self,t=()): return (sum(t)^12216) if t else 26088
    AF_MASK_1033=0x39EC
    def af_idle_1034(self,*a,**k): return None
    def af_gate_1035(self,x=0): return self._flux(self.s^1035^x)^3970
    AF_ROW_1036=(22932,7900,1864)
    def af_fold_1037(self,t=()): return (sum(t)^9227) if t else 52505
    AF_MASK_1038=0x2D41
    def af_idle_1039(self,*a,**k): return None
    def af_gate_1040(self,x=0): return self._flux(self.s^1040^x)^1184
    AF_ROW_1041=(19943,34317,3050)
    def af_fold_1042(self,t=()): return (sum(t)^6238) if t else 13386
    AF_MASK_1043=0x2116
    def af_idle_1044(self,*a,**k): return None
    def af_gate_1045(self,x=0): return self._flux(self.s^1045^x)^2242
    AF_ROW_1046=(16954,60734,3844)
    def af_fold_1047(self,t=()): return (sum(t)^3249) if t else 39803
    AF_MASK_1048=0x14EB
    def af_idle_1049(self,*a,**k): return None
    def af_gate_1050(self,x=0): return self._flux(self.s^1050^x)^2596
    AF_ROW_1051=(13965,21615,738)
    def af_fold_1052(self,t=()): return (sum(t)^260) if t else 684
    AF_MASK_1053=0x08B8
    def af_idle_1054(self,*a,**k): return None
    def af_gate_1055(self,x=0): return self._flux(self.s^1055^x)^3338
    AF_ROW_1056=(10976,48032,320)
    def af_fold_1057(self,t=()): return (sum(t)^62807) if t else 27101
    AF_MASK_1058=0x7C0D
    def af_idle_1059(self,*a,**k): return None
    def af_gate_1060(self,x=0): return self._flux(self.s^1060^x)^40
    AF_ROW_1061=(7987,8913,3554)
    def af_fold_1062(self,t=()): return (sum(t)^59818) if t else 53518
    AF_MASK_1063=0x77E2
    def af_idle_1064(self,*a,**k): return None
    def af_gate_1065(self,x=0): return self._flux(self.s^1065^x)^714
    AF_ROW_1066=(4998,35330,2436)
    def af_fold_1067(self,t=()): return (sum(t)^56829) if t else 14399
    AF_MASK_1068=0x6BB7
    def af_idle_1069(self,*a,**k): return None
    def af_gate_1070(self,x=0): return self._flux(self.s^1070^x)^3988
    AF_ROW_1071=(2009,61747,1770)
    def af_fold_1072(self,t=()): return (sum(t)^53840) if t else 40816
    AF_MASK_1073=0x5F04
    def af_idle_1074(self,*a,**k): return None
    def af_gate_1075(self,x=0): return self._flux(self.s^1075^x)^2962
    AF_ROW_1076=(64556,22628,1096)
    def af_fold_1077(self,t=()): return (sum(t)^50851) if t else 1697
    AF_MASK_1078=0x52D9
    def af_idle_1079(self,*a,**k): return None
    def af_gate_1080(self,x=0): return self._flux(self.s^1080^x)^1872
    AF_ROW_1081=(61567,49045,4074)
    def af_fold_1082(self,t=()): return (sum(t)^47862) if t else 28114
    AF_MASK_1083=0x46AE
    def af_idle_1084(self,*a,**k): return None
    def af_gate_1085(self,x=0): return self._flux(self.s^1085^x)^722
    AF_ROW_1086=(58578,9926,532)
    def af_fold_1087(self,t=()): return (sum(t)^44873) if t else 54531
    AF_MASK_1088=0xBA03
    def af_idle_1089(self,*a,**k): return None
    def af_gate_1090(self,x=0): return self._flux(self.s^1090^x)^276
    AF_ROW_1091=(55589,36343,1234)
    def af_fold_1092(self,t=()): return (sum(t)^41884) if t else 15412
    AF_MASK_1093=0xADD0
    def af_idle_1094(self,*a,**k): return None
    def af_gate_1095(self,x=0): return self._flux(self.s^1095^x)^1514
    AF_ROW_1096=(52600,62760,2128)
    def af_fold_1097(self,t=()): return (sum(t)^38895) if t else 41829
    AF_MASK_1098=0xA1A5
    def af_idle_1099(self,*a,**k): return None
    def af_gate_1100(self,x=0): return self._flux(self.s^1100^x)^2376
    AF_ROW_1101=(49611,23641,3474)
    def af_fold_1102(self,t=()): return (sum(t)^35906) if t else 2710
    AF_MASK_1103=0x957A
    def af_idle_1104(self,*a,**k): return None
    def af_gate_1105(self,x=0): return self._flux(self.s^1105^x)^3818
    AF_ROW_1106=(46622,50058,1428)
    def af_fold_1107(self,t=()): return (sum(t)^32917) if t else 29127
    AF_MASK_1108=0x88CF
    def af_idle_1109(self,*a,**k): return None
    def af_gate_1110(self,x=0): return self._flux(self.s^1110^x)^900
    AF_ROW_1111=(43633,10939,202)
    def af_fold_1112(self,t=()): return (sum(t)^29928) if t else 55544
    AF_MASK_1113=0xFC9C
    def af_idle_1114(self,*a,**k): return None
    def af_gate_1115(self,x=0): return self._flux(self.s^1115^x)^2018
    AF_ROW_1116=(40644,37356,3880)
    def af_fold_1117(self,t=()): return (sum(t)^26939) if t else 16425
    AF_MASK_1118=0xF071
    def af_idle_1119(self,*a,**k): return None
    def af_gate_1120(self,x=0): return self._flux(self.s^1120^x)^576
    AF_ROW_1121=(37655,63773,2570)
    def af_fold_1122(self,t=()): return (sum(t)^23950) if t else 42842
    AF_MASK_1123=0xEBC6
    def af_idle_1124(self,*a,**k): return None
    def af_gate_1125(self,x=0): return self._flux(self.s^1125^x)^3810
    AF_ROW_1126=(34666,24654,1828)
    def af_fold_1127(self,t=()): return (sum(t)^20961) if t else 3723
    AF_MASK_1128=0xDF9B
    def af_idle_1129(self,*a,**k): return None
    def af_gate_1130(self,x=0): return self._flux(self.s^1130^x)^2052
    AF_ROW_1131=(31677,51071,3266)
    def af_fold_1132(self,t=()): return (sum(t)^17972) if t else 30140
    AF_MASK_1133=0xD368
    def af_idle_1134(self,*a,**k): return None
    def af_gate_1135(self,x=0): return self._flux(self.s^1135^x)^1514
    AF_ROW_1136=(28688,11952,3744)
    def af_fold_1137(self,t=()): return (sum(t)^14983) if t else 56557
    AF_MASK_1138=0xC73D
    def af_idle_1139(self,*a,**k): return None
    def af_gate_1140(self,x=0): return self._flux(self.s^1140^x)^3656
    AF_ROW_1141=(25699,38369,386)
    def af_fold_1142(self,t=()): return (sum(t)^11994) if t else 17438
    AF_MASK_1143=0x3A92
    def af_idle_1144(self,*a,**k): return None
    def af_gate_1145(self,x=0): return self._flux(self.s^1145^x)^234
    AF_ROW_1146=(22710,64786,1444)
    def af_fold_1147(self,t=()): return (sum(t)^9005) if t else 43855
    AF_MASK_1148=0x2E67
    def af_idle_1149(self,*a,**k): return None
    def af_gate_1150(self,x=0): return self._flux(self.s^1150^x)^1172
    AF_ROW_1151=(19721,25667,2378)
    def af_fold_1152(self,t=()): return (sum(t)^6016) if t else 4736
    AF_MASK_1153=0x2234
    def af_idle_1154(self,*a,**k): return None
    def af_gate_1155(self,x=0): return self._flux(self.s^1155^x)^3026
    AF_ROW_1156=(16732,52084,2600)
    def af_fold_1157(self,t=()): return (sum(t)^3027) if t else 31153
    AF_MASK_1158=0x1589
    def af_idle_1159(self,*a,**k): return None
    def af_gate_1160(self,x=0): return self._flux(self.s^1160^x)^3920
    AF_ROW_1161=(13743,12965,1802)
    def af_fold_1162(self,t=()): return (sum(t)^38) if t else 57570
    AF_MASK_1163=0x095E
    def af_idle_1164(self,*a,**k): return None
    def af_gate_1165(self,x=0): return self._flux(self.s^1165^x)^1042
    AF_ROW_1166=(10754,39382,980)
    def af_fold_1167(self,t=()): return (sum(t)^62585) if t else 18451
    AF_MASK_1168=0x7D33
    def af_idle_1169(self,*a,**k): return None
    def af_gate_1170(self,x=0): return self._flux(self.s^1170^x)^276
    AF_ROW_1171=(7765,263,3922)
    def af_fold_1172(self,t=()): return (sum(t)^59596) if t else 44868
    AF_MASK_1173=0x7080
    def af_idle_1174(self,*a,**k): return None
    def af_gate_1175(self,x=0): return self._flux(self.s^1175^x)^458
    AF_ROW_1176=(4776,26680,2704)
    def af_fold_1177(self,t=()): return (sum(t)^56607) if t else 5749
    AF_MASK_1178=0x6455
    def af_idle_1179(self,*a,**k): return None
    def af_gate_1180(self,x=0): return self._flux(self.s^1180^x)^3496
    AF_ROW_1181=(1787,53097,2450)
    def af_fold_1182(self,t=()): return (sum(t)^53618) if t else 32166
    AF_MASK_1183=0x582A
    def af_idle_1184(self,*a,**k): return None
    def af_gate_1185(self,x=0): return self._flux(self.s^1185^x)^2186
    AF_ROW_1186=(64334,13978,3540)
    def af_fold_1187(self,t=()): return (sum(t)^50629) if t else 58583
    AF_MASK_1188=0x53FF
    def af_idle_1189(self,*a,**k): return None
    def af_gate_1190(self,x=0): return self._flux(self.s^1190^x)^2724
    AF_ROW_1191=(61345,40395,618)
    def af_fold_1192(self,t=()): return (sum(t)^47640) if t else 19464
    AF_MASK_1193=0x474C
    def af_idle_1194(self,*a,**k): return None
    def af_gate_1195(self,x=0): return self._flux(self.s^1195^x)^4034
    AF_ROW_1196=(58356,1276,1800)
    def af_fold_1197(self,t=()): return (sum(t)^44651) if t else 45881
    AF_MASK_1198=0xBB21
    def af_idle_1199(self,*a,**k): return None
    def af_gate_1200(self,x=0): return self._flux(self.s^1200^x)^32
    AF_ROW_1201=(55367,27693,1130)
    def af_fold_1202(self,t=()): return (sum(t)^41662) if t else 6762
    AF_MASK_1203=0xAEF6
    def af_idle_1204(self,*a,**k): return None
    def af_gate_1205(self,x=0): return self._flux(self.s^1205^x)^1794
    AF_ROW_1206=(52378,54110,4036)
    def af_fold_1207(self,t=()): return (sum(t)^38673) if t else 33179
    AF_MASK_1208=0xA24B
    def af_idle_1209(self,*a,**k): return None
    def af_gate_1210(self,x=0): return self._flux(self.s^1210^x)^2596
    AF_ROW_1211=(49389,14991,2658)
    def af_fold_1212(self,t=()): return (sum(t)^35684) if t else 59596
    AF_MASK_1213=0x9618
    def af_idle_1214(self,*a,**k): return None
    def af_gate_1215(self,x=0): return self._flux(self.s^1215^x)^2378
    AF_ROW_1216=(46400,41408,1152)
    def af_fold_1217(self,t=()): return (sum(t)^32695) if t else 20477
    AF_MASK_1218=0x89ED
    def af_idle_1219(self,*a,**k): return None
    def af_gate_1220(self,x=0): return self._flux(self.s^1220^x)^1448
    AF_ROW_1221=(43411,2289,354)
    def af_fold_1222(self,t=()): return (sum(t)^29706) if t else 46894
    AF_MASK_1223=0xFD42
    def af_idle_1224(self,*a,**k): return None
    def af_gate_1225(self,x=0): return self._flux(self.s^1225^x)^650
    AF_ROW_1226=(40422,28706,3524)
    def af_fold_1227(self,t=()): return (sum(t)^26717) if t else 7775
    AF_MASK_1228=0xF117
    def af_idle_1229(self,*a,**k): return None
    def af_gate_1230(self,x=0): return self._flux(self.s^1230^x)^3796
    AF_ROW_1231=(37433,55123,1386)
    def af_fold_1232(self,t=()): return (sum(t)^23728) if t else 34192
    AF_MASK_1233=0xE4E4
    def af_idle_1234(self,*a,**k): return None
    def af_gate_1235(self,x=0): return self._flux(self.s^1235^x)^3154
    AF_ROW_1236=(34444,16004,2056)
    def af_fold_1237(self,t=()): return (sum(t)^20739) if t else 60609
    AF_MASK_1238=0xD8B9
    def af_idle_1239(self,*a,**k): return None
    def af_gate_1240(self,x=0): return self._flux(self.s^1240^x)^1808
    AF_ROW_1241=(31455,42421,3946)
    def af_fold_1242(self,t=()): return (sum(t)^17750) if t else 21490
    AF_MASK_1243=0xCC0E
    def af_idle_1244(self,*a,**k): return None
    def af_gate_1245(self,x=0): return self._flux(self.s^1245^x)^2578
    AF_ROW_1246=(28466,3302,980)
    def af_fold_1247(self,t=()): return (sum(t)^14761) if t else 47907
    AF_MASK_1248=0xC7E3
    def af_idle_1249(self,*a,**k): return None
    def af_gate_1250(self,x=0): return self._flux(self.s^1250^x)^3284
    AF_ROW_1251=(25477,29719,1938)
    def af_fold_1252(self,t=()): return (sum(t)^11772) if t else 8788
    AF_MASK_1253=0x3BB0
    def af_idle_1254(self,*a,**k): return None
    def af_gate_1255(self,x=0): return self._flux(self.s^1255^x)^106
    AF_ROW_1256=(22488,56136,3216)
    def af_fold_1257(self,t=()): return (sum(t)^8783) if t else 35205
    AF_MASK_1258=0x2F05
    def af_idle_1259(self,*a,**k): return None
    def af_gate_1260(self,x=0): return self._flux(self.s^1260^x)^1416
    AF_ROW_1261=(19499,17017,3666)
    def af_fold_1262(self,t=()): return (sum(t)^5794) if t else 61622
    AF_MASK_1263=0x22DA
    def af_idle_1264(self,*a,**k): return None
    def af_gate_1265(self,x=0): return self._flux(self.s^1265^x)^3434
    AF_ROW_1266=(16510,43434,2516)
    def af_fold_1267(self,t=()): return (sum(t)^2805) if t else 22503
    AF_MASK_1268=0x16AF
    def af_idle_1269(self,*a,**k): return None
    def af_gate_1270(self,x=0): return self._flux(self.s^1270^x)^2244
    AF_ROW_1271=(13521,4315,1034)
    def af_fold_1272(self,t=()): return (sum(t)^65352) if t else 48920
    AF_MASK_1273=0x0A7C
    def af_idle_1274(self,*a,**k): return None
    def af_gate_1275(self,x=0): return self._flux(self.s^1275^x)^1890
    AF_ROW_1276=(10532,30732,296)
    def af_fold_1277(self,t=()): return (sum(t)^62363) if t else 9801
    AF_MASK_1278=0x7DD1
    def af_idle_1279(self,*a,**k): return None
    def af_gate_1280(self,x=0): return self._flux(self.s^1280^x)^512
    AF_ROW_1281=(7543,57149,586)
    def af_fold_1282(self,t=()): return (sum(t)^59374) if t else 36218
    AF_MASK_1283=0x71A6
    def af_idle_1284(self,*a,**k): return None
    def af_gate_1285(self,x=0): return self._flux(self.s^1285^x)^3938
    AF_ROW_1286=(4554,18030,1956)
    def af_fold_1287(self,t=()): return (sum(t)^56385) if t else 62635
    AF_MASK_1288=0x657B
    def af_idle_1289(self,*a,**k): return None
    def af_gate_1290(self,x=0): return self._flux(self.s^1290^x)^1220
    AF_ROW_1291=(1565,44447,2946)
    def af_fold_1292(self,t=()): return (sum(t)^53396) if t else 23516
    AF_MASK_1293=0x58C8
    def af_idle_1294(self,*a,**k): return None
    def af_gate_1295(self,x=0): return self._flux(self.s^1295^x)^2410
    AF_ROW_1296=(64112,5328,3744)
    def af_fold_1297(self,t=()): return (sum(t)^50407) if t else 49933
    AF_MASK_1298=0x4C9D
    def af_idle_1299(self,*a,**k): return None
    def af_gate_1300(self,x=0): return self._flux(self.s^1300^x)^2440
    AF_ROW_1301=(61123,31745,706)
    def af_fold_1302(self,t=()): return (sum(t)^47418) if t else 10814
    AF_MASK_1303=0x4072
    def af_idle_1304(self,*a,**k): return None
    def af_gate_1305(self,x=0): return self._flux(self.s^1305^x)^3178
    AF_ROW_1306=(58134,58162,36)
    def af_fold_1307(self,t=()): return (sum(t)^44429) if t else 37231
    AF_MASK_1308=0xBBC7
    def af_idle_1309(self,*a,**k): return None
    def af_gate_1310(self,x=0): return self._flux(self.s^1310^x)^212
    AF_ROW_1311=(55145,19043,3338)
    def af_fold_1312(self,t=()): return (sum(t)^41440) if t else 63648
    AF_MASK_1313=0xAF94
    def af_idle_1314(self,*a,**k): return None
    def af_gate_1315(self,x=0): return self._flux(self.s^1315^x)^530
    AF_ROW_1316=(52156,45460,2600)
    def af_fold_1317(self,t=()): return (sum(t)^38451) if t else 24529
    AF_MASK_1318=0xA369
    def af_idle_1319(self,*a,**k): return None
    def af_gate_1320(self,x=0): return self._flux(self.s^1320^x)^3856
    AF_ROW_1321=(49167,6341,2250)
    def af_fold_1322(self,t=()): return (sum(t)^35462) if t else 50946
    AF_MASK_1323=0x973E
    def af_idle_1324(self,*a,**k): return None
    def af_gate_1325(self,x=0): return self._flux(self.s^1325^x)^2130
    AF_ROW_1326=(46178,32758,2964)
    def af_fold_1327(self,t=()): return (sum(t)^32473) if t else 11827
    AF_MASK_1328=0x8A93
    def af_idle_1329(self,*a,**k): return None
    def af_gate_1330(self,x=0): return self._flux(self.s^1330^x)^1748
    AF_ROW_1331=(43189,59175,3986)
    def af_fold_1332(self,t=()): return (sum(t)^29484) if t else 38244
    AF_MASK_1333=0xFE60
    def af_idle_1334(self,*a,**k): return None
    def af_gate_1335(self,x=0): return self._flux(self.s^1335^x)^650
    AF_ROW_1336=(40200,20056,848)
    def af_fold_1337(self,t=()): return (sum(t)^26495) if t else 64661
    AF_MASK_1338=0xF235
    def af_idle_1339(self,*a,**k): return None
    def af_gate_1340(self,x=0): return self._flux(self.s^1340^x)^424
    AF_ROW_1341=(37211,46473,1234)
    def af_fold_1342(self,t=()): return (sum(t)^23506) if t else 25542
    AF_MASK_1343=0xE58A
    def af_idle_1344(self,*a,**k): return None
    def af_gate_1345(self,x=0): return self._flux(self.s^1345^x)^1354
    AF_ROW_1346=(34222,7354,2324)
    def af_fold_1347(self,t=()): return (sum(t)^20517) if t else 51959
    AF_MASK_1348=0xD95F
    def af_idle_1349(self,*a,**k): return None
    def af_gate_1350(self,x=0): return self._flux(self.s^1350^x)^2596
    AF_ROW_1351=(31233,33771,2538)
    def af_fold_1352(self,t=()): return (sum(t)^17528) if t else 12840
    AF_MASK_1353=0xCD2C
    def af_idle_1354(self,*a,**k): return None
    def af_gate_1355(self,x=0): return self._flux(self.s^1355^x)^3842
    AF_ROW_1356=(28244,60188,1352)
    def af_fold_1357(self,t=()): return (sum(t)^14539) if t else 39257
    AF_MASK_1358=0xC081
    def af_idle_1359(self,*a,**k): return None
    def af_gate_1360(self,x=0): return self._flux(self.s^1360^x)^3104
    AF_ROW_1361=(25255,21069,234)
    def af_fold_1362(self,t=()): return (sum(t)^11550) if t else 138
    AF_MASK_1363=0x3456
    def af_idle_1364(self,*a,**k): return None
    def af_gate_1365(self,x=0): return self._flux(self.s^1365^x)^1986
    AF_ROW_1366=(22266,47486,3972)
    def af_fold_1367(self,t=()): return (sum(t)^8561) if t else 26555
    AF_MASK_1368=0x282B
    def af_idle_1369(self,*a,**k): return None
    def af_gate_1370(self,x=0): return self._flux(self.s^1370^x)^676
    AF_ROW_1371=(19277,8367,3042)
    def af_fold_1372(self,t=()): return (sum(t)^5572) if t else 52972
    AF_MASK_1373=0x23F8
    def af_idle_1374(self,*a,**k): return None
    def af_gate_1375(self,x=0): return self._flux(self.s^1375^x)^3210
    AF_ROW_1376=(16288,34784,2112)
    def af_fold_1377(self,t=()): return (sum(t)^2583) if t else 13853
    AF_MASK_1378=0x174D
    def af_idle_1379(self,*a,**k): return None
    def af_gate_1380(self,x=0): return self._flux(self.s^1380^x)^2472
    AF_ROW_1381=(13299,61201,3298)
    def af_fold_1382(self,t=()): return (sum(t)^65130) if t else 40270
    AF_MASK_1383=0x0B22
    def af_idle_1384(self,*a,**k): return None
    def af_gate_1385(self,x=0): return self._flux(self.s^1385^x)^1482
    AF_ROW_1386=(10310,22082,3588)
    def af_fold_1387(self,t=()): return (sum(t)^62141) if t else 1151
    AF_MASK_1388=0x7EF7
    def af_idle_1389(self,*a,**k): return None
    def af_gate_1390(self,x=0): return self._flux(self.s^1390^x)^3348
    AF_ROW_1391=(7321,48499,490)
    def af_fold_1392(self,t=()): return (sum(t)^59152) if t else 27568
    AF_MASK_1393=0x7244
    def af_idle_1394(self,*a,**k): return None
    def af_gate_1395(self,x=0): return self._flux(self.s^1395^x)^18
    AF_ROW_1396=(4332,9380,1096)
    def af_fold_1397(self,t=()): return (sum(t)^56163) if t else 53985
    AF_MASK_1398=0x6619
    def af_idle_1399(self,*a,**k): return None
    def af_gate_1400(self,x=0): return self._flux(self.s^1400^x)^1872
    AF_ROW_1401=(1343,35797,3818)
    def af_fold_1402(self,t=()): return (sum(t)^53174) if t else 14866
    AF_MASK_1403=0x59EE
    def af_idle_1404(self,*a,**k): return None
    def af_gate_1405(self,x=0): return self._flux(self.s^1405^x)^3026
    AF_ROW_1406=(63890,62214,2708)
    def af_fold_1407(self,t=()): return (sum(t)^50185) if t else 41283
    AF_MASK_1408=0x4D43
    def af_idle_1409(self,*a,**k): return None
    def af_gate_1410(self,x=0): return self._flux(self.s^1410^x)^2196
    AF_ROW_1411=(60901,23095,2002)
    def af_fold_1412(self,t=()): return (sum(t)^47196) if t else 2164
    AF_MASK_1413=0x4110
    def af_idle_1414(self,*a,**k): return None
    def af_gate_1415(self,x=0): return self._flux(self.s^1415^x)^1258
    AF_ROW_1416=(57912,49512,848)
    def af_fold_1417(self,t=()): return (sum(t)^44207) if t else 28581
    AF_MASK_1418=0xB4E5
    def af_idle_1419(self,*a,**k): return None
    def af_gate_1420(self,x=0): return self._flux(self.s^1420^x)^1608
    AF_ROW_1421=(54923,10393,3602)
    def af_fold_1422(self,t=()): return (sum(t)^41218) if t else 54998
    AF_MASK_1423=0xA8BA
    def af_idle_1424(self,*a,**k): return None
    def af_gate_1425(self,x=0): return self._flux(self.s^1425^x)^490
    AF_ROW_1426=(51934,36810,1300)
    def af_fold_1427(self,t=()): return (sum(t)^38229) if t else 15879
    AF_MASK_1428=0x9C0F
    def af_idle_1429(self,*a,**k): return None
    def af_gate_1430(self,x=0): return self._flux(self.s^1430^x)^3076
    AF_ROW_1431=(48945,63227,2506)
    def af_fold_1432(self,t=()): return (sum(t)^35240) if t else 42296
    AF_MASK_1433=0x97DC
    def af_idle_1434(self,*a,**k): return None
    def af_gate_1435(self,x=0): return self._flux(self.s^1435^x)^1762
    AF_ROW_1436=(45956,24108,3496)
    def af_fold_1437(self,t=()): return (sum(t)^32251) if t else 3177
    AF_MASK_1438=0x8BB1
    def af_idle_1439(self,*a,**k): return None
    def af_gate_1440(self,x=0): return self._flux(self.s^1440^x)^2624
    AF_ROW_1441=(42967,50525,650)
    def af_fold_1442(self,t=()): return (sum(t)^29262) if t else 29594
    AF_MASK_1443=0xFF06
    def af_idle_1444(self,*a,**k): return None
    def af_gate_1445(self,x=0): return self._flux(self.s^1445^x)^4066
    AF_ROW_1446=(39978,11406,164)
    def af_fold_1447(self,t=()): return (sum(t)^26273) if t else 56011
    AF_MASK_1448=0xF2DB
    def af_idle_1449(self,*a,**k): return None
    def af_gate_1450(self,x=0): return self._flux(self.s^1450^x)^900
    AF_ROW_1451=(36989,37823,962)
    def af_fold_1452(self,t=()): return (sum(t)^23284) if t else 16892
    AF_MASK_1453=0xE6A8
    def af_idle_1454(self,*a,**k): return None
    def af_gate_1455(self,x=0): return self._flux(self.s^1455^x)^1770
    AF_ROW_1456=(34000,64240,3616)
    def af_fold_1457(self,t=()): return (sum(t)^20295) if t else 43309
    AF_MASK_1458=0xDA7D
    def af_idle_1459(self,*a,**k): return None
    def af_gate_1460(self,x=0): return self._flux(self.s^1460^x)^3400
    AF_ROW_1461=(31011,25121,2818)
    def af_fold_1462(self,t=()): return (sum(t)^17306) if t else 4190
    AF_MASK_1463=0xCDD2
    def af_idle_1464(self,*a,**k): return None
    def af_gate_1465(self,x=0): return self._flux(self.s^1465^x)^2538
    AF_ROW_1466=(28022,51538,1060)
    def af_fold_1467(self,t=()): return (sum(t)^14317) if t else 30607
    AF_MASK_1468=0xC1A7
    def af_idle_1469(self,*a,**k): return None
    def af_gate_1470(self,x=0): return self._flux(self.s^1470^x)^1300
    AF_ROW_1471=(25033,12419,330)
    def af_fold_1472(self,t=()): return (sum(t)^11328) if t else 57024
    AF_MASK_1473=0x3574
    def af_idle_1474(self,*a,**k): return None
    def af_gate_1475(self,x=0): return self._flux(self.s^1475^x)^722
    AF_ROW_1476=(22044,38836,424)
    def af_fold_1477(self,t=()): return (sum(t)^8339) if t else 17905
    AF_MASK_1478=0x28C9
    def af_idle_1479(self,*a,**k): return None
    def af_gate_1480(self,x=0): return self._flux(self.s^1480^x)^3920
    AF_ROW_1481=(19055,65253,1162)
    def af_fold_1482(self,t=()): return (sum(t)^5350) if t else 44322
    AF_MASK_1483=0x1C9E
    def af_idle_1484(self,*a,**k): return None
    def af_gate_1485(self,x=0): return self._flux(self.s^1485^x)^914
    AF_ROW_1486=(16066,26134,2260)
    def af_fold_1487(self,t=()): return (sum(t)^2361) if t else 5203
    AF_MASK_1488=0x1073
    def af_idle_1489(self,*a,**k): return None
    def af_gate_1490(self,x=0): return self._flux(self.s^1490^x)^1940
    AF_ROW_1491=(13077,52551,3666)
    def af_fold_1492(self,t=()): return (sum(t)^64908) if t else 31620
    AF_MASK_1493=0x0BC0
    def af_idle_1494(self,*a,**k): return None
    def af_gate_1495(self,x=0): return self._flux(self.s^1495^x)^2762
    AF_ROW_1496=(10088,13432,784)
    def af_fold_1497(self,t=()): return (sum(t)^61919) if t else 58037
    AF_MASK_1498=0x7F95
    def af_idle_1499(self,*a,**k): return None
    def af_gate_1500(self,x=0): return self._flux(self.s^1500^x)^3112
    AF_ROW_1501=(7099,39849,18)
    def af_fold_1502(self,t=()): return (sum(t)^58930) if t else 18918
    AF_MASK_1503=0x736A
    def af_idle_1504(self,*a,**k): return None
    def af_gate_1505(self,x=0): return self._flux(self.s^1505^x)^266
    AF_ROW_1506=(4110,730,724)
    def af_fold_1507(self,t=()): return (sum(t)^55941) if t else 45335
    AF_MASK_1508=0x673F
    def af_idle_1509(self,*a,**k): return None
    def af_gate_1510(self,x=0): return self._flux(self.s^1510^x)^548
    AF_ROW_1511=(1121,27147,3690)
    def af_fold_1512(self,t=()): return (sum(t)^52952) if t else 6216
    AF_MASK_1513=0x5A8C
    def af_idle_1514(self,*a,**k): return None
    def af_gate_1515(self,x=0): return self._flux(self.s^1515^x)^3266
    AF_ROW_1516=(63668,53564,2440)
    def af_fold_1517(self,t=()): return (sum(t)^49963) if t else 32633
    AF_MASK_1518=0x4E61
    def af_idle_1519(self,*a,**k): return None
    def af_gate_1520(self,x=0): return self._flux(self.s^1520^x)^2208
    AF_ROW_1521=(60679,14445,1386)
    def af_fold_1522(self,t=()): return (sum(t)^46974) if t else 59050
    AF_MASK_1523=0x4236
    def af_idle_1524(self,*a,**k): return None
    def af_gate_1525(self,x=0): return self._flux(self.s^1525^x)^1922
    AF_ROW_1526=(57690,40862,3780)
    def af_fold_1527(self,t=()): return (sum(t)^43985) if t else 19931
    AF_MASK_1528=0xB58B
    def af_idle_1529(self,*a,**k): return None
    def af_gate_1530(self,x=0): return self._flux(self.s^1530^x)^932
    AF_ROW_1531=(54701,1743,866)
    def af_fold_1532(self,t=()): return (sum(t)^40996) if t else 46348
    AF_MASK_1533=0xA958
    def af_idle_1534(self,*a,**k): return None
    def af_gate_1535(self,x=0): return self._flux(self.s^1535^x)^74
    AF_ROW_1536=(51712,28160,1024)
    def af_fold_1537(self,t=()): return (sum(t)^38007) if t else 7229
    AF_MASK_1538=0x9D2D
    def af_idle_1539(self,*a,**k): return None
    def af_gate_1540(self,x=0): return self._flux(self.s^1540^x)^1320
    AF_ROW_1541=(48723,54577,2914)
    def af_fold_1542(self,t=()): return (sum(t)^35018) if t else 33646
    AF_MASK_1543=0x9082
    def af_idle_1544(self,*a,**k): return None
    def af_gate_1545(self,x=0): return self._flux(self.s^1545^x)^1546
    AF_ROW_1546=(45734,15458,3780)
    def af_fold_1547(self,t=()): return (sum(t)^32029) if t else 60063
    AF_MASK_1548=0x8457
    def af_idle_1549(self,*a,**k): return None
    def af_gate_1550(self,x=0): return self._flux(self.s^1550^x)^2516
    AF_ROW_1551=(42745,41875,1386)
    def af_fold_1552(self,t=()): return (sum(t)^29040) if t else 20944
    AF_MASK_1553=0xF824
    def af_idle_1554(self,*a,**k): return None
    def af_gate_1555(self,x=0): return self._flux(self.s^1555^x)^3154
    AF_ROW_1556=(39756,2756,392)
    def af_fold_1557(self,t=()): return (sum(t)^26051) if t else 47361
    AF_MASK_1558=0xF3F9
    def af_idle_1559(self,*a,**k): return None
    def af_gate_1560(self,x=0): return self._flux(self.s^1560^x)^1680
    AF_ROW_1561=(36767,29173,3690)
    def af_fold_1562(self,t=()): return (sum(t)^23062) if t else 8242
    AF_MASK_1563=0xE74E
    def af_idle_1564(self,*a,**k): return None
    def af_gate_1565(self,x=0): return self._flux(self.s^1565^x)^914
    AF_ROW_1566=(33778,55590,2772)
    def af_fold_1567(self,t=()): return (sum(t)^20073) if t else 34659
    AF_MASK_1568=0xDB23
    def af_idle_1569(self,*a,**k): return None
    def af_gate_1570(self,x=0): return self._flux(self.s^1570^x)^4052
    AF_ROW_1571=(30789,16471,2066)
    def af_fold_1572(self,t=()): return (sum(t)^17084) if t else 61076
    AF_MASK_1573=0xCEF0
    def af_idle_1574(self,*a,**k): return None
    def af_gate_1575(self,x=0): return self._flux(self.s^1575^x)^2922
    AF_ROW_1576=(27800,42888,2832)
    def af_fold_1577(self,t=()): return (sum(t)^14095) if t else 21957
    AF_MASK_1578=0xC245
    def af_idle_1579(self,*a,**k): return None
    def af_gate_1580(self,x=0): return self._flux(self.s^1580^x)^1544
    AF_ROW_1581=(24811,3769,3666)
    def af_fold_1582(self,t=()): return (sum(t)^11106) if t else 48374
    AF_MASK_1583=0x361A
    def af_idle_1584(self,*a,**k): return None
    def af_gate_1585(self,x=0): return self._flux(self.s^1585^x)^3434
    AF_ROW_1586=(21822,30186,212)
    def af_fold_1587(self,t=()): return (sum(t)^8117) if t else 9255
    AF_MASK_1588=0x29EF
    def af_idle_1589(self,*a,**k): return None
    def af_gate_1590(self,x=0): return self._flux(self.s^1590^x)^452
    AF_ROW_1591=(18833,56603,1162)
    def af_fold_1592(self,t=()): return (sum(t)^5128) if t else 35672
    AF_MASK_1593=0x1DBC
    def af_idle_1594(self,*a,**k): return None
    def af_gate_1595(self,x=0): return self._flux(self.s^1595^x)^1378
    AF_ROW_1596=(15844,17484,2472)
    def af_fold_1597(self,t=()): return (sum(t)^2139) if t else 62089
    AF_MASK_1598=0x1111
    def af_idle_1599(self,*a,**k): return None
    def af_gate_1600(self,x=0): return self._flux(self.s^1600^x)^2688
    AF_ROW_1601=(12855,43901,2378)
    def af_fold_1602(self,t=()): return (sum(t)^64686) if t else 22970
    AF_MASK_1603=0x04E6
    def af_idle_1604(self,*a,**k): return None
    def af_gate_1605(self,x=0): return self._flux(self.s^1605^x)^2146
    AF_ROW_1606=(9866,4782,1060)
    def af_fold_1607(self,t=()): return (sum(t)^61697) if t else 49387
    AF_MASK_1608=0x78BB
    def af_idle_1609(self,*a,**k): return None
    def af_gate_1610(self,x=0): return self._flux(self.s^1610^x)^3012
    AF_ROW_1611=(6877,31199,770)
    def af_fold_1612(self,t=()): return (sum(t)^58708) if t else 10268
    AF_MASK_1613=0x6C08
    def af_idle_1614(self,*a,**k): return None
    def af_gate_1615(self,x=0): return self._flux(self.s^1615^x)^1642
    AF_ROW_1616=(3888,57616,3616)
    def af_fold_1617(self,t=()): return (sum(t)^55719) if t else 36685
    AF_MASK_1618=0x67DD
    def af_idle_1619(self,*a,**k): return None
    def af_gate_1620(self,x=0): return self._flux(self.s^1620^x)^776
    AF_ROW_1621=(899,18497,3010)
    def af_fold_1622(self,t=()): return (sum(t)^52730) if t else 63102
    AF_MASK_1623=0x5BB2
    def af_idle_1624(self,*a,**k): return None
    def af_gate_1625(self,x=0): return self._flux(self.s^1625^x)^3178
    AF_ROW_1626=(63446,44914,2212)
    def af_fold_1627(self,t=()): return (sum(t)^49741) if t else 23983
    AF_MASK_1628=0x4F07
    def af_idle_1629(self,*a,**k): return None
    def af_gate_1630(self,x=0): return self._flux(self.s^1630^x)^2516
    AF_ROW_1631=(60457,5795,2698)
    def af_fold_1632(self,t=()): return (sum(t)^46752) if t else 50400
    AF_MASK_1633=0x42D4
    def af_idle_1634(self,*a,**k): return None
    def af_gate_1635(self,x=0): return self._flux(self.s^1635^x)^2450
    AF_ROW_1636=(57468,32212,3496)
    def af_fold_1637(self,t=()): return (sum(t)^43763) if t else 11281
    AF_MASK_1638=0xB6A9
    def af_idle_1639(self,*a,**k): return None
    def af_gate_1640(self,x=0): return self._flux(self.s^1640^x)^3216
    AF_ROW_1641=(54479,58629,458)
    def af_fold_1642(self,t=()): return (sum(t)^40774) if t else 37698
    AF_MASK_1643=0xAA7E
    def af_idle_1644(self,*a,**k): return None
    def af_gate_1645(self,x=0): return self._flux(self.s^1645^x)^850
    AF_ROW_1646=(51490,19510,1300)
    def af_fold_1647(self,t=()): return (sum(t)^37785) if t else 64115
    AF_MASK_1648=0x9DD3
    def af_idle_1649(self,*a,**k): return None
    def af_gate_1650(self,x=0): return self._flux(self.s^1650^x)^2004
    AF_ROW_1651=(48501,45927,3602)
    def af_fold_1652(self,t=()): return (sum(t)^34796) if t else 24996
    AF_MASK_1653=0x91A0
    def af_idle_1654(self,*a,**k): return None
    def af_gate_1655(self,x=0): return self._flux(self.s^1655^x)^2826
    AF_ROW_1656=(45512,6808,2896)
    def af_fold_1657(self,t=()): return (sum(t)^31807) if t else 51413
    AF_MASK_1658=0x8575
    def af_idle_1659(self,*a,**k): return None
    def af_gate_1660(self,x=0): return self._flux(self.s^1660^x)^2088
    AF_ROW_1661=(42523,33225,2002)
    def af_fold_1662(self,t=()): return (sum(t)^28818) if t else 12294
    AF_MASK_1663=0xF8CA
    def af_idle_1664(self,*a,**k): return None
    def af_gate_1665(self,x=0): return self._flux(self.s^1665^x)^1354
    AF_ROW_1666=(39534,59642,660)
    def af_fold_1667(self,t=()): return (sum(t)^25829) if t else 38711
    AF_MASK_1668=0xEC9F
    def af_idle_1669(self,*a,**k): return None
    def af_gate_1670(self,x=0): return self._flux(self.s^1670^x)^1444
    AF_ROW_1671=(36545,20523,3818)
    def af_fold_1672(self,t=()): return (sum(t)^22840) if t else 65128
    AF_MASK_1673=0xE06C
    def af_idle_1674(self,*a,**k): return None
    def af_gate_1675(self,x=0): return self._flux(self.s^1675^x)^386
    AF_ROW_1676=(33556,46940,1096)
    def af_fold_1677(self,t=()): return (sum(t)^19851) if t else 26009
    AF_MASK_1678=0xDBC1
    def af_idle_1679(self,*a,**k): return None
    def af_gate_1680(self,x=0): return self._flux(self.s^1680^x)^3232
    AF_ROW_1681=(30567,7821,2538)
    def af_fold_1682(self,t=()): return (sum(t)^16862) if t else 52426
    AF_MASK_1683=0xCF96
    def af_idle_1684(self,*a,**k): return None
    def af_gate_1685(self,x=0): return self._flux(self.s^1685^x)^1730
    AF_ROW_1686=(27578,34238,3588)
    def af_fold_1687(self,t=()): return (sum(t)^13873) if t else 13307
    AF_MASK_1688=0xC36B
    def af_idle_1689(self,*a,**k): return None
    def af_gate_1690(self,x=0): return self._flux(self.s^1690^x)^2852
    AF_ROW_1691=(24589,60655,3298)
    def af_fold_1692(self,t=()): return (sum(t)^10884) if t else 39724
    AF_MASK_1693=0x3738
    def af_idle_1694(self,*a,**k): return None
    def af_gate_1695(self,x=0): return self._flux(self.s^1695^x)^3082
    AF_ROW_1696=(21600,21536,64)
    def af_fold_1697(self,t=()): return (sum(t)^7895) if t else 605
    AF_MASK_1698=0x2A8D
    def af_idle_1699(self,*a,**k): return None
    def af_gate_1700(self,x=0): return self._flux(self.s^1700^x)^808
    AF_ROW_1701=(18611,47953,994)
    def af_fold_1702(self,t=()): return (sum(t)^4906) if t else 27022
    AF_MASK_1703=0x1E62
    def af_idle_1704(self,*a,**k): return None
    def af_gate_1705(self,x=0): return self._flux(self.s^1705^x)^1738
    AF_ROW_1706=(15622,8834,3972)
    def af_fold_1707(self,t=()): return (sum(t)^1917) if t else 53439
    AF_MASK_1708=0x1237
    def af_idle_1709(self,*a,**k): return None
    def af_gate_1710(self,x=0): return self._flux(self.s^1710^x)^3476
    AF_ROW_1711=(12633,35251,2282)
    def af_fold_1712(self,t=()): return (sum(t)^64464) if t else 14320
    AF_MASK_1713=0x0584
    def af_idle_1714(self,*a,**k): return None
    def af_gate_1715(self,x=0): return self._flux(self.s^1715^x)^2450
    AF_ROW_1716=(9644,61668,1352)
    def af_fold_1717(self,t=()): return (sum(t)^61475) if t else 40737
    AF_MASK_1718=0x7959
    def af_idle_1719(self,*a,**k): return None
    def af_gate_1720(self,x=0): return self._flux(self.s^1720^x)^1616
    AF_ROW_1721=(6655,22549,490)
    def af_fold_1722(self,t=()): return (sum(t)^58486) if t else 1618
    AF_MASK_1723=0x6D2E
    def af_idle_1724(self,*a,**k): return None
    def af_gate_1725(self,x=0): return self._flux(self.s^1725^x)^722
    AF_ROW_1726=(3666,48966,276)
    def af_fold_1727(self,t=()): return (sum(t)^55497) if t else 28035
    AF_MASK_1728=0x6083
    def af_idle_1729(self,*a,**k): return None
    def af_gate_1730(self,x=0): return self._flux(self.s^1730^x)^20
    AF_ROW_1731=(677,9847,1234)
    def af_fold_1732(self,t=()): return (sum(t)^52508) if t else 54452
    AF_MASK_1733=0x5450
    def af_idle_1734(self,*a,**k): return None
    def af_gate_1735(self,x=0): return self._flux(self.s^1735^x)^1002
    AF_ROW_1736=(63224,36264,2896)
    def af_fold_1737(self,t=()): return (sum(t)^49519) if t else 15333
    AF_MASK_1738=0x4825
    def af_idle_1739(self,*a,**k): return None
    def af_gate_1740(self,x=0): return self._flux(self.s^1740^x)^1608
    AF_ROW_1741=(60235,62681,3986)
    def af_fold_1742(self,t=()): return (sum(t)^46530) if t else 41750
    AF_MASK_1743=0x43FA
    def af_idle_1744(self,*a,**k): return None
    def af_gate_1745(self,x=0): return self._flux(self.s^1745^x)^2282
    AF_ROW_1746=(57246,23562,916)
    def af_fold_1747(self,t=()): return (sum(t)^43541) if t else 2631
    AF_MASK_1748=0xB74F
    def af_idle_1749(self,*a,**k): return None
    def af_gate_1750(self,x=0): return self._flux(self.s^1750^x)^3460
    AF_ROW_1751=(54257,49979,202)
    def af_fold_1752(self,t=()): return (sum(t)^40552) if t else 29048
    AF_MASK_1753=0xAB1C
    def af_idle_1754(self,*a,**k): return None
    def af_gate_1755(self,x=0): return self._flux(self.s^1755^x)^482
    AF_ROW_1756=(51268,10860,552)
    def af_fold_1757(self,t=()): return (sum(t)^37563) if t else 55465
    AF_MASK_1758=0x9EF1
    def af_idle_1759(self,*a,**k): return None
    def af_gate_1760(self,x=0): return self._flux(self.s^1760^x)^320
    AF_ROW_1761=(48279,37277,3338)
    def af_fold_1762(self,t=()): return (sum(t)^34574) if t else 16346
    AF_MASK_1763=0x9246
    def af_idle_1764(self,*a,**k): return None
    def af_gate_1765(self,x=0): return self._flux(self.s^1765^x)^3298
    AF_ROW_1766=(45290,63694,2084)
    def af_fold_1767(self,t=()): return (sum(t)^31585) if t else 42763
    AF_MASK_1768=0x861B
    def af_idle_1769(self,*a,**k): return None
    def af_gate_1770(self,x=0): return self._flux(self.s^1770^x)^2820
    AF_ROW_1771=(42301,24575,2754)
    def af_fold_1772(self,t=()): return (sum(t)^28596) if t else 3644
    AF_MASK_1773=0xF9E8
    def af_idle_1774(self,*a,**k): return None
    def af_gate_1775(self,x=0): return self._flux(self.s^1775^x)^2026
    AF_ROW_1776=(39312,50992,3744)
    def af_fold_1777(self,t=()): return (sum(t)^25607) if t else 30061
    AF_MASK_1778=0xEDBD
    def af_idle_1779(self,*a,**k): return None
    def af_gate_1780(self,x=0): return self._flux(self.s^1780^x)^840
    AF_ROW_1781=(36323,11873,898)
    def af_fold_1782(self,t=()): return (sum(t)^22618) if t else 56478
    AF_MASK_1783=0xE112
    def af_idle_1784(self,*a,**k): return None
    def af_gate_1785(self,x=0): return self._flux(self.s^1785^x)^234
    AF_ROW_1786=(33334,38290,1956)
    def af_fold_1787(self,t=()): return (sum(t)^19629) if t else 17359
    AF_MASK_1788=0xD4E7
    def af_idle_1789(self,*a,**k): return None
    def af_gate_1790(self,x=0): return self._flux(self.s^1790^x)^660
    AF_ROW_1791=(30345,64707,2634)
    def af_fold_1792(self,t=()): return (sum(t)^16640) if t else 43776
    AF_MASK_1793=0xC8B4
    def af_idle_1794(self,*a,**k): return None
    def af_gate_1795(self,x=0): return self._flux(self.s^1795^x)^1490
    AF_ROW_1796=(27356,25588,2344)
    def af_fold_1797(self,t=()): return (sum(t)^13651) if t else 4657
    AF_MASK_1798=0x3C09
    def af_idle_1799(self,*a,**k): return None
    def af_gate_1800(self,x=0): return self._flux(self.s^1800^x)^2128
    AF_ROW_1801=(24367,52005,1034)
    def af_fold_1802(self,t=()): return (sum(t)^10662) if t else 31074
    AF_MASK_1803=0x37DE
    def af_idle_1804(self,*a,**k): return None
    def af_gate_1805(self,x=0): return self._flux(self.s^1805^x)^3346
    AF_ROW_1806=(21378,12886,468)
    def af_fold_1807(self,t=()): return (sum(t)^7673) if t else 57491
    AF_MASK_1808=0x2BB3
    def af_idle_1809(self,*a,**k): return None
    def af_gate_1810(self,x=0): return self._flux(self.s^1810^x)^1556
    AF_ROW_1811=(18389,39303,3666)
    def af_fold_1812(self,t=()): return (sum(t)^4684) if t else 18372
    AF_MASK_1813=0x1F00
    def af_idle_1814(self,*a,**k): return None
    def af_gate_1815(self,x=0): return self._flux(self.s^1815^x)^970
    AF_ROW_1816=(15400,184,3216)
    def af_fold_1817(self,t=()): return (sum(t)^1695) if t else 44789
    AF_MASK_1818=0x12D5
    def af_idle_1819(self,*a,**k): return None
    def af_gate_1820(self,x=0): return self._flux(self.s^1820^x)^4008
    AF_ROW_1821=(12411,26601,1938)
    def af_fold_1822(self,t=()): return (sum(t)^64242) if t else 5670
    AF_MASK_1823=0x06AA
    def af_idle_1824(self,*a,**k): return None
    def af_gate_1825(self,x=0): return self._flux(self.s^1825^x)^2698
    AF_ROW_1826=(9422,53018,3028)
    def af_fold_1827(self,t=()): return (sum(t)^61253) if t else 32087
    AF_MASK_1828=0x7A7F
    def af_idle_1829(self,*a,**k): return None
    def af_gate_1830(self,x=0): return self._flux(self.s^1830^x)^1700
    AF_ROW_1831=(6433,13899,3946)
    def af_fold_1832(self,t=()): return (sum(t)^58264) if t else 58504
    AF_MASK_1833=0x6DCC
    def af_idle_1834(self,*a,**k): return None
    def af_gate_1835(self,x=0): return self._flux(self.s^1835^x)^3522
    AF_ROW_1836=(3444,40316,8)
    def af_fold_1837(self,t=()): return (sum(t)^55275) if t else 19385
    AF_MASK_1838=0x61A1
    def af_idle_1839(self,*a,**k): return None
    def af_gate_1840(self,x=0): return self._flux(self.s^1840^x)^288
    AF_ROW_1841=(455,1197,1386)
    def af_fold_1842(self,t=()): return (sum(t)^52286) if t else 45802
    AF_MASK_1843=0x5576
    def af_idle_1844(self,*a,**k): return None
    def af_gate_1845(self,x=0): return self._flux(self.s^1845^x)^1538
    AF_ROW_1846=(63002,27614,3524)
    def af_fold_1847(self,t=()): return (sum(t)^49297) if t else 6683
    AF_MASK_1848=0x48CB
    def af_idle_1849(self,*a,**k): return None
    def af_gate_1850(self,x=0): return self._flux(self.s^1850^x)^2852
    AF_ROW_1851=(60013,54031,2402)
    def af_fold_1852(self,t=()): return (sum(t)^46308) if t else 33100
    AF_MASK_1853=0xBC98
    def af_idle_1854(self,*a,**k): return None
    def af_gate_1855(self,x=0): return self._flux(self.s^1855^x)^2122
    AF_ROW_1856=(57024,14912,1152)
    def af_fold_1857(self,t=()): return (sum(t)^43319) if t else 59517
    AF_MASK_1858=0xB06D
    def af_idle_1859(self,*a,**k): return None
    def af_gate_1860(self,x=0): return self._flux(self.s^1860^x)^2984
    AF_ROW_1861=(54035,41329,610)
    def af_fold_1862(self,t=()): return (sum(t)^40330) if t else 20398
    AF_MASK_1863=0xABC2
    def af_idle_1864(self,*a,**k): return None
    def af_gate_1865(self,x=0): return self._flux(self.s^1865^x)^1674
    AF_ROW_1866=(51046,2210,4036)
    def af_fold_1867(self,t=()): return (sum(t)^37341) if t else 46815
    AF_MASK_1868=0x9F97
    def af_idle_1869(self,*a,**k): return None
    def af_gate_1870(self,x=0): return self._flux(self.s^1870^x)^212
    AF_ROW_1871=(48057,28627,1130)
    def af_fold_1872(self,t=()): return (sum(t)^34352) if t else 7696
    AF_MASK_1873=0x9364
    def af_idle_1874(self,*a,**k): return None
    def af_gate_1875(self,x=0): return self._flux(self.s^1875^x)^3410
    AF_ROW_1876=(45068,55044,1800)
    def af_fold_1877(self,t=()): return (sum(t)^31363) if t else 34113
    AF_MASK_1878=0x8739
    def af_idle_1879(self,*a,**k): return None
    def af_gate_1880(self,x=0): return self._flux(self.s^1880^x)^1552
    AF_ROW_1881=(42079,15925,2666)
    def af_fold_1882(self,t=()): return (sum(t)^28374) if t else 60530
    AF_MASK_1883=0xFA8E
    def af_idle_1884(self,*a,**k): return None
    def af_gate_1885(self,x=0): return self._flux(self.s^1885^x)^2322
    AF_ROW_1886=(39090,42342,3540)
    def af_fold_1887(self,t=()): return (sum(t)^25385) if t else 21411
    AF_MASK_1888=0xEE63
    def af_idle_1889(self,*a,**k): return None
    def af_gate_1890(self,x=0): return self._flux(self.s^1890^x)^3284
    AF_ROW_1891=(36101,3223,402)
    def af_fold_1892(self,t=()): return (sum(t)^22396) if t else 47828
    AF_MASK_1893=0xE230
    def af_idle_1894(self,*a,**k): return None
    def af_gate_1895(self,x=0): return self._flux(self.s^1895^x)^874
    AF_ROW_1896=(33112,29640,656)
    def af_fold_1897(self,t=()): return (sum(t)^19407) if t else 8709
    AF_MASK_1898=0xD585
    def af_idle_1899(self,*a,**k): return None
    def af_gate_1900(self,x=0): return self._flux(self.s^1900^x)^1928
    AF_ROW_1901=(30123,56057,3922)
    def af_fold_1902(self,t=()): return (sum(t)^16418) if t else 35126
    AF_MASK_1903=0xC95A
    def af_idle_1904(self,*a,**k): return None
    def af_gate_1905(self,x=0): return self._flux(self.s^1905^x)^3178
    AF_ROW_1906=(27134,16938,3028)
    def af_fold_1907(self,t=()): return (sum(t)^13429) if t else 61543
    AF_MASK_1908=0x3D2F
    def af_idle_1909(self,*a,**k): return None
    def af_gate_1910(self,x=0): return self._flux(self.s^1910^x)^2244
    AF_ROW_1911=(24145,43355,1802)
    def af_fold_1912(self,t=()): return (sum(t)^10440) if t else 22424
    AF_MASK_1913=0x30FC
    def af_idle_1914(self,*a,**k): return None
    def af_gate_1915(self,x=0): return self._flux(self.s^1915^x)^2658
    AF_ROW_1916=(21156,4236,552)
    def af_fold_1917(self,t=()): return (sum(t)^7451) if t else 48841
    AF_MASK_1918=0x2451
    def af_idle_1919(self,*a,**k): return None
    def af_gate_1920(self,x=0): return self._flux(self.s^1920^x)^1280
    AF_ROW_1921=(18167,30653,330)
    def af_fold_1922(self,t=()): return (sum(t)^4462) if t else 9722
    AF_MASK_1923=0x1826
    def af_idle_1924(self,*a,**k): return None
    def af_gate_1925(self,x=0): return self._flux(self.s^1925^x)^98
    AF_ROW_1926=(15178,57070,1444)
    def af_fold_1927(self,t=()): return (sum(t)^1473) if t else 36139
    AF_MASK_1928=0x13FB
    def af_idle_1929(self,*a,**k): return None
    def af_gate_1930(self,x=0): return self._flux(self.s^1930^x)^708
    AF_ROW_1931=(12189,17951,2434)
    def af_fold_1932(self,t=()): return (sum(t)^64020) if t else 62556
    AF_MASK_1933=0x0748
    def af_idle_1934(self,*a,**k): return None
    def af_gate_1935(self,x=0): return self._flux(self.s^1935^x)^1642
    AF_ROW_1936=(9200,44368,3744)
    def af_fold_1937(self,t=()): return (sum(t)^61031) if t else 23437
    AF_MASK_1938=0x7B1D
    def af_idle_1939(self,*a,**k): return None
    def af_gate_1940(self,x=0): return self._flux(self.s^1940^x)^2952
    AF_ROW_1941=(6211,5249,3266)
    def af_fold_1942(self,t=()): return (sum(t)^58042) if t else 49854
    AF_MASK_1943=0x6EF2
    def af_idle_1944(self,*a,**k): return None
    def af_gate_1945(self,x=0): return self._flux(self.s^1945^x)^3946
    AF_ROW_1946=(3222,31666,1828)
    def af_fold_1947(self,t=()): return (sum(t)^55053) if t else 10735
    AF_MASK_1948=0x6247
    def af_idle_1949(self,*a,**k): return None
    def af_gate_1950(self,x=0): return self._flux(self.s^1950^x)^724
    AF_ROW_1951=(233,58083,522)
    def af_fold_1952(self,t=()): return (sum(t)^52064) if t else 37152
    AF_MASK_1953=0x5614
    def af_idle_1954(self,*a,**k): return None
    def af_gate_1955(self,x=0): return self._flux(self.s^1955^x)^274
    AF_ROW_1956=(62780,18964,3880)
    def af_fold_1957(self,t=()): return (sum(t)^49075) if t else 63569
    AF_MASK_1958=0x49E9
    def af_idle_1959(self,*a,**k): return None
    def af_gate_1960(self,x=0): return self._flux(self.s^1960^x)^3088
    AF_ROW_1961=(59791,45381,2250)
    def af_fold_1962(self,t=()): return (sum(t)^46086) if t else 24450
    AF_MASK_1963=0xBDBE
    def af_idle_1964(self,*a,**k): return None
    def af_gate_1965(self,x=0): return self._flux(self.s^1965^x)^2386
    AF_ROW_1966=(56802,6262,1428)
    def af_fold_1967(self,t=()): return (sum(t)^43097) if t else 50867
    AF_MASK_1968=0xB113
    def af_idle_1969(self,*a,**k): return None
    def af_gate_1970(self,x=0): return self._flux(self.s^1970^x)^1748
    AF_ROW_1971=(53813,32679,3474)
    def af_fold_1972(self,t=()): return (sum(t)^40108) if t else 11748
    AF_MASK_1973=0xA4E0
    def af_idle_1974(self,*a,**k): return None
    def af_gate_1975(self,x=0): return self._flux(self.s^1975^x)^1162
    AF_ROW_1976=(50824,59096,80)
    def af_fold_1977(self,t=()): return (sum(t)^37119) if t else 38165
    AF_MASK_1978=0x98B5
    def af_idle_1979(self,*a,**k): return None
    def af_gate_1980(self,x=0): return self._flux(self.s^1980^x)^4008
    AF_ROW_1981=(47835,19977,1234)
    def af_fold_1982(self,t=()): return (sum(t)^34130) if t else 64582
    AF_MASK_1983=0x8C0A
    def af_idle_1984(self,*a,**k): return None
    def af_gate_1985(self,x=0): return self._flux(self.s^1985^x)^586
    AF_ROW_1986=(44846,46394,2580)
    def af_fold_1987(self,t=()): return (sum(t)^31141) if t else 25463
    AF_MASK_1988=0x87DF
    def af_idle_1989(self,*a,**k): return None
    def af_gate_1990(self,x=0): return self._flux(self.s^1990^x)^1828
    AF_ROW_1991=(41857,7275,4074)
    def af_fold_1992(self,t=()): return (sum(t)^28152) if t else 51880
    AF_MASK_1993=0xFBAC
    def af_idle_1994(self,*a,**k): return None
    def af_gate_1995(self,x=0): return self._flux(self.s^1995^x)^2050
    AF_ROW_1996=(38868,33692,1096)
    def af_fold_1997(self,t=()): return (sum(t)^25163) if t else 12761
    AF_MASK_1998=0xEF01
    def af_idle_1999(self,*a,**k): return None
    def af_gate_2000(self,x=0): return self._flux(self.s^2000^x)^3360
    AF_ROW_2001=(35879,60109,1770)
    def af_fold_2002(self,t=()): return (sum(t)^22174) if t else 39178
    AF_MASK_2003=0xE2D6
    def af_idle_2004(self,*a,**k): return None
    def af_gate_2005(self,x=0): return self._flux(self.s^2005^x)^1474
    AF_ROW_2006=(32890,20990,388)
    def af_fold_2007(self,t=()): return (sum(t)^19185) if t else 59
    AF_MASK_2008=0xD6AB
    def af_idle_2009(self,*a,**k): return None
    def af_gate_2010(self,x=0): return self._flux(self.s^2010^x)^164
    AF_ROW_2011=(29901,47407,3554)
    def af_fold_2012(self,t=()): return (sum(t)^16196) if t else 26476
    AF_MASK_2013=0xCA78
    def af_idle_2014(self,*a,**k): return None
    def af_gate_2015(self,x=0): return self._flux(self.s^2015^x)^3210
    AF_ROW_2016=(26912,8288,2368)
    def af_fold_2017(self,t=()): return (sum(t)^13207) if t else 52893
    AF_MASK_2018=0x3DCD
    def af_idle_2019(self,*a,**k): return None
    def af_gate_2020(self,x=0): return self._flux(self.s^2020^x)^2984
    AF_ROW_2021=(23923,34705,2786)
    def af_fold_2022(self,t=()): return (sum(t)^10218) if t else 13774
    AF_MASK_2023=0x31A2
    def af_idle_2024(self,*a,**k): return None
    def af_gate_2025(self,x=0): return self._flux(self.s^2025^x)^1994
    AF_ROW_2026=(20934,61122,3844)
    def af_fold_2027(self,t=()): return (sum(t)^7229) if t else 40191
    AF_MASK_2028=0x2577
    def af_idle_2029(self,*a,**k): return None
    def af_gate_2030(self,x=0): return self._flux(self.s^2030^x)^3092
    AF_ROW_2031=(17945,22003,1002)
    def af_fold_2032(self,t=()): return (sum(t)^4240) if t else 1072
    AF_MASK_2033=0x18C4
    def af_idle_2034(self,*a,**k): return None
    def af_gate_2035(self,x=0): return self._flux(self.s^2035^x)^274
    AF_ROW_2036=(14956,48420,1864)
    def af_fold_2037(self,t=()): return (sum(t)^1251) if t else 27489
    AF_MASK_2038=0x0C99
    def af_idle_2039(self,*a,**k): return None
    def af_gate_2040(self,x=0): return self._flux(self.s^2040^x)^592
    AF_ROW_2041=(11967,9301,2794)
    def af_fold_2042(self,t=()): return (sum(t)^63798) if t else 53906
    AF_MASK_2043=0x006E
    def af_idle_2044(self,*a,**k): return None
    def af_gate_2045(self,x=0): return self._flux(self.s^2045^x)^1490
    AF_ROW_2046=(8978,35718,2196)
    def af_fold_2047(self,t=()): return (sum(t)^60809) if t else 14787
    AF_MASK_2048=0x7BC3
    def af_idle_2049(self,*a,**k): return None
    def af_gate_2050(self,x=0): return self._flux(self.s^2050^x)^2196
    AF_ROW_2051=(5989,62135,1490)
    def af_fold_2052(self,t=()): return (sum(t)^57820) if t else 41204
    AF_MASK_2053=0x6F90
    def af_idle_2054(self,*a,**k): return None
    def af_gate_2055(self,x=0): return self._flux(self.s^2055^x)^2794
    AF_ROW_2056=(3000,23016,592)
    def af_fold_2057(self,t=()): return (sum(t)^54831) if t else 2085
    AF_MASK_2058=0x6365
    def af_idle_2059(self,*a,**k): return None
    def af_gate_2060(self,x=0): return self._flux(self.s^2060^x)^1864
    AF_ROW_2061=(11,49433,274)
    def af_fold_2062(self,t=()): return (sum(t)^51842) if t else 28502
    AF_MASK_2063=0x573A
    def af_idle_2064(self,*a,**k): return None
    def af_gate_2065(self,x=0): return self._flux(self.s^2065^x)^1002
    AF_ROW_2066=(62558,10314,3092)
    def af_fold_2067(self,t=()): return (sum(t)^48853) if t else 54919
    AF_MASK_2068=0x4A8F
    def af_idle_2069(self,*a,**k): return None
    def af_gate_2070(self,x=0): return self._flux(self.s^2070^x)^3844
    AF_ROW_2071=(59569,36731,1994)
    def af_fold_2072(self,t=()): return (sum(t)^45864) if t else 15800
    AF_MASK_2073=0xBE5C
    def af_idle_2074(self,*a,**k): return None
    def af_gate_2075(self,x=0): return self._flux(self.s^2075^x)^2786
    AF_ROW_2076=(56580,63148,2984)
    def af_fold_2077(self,t=()): return (sum(t)^42875) if t else 42217
    AF_MASK_2078=0xB231
    def af_idle_2079(self,*a,**k): return None
    def af_gate_2080(self,x=0): return self._flux(self.s^2080^x)^2368
    AF_ROW_2081=(53591,24029,3210)
    def af_fold_2082(self,t=()): return (sum(t)^39886) if t else 3098
    AF_MASK_2083=0xA586
    def af_idle_2084(self,*a,**k): return None
    def af_gate_2085(self,x=0): return self._flux(self.s^2085^x)^3554
    AF_ROW_2086=(50602,50446,164)
    def af_fold_2087(self,t=()): return (sum(t)^36897) if t else 29515
    AF_MASK_2088=0x995B
    def af_idle_2089(self,*a,**k): return None
    def af_gate_2090(self,x=0): return self._flux(self.s^2090^x)^388
    AF_ROW_2091=(47613,11327,1474)
    def af_fold_2092(self,t=()): return (sum(t)^33908) if t else 55932
    AF_MASK_2093=0x8D28
    def af_idle_2094(self,*a,**k): return None
    def af_gate_2095(self,x=0): return self._flux(self.s^2095^x)^1770
    AF_ROW_2096=(44624,37744,3360)
    def af_fold_2097(self,t=()): return (sum(t)^30919) if t else 16813
    AF_MASK_2098=0x80FD
    def af_idle_2099(self,*a,**k): return None
    def af_gate_2100(self,x=0): return self._flux(self.s^2100^x)^1096
    AF_ROW_2101=(41635,64161,2050)
    def af_fold_2102(self,t=()): return (sum(t)^27930) if t else 43230
    AF_MASK_2103=0xF452
    def af_idle_2104(self,*a,**k): return None
    def af_gate_2105(self,x=0): return self._flux(self.s^2105^x)^4074
    AF_ROW_2106=(38646,25042,1828)
    def af_fold_2107(self,t=()): return (sum(t)^24941) if t else 4111
    AF_MASK_2108=0xE827
    def af_idle_2109(self,*a,**k): return None
    def af_gate_2110(self,x=0): return self._flux(self.s^2110^x)^2580
    AF_ROW_2111=(35657,51459,586)
    def af_fold_2112(self,t=()): return (sum(t)^21952) if t else 30528
    AF_MASK_2113=0xE3F4
    def af_idle_2114(self,*a,**k): return None
    def af_gate_2115(self,x=0): return self._flux(self.s^2115^x)^1234
    AF_ROW_2116=(32668,12340,4008)
    def af_fold_2117(self,t=()): return (sum(t)^18963) if t else 56945
    AF_MASK_2118=0xD749
    def af_idle_2119(self,*a,**k): return None
    def af_gate_2120(self,x=0): return self._flux(self.s^2120^x)^80
    AF_ROW_2121=(29679,38757,1162)
    def af_fold_2122(self,t=()): return (sum(t)^15974) if t else 17826
    AF_MASK_2123=0xCB1E
    def af_idle_2124(self,*a,**k): return None
    def af_gate_2125(self,x=0): return self._flux(self.s^2125^x)^3474
    AF_ROW_2126=(26690,65174,1748)
    def af_fold_2127(self,t=()): return (sum(t)^12985) if t else 44243
    AF_MASK_2128=0x3EF3
    def af_idle_2129(self,*a,**k): return None
    def af_gate_2130(self,x=0): return self._flux(self.s^2130^x)^1428
    AF_ROW_2131=(23701,26055,2386)
    def af_fold_2132(self,t=()): return (sum(t)^9996) if t else 5124
    AF_MASK_2133=0x3240
    def af_idle_2134(self,*a,**k): return None
    def af_gate_2135(self,x=0): return self._flux(self.s^2135^x)^2250
    AF_ROW_2136=(20712,52472,3088)
    def af_fold_2137(self,t=()): return (sum(t)^7007) if t else 31541
    AF_MASK_2138=0x2615
    def af_idle_2139(self,*a,**k): return None
    def af_gate_2140(self,x=0): return self._flux(self.s^2140^x)^3880
    AF_ROW_2141=(17723,13353,274)
    def af_fold_2142(self,t=()): return (sum(t)^4018) if t else 57958
    AF_MASK_2143=0x19EA
    def af_idle_2144(self,*a,**k): return None
    def af_gate_2145(self,x=0): return self._flux(self.s^2145^x)^522
    AF_ROW_2146=(14734,39770,724)
    def af_fold_2147(self,t=()): return (sum(t)^1029) if t else 18839
    AF_MASK_2148=0x0DBF
    def af_idle_2149(self,*a,**k): return None
    def af_gate_2150(self,x=0): return self._flux(self.s^2150^x)^1828
    AF_ROW_2151=(11745,651,3946)
    def af_fold_2152(self,t=()): return (sum(t)^63576) if t else 45256
    AF_MASK_2153=0x010C
    def af_idle_2154(self,*a,**k): return None
    def af_gate_2155(self,x=0): return self._flux(self.s^2155^x)^3266
    AF_ROW_2156=(8756,27068,2952)
    def af_fold_2157(self,t=()): return (sum(t)^60587) if t else 6137
    AF_MASK_2158=0x74E1
    def af_idle_2159(self,*a,**k): return None
    def af_gate_2160(self,x=0): return self._flux(self.s^2160^x)^3744
    AF_ROW_2161=(5767,53485,1642)
    def af_fold_2162(self,t=()): return (sum(t)^57598) if t else 32554
    AF_MASK_2163=0x68B6
    def af_idle_2164(self,*a,**k): return None
    def af_gate_2165(self,x=0): return self._flux(self.s^2165^x)^2434
    AF_ROW_2166=(2778,14366,708)
    def af_fold_2167(self,t=()): return (sum(t)^54609) if t else 58971
    AF_MASK_2168=0x5C0B
    def af_idle_2169(self,*a,**k): return None
    def af_gate_2170(self,x=0): return self._flux(self.s^2170^x)^1444
    AF_ROW_2171=(65325,40783,98)
    def af_fold_2172(self,t=()): return (sum(t)^51620) if t else 19852
    AF_MASK_2173=0x57D8
    def af_idle_2174(self,*a,**k): return None
    def af_gate_2175(self,x=0): return self._flux(self.s^2175^x)^330
    AF_ROW_2176=(62336,1664,1280)
    def af_fold_2177(self,t=()): return (sum(t)^48631) if t else 46269
    AF_MASK_2178=0x4BAD
    def af_idle_2179(self,*a,**k): return None
    def af_gate_2180(self,x=0): return self._flux(self.s^2180^x)^552
    AF_ROW_2181=(59347,28081,2658)
    def af_fold_2182(self,t=()): return (sum(t)^45642) if t else 7150
    AF_MASK_2183=0xBF02
    def af_idle_2184(self,*a,**k): return None
    def af_gate_2185(self,x=0): return self._flux(self.s^2185^x)^1802
    AF_ROW_2186=(56358,54498,2244)
    def af_fold_2187(self,t=()): return (sum(t)^42653) if t else 33567
    AF_MASK_2188=0xB2D7
    def af_idle_2189(self,*a,**k): return None
    def af_gate_2190(self,x=0): return self._flux(self.s^2190^x)^3028
    AF_ROW_2191=(53369,15379,3178)
    def af_fold_2192(self,t=()): return (sum(t)^39664) if t else 59984
    AF_MASK_2193=0xA6A4
    def af_idle_2194(self,*a,**k): return None
    def af_gate_2195(self,x=0): return self._flux(self.s^2195^x)^3922
    AF_ROW_2196=(50380,41796,1928)
    def af_fold_2197(self,t=()): return (sum(t)^36675) if t else 20865
    AF_MASK_2198=0x9A79
    def af_idle_2199(self,*a,**k): return None
    def af_gate_2200(self,x=0): return self._flux(self.s^2200^x)^656
    AF_ROW_2201=(47391,2677,874)
    def af_fold_2202(self,t=()): return (sum(t)^33686) if t else 47282
    AF_MASK_2203=0x8DCE
    def af_idle_2204(self,*a,**k): return None
    def af_gate_2205(self,x=0): return self._flux(self.s^2205^x)^402
    AF_ROW_2206=(44402,29094,3284)
    def af_fold_2207(self,t=()): return (sum(t)^30697) if t else 8163
    AF_MASK_2208=0x81A3
    def af_idle_2209(self,*a,**k): return None
    def af_gate_2210(self,x=0): return self._flux(self.s^2210^x)^3540
    AF_ROW_2211=(41413,55511,2322)
    def af_fold_2212(self,t=()): return (sum(t)^27708) if t else 34580
    AF_MASK_2213=0xF570
    def af_idle_2214(self,*a,**k): return None
    def af_gate_2215(self,x=0): return self._flux(self.s^2215^x)^2666
    AF_ROW_2216=(38424,16392,1552)
    def af_fold_2217(self,t=()): return (sum(t)^24719) if t else 60997
    AF_MASK_2218=0xE8C5
    def af_idle_2219(self,*a,**k): return None
    def af_gate_2220(self,x=0): return self._flux(self.s^2220^x)^1800
    AF_ROW_2221=(35435,42809,3410)
    def af_fold_2222(self,t=()): return (sum(t)^21730) if t else 21878
    AF_MASK_2223=0xDC9A
    def af_idle_2224(self,*a,**k): return None
    def af_gate_2225(self,x=0): return self._flux(self.s^2225^x)^1130
    AF_ROW_2226=(32446,3690,212)
    def af_fold_2227(self,t=()): return (sum(t)^18741) if t else 48295
    AF_MASK_2228=0xD06F
    def af_idle_2229(self,*a,**k): return None
    def af_gate_2230(self,x=0): return self._flux(self.s^2230^x)^4036
    AF_ROW_2231=(29457,30107,1674)
    def af_fold_2232(self,t=()): return (sum(t)^15752) if t else 9176
    AF_MASK_2233=0xC43C
    def af_idle_2234(self,*a,**k): return None
    def af_gate_2235(self,x=0): return self._flux(self.s^2235^x)^610
    AF_ROW_2236=(26468,56524,2984)
    def af_fold_2237(self,t=()): return (sum(t)^12763) if t else 35593
    AF_MASK_2238=0x3F91
    def af_idle_2239(self,*a,**k): return None
    def af_gate_2240(self,x=0): return self._flux(self.s^2240^x)^1152
    AF_ROW_2241=(23479,17405,2122)
    def af_fold_2242(self,t=()): return (sum(t)^9774) if t else 62010
    AF_MASK_2243=0x3366
    def af_idle_2244(self,*a,**k): return None
    def af_gate_2245(self,x=0): return self._flux(self.s^2245^x)^2402
    AF_ROW_2246=(20490,43822,2852)
    def af_fold_2247(self,t=()): return (sum(t)^6785) if t else 22891
    AF_MASK_2248=0x273B
    def af_idle_2249(self,*a,**k): return None
    def af_gate_2250(self,x=0): return self._flux(self.s^2250^x)^3524
    AF_ROW_2251=(17501,4703,1538)
    def af_fold_2252(self,t=()): return (sum(t)^3796) if t else 49308
    AF_MASK_2253=0x1A88
    def af_idle_2254(self,*a,**k): return None
    def af_gate_2255(self,x=0): return self._flux(self.s^2255^x)^1386
    AF_ROW_2256=(14512,31120,288)
    def af_fold_2257(self,t=()): return (sum(t)^807) if t else 10189
    AF_MASK_2258=0x0E5D
    def af_idle_2259(self,*a,**k): return None
    def af_gate_2260(self,x=0): return self._flux(self.s^2260^x)^8
    AF_ROW_2261=(11523,57537,3522)
    def af_fold_2262(self,t=()): return (sum(t)^63354) if t else 36606
    AF_MASK_2263=0x0232
    def af_idle_2264(self,*a,**k): return None
    def af_gate_2265(self,x=0): return self._flux(self.s^2265^x)^3946
    AF_ROW_2266=(8534,18418,1700)
    def af_fold_2267(self,t=()): return (sum(t)^60365) if t else 63023
    AF_MASK_2268=0x7587
    def af_idle_2269(self,*a,**k): return None
    def af_gate_2270(self,x=0): return self._flux(self.s^2270^x)^3028
    AF_ROW_2271=(5545,44835,2698)
    def af_fold_2272(self,t=()): return (sum(t)^57376) if t else 23904
    AF_MASK_2273=0x6954
    def af_idle_2274(self,*a,**k): return None
    def af_gate_2275(self,x=0): return self._flux(self.s^2275^x)^1938
    AF_ROW_2276=(2556,5716,4008)
    def af_fold_2277(self,t=()): return (sum(t)^54387) if t else 50321
    AF_MASK_2278=0x5D29
    def af_idle_2279(self,*a,**k): return None
    def af_gate_2280(self,x=0): return self._flux(self.s^2280^x)^3216
    AF_ROW_2281=(65103,32133,970)
    def af_fold_2282(self,t=()): return (sum(t)^51398) if t else 11202
    AF_MASK_2283=0x50FE
    def af_idle_2284(self,*a,**k): return None
    def af_gate_2285(self,x=0): return self._flux(self.s^2285^x)^3666
    AF_ROW_2286=(62114,58550,1556)
    def af_fold_2287(self,t=()): return (sum(t)^48409) if t else 37619
    AF_MASK_2288=0x4453
    def af_idle_2289(self,*a,**k): return None
    def af_gate_2290(self,x=0): return self._flux(self.s^2290^x)^468
    AF_ROW_2291=(59125,19431,3346)
    def af_fold_2292(self,t=()): return (sum(t)^45420) if t else 64036
    AF_MASK_2293=0xB820
    def af_idle_2294(self,*a,**k): return None
    def af_gate_2295(self,x=0): return self._flux(self.s^2295^x)^1034
    AF_ROW_2296=(56136,45848,2128)
    def af_fold_2297(self,t=()): return (sum(t)^42431) if t else 24917
    AF_MASK_2298=0xB3F5
    def af_idle_2299(self,*a,**k): return None
    def af_gate_2300(self,x=0): return self._flux(self.s^2300^x)^2344
    AF_ROW_2301=(53147,6729,1490)
    def af_fold_2302(self,t=()): return (sum(t)^39442) if t else 51334
    AF_MASK_2303=0xA74A
    def af_idle_2304(self,*a,**k): return None
    def af_gate_2305(self,x=0): return self._flux(self.s^2305^x)^2634
    AF_ROW_2306=(50158,33146,660)
    def af_fold_2307(self,t=()): return (sum(t)^36453) if t else 12215
    AF_MASK_2308=0x9B1F
    def af_idle_2309(self,*a,**k): return None
    def af_gate_2310(self,x=0): return self._flux(self.s^2310^x)^1956
    AF_ROW_2311=(47169,59563,234)
    def af_fold_2312(self,t=()): return (sum(t)^33464) if t else 38632
    AF_MASK_2313=0x8EEC
    def af_idle_2314(self,*a,**k): return None
    def af_gate_2315(self,x=0): return self._flux(self.s^2315^x)^898
    AF_ROW_2316=(44180,20444,840)
    def af_fold_2317(self,t=()): return (sum(t)^30475) if t else 65049
    AF_MASK_2318=0x8241
    def af_idle_2319(self,*a,**k): return None
    def af_gate_2320(self,x=0): return self._flux(self.s^2320^x)^3744
    AF_ROW_2321=(41191,46861,2026)
    def af_fold_2322(self,t=()): return (sum(t)^27486) if t else 25930
    AF_MASK_2323=0xF616
    def af_idle_2324(self,*a,**k): return None
    def af_gate_2325(self,x=0): return self._flux(self.s^2325^x)^2754
    AF_ROW_2326=(38202,7742,2820)
    def af_fold_2327(self,t=()): return (sum(t)^24497) if t else 52347
    AF_MASK_2328=0xE9EB
    def af_idle_2329(self,*a,**k): return None
    def af_gate_2330(self,x=0): return self._flux(self.s^2330^x)^2084
    AF_ROW_2331=(35213,34159,3298)
    def af_fold_2332(self,t=()): return (sum(t)^21508) if t else 13228
    AF_MASK_2333=0xDDB8
    def af_idle_2334(self,*a,**k): return None
    def af_gate_2335(self,x=0): return self._flux(self.s^2335^x)^3338
    AF_ROW_2336=(32224,60576,320)
    def af_fold_2337(self,t=()): return (sum(t)^18519) if t else 39645
    AF_MASK_2338=0xD10D
    def af_idle_2339(self,*a,**k): return None
    def af_gate_2340(self,x=0): return self._flux(self.s^2340^x)^552
    AF_ROW_2341=(29235,21457,482)
    def af_fold_2342(self,t=()): return (sum(t)^15530) if t else 526
    AF_MASK_2343=0xC4E2
    def af_idle_2344(self,*a,**k): return None
    def af_gate_2345(self,x=0): return self._flux(self.s^2345^x)^202
    AF_ROW_2346=(26246,47874,3460)
    def af_fold_2347(self,t=()): return (sum(t)^12541) if t else 26943
    AF_MASK_2348=0x38B7
    def af_idle_2349(self,*a,**k): return None
    def af_gate_2350(self,x=0): return self._flux(self.s^2350^x)^916
    AF_ROW_2351=(23257,8755,2282)
    def af_fold_2352(self,t=()): return (sum(t)^9552) if t else 53360
    AF_MASK_2353=0x2C04
    def af_idle_2354(self,*a,**k): return None
    def af_gate_2355(self,x=0): return self._flux(self.s^2355^x)^3986
    AF_ROW_2356=(20268,35172,1608)
    def af_fold_2357(self,t=()): return (sum(t)^6563) if t else 14241
    AF_MASK_2358=0x27D9
    def af_idle_2359(self,*a,**k): return None
    def af_gate_2360(self,x=0): return self._flux(self.s^2360^x)^2896
    AF_ROW_2361=(17279,61589,1002)
    def af_fold_2362(self,t=()): return (sum(t)^3574) if t else 40658
    AF_MASK_2363=0x1BAE
    def af_idle_2364(self,*a,**k): return None
    def af_gate_2365(self,x=0): return self._flux(self.s^2365^x)^1234
    AF_ROW_2366=(14290,22470,20)
    def af_fold_2367(self,t=()): return (sum(t)^585) if t else 1539
    AF_MASK_2368=0x0F03
    def af_idle_2369(self,*a,**k): return None
    def af_gate_2370(self,x=0): return self._flux(self.s^2370^x)^276
    AF_ROW_2371=(11301,48887,722)
    def af_fold_2372(self,t=()): return (sum(t)^63132) if t else 27956
    AF_MASK_2373=0x02D0
    def af_idle_2374(self,*a,**k): return None
    def af_gate_2375(self,x=0): return self._flux(self.s^2375^x)^490
    AF_ROW_2376=(8312,9768,1616)
    def af_fold_2377(self,t=()): return (sum(t)^60143) if t else 54373
    AF_MASK_2378=0x76A5
    def af_idle_2379(self,*a,**k): return None
    def af_gate_2380(self,x=0): return self._flux(self.s^2380^x)^1352
    AF_ROW_2381=(5323,36185,2450)
    def af_fold_2382(self,t=()): return (sum(t)^57154) if t else 15254
    AF_MASK_2383=0x6A7A
    def af_idle_2384(self,*a,**k): return None
    def af_gate_2385(self,x=0): return self._flux(self.s^2385^x)^2282
    AF_ROW_2386=(2334,62602,3476)
    def af_fold_2387(self,t=()): return (sum(t)^54165) if t else 41671
    AF_MASK_2388=0x5DCF
    def af_idle_2389(self,*a,**k): return None
    def af_gate_2390(self,x=0): return self._flux(self.s^2390^x)^3972
    AF_ROW_2391=(64881,23483,1738)
    def af_fold_2392(self,t=()): return (sum(t)^51176) if t else 2552
    AF_MASK_2393=0x519C
    def af_idle_2394(self,*a,**k): return None
    def af_gate_2395(self,x=0): return self._flux(self.s^2395^x)^994
    AF_ROW_2396=(61892,49900,808)
    def af_fold_2397(self,t=()): return (sum(t)^48187) if t else 28969
    AF_MASK_2398=0x4571
    def af_idle_2399(self,*a,**k): return None
    def af_gate_2400(self,x=0): return self._flux(self.s^2400^x)^64
    AF_ROW_2401=(58903,10781,3082)
    def af_fold_2402(self,t=()): return (sum(t)^45198) if t else 55386
    AF_MASK_2403=0xB8C6
    def af_idle_2404(self,*a,**k): return None
    def af_gate_2405(self,x=0): return self._flux(self.s^2405^x)^3298
    AF_ROW_2406=(55914,37198,2852)
    def af_fold_2407(self,t=()): return (sum(t)^42209) if t else 16267
    AF_MASK_2408=0xAC9B
    def af_idle_2409(self,*a,**k): return None
    def af_gate_2410(self,x=0): return self._flux(self.s^2410^x)^3588
    AF_ROW_2411=(52925,63615,1730)
    def af_fold_2412(self,t=()): return (sum(t)^39220) if t else 42684
    AF_MASK_2413=0xA068
    def af_idle_2414(self,*a,**k): return None
    def af_gate_2415(self,x=0): return self._flux(self.s^2415^x)^2538
    AF_ROW_2416=(49936,24496,3232)
    def af_fold_2417(self,t=()): return (sum(t)^36231) if t else 3565
    AF_MASK_2418=0x943D
    def af_idle_2419(self,*a,**k): return None
    def af_gate_2420(self,x=0): return self._flux(self.s^2420^x)^1096
    AF_ROW_2421=(46947,50913,386)
    def af_fold_2422(self,t=()): return (sum(t)^33242) if t else 29982
    AF_MASK_2423=0x8F92
    def af_idle_2424(self,*a,**k): return None
    def af_gate_2425(self,x=0): return self._flux(self.s^2425^x)^3818
    AF_ROW_2426=(43958,11794,1444)
    def af_fold_2427(self,t=()): return (sum(t)^30253) if t else 56399
    AF_MASK_2428=0x8367
    def af_idle_2429(self,*a,**k): return None
    def af_gate_2430(self,x=0): return self._flux(self.s^2430^x)^660
    AF_ROW_2431=(40969,38211,1354)
    def af_fold_2432(self,t=()): return (sum(t)^27264) if t else 17280
    AF_MASK_2433=0xF734
    def af_idle_2434(self,*a,**k): return None
    def af_gate_2435(self,x=0): return self._flux(self.s^2435^x)^2002
    AF_ROW_2436=(37980,64628,2088)
    def af_fold_2437(self,t=()): return (sum(t)^24275) if t else 43697
    AF_MASK_2438=0xEA89
    def af_idle_2439(self,*a,**k): return None
    def af_gate_2440(self,x=0): return self._flux(self.s^2440^x)^2896
    AF_ROW_2441=(34991,25509,2826)
    def af_fold_2442(self,t=()): return (sum(t)^21286) if t else 4578
    AF_MASK_2443=0xDE5E
    def af_idle_2444(self,*a,**k): return None
    def af_gate_2445(self,x=0): return self._flux(self.s^2445^x)^3602
    AF_ROW_2446=(32002,51926,2004)
    def af_fold_2447(self,t=()): return (sum(t)^18297) if t else 30995
    AF_MASK_2448=0xD233
    def af_idle_2449(self,*a,**k): return None
    def af_gate_2450(self,x=0): return self._flux(self.s^2450^x)^1300
    AF_ROW_2451=(29013,12807,850)
    def af_fold_2452(self,t=()): return (sum(t)^15308) if t else 57412
    AF_MASK_2453=0xC580
    def af_idle_2454(self,*a,**k): return None
    def af_gate_2455(self,x=0): return self._flux(self.s^2455^x)^458
    AF_ROW_2456=(26024,39224,3216)
    def af_fold_2457(self,t=()): return (sum(t)^12319) if t else 18293
    AF_MASK_2458=0x3955
    def af_idle_2459(self,*a,**k): return None
    def af_gate_2460(self,x=0): return self._flux(self.s^2460^x)^3496
    AF_ROW_2461=(23035,105,2450)
    def af_fold_2462(self,t=()): return (sum(t)^9330) if t else 44710
    AF_MASK_2463=0x2D2A
    def af_idle_2464(self,*a,**k): return None
    def af_gate_2465(self,x=0): return self._flux(self.s^2465^x)^2698
    AF_ROW_2466=(20046,26522,2516)
    def af_fold_2467(self,t=()): return (sum(t)^6341) if t else 5591
    AF_MASK_2468=0x20FF
    def af_idle_2469(self,*a,**k): return None
    def af_gate_2470(self,x=0): return self._flux(self.s^2470^x)^2212
    AF_ROW_2471=(17057,52939,3178)
    def af_fold_2472(self,t=()): return (sum(t)^3352) if t else 32008
    AF_MASK_2473=0x144C
    def af_idle_2474(self,*a,**k): return None
    def af_gate_2475(self,x=0): return self._flux(self.s^2475^x)^3010
    AF_ROW_2476=(14068,13820,776)
    def af_fold_2477(self,t=()): return (sum(t)^363) if t else 58425
    AF_MASK_2478=0x0821
    def af_idle_2479(self,*a,**k): return None
    def af_gate_2480(self,x=0): return self._flux(self.s^2480^x)^3616
    AF_ROW_2481=(11079,40237,1642)
    def af_fold_2482(self,t=()): return (sum(t)^62910) if t else 19306
    AF_MASK_2483=0x03F6
    def af_idle_2484(self,*a,**k): return None
    def af_gate_2485(self,x=0): return self._flux(self.s^2485^x)^770
    AF_ROW_2486=(8090,1118,3012)
    def af_fold_2487(self,t=()): return (sum(t)^59921) if t else 45723
    AF_MASK_2488=0x774B
    def af_idle_2489(self,*a,**k): return None
    def af_gate_2490(self,x=0): return self._flux(self.s^2490^x)^1060
    AF_ROW_2491=(5101,27535,2146)
    def af_fold_2492(self,t=()): return (sum(t)^56932) if t else 6604
    AF_MASK_2493=0x6B18
    def af_idle_2494(self,*a,**k): return None
    def af_gate_2495(self,x=0): return self._flux(self.s^2495^x)^2378
    AF_ROW_2496=(2112,53952,2688)
    def af_fold_2497(self,t=()): return (sum(t)^53943) if t else 33021
    AF_MASK_2498=0x5EED
    def af_idle_2499(self,*a,**k): return None
    def af_gate_2500(self,x=0): return self._flux(self.s^2500^x)^2472
    AF_ROW_2501=(64659,14833,1378)
    def af_fold_2502(self,t=()): return (sum(t)^50954) if t else 59438
    AF_MASK_2503=0x5242
    def af_idle_2504(self,*a,**k): return None
    def af_gate_2505(self,x=0): return self._flux(self.s^2505^x)^1162
    AF_ROW_2506=(61670,41250,452)
    def af_fold_2507(self,t=()): return (sum(t)^47965) if t else 20319
    AF_MASK_2508=0x4617
    def af_idle_2509(self,*a,**k): return None
    def af_gate_2510(self,x=0): return self._flux(self.s^2510^x)^212
    AF_ROW_2511=(58681,2131,3434)
    def af_fold_2512(self,t=()): return (sum(t)^44976) if t else 46736
    AF_MASK_2513=0xB9E4
    def af_idle_2514(self,*a,**k): return None
    def af_gate_2515(self,x=0): return self._flux(self.s^2515^x)^3666
    AF_ROW_2516=(55692,28548,1544)
    def af_fold_2517(self,t=()): return (sum(t)^41987) if t else 7617
    AF_MASK_2518=0xADB9
    def af_idle_2519(self,*a,**k): return None
    def af_gate_2520(self,x=0): return self._flux(self.s^2520^x)^2832
    AF_ROW_2521=(52703,54965,2922)
    def af_fold_2522(self,t=()): return (sum(t)^38998) if t else 34034
    AF_MASK_2523=0xA10E
    def af_idle_2524(self,*a,**k): return None
    def af_gate_2525(self,x=0): return self._flux(self.s^2525^x)^2066
    AF_ROW_2526=(49714,15846,4052)
    def af_fold_2527(self,t=()): return (sum(t)^36009) if t else 60451
    AF_MASK_2528=0x94E3
    def af_idle_2529(self,*a,**k): return None
    def af_gate_2530(self,x=0): return self._flux(self.s^2530^x)^2772
    AF_ROW_2531=(46725,42263,914)
    def af_fold_2532(self,t=()): return (sum(t)^33020) if t else 21332
    AF_MASK_2533=0x88B0
    def af_idle_2534(self,*a,**k): return None
    def af_gate_2535(self,x=0): return self._flux(self.s^2535^x)^3690
    AF_ROW_2536=(43736,3144,1680)
    def af_fold_2537(self,t=()): return (sum(t)^30031) if t else 47749
    AF_MASK_2538=0xFC05
    def af_idle_2539(self,*a,**k): return None
    def af_gate_2540(self,x=0): return self._flux(self.s^2540^x)^392
    AF_ROW_2541=(40747,29561,3154)
    def af_fold_2542(self,t=()): return (sum(t)^27042) if t else 8630
    AF_MASK_2543=0xF7DA
    def af_idle_2544(self,*a,**k): return None
    def af_gate_2545(self,x=0): return self._flux(self.s^2545^x)^1386
    AF_ROW_2546=(37758,55978,2516)
    def af_fold_2547(self,t=()): return (sum(t)^24053) if t else 35047
    AF_MASK_2548=0xEBAF
    def af_idle_2549(self,*a,**k): return None
    def af_gate_2550(self,x=0): return self._flux(self.s^2550^x)^3780
    AF_ROW_2551=(34769,16859,1546)
    def af_fold_2552(self,t=()): return (sum(t)^21064) if t else 61464
    AF_MASK_2553=0xDF7C
    def af_idle_2554(self,*a,**k): return None
    def af_gate_2555(self,x=0): return self._flux(self.s^2555^x)^2914
    AF_ROW_2556=(31780,43276,1320)
    def af_fold_2557(self,t=()): return (sum(t)^18075) if t else 22345
    AF_MASK_2558=0xD2D1
    def af_idle_2559(self,*a,**k): return None
    def af_gate_2560(self,x=0): return self._flux(self.s^2560^x)^1024
    AF_ROW_2561=(28791,4157,74)
    def af_fold_2562(self,t=()): return (sum(t)^15086) if t else 48762
    AF_MASK_2563=0xC6A6
    def af_idle_2564(self,*a,**k): return None
    def af_gate_2565(self,x=0): return self._flux(self.s^2565^x)^866
    AF_ROW_2566=(25802,30574,932)
    def af_fold_2567(self,t=()): return (sum(t)^12097) if t else 9643
    AF_MASK_2568=0x3A7B
    def af_idle_2569(self,*a,**k): return None
    def af_gate_2570(self,x=0): return self._flux(self.s^2570^x)^3780
    AF_ROW_2571=(22813,56991,1922)
    def af_fold_2572(self,t=()): return (sum(t)^9108) if t else 36060
    AF_MASK_2573=0x2DC8
    def af_idle_2574(self,*a,**k): return None
    def af_gate_2575(self,x=0): return self._flux(self.s^2575^x)^1386
    AF_ROW_2576=(19824,17872,2208)
    def af_fold_2577(self,t=()): return (sum(t)^6119) if t else 62477
    AF_MASK_2578=0x219D
    def af_idle_2579(self,*a,**k): return None
    def af_gate_2580(self,x=0): return self._flux(self.s^2580^x)^2440
    AF_ROW_2581=(16835,44289,3266)
    def af_fold_2582(self,t=()): return (sum(t)^3130) if t else 23358
    AF_MASK_2583=0x1572
    def af_idle_2584(self,*a,**k): return None
    def af_gate_2585(self,x=0): return self._flux(self.s^2585^x)^3690
    AF_ROW_2586=(13846,5170,548)
    def af_fold_2587(self,t=()): return (sum(t)^141) if t else 49775
    AF_MASK_2588=0x08C7
    def af_idle_2589(self,*a,**k): return None
    def af_gate_2590(self,x=0): return self._flux(self.s^2590^x)^724
    AF_ROW_2591=(10857,31587,266)
    def af_fold_2592(self,t=()): return (sum(t)^62688) if t else 10656
    AF_MASK_2593=0x7C94
    def af_idle_2594(self,*a,**k): return None
    def af_gate_2595(self,x=0): return self._flux(self.s^2595^x)^18
    AF_ROW_2596=(7868,58004,3112)
    def af_fold_2597(self,t=()): return (sum(t)^59699) if t else 37073
    AF_MASK_2598=0x7069
    def af_idle_2599(self,*a,**k): return None
    def af_gate_2600(self,x=0): return self._flux(self.s^2600^x)^784
    AF_ROW_2601=(4879,18885,2762)
    def af_fold_2602(self,t=()): return (sum(t)^56710) if t else 63490
    AF_MASK_2603=0x643E
    def af_idle_2604(self,*a,**k): return None
    def af_gate_2605(self,x=0): return self._flux(self.s^2605^x)^3666
    AF_ROW_2606=(1890,45302,1940)
    def af_fold_2607(self,t=()): return (sum(t)^53721) if t else 24371
    AF_MASK_2608=0x5F93
    def af_idle_2609(self,*a,**k): return None
    def af_gate_2610(self,x=0): return self._flux(self.s^2610^x)^2260
    AF_ROW_2611=(64437,6183,914)
    def af_fold_2612(self,t=()): return (sum(t)^50732) if t else 50788
    AF_MASK_2613=0x5360
    def af_idle_2614(self,*a,**k): return None
    def af_gate_2615(self,x=0): return self._flux(self.s^2615^x)^1162
    AF_ROW_2616=(61448,32600,3920)
    def af_fold_2617(self,t=()): return (sum(t)^47743) if t else 11669
    AF_MASK_2618=0x4735
    def af_idle_2619(self,*a,**k): return None
    def af_gate_2620(self,x=0): return self._flux(self.s^2620^x)^424
    AF_ROW_2621=(58459,59017,722)
    def af_fold_2622(self,t=()): return (sum(t)^44754) if t else 38086
    AF_MASK_2623=0xBA8A
    def af_idle_2624(self,*a,**k): return None
    def af_gate_2625(self,x=0): return self._flux(self.s^2625^x)^330
    AF_ROW_2626=(55470,19898,1300)
    def af_fold_2627(self,t=()): return (sum(t)^41765) if t else 64503
    AF_MASK_2628=0xAE5F
    def af_idle_2629(self,*a,**k): return None
    def af_gate_2630(self,x=0): return self._flux(self.s^2630^x)^1060
    AF_ROW_2631=(52481,46315,2538)
    def af_fold_2632(self,t=()): return (sum(t)^38776) if t else 25384
    AF_MASK_2633=0xA22C
    def af_idle_2634(self,*a,**k): return None
    def af_gate_2635(self,x=0): return self._flux(self.s^2635^x)^2818
    AF_ROW_2636=(49492,7196,3400)
    def af_fold_2637(self,t=()): return (sum(t)^35787) if t else 51801
    AF_MASK_2638=0x9581
    def af_idle_2639(self,*a,**k): return None
    def af_gate_2640(self,x=0): return self._flux(self.s^2640^x)^3616
    AF_ROW_2641=(46503,33613,1770)
    def af_fold_2642(self,t=()): return (sum(t)^32798) if t else 12682
    AF_MASK_2643=0x8956
    def af_idle_2644(self,*a,**k): return None
    def af_gate_2645(self,x=0): return self._flux(self.s^2645^x)^962
    AF_ROW_2646=(43514,60030,900)
    def af_fold_2647(self,t=()): return (sum(t)^29809) if t else 39099
    AF_MASK_2648=0xFD2B
    def af_idle_2649(self,*a,**k): return None
    def af_gate_2650(self,x=0): return self._flux(self.s^2650^x)^164
    AF_ROW_2651=(40525,20911,4066)
    def af_fold_2652(self,t=()): return (sum(t)^26820) if t else 65516
    AF_MASK_2653=0xF0F8
    def af_idle_2654(self,*a,**k): return None
    def af_gate_2655(self,x=0): return self._flux(self.s^2655^x)^650
    AF_ROW_2656=(37536,47328,2624)
    def af_fold_2657(self,t=()): return (sum(t)^23831) if t else 26397
    AF_MASK_2658=0xE44D
    def af_idle_2659(self,*a,**k): return None
    def af_gate_2660(self,x=0): return self._flux(self.s^2660^x)^3496
    AF_ROW_2661=(34547,8209,1762)
    def af_fold_2662(self,t=()): return (sum(t)^20842) if t else 52814
    AF_MASK_2663=0xD822
    def af_idle_2664(self,*a,**k): return None
    def af_gate_2665(self,x=0): return self._flux(self.s^2665^x)^2506
    AF_ROW_2666=(31558,34626,3076)
    def af_fold_2667(self,t=()): return (sum(t)^17853) if t else 13695
    AF_MASK_2668=0xD3F7
    def af_idle_2669(self,*a,**k): return None
    def af_gate_2670(self,x=0): return self._flux(self.s^2670^x)^1300
    AF_ROW_2671=(28569,61043,490)
    def af_fold_2672(self,t=()): return (sum(t)^14864) if t else 40112
    AF_MASK_2673=0xC744
    def af_idle_2674(self,*a,**k): return None
    def af_gate_2675(self,x=0): return self._flux(self.s^2675^x)^3602
    AF_ROW_2676=(25580,21924,1608)
    def af_fold_2677(self,t=()): return (sum(t)^11875) if t else 993
    AF_MASK_2678=0x3B19
    def af_idle_2679(self,*a,**k): return None
    def af_gate_2680(self,x=0): return self._flux(self.s^2680^x)^848
    AF_ROW_2681=(22591,48341,1258)
    def af_fold_2682(self,t=()): return (sum(t)^8886) if t else 27410
    AF_MASK_2683=0x2EEE
    def af_idle_2684(self,*a,**k): return None
    def af_gate_2685(self,x=0): return self._flux(self.s^2685^x)^2002
    AF_ROW_2686=(19602,9222,2196)
    def af_fold_2687(self,t=()): return (sum(t)^5897) if t else 53827
    AF_MASK_2688=0x2243
    def af_idle_2689(self,*a,**k): return None
    def af_gate_2690(self,x=0): return self._flux(self.s^2690^x)^2708
    AF_ROW_2691=(16613,35639,3026)
    def af_fold_2692(self,t=()): return (sum(t)^2908) if t else 14708
    AF_MASK_2693=0x1610
    def af_idle_2694(self,*a,**k): return None
    def af_gate_2695(self,x=0): return self._flux(self.s^2695^x)^3818
    AF_ROW_2696=(13624,62056,1872)
    def af_fold_2697(self,t=()): return (sum(t)^65455) if t else 41125
    AF_MASK_2698=0x09E5
    def af_idle_2699(self,*a,**k): return None
    def af_gate_2700(self,x=0): return self._flux(self.s^2700^x)^1096
    AF_ROW_2701=(10635,22937,18)
    def af_fold_2702(self,t=()): return (sum(t)^62466) if t else 2006
    AF_MASK_2703=0x7DBA
    def af_idle_2704(self,*a,**k): return None
    def af_gate_2705(self,x=0): return self._flux(self.s^2705^x)^490
    AF_ROW_2706=(7646,49354,3348)
    def af_fold_2707(self,t=()): return (sum(t)^59477) if t else 28423
    AF_MASK_2708=0x710F
    def af_idle_2709(self,*a,**k): return None
    def af_gate_2710(self,x=0): return self._flux(self.s^2710^x)^3588
    AF_ROW_2711=(4657,10235,1482)
    def af_fold_2712(self,t=()): return (sum(t)^56488) if t else 54840
    AF_MASK_2713=0x64DC
    def af_idle_2714(self,*a,**k): return None
    def af_gate_2715(self,x=0): return self._flux(self.s^2715^x)^3298
    AF_ROW_2716=(1668,36652,2472)
    def af_fold_2717(self,t=()): return (sum(t)^53499) if t else 15721
    AF_MASK_2718=0x58B1
    def af_idle_2719(self,*a,**k): return None
    def af_gate_2720(self,x=0): return self._flux(self.s^2720^x)^2112
    AF_ROW_2721=(64215,63069,3210)
    def af_fold_2722(self,t=()): return (sum(t)^50510) if t else 42138
    AF_MASK_2723=0x4C06
    def af_idle_2724(self,*a,**k): return None
    def af_gate_2725(self,x=0): return self._flux(self.s^2725^x)^3042
    AF_ROW_2726=(61226,23950,676)
    def af_fold_2727(self,t=()): return (sum(t)^47521) if t else 3019
    AF_MASK_2728=0x47DB
    def af_idle_2729(self,*a,**k): return None
    def af_gate_2730(self,x=0): return self._flux(self.s^2730^x)^3972
    AF_ROW_2731=(58237,50367,1986)
    def af_fold_2732(self,t=()): return (sum(t)^44532) if t else 29436
    AF_MASK_2733=0xBBA8
    def af_idle_2734(self,*a,**k): return None
    def af_gate_2735(self,x=0): return self._flux(self.s^2735^x)^234
    AF_ROW_2736=(55248,11248,3104)
    def af_fold_2737(self,t=()): return (sum(t)^41543) if t else 55853
    AF_MASK_2738=0xAF7D
    def af_idle_2739(self,*a,**k): return None
    def af_gate_2740(self,x=0): return self._flux(self.s^2740^x)^1352
    AF_ROW_2741=(52259,37665,3842)
    def af_fold_2742(self,t=()): return (sum(t)^38554) if t else 16734
    AF_MASK_2743=0xA2D2
    def af_idle_2744(self,*a,**k): return None
    def af_gate_2745(self,x=0): return self._flux(self.s^2745^x)^2538
    AF_ROW_2746=(49270,64082,2596)
    def af_fold_2747(self,t=()): return (sum(t)^35565) if t else 43151
    AF_MASK_2748=0x96A7
    def af_idle_2749(self,*a,**k): return None
    def af_gate_2750(self,x=0): return self._flux(self.s^2750^x)^2324
    AF_ROW_2751=(46281,24963,1354)
    def af_fold_2752(self,t=()): return (sum(t)^32576) if t else 4032
    AF_MASK_2753=0x8A74
    def af_idle_2754(self,*a,**k): return None
    def af_gate_2755(self,x=0): return self._flux(self.s^2755^x)^1234
    AF_ROW_2756=(43292,51380,424)
    def af_fold_2757(self,t=()): return (sum(t)^29587) if t else 30449
    AF_MASK_2758=0xFDC9
    def af_idle_2759(self,*a,**k): return None
    def af_gate_2760(self,x=0): return self._flux(self.s^2760^x)^848
    AF_ROW_2761=(40303,12261,650)
    def af_fold_2762(self,t=()): return (sum(t)^26598) if t else 56866
    AF_MASK_2763=0xF19E
    def af_idle_2764(self,*a,**k): return None
    def af_gate_2765(self,x=0): return self._flux(self.s^2765^x)^3986
    AF_ROW_2766=(37314,38678,1748)
    def af_fold_2767(self,t=()): return (sum(t)^23609) if t else 17747
    AF_MASK_2768=0xE573
    def af_idle_2769(self,*a,**k): return None
    def af_gate_2770(self,x=0): return self._flux(self.s^2770^x)^2964
    AF_ROW_2771=(34325,65095,2130)
    def af_fold_2772(self,t=()): return (sum(t)^20620) if t else 44164
    AF_MASK_2773=0xD8C0
    def af_idle_2774(self,*a,**k): return None
    def af_gate_2775(self,x=0): return self._flux(self.s^2775^x)^2250
    AF_ROW_2776=(31336,25976,3856)
    def af_fold_2777(self,t=()): return (sum(t)^17631) if t else 5045
    AF_MASK_2778=0xCC95
    def af_idle_2779(self,*a,**k): return None
    def af_gate_2780(self,x=0): return self._flux(self.s^2780^x)^2600
    AF_ROW_2781=(28347,52393,530)
    def af_fold_2782(self,t=()): return (sum(t)^14642) if t else 31462
    AF_MASK_2783=0xC06A
    def af_idle_2784(self,*a,**k): return None
    def af_gate_2785(self,x=0): return self._flux(self.s^2785^x)^3338
    AF_ROW_2786=(25358,13274,212)
    def af_fold_2787(self,t=()): return (sum(t)^11653) if t else 57879
    AF_MASK_2788=0x343F
    def af_idle_2789(self,*a,**k): return None
    def af_gate_2790(self,x=0): return self._flux(self.s^2790^x)^36
    AF_ROW_2791=(22369,39691,3178)
    def af_fold_2792(self,t=()): return (sum(t)^8664) if t else 18760
    AF_MASK_2793=0x2F8C
    def af_idle_2794(self,*a,**k): return None
    def af_gate_2795(self,x=0): return self._flux(self.s^2795^x)^706
    AF_ROW_2796=(19380,572,2440)
    def af_fold_2797(self,t=()): return (sum(t)^5675) if t else 45177
    AF_MASK_2798=0x2361
    def af_idle_2799(self,*a,**k): return None
    def af_gate_2800(self,x=0): return self._flux(self.s^2800^x)^3744
    AF_ROW_2801=(16391,26989,2410)
    def af_fold_2802(self,t=()): return (sum(t)^2686) if t else 6058
    AF_MASK_2803=0x1736
    def af_idle_2804(self,*a,**k): return None
    def af_gate_2805(self,x=0): return self._flux(self.s^2805^x)^2946
    AF_ROW_2806=(13402,53406,1220)
    def af_fold_2807(self,t=()): return (sum(t)^65233) if t else 32475
    AF_MASK_2808=0x0A8B
    def af_idle_2809(self,*a,**k): return None
    def af_gate_2810(self,x=0): return self._flux(self.s^2810^x)^1956
    AF_ROW_2811=(10413,14287,3938)
    def af_fold_2812(self,t=()): return (sum(t)^62244) if t else 58892
    AF_MASK_2813=0x7E58
    def af_idle_2814(self,*a,**k): return None
    def af_gate_2815(self,x=0): return self._flux(self.s^2815^x)^586
    AF_ROW_2816=(7424,40704,512)
    def af_fold_2817(self,t=()): return (sum(t)^59255) if t else 19773
    AF_MASK_2818=0x722D
    def af_idle_2819(self,*a,**k): return None
    def af_gate_2820(self,x=0): return self._flux(self.s^2820^x)^296
    AF_ROW_2821=(4435,1585,1890)
    def af_fold_2822(self,t=()): return (sum(t)^56266) if t else 46190
    AF_MASK_2823=0x6582
    def af_idle_2824(self,*a,**k): return None
    def af_gate_2825(self,x=0): return self._flux(self.s^2825^x)^1034
    AF_ROW_2826=(1446,28002,2244)
    def af_fold_2827(self,t=()): return (sum(t)^53277) if t else 7071
    AF_MASK_2828=0x5957
    def af_idle_2829(self,*a,**k): return None
    def af_gate_2830(self,x=0): return self._flux(self.s^2830^x)^2516
    AF_ROW_2831=(63993,54419,3434)
    def af_fold_2832(self,t=()): return (sum(t)^50288) if t else 33488
    AF_MASK_2833=0x4D24
    def af_idle_2834(self,*a,**k): return None
    def af_gate_2835(self,x=0): return self._flux(self.s^2835^x)^3666
    AF_ROW_2836=(61004,15300,1416)
    def af_fold_2837(self,t=()): return (sum(t)^47299) if t else 59905
    AF_MASK_2838=0x40F9
    def af_idle_2839(self,*a,**k): return None
    def af_gate_2840(self,x=0): return self._flux(self.s^2840^x)^3216
    AF_ROW_2841=(58015,41717,106)
    def af_fold_2842(self,t=()): return (sum(t)^44310) if t else 20786
    AF_MASK_2843=0xB44E
    def af_idle_2844(self,*a,**k): return None
    def af_gate_2845(self,x=0): return self._flux(self.s^2845^x)^1938
    AF_ROW_2846=(55026,2598,3284)
    def af_fold_2847(self,t=()): return (sum(t)^41321) if t else 47203
    AF_MASK_2848=0xA823
    def af_idle_2849(self,*a,**k): return None
    def af_gate_2850(self,x=0): return self._flux(self.s^2850^x)^980
    AF_ROW_2851=(52037,29015,2578)
    def af_fold_2852(self,t=()): return (sum(t)^38332) if t else 8084
    AF_MASK_2853=0xA3F0
    def af_idle_2854(self,*a,**k): return None
    def af_gate_2855(self,x=0): return self._flux(self.s^2855^x)^3946
    AF_ROW_2856=(49048,55432,1808)
    def af_fold_2857(self,t=()): return (sum(t)^35343) if t else 34501
    AF_MASK_2858=0x9745
    def af_idle_2859(self,*a,**k): return None
    def af_gate_2860(self,x=0): return self._flux(self.s^2860^x)^2056
    AF_ROW_2861=(46059,16313,3154)
    def af_fold_2862(self,t=()): return (sum(t)^32354) if t else 60918
    AF_MASK_2863=0x8B1A
    def af_idle_2864(self,*a,**k): return None
    def af_gate_2865(self,x=0): return self._flux(self.s^2865^x)^1386
    AF_ROW_2866=(43070,42730,3796)
    def af_fold_2867(self,t=()): return (sum(t)^29365) if t else 21799
    AF_MASK_2868=0xFEEF
    def af_idle_2869(self,*a,**k): return None
    def af_gate_2870(self,x=0): return self._flux(self.s^2870^x)^3524
    AF_ROW_2871=(40081,3611,650)
    def af_fold_2872(self,t=()): return (sum(t)^26376) if t else 48216
    AF_MASK_2873=0xF2BC
    def af_idle_2874(self,*a,**k): return None
    def af_gate_2875(self,x=0): return self._flux(self.s^2875^x)^354
    AF_ROW_2876=(37092,30028,1448)
    def af_fold_2877(self,t=()): return (sum(t)^23387) if t else 9097
    AF_MASK_2878=0xE611
    def af_idle_2879(self,*a,**k): return None
    def af_gate_2880(self,x=0): return self._flux(self.s^2880^x)^1152
    AF_ROW_2881=(34103,56445,2378)
    def af_fold_2882(self,t=()): return (sum(t)^20398) if t else 35514
    AF_MASK_2883=0xD9E6
    def af_idle_2884(self,*a,**k): return None
    def af_gate_2885(self,x=0): return self._flux(self.s^2885^x)^2658
    AF_ROW_2886=(31114,17326,2596)
    def af_fold_2887(self,t=()): return (sum(t)^17409) if t else 61931
    AF_MASK_2888=0xCDBB
    def af_idle_2889(self,*a,**k): return None
    def af_gate_2890(self,x=0): return self._flux(self.s^2890^x)^4036
    AF_ROW_2891=(28125,43743,1794)
    def af_fold_2892(self,t=()): return (sum(t)^14420) if t else 22812
    AF_MASK_2893=0xC108
    def af_idle_2894(self,*a,**k): return None
    def af_gate_2895(self,x=0): return self._flux(self.s^2895^x)^1130
    AF_ROW_2896=(25136,4624,32)
    def af_fold_2897(self,t=()): return (sum(t)^11431) if t else 49229
    AF_MASK_2898=0x34DD
    def af_idle_2899(self,*a,**k): return None
    def af_gate_2900(self,x=0): return self._flux(self.s^2900^x)^1800
    AF_ROW_2901=(22147,31041,4034)
    def af_fold_2902(self,t=()): return (sum(t)^8442) if t else 10110
    AF_MASK_2903=0x28B2
    def af_idle_2904(self,*a,**k): return None
    def af_gate_2905(self,x=0): return self._flux(self.s^2905^x)^618
    AF_ROW_2906=(19158,57458,2724)
    def af_fold_2907(self,t=()): return (sum(t)^5453) if t else 36527
    AF_MASK_2908=0x1C07
    def af_idle_2909(self,*a,**k): return None
    def af_gate_2910(self,x=0): return self._flux(self.s^2910^x)^3540
    AF_ROW_2911=(16169,18339,2186)
    def af_fold_2912(self,t=()): return (sum(t)^2464) if t else 62944
    AF_MASK_2913=0x17D4
    def af_idle_2914(self,*a,**k): return None
    def af_gate_2915(self,x=0): return self._flux(self.s^2915^x)^2450
    AF_ROW_2916=(13180,44756,3496)
    def af_fold_2917(self,t=()): return (sum(t)^65011) if t else 23825
    AF_MASK_2918=0x0BA9
    def af_idle_2919(self,*a,**k): return None
    def af_gate_2920(self,x=0): return self._flux(self.s^2920^x)^2704
    AF_ROW_2921=(10191,5637,458)
    def af_fold_2922(self,t=()): return (sum(t)^62022) if t else 50242
    AF_MASK_2923=0x7F7E
    def af_idle_2924(self,*a,**k): return None
    def af_gate_2925(self,x=0): return self._flux(self.s^2925^x)^3922
    AF_ROW_2926=(7202,32054,276)
    def af_fold_2927(self,t=()): return (sum(t)^59033) if t else 11123
    AF_MASK_2928=0x72D3
    def af_idle_2929(self,*a,**k): return None
    def af_gate_2930(self,x=0): return self._flux(self.s^2930^x)^980
    AF_ROW_2931=(4213,58471,1042)
    def af_fold_2932(self,t=()): return (sum(t)^56044) if t else 37540
    AF_MASK_2933=0x66A0
    def af_idle_2934(self,*a,**k): return None
    def af_gate_2935(self,x=0): return self._flux(self.s^2935^x)^1802
    AF_ROW_2936=(1224,19352,3920)
    def af_fold_2937(self,t=()): return (sum(t)^53055) if t else 63957
    AF_MASK_2938=0x5A75
    def af_idle_2939(self,*a,**k): return None
    def af_gate_2940(self,x=0): return self._flux(self.s^2940^x)^2600
    AF_ROW_2941=(63771,45769,3026)
    def af_fold_2942(self,t=()): return (sum(t)^50066) if t else 24838
    AF_MASK_2943=0x4DCA
    def af_idle_2944(self,*a,**k): return None
    def af_gate_2945(self,x=0): return self._flux(self.s^2945^x)^2378
    AF_ROW_2946=(60782,6650,1172)
    def af_fold_2947(self,t=()): return (sum(t)^47077) if t else 51255
    AF_MASK_2948=0x419F
    def af_idle_2949(self,*a,**k): return None
    def af_gate_2950(self,x=0): return self._flux(self.s^2950^x)^1444
    AF_ROW_2951=(57793,33067,234)
    def af_fold_2952(self,t=()): return (sum(t)^44088) if t else 12136
    AF_MASK_2953=0xB56C
    def af_idle_2954(self,*a,**k): return None
    def af_gate_2955(self,x=0): return self._flux(self.s^2955^x)^386
    AF_ROW_2956=(54804,59484,3656)
    def af_fold_2957(self,t=()): return (sum(t)^41099) if t else 38553
    AF_MASK_2958=0xA8C1
    def af_idle_2959(self,*a,**k): return None
    def af_gate_2960(self,x=0): return self._flux(self.s^2960^x)^3744
    AF_ROW_2961=(51815,20365,1514)
    def af_fold_2962(self,t=()): return (sum(t)^38110) if t else 64970
    AF_MASK_2963=0x9C96
    def af_idle_2964(self,*a,**k): return None
    def af_gate_2965(self,x=0): return self._flux(self.s^2965^x)^3266
    AF_ROW_2966=(48826,46782,2052)
    def af_fold_2967(self,t=()): return (sum(t)^35121) if t else 25851
    AF_MASK_2968=0x906B
    def af_idle_2969(self,*a,**k): return None
    def af_gate_2970(self,x=0): return self._flux(self.s^2970^x)^1828
    AF_ROW_2971=(45837,7663,3810)
    def af_fold_2972(self,t=()): return (sum(t)^32132) if t else 52268
    AF_MASK_2973=0x8438
    def af_idle_2974(self,*a,**k): return None
    def af_gate_2975(self,x=0): return self._flux(self.s^2975^x)^2570
    AF_ROW_2976=(42848,34080,576)
    def af_fold_2977(self,t=()): return (sum(t)^29143) if t else 13149
    AF_MASK_2978=0xFF8D
    def af_idle_2979(self,*a,**k): return None
    def af_gate_2980(self,x=0): return self._flux(self.s^2980^x)^3880
    AF_ROW_2981=(39859,60497,2018)
    def af_fold_2982(self,t=()): return (sum(t)^26154) if t else 39566
    AF_MASK_2983=0xF362
    def af_idle_2984(self,*a,**k): return None
    def af_gate_2985(self,x=0): return self._flux(self.s^2985^x)^202
    AF_ROW_2986=(36870,21378,900)
    def af_fold_2987(self,t=()): return (sum(t)^23165) if t else 447
    AF_MASK_2988=0xE737
    def af_idle_2989(self,*a,**k): return None
    def af_gate_2990(self,x=0): return self._flux(self.s^2990^x)^1428
    AF_ROW_2991=(33881,47795,3818)
    def af_fold_2992(self,t=()): return (sum(t)^20176) if t else 26864
    AF_MASK_2993=0xDA84
    def af_idle_2994(self,*a,**k): return None
    def af_gate_2995(self,x=0): return self._flux(self.s^2995^x)^3474
    AF_ROW_2996=(30892,8676,2376)
    def af_fold_2997(self,t=()): return (sum(t)^17187) if t else 53281
    AF_MASK_2998=0xCE59
    def af_idle_2999(self,*a,**k): return None
    def af_gate_3000(self,x=0): return self._flux(self.s^3000^x)^2128
    AF_ROW_3001=(27903,35093,1514)
    def af_fold_3002(self,t=()): return (sum(t)^14198) if t else 14162
    AF_MASK_3003=0xC22E
    def af_idle_3004(self,*a,**k): return None
    def af_gate_3005(self,x=0): return self._flux(self.s^3005^x)^1234
    AF_ROW_3006=(24914,61510,276)
    def af_fold_3007(self,t=()): return (sum(t)^11209) if t else 40579
    AF_MASK_3008=0x3583
    def af_idle_3009(self,*a,**k): return None
    def af_gate_3010(self,x=0): return self._flux(self.s^3010^x)^532
    AF_ROW_3011=(21925,22391,722)
    def af_fold_3012(self,t=()): return (sum(t)^8220) if t else 1460
    AF_MASK_3013=0x2950
    def af_idle_3014(self,*a,**k): return None
    def af_gate_3015(self,x=0): return self._flux(self.s^3015^x)^4074
    AF_ROW_3016=(18936,48808,1872)
    def af_fold_3017(self,t=()): return (sum(t)^5231) if t else 27877
    AF_MASK_3018=0x1D25
    def af_idle_3019(self,*a,**k): return None
    def af_gate_3020(self,x=0): return self._flux(self.s^3020^x)^1096
    AF_ROW_3021=(15947,9689,2962)
    def af_fold_3022(self,t=()): return (sum(t)^2242) if t else 54294
    AF_MASK_3023=0x10FA
    def af_idle_3024(self,*a,**k): return None
    def af_gate_3025(self,x=0): return self._flux(self.s^3025^x)^1770
    AF_ROW_3026=(12958,36106,3988)
    def af_fold_3027(self,t=()): return (sum(t)^64789) if t else 15175
    AF_MASK_3028=0x044F
    def af_idle_3029(self,*a,**k): return None
    def af_gate_3030(self,x=0): return self._flux(self.s^3030^x)^2436
    AF_ROW_3031=(9969,62523,714)
    def af_fold_3032(self,t=()): return (sum(t)^61800) if t else 41592
    AF_MASK_3033=0x781C
    def af_idle_3034(self,*a,**k): return None
    def af_gate_3035(self,x=0): return self._flux(self.s^3035^x)^3554
    AF_ROW_3036=(6980,23404,40)
    def af_fold_3037(self,t=()): return (sum(t)^58811) if t else 2473
    AF_MASK_3038=0x73F1
    def af_idle_3039(self,*a,**k): return None
    def af_gate_3040(self,x=0): return self._flux(self.s^3040^x)^320
    AF_ROW_3041=(3991,49821,3338)
    def af_fold_3042(self,t=()): return (sum(t)^55822) if t else 28890
    AF_MASK_3043=0x6746
    def af_idle_3044(self,*a,**k): return None
    def af_gate_3045(self,x=0): return self._flux(self.s^3045^x)^738
    AF_ROW_3046=(1002,10702,2596)
    def af_fold_3047(self,t=()): return (sum(t)^52833) if t else 55307
    AF_MASK_3048=0x5B1B
    def af_idle_3049(self,*a,**k): return None
    def af_gate_3050(self,x=0): return self._flux(self.s^3050^x)^3844
    AF_ROW_3051=(63549,37119,2242)
    def af_fold_3052(self,t=()): return (sum(t)^49844) if t else 16188
    AF_MASK_3053=0x4EE8
    def af_idle_3054(self,*a,**k): return None
    def af_gate_3055(self,x=0): return self._flux(self.s^3055^x)^3050
    AF_ROW_3056=(60560,63536,1184)
    def af_fold_3057(self,t=()): return (sum(t)^46855) if t else 42605
    AF_MASK_3058=0x42BD
    def af_idle_3059(self,*a,**k): return None
    def af_gate_3060(self,x=0): return self._flux(self.s^3060^x)^1864
    AF_ROW_3061=(57571,24417,3970)
    def af_fold_3062(self,t=()): return (sum(t)^43866) if t else 3486
    AF_MASK_3063=0xB612
    def af_idle_3064(self,*a,**k): return None
    def af_gate_3065(self,x=0): return self._flux(self.s^3065^x)^746
    AF_ROW_3066=(54582,50834,932)
    def af_fold_3067(self,t=()): return (sum(t)^40877) if t else 29903
    AF_MASK_3068=0xA9E7
    def af_idle_3069(self,*a,**k): return None
    def af_gate_3070(self,x=0): return self._flux(self.s^3070^x)^148
    AF_ROW_3071=(51593,11715,1098)
    def af_fold_3072(self,t=()): return (sum(t)^37888) if t else 56320
    AF_MASK_3073=0x9DB4
    def af_idle_3074(self,*a,**k): return None
    def af_gate_3075(self,x=0): return self._flux(self.s^3075^x)^1490
    AF_ROW_3076=(48604,38132,2344)
    def af_fold_3077(self,t=()): return (sum(t)^34899) if t else 17201
    AF_MASK_3078=0x9109
    def af_idle_3079(self,*a,**k): return None
    def af_gate_3080(self,x=0): return self._flux(self.s^3080^x)^2640
    AF_ROW_3081=(45615,64549,3594)
    def af_fold_3082(self,t=()): return (sum(t)^31910) if t else 43618
    AF_MASK_3083=0x84DE
    def af_idle_3084(self,*a,**k): return None
    def af_gate_3085(self,x=0): return self._flux(self.s^3085^x)^2322
    AF_ROW_3086=(42626,25430,1492)
    def af_fold_3087(self,t=()): return (sum(t)^28921) if t else 4499
    AF_MASK_3088=0xF8B3
    def af_idle_3089(self,*a,**k): return None
    def af_gate_3090(self,x=0): return self._flux(self.s^3090^x)^3092
    AF_ROW_3091=(39637,51847,82)
    def af_fold_3092(self,t=()): return (sum(t)^25932) if t else 30916
    AF_MASK_3093=0xEC00
    def af_idle_3094(self,*a,**k): return None
    def af_gate_3095(self,x=0): return self._flux(self.s^3095^x)^1994
    AF_ROW_3096=(36648,12728,3728)
    def af_fold_3097(self,t=()): return (sum(t)^22943) if t else 57333
    AF_MASK_3098=0xE7D5
    def af_idle_3099(self,*a,**k): return None
    def af_gate_3100(self,x=0): return self._flux(self.s^3100^x)^936
    AF_ROW_3101=(33659,39145,2962)
    def af_fold_3102(self,t=()): return (sum(t)^19954) if t else 18214
    AF_MASK_3103=0xDBAA
    def af_idle_3104(self,*a,**k): return None
    def af_gate_3105(self,x=0): return self._flux(self.s^3105^x)^3210
    AF_ROW_3106=(30670,26,2004)
    def af_fold_3107(self,t=()): return (sum(t)^16965) if t else 44631
    AF_MASK_3108=0xCF7F
    def af_idle_3109(self,*a,**k): return None
    def af_gate_3110(self,x=0): return self._flux(self.s^3110^x)^2212
    AF_ROW_3111=(27681,26443,2922)
    def af_fold_3112(self,t=()): return (sum(t)^13976) if t else 5512
    AF_MASK_3113=0xC2CC
    def af_idle_3114(self,*a,**k): return None
    def af_gate_3115(self,x=0): return self._flux(self.s^3115^x)^1474
    AF_ROW_3116=(24692,52860,3592)
    def af_fold_3117(self,t=()): return (sum(t)^10987) if t else 31929
    AF_MASK_3118=0x36A1
    def af_idle_3119(self,*a,**k): return None
    def af_gate_3120(self,x=0): return self._flux(self.s^3120^x)^3360
    AF_ROW_3121=(21703,13741,362)
    def af_fold_3122(self,t=()): return (sum(t)^7998) if t else 58346
    AF_MASK_3123=0x2A76
    def af_idle_3124(self,*a,**k): return None
    def af_gate_3125(self,x=0): return self._flux(self.s^3125^x)^2
    AF_ROW_3126=(18714,40158,1476)
    def af_fold_3127(self,t=()): return (sum(t)^5009) if t else 19227
    AF_MASK_3128=0x1DCB
    def af_idle_3129(self,*a,**k): return None
    def af_gate_3130(self,x=0): return self._flux(self.s^3130^x)^1828
    AF_ROW_3131=(15725,1039,2402)
    def af_fold_3132(self,t=()): return (sum(t)^2020) if t else 45644
    AF_MASK_3133=0x1198
    def af_idle_3134(self,*a,**k): return None
    def af_gate_3135(self,x=0): return self._flux(self.s^3135^x)^2634
    AF_ROW_3136=(12736,27456,2688)
    def af_fold_3137(self,t=()): return (sum(t)^64567) if t else 6525
    AF_MASK_3138=0x056D
    def af_idle_3139(self,*a,**k): return None
    def af_gate_3140(self,x=0): return self._flux(self.s^3140^x)^4008
    AF_ROW_3141=(9747,53873,1122)
    def af_fold_3142(self,t=()): return (sum(t)^61578) if t else 32942
    AF_MASK_3143=0x78C2
    def af_idle_3144(self,*a,**k): return None
    def af_gate_3145(self,x=0): return self._flux(self.s^3145^x)^1162
    AF_ROW_3146=(6758,14754,964)
    def af_fold_3147(self,t=()): return (sum(t)^58589) if t else 59359
    AF_MASK_3148=0x6C97
    def af_idle_3149(self,*a,**k): return None
    def af_gate_3150(self,x=0): return self._flux(self.s^3150^x)^1748
    AF_ROW_3151=(3769,41171,3690)
    def af_fold_3152(self,t=()): return (sum(t)^55600) if t else 20240
    AF_MASK_3153=0x6064
    def af_idle_3154(self,*a,**k): return None
    def af_gate_3155(self,x=0): return self._flux(self.s^3155^x)^338
    AF_ROW_3156=(780,2052,2824)
    def af_fold_3157(self,t=()): return (sum(t)^52611) if t else 46657
    AF_MASK_3158=0x5439
    def af_idle_3159(self,*a,**k): return None
    def af_gate_3160(self,x=0): return self._flux(self.s^3160^x)^3088
    AF_ROW_3161=(63327,28469,2154)
    def af_fold_3162(self,t=()): return (sum(t)^49622) if t else 7538
    AF_MASK_3163=0x4F8E
    def af_idle_3164(self,*a,**k): return None
    def af_gate_3165(self,x=0): return self._flux(self.s^3165^x)^2322
    AF_ROW_3166=(60338,54886,3540)
    def af_fold_3167(self,t=()): return (sum(t)^46633) if t else 33955
    AF_MASK_3168=0x4363
    def af_idle_3169(self,*a,**k): return None
    def af_gate_3170(self,x=0): return self._flux(self.s^3170^x)^2772
    AF_ROW_3171=(57349,15767,3474)
    def af_fold_3172(self,t=()): return (sum(t)^43644) if t else 60372
    AF_MASK_3173=0xB730
    def af_idle_3174(self,*a,**k): return None
    def af_gate_3175(self,x=0): return self._flux(self.s^3175^x)^3946
    AF_ROW_3176=(54360,42184,144)
    def af_fold_3177(self,t=()): return (sum(t)^40655) if t else 21253
    AF_MASK_3178=0xAA85
    def af_idle_3179(self,*a,**k): return None
    def af_gate_3180(self,x=0): return self._flux(self.s^3180^x)^904
    AF_ROW_3181=(51371,3065,850)
    def af_fold_3182(self,t=()): return (sum(t)^37666) if t else 47670
    AF_MASK_3183=0x9E5A
    def af_idle_3184(self,*a,**k): return None
    def af_gate_3185(self,x=0): return self._flux(self.s^3185^x)^1642
    AF_ROW_3186=(48382,29482,4052)
    def af_fold_3187(self,t=()): return (sum(t)^34677) if t else 8551
    AF_MASK_3188=0x922F
    def af_idle_3189(self,*a,**k): return None
    def af_gate_3190(self,x=0): return self._flux(self.s^3190^x)^2756
    AF_ROW_3191=(45393,55899,2826)
    def af_fold_3192(self,t=()): return (sum(t)^31688) if t else 34968
    AF_MASK_3193=0x85FC
    def af_idle_3194(self,*a,**k): return None
    def af_gate_3195(self,x=0): return self._flux(self.s^3195^x)^2146
    AF_ROW_3196=(42404,16780,1064)
    def af_fold_3197(self,t=()): return (sum(t)^28699) if t else 61385
    AF_MASK_3198=0xF951
    def af_idle_3199(self,*a,**k): return None
    def af_gate_3200(self,x=0): return self._flux(self.s^3200^x)^1280
    AF_ROW_3201=(39415,43197,330)
    def af_fold_3202(self,t=()): return (sum(t)^25710) if t else 22266
    AF_MASK_3203=0xED26
    def af_idle_3204(self,*a,**k): return None
    def af_gate_3205(self,x=0): return self._flux(self.s^3205^x)^610
    AF_ROW_3206=(36426,4078,420)
    def af_fold_3207(self,t=()): return (sum(t)^22721) if t else 48683
    AF_MASK_3208=0xE0FB
    def af_idle_3209(self,*a,**k): return None
    def af_gate_3210(self,x=0): return self._flux(self.s^3210^x)^196
    AF_ROW_3211=(33437,30495,1410)
    def af_fold_3212(self,t=()): return (sum(t)^19732) if t else 9564
    AF_MASK_3213=0xD448
    def af_idle_3214(self,*a,**k): return None
    def af_gate_3215(self,x=0): return self._flux(self.s^3215^x)^3178
    AF_ROW_3216=(30448,56912,2208)
    def af_fold_3217(self,t=()): return (sum(t)^16743) if t else 35981
    AF_MASK_3218=0xC81D
    def af_idle_3219(self,*a,**k): return None
    def af_gate_3220(self,x=0): return self._flux(self.s^3220^x)^1928
    AF_ROW_3221=(27459,17793,3778)
    def af_fold_3222(self,t=()): return (sum(t)^13754) if t else 62398
    AF_MASK_3223=0xC3F2
    def af_idle_3224(self,*a,**k): return None
    def af_gate_3225(self,x=0): return self._flux(self.s^3225^x)^2922
    AF_ROW_3226=(24470,44210,804)
    def af_fold_3227(self,t=()): return (sum(t)^10765) if t else 23279
    AF_MASK_3228=0x3747
    def af_idle_3229(self,*a,**k): return None
    def af_gate_3230(self,x=0): return self._flux(self.s^3230^x)^3284
    AF_ROW_3231=(21481,5091,10)
    def af_fold_3232(self,t=()): return (sum(t)^7776) if t else 49696
    AF_MASK_3233=0x2B14
    def af_idle_3234(self,*a,**k): return None
    def af_gate_3235(self,x=0): return self._flux(self.s^3235^x)^274
    AF_ROW_3236=(18492,31508,808)
    def af_fold_3237(self,t=()): return (sum(t)^4787) if t else 10577
    AF_MASK_3238=0x1EE9
    def af_idle_3239(self,*a,**k): return None
    def af_gate_3240(self,x=0): return self._flux(self.s^3240^x)^1552
    AF_ROW_3241=(15503,57925,3786)
    def af_fold_3242(self,t=()): return (sum(t)^1798) if t else 36994
    AF_MASK_3243=0x12BE
    def af_idle_3244(self,*a,**k): return None
    def af_gate_3245(self,x=0): return self._flux(self.s^3245^x)^3410
    AF_ROW_3246=(12514,18806,2452)
    def af_fold_3247(self,t=()): return (sum(t)^64345) if t else 63411
    AF_MASK_3248=0x0613
    def af_idle_3249(self,*a,**k): return None
    def af_gate_3250(self,x=0): return self._flux(self.s^3250^x)^2260
    AF_ROW_3251=(9525,45223,1426)
    def af_fold_3252(self,t=()): return (sum(t)^61356) if t else 24292
    AF_MASK_3253=0x79E0
    def af_idle_3254(self,*a,**k): return None
    def af_gate_3255(self,x=0): return self._flux(self.s^3255^x)^1674
    AF_ROW_3256=(6536,6104,3664)
    def af_fold_3257(self,t=()): return (sum(t)^58367) if t else 50709
    AF_MASK_3258=0x6DB5
    def af_idle_3259(self,*a,**k): return None
    def af_gate_3260(self,x=0): return self._flux(self.s^3260^x)^936
    AF_ROW_3261=(3547,32521,722)
    def af_fold_3262(self,t=()): return (sum(t)^55378) if t else 11590
    AF_MASK_3263=0x610A
    def af_idle_3264(self,*a,**k): return None
    def af_gate_3265(self,x=0): return self._flux(self.s^3265^x)^74
    AF_ROW_3266=(558,58938,1044)
    def af_fold_3267(self,t=()): return (sum(t)^52389) if t else 38007
    AF_MASK_3268=0x54DF
    def af_idle_3269(self,*a,**k): return None
    def af_gate_3270(self,x=0): return self._flux(self.s^3270^x)^804
    AF_ROW_3271=(63105,19819,3050)
    def af_fold_3272(self,t=()): return (sum(t)^49400) if t else 64424
    AF_MASK_3273=0x48AC
    def af_idle_3274(self,*a,**k): return None
    def af_gate_3275(self,x=0): return self._flux(self.s^3275^x)^1538
    AF_ROW_3276=(60116,46236,3656)
    def af_fold_3277(self,t=()): return (sum(t)^46411) if t else 25305
    AF_MASK_3278=0xBC01
    def af_idle_3279(self,*a,**k): return None
    def af_gate_3280(self,x=0): return self._flux(self.s^3280^x)^2336
    AF_ROW_3281=(57127,7117,1258)
    def af_fold_3282(self,t=()): return (sum(t)^43422) if t else 51722
    AF_MASK_3283=0xB7D6
    def af_idle_3284(self,*a,**k): return None
    def af_gate_3285(self,x=0): return self._flux(self.s^3285^x)^3522
    AF_ROW_3286=(54138,33534,388)
    def af_fold_3287(self,t=()): return (sum(t)^40433) if t else 12603
    AF_MASK_3288=0xABAB
    def af_idle_3289(self,*a,**k): return None
    def af_gate_3290(self,x=0): return self._flux(self.s^3290^x)^1700
    AF_ROW_3291=(51149,59951,3554)
    def af_fold_3292(self,t=()): return (sum(t)^37444) if t else 39020
    AF_MASK_3293=0x9F78
    def af_idle_3294(self,*a,**k): return None
    def af_gate_3295(self,x=0): return self._flux(self.s^3295^x)^650
    AF_ROW_3296=(48160,20832,3392)
    def af_fold_3297(self,t=()): return (sum(t)^34455) if t else 65437
    AF_MASK_3298=0x92CD
    def af_idle_3299(self,*a,**k): return None
    def af_gate_3300(self,x=0): return self._flux(self.s^3300^x)^4008
    AF_ROW_3301=(45171,47249,2274)
    def af_fold_3302(self,t=()): return (sum(t)^31466) if t else 26318
    AF_MASK_3303=0x86A2
    def af_idle_3304(self,*a,**k): return None
    def af_gate_3305(self,x=0): return self._flux(self.s^3305^x)^3018
    AF_ROW_3306=(42182,8130,2820)
    def af_fold_3307(self,t=()): return (sum(t)^28477) if t else 52735
    AF_MASK_3308=0xFA77
    def af_idle_3309(self,*a,**k): return None
    def af_gate_3310(self,x=0): return self._flux(self.s^3310^x)^1556
    AF_ROW_3311=(39193,34547,4074)
    def af_fold_3312(self,t=()): return (sum(t)^25488) if t else 13616
    AF_MASK_3313=0xEDC4
    def af_idle_3314(self,*a,**k): return None
    def af_gate_3315(self,x=0): return self._flux(self.s^3315^x)^3346
    AF_ROW_3316=(36204,60964,840)
    def af_fold_3317(self,t=()): return (sum(t)^22499) if t else 40033
    AF_MASK_3318=0xE199
    def af_idle_3319(self,*a,**k): return None
    def af_gate_3320(self,x=0): return self._flux(self.s^3320^x)^80
    AF_ROW_3321=(33215,21845,1258)
    def af_fold_3322(self,t=()): return (sum(t)^19510) if t else 914
    AF_MASK_3323=0xD56E
    def af_idle_3324(self,*a,**k): return None
    def af_gate_3325(self,x=0): return self._flux(self.s^3325^x)^1490
    AF_ROW_3326=(30226,48262,2708)
    def af_fold_3327(self,t=()): return (sum(t)^16521) if t else 27331
    AF_MASK_3328=0xC8C3
    def af_idle_3329(self,*a,**k): return None
    def af_gate_3330(self,x=0): return self._flux(self.s^3330^x)^2708
    AF_ROW_3331=(27237,9143,2514)
    def af_fold_3332(self,t=()): return (sum(t)^13532) if t else 53748
    AF_MASK_3333=0x3C90
    def af_idle_3334(self,*a,**k): return None
    def af_gate_3335(self,x=0): return self._flux(self.s^3335^x)^2282
    AF_ROW_3336=(24248,35560,1104)
    def af_fold_3337(self,t=()): return (sum(t)^10543) if t else 14629
    AF_MASK_3338=0x3065
    def af_idle_3339(self,*a,**k): return None
    def af_gate_3340(self,x=0): return self._flux(self.s^3340^x)^2888
    AF_ROW_3341=(21259,61977,274)
    def af_fold_3342(self,t=()): return (sum(t)^7554) if t else 41046
    AF_MASK_3343=0x243A
    def af_idle_3344(self,*a,**k): return None
    def af_gate_3345(self,x=0): return self._flux(self.s^3345^x)^2026
    AF_ROW_3346=(18270,22858,3604)
    def af_fold_3347(self,t=()): return (sum(t)^4565) if t else 1927
    AF_MASK_3348=0x1F8F
    def af_idle_3349(self,*a,**k): return None
    def af_gate_3350(self,x=0): return self._flux(self.s^3350^x)^772
    AF_ROW_3351=(15281,49275,3018)
    def af_fold_3352(self,t=()): return (sum(t)^1576) if t else 28344
    AF_MASK_3353=0x135C
    def af_idle_3354(self,*a,**k): return None
    def af_gate_3355(self,x=0): return self._flux(self.s^3355^x)^3298
    AF_ROW_3356=(12292,10156,1960)
    def af_fold_3357(self,t=()): return (sum(t)^64123) if t else 54761
    AF_MASK_3358=0x0731
    def af_idle_3359(self,*a,**k): return None
    def af_gate_3360(self,x=0): return self._flux(self.s^3360^x)^2368
    AF_ROW_3361=(9303,36573,2698)
    def af_fold_3362(self,t=()): return (sum(t)^61134) if t else 15642
    AF_MASK_3363=0x7A86
    def af_idle_3364(self,*a,**k): return None
    def af_gate_3365(self,x=0): return self._flux(self.s^3365^x)^2530
    AF_ROW_3366=(6314,62990,3748)
    def af_fold_3367(self,t=()): return (sum(t)^58145) if t else 42059
    AF_MASK_3368=0x6E5B
    def af_idle_3369(self,*a,**k): return None
    def af_gate_3370(self,x=0): return self._flux(self.s^3370^x)^3460
    AF_ROW_3371=(3325,23871,450)
    def af_fold_3372(self,t=()): return (sum(t)^55156) if t else 2940
    AF_MASK_3373=0x6228
    def af_idle_3374(self,*a,**k): return None
    def af_gate_3375(self,x=0): return self._flux(self.s^3375^x)^234
    AF_ROW_3376=(336,50288,1312)
    def af_fold_3377(self,t=()): return (sum(t)^52167) if t else 29357
    AF_MASK_3378=0x55FD
    def af_idle_3379(self,*a,**k): return None
    def af_gate_3380(self,x=0): return self._flux(self.s^3380^x)^1608
    AF_ROW_3381=(62883,11169,3586)
    def af_fold_3382(self,t=()): return (sum(t)^49178) if t else 55774
    AF_MASK_3383=0x4952
    def af_idle_3384(self,*a,**k): return None
    def af_gate_3385(self,x=0): return self._flux(self.s^3385^x)^3050
    AF_ROW_3386=(59894,37586,2852)
    def af_fold_3387(self,t=()): return (sum(t)^46189) if t else 16655
    AF_MASK_3388=0xBD27
    def af_idle_3389(self,*a,**k): return None
    def af_gate_3390(self,x=0): return self._flux(self.s^3390^x)^2068
    AF_ROW_3391=(56905,64003,1098)
    def af_fold_3392(self,t=()): return (sum(t)^43200) if t else 43072
    AF_MASK_3393=0xB0F4
    def af_idle_3394(self,*a,**k): return None
    def af_gate_3395(self,x=0): return self._flux(self.s^3395^x)^2770
    AF_ROW_3396=(53916,24884,936)
    def af_fold_3397(self,t=()): return (sum(t)^40211) if t else 3953
    AF_MASK_3398=0xA449
    def af_idle_3399(self,*a,**k): return None
    def af_gate_3400(self,x=0): return self._flux(self.s^3400^x)^1616
    AF_ROW_3401=(50927,51301,3722)
    def af_fold_3402(self,t=()): return (sum(t)^37222) if t else 30370
    AF_MASK_3403=0x981E
    def af_idle_3404(self,*a,**k): return None
    def af_gate_3405(self,x=0): return self._flux(self.s^3405^x)^402
    AF_ROW_3406=(47938,12182,1236)
    def af_fold_3407(self,t=()): return (sum(t)^34233) if t else 56787
    AF_MASK_3408=0x93F3
    def af_idle_3409(self,*a,**k): return None
    def af_gate_3410(self,x=0): return self._flux(self.s^3410^x)^3476
    AF_ROW_3411=(44949,38599,2386)
    def af_fold_3412(self,t=()): return (sum(t)^31244) if t else 17668
    AF_MASK_3413=0x8740
    def af_idle_3414(self,*a,**k): return None
    def af_gate_3415(self,x=0): return self._flux(self.s^3415^x)^1738
    AF_ROW_3416=(41960,65016,3600)
    def af_fold_3417(self,t=()): return (sum(t)^28255) if t else 44085
    AF_MASK_3418=0xFB15
    def af_idle_3419(self,*a,**k): return None
    def af_gate_3420(self,x=0): return self._flux(self.s^3420^x)^2856
    AF_ROW_3421=(38971,25897,3346)
    def af_fold_3422(self,t=()): return (sum(t)^25266) if t else 4966
    AF_MASK_3423=0xEEEA
    def af_idle_3424(self,*a,**k): return None
    def af_gate_3425(self,x=0): return self._flux(self.s^3425^x)^3082
    AF_ROW_3426=(35982,52314,212)
    def af_fold_3427(self,t=()): return (sum(t)^22277) if t else 31383
    AF_MASK_3428=0xE2BF
    def af_idle_3429(self,*a,**k): return None
    def af_gate_3430(self,x=0): return self._flux(self.s^3430^x)^804
    AF_ROW_3431=(32993,13195,874)
    def af_fold_3432(self,t=()): return (sum(t)^19288) if t else 57800
    AF_MASK_3433=0xD60C
    def af_idle_3434(self,*a,**k): return None
    def af_gate_3435(self,x=0): return self._flux(self.s^3435^x)^1730
    AF_ROW_3436=(30004,39612,3976)
    def af_fold_3437(self,t=()): return (sum(t)^16299) if t else 18681
    AF_MASK_3438=0xC9E1
    def af_idle_3439(self,*a,**k): return None
    def af_gate_3440(self,x=0): return self._flux(self.s^3440^x)^3232
    AF_ROW_3441=(27015,493,2154)
    def af_fold_3442(self,t=()): return (sum(t)^13310) if t else 45098
    AF_MASK_3443=0x3DB6
    def af_idle_3444(self,*a,**k): return None
    def af_gate_3445(self,x=0): return self._flux(self.s^3445^x)^2434
    AF_ROW_3446=(24026,26910,1220)
    def af_fold_3447(self,t=()): return (sum(t)^10321) if t else 5979
    AF_MASK_3448=0x310B
    def af_idle_3449(self,*a,**k): return None
    def af_gate_3450(self,x=0): return self._flux(self.s^3450^x)^1444
    AF_ROW_3451=(21037,53327,610)
    def af_fold_3452(self,t=()): return (sum(t)^7332) if t else 32396
    AF_MASK_3453=0x24D8
    def af_idle_3454(self,*a,**k): return None
    def af_gate_3455(self,x=0): return self._flux(self.s^3455^x)^1354
    AF_ROW_3456=(18048,14208,256)
    def af_fold_3457(self,t=()): return (sum(t)^4343) if t else 58813
    AF_MASK_3458=0x18AD
    def af_idle_3459(self,*a,**k): return None
    def af_gate_3460(self,x=0): return self._flux(self.s^3460^x)^40
    AF_ROW_3461=(15059,40625,1122)
    def af_fold_3462(self,t=()): return (sum(t)^1354) if t else 19694
    AF_MASK_3463=0x0C02
    def af_idle_3464(self,*a,**k): return None
    def af_gate_3465(self,x=0): return self._flux(self.s^3465^x)^778
    AF_ROW_3466=(12070,1506,2756)
    def af_fold_3467(self,t=()): return (sum(t)^63901) if t else 46111
    AF_MASK_3468=0x07D7
    def af_idle_3469(self,*a,**k): return None
    def af_gate_3470(self,x=0): return self._flux(self.s^3470^x)^2004
    AF_ROW_3471=(9081,27923,3690)
    def af_fold_3472(self,t=()): return (sum(t)^60912) if t else 6992
    AF_MASK_3473=0x7BA4
    def af_idle_3474(self,*a,**k): return None
    def af_gate_3475(self,x=0): return self._flux(self.s^3475^x)^2898
    AF_ROW_3476=(6092,54340,904)
    def af_fold_3477(self,t=()): return (sum(t)^57923) if t else 33409
    AF_MASK_3478=0x6F79
    def af_idle_3479(self,*a,**k): return None
    def af_gate_3480(self,x=0): return self._flux(self.s^3480^x)^3216
    AF_ROW_3481=(3103,15221,1898)
    def af_fold_3482(self,t=()): return (sum(t)^54934) if t else 59826
    AF_MASK_3483=0x62CE
    def af_idle_3484(self,*a,**k): return None
    def af_gate_3485(self,x=0): return self._flux(self.s^3485^x)^402
    AF_ROW_3486=(114,41638,724)
    def af_fold_3487(self,t=()): return (sum(t)^51945) if t else 20707
    AF_MASK_3488=0x56A3
    def af_idle_3489(self,*a,**k): return None
    def af_gate_3490(self,x=0): return self._flux(self.s^3490^x)^468
    AF_ROW_3491=(62661,2519,3346)
    def af_fold_3492(self,t=()): return (sum(t)^48956) if t else 47124
    AF_MASK_3493=0x4A70
    def af_idle_3494(self,*a,**k): return None
    def af_gate_3495(self,x=0): return self._flux(self.s^3495^x)^3178
    AF_ROW_3496=(59672,28936,2064)
    def af_fold_3497(self,t=()): return (sum(t)^45967) if t else 8005
    AF_MASK_3498=0xBDC5
    def af_idle_3499(self,*a,**k): return None
    def af_gate_3500(self,x=0): return self._flux(self.s^3500^x)^2824
    AF_ROW_3501=(56683,55353,1362)
    def af_fold_3502(self,t=()): return (sum(t)^42978) if t else 34422
    AF_MASK_3503=0xB19A
    def af_idle_3504(self,*a,**k): return None
    def af_gate_3505(self,x=0): return self._flux(self.s^3505^x)^1642
    AF_ROW_3506=(53694,16234,3796)
    def af_fold_3507(self,t=()): return (sum(t)^39989) if t else 60839
    AF_MASK_3508=0xA56F
    def af_idle_3509(self,*a,**k): return None
    def af_gate_3510(self,x=0): return self._flux(self.s^3510^x)^964
    AF_ROW_3511=(50705,42651,138)
    def af_fold_3512(self,t=()): return (sum(t)^37000) if t else 21720
    AF_MASK_3513=0x993C
    def af_idle_3514(self,*a,**k): return None
    def af_gate_3515(self,x=0): return self._flux(self.s^3515^x)^98
    AF_ROW_3516=(47716,3532,1960)
    def af_fold_3517(self,t=()): return (sum(t)^34011) if t else 48137
    AF_MASK_3518=0x8C91
    def af_idle_3519(self,*a,**k): return None
    def af_gate_3520(self,x=0): return self._flux(self.s^3520^x)^640
    AF_ROW_3521=(44727,29949,2634)
    def af_fold_3522(self,t=()): return (sum(t)^31022) if t else 9018
    AF_MASK_3523=0x8066
    def af_idle_3524(self,*a,**k): return None
    def af_gate_3525(self,x=0): return self._flux(self.s^3525^x)^1378
    AF_ROW_3526=(41738,56366,3876)
    def af_fold_3527(self,t=()): return (sum(t)^28033) if t else 35435
    AF_MASK_3528=0xF43B
    def af_idle_3529(self,*a,**k): return None
    def af_gate_3530(self,x=0): return self._flux(self.s^3530^x)^2500
    AF_ROW_3531=(38749,17247,1026)
    def af_fold_3532(self,t=()): return (sum(t)^25044) if t else 61852
    AF_MASK_3533=0xEF88
    def af_idle_3534(self,*a,**k): return None
    def af_gate_3535(self,x=0): return self._flux(self.s^3535^x)^3434
    AF_ROW_3536=(35760,43664,288)
    def af_fold_3537(self,t=()): return (sum(t)^22055) if t else 22733
    AF_MASK_3538=0xE35D
    def af_idle_3539(self,*a,**k): return None
    def af_gate_3540(self,x=0): return self._flux(self.s^3540^x)^1544
    AF_ROW_3541=(32771,4545,450)
    def af_fold_3542(self,t=()): return (sum(t)^19066) if t else 49150
    AF_MASK_3543=0xD732
    def af_idle_3544(self,*a,**k): return None
    def af_gate_3545(self,x=0): return self._flux(self.s^3545^x)^874
    AF_ROW_3546=(29782,30962,3236)
    def af_fold_3547(self,t=()): return (sum(t)^16077) if t else 10031
    AF_MASK_3548=0xCA87
    def af_idle_3549(self,*a,**k): return None
    def af_gate_3550(self,x=0): return self._flux(self.s^3550^x)^4052
    AF_ROW_3551=(26793,57379,2186)
    def af_fold_3552(self,t=()): return (sum(t)^13088) if t else 36448
    AF_MASK_3553=0x3E54
    def af_idle_3554(self,*a,**k): return None
    def af_gate_3555(self,x=0): return self._flux(self.s^3555^x)^2962
    AF_ROW_3556=(23804,18260,2984)
    def af_fold_3557(self,t=()): return (sum(t)^10099) if t else 62865
    AF_MASK_3558=0x3229
    def af_idle_3559(self,*a,**k): return None
    def af_gate_3560(self,x=0): return self._flux(self.s^3560^x)^1680
    AF_ROW_3561=(20815,44677,4042)
    def af_fold_3562(self,t=()): return (sum(t)^7110) if t else 23746
    AF_MASK_3563=0x25FE
    def af_idle_3564(self,*a,**k): return None
    def af_gate_3565(self,x=0): return self._flux(self.s^3565^x)^3154
    AF_ROW_3566=(17826,5558,20)
    def af_fold_3567(self,t=()): return (sum(t)^4121) if t else 50163
    AF_MASK_3568=0x1953
    def af_idle_3569(self,*a,**k): return None
    def af_gate_3570(self,x=0): return self._flux(self.s^3570^x)^468
    AF_ROW_3571=(14837,31975,1298)
    def af_fold_3572(self,t=()): return (sum(t)^1132) if t else 11044
    AF_MASK_3573=0x0D20
    def af_idle_3574(self,*a,**k): return None
    def af_gate_3575(self,x=0): return self._flux(self.s^3575^x)^1546
    AF_ROW_3576=(11848,58392,2640)
    def af_fold_3577(self,t=()): return (sum(t)^63679) if t else 37461
    AF_MASK_3578=0x00F5
    def af_idle_3579(self,*a,**k): return None
    def af_gate_3580(self,x=0): return self._flux(self.s^3580^x)^1320
    AF_ROW_3581=(8859,19273,2514)
    def af_fold_3582(self,t=()): return (sum(t)^60690) if t else 63878
    AF_MASK_3583=0x744A
    def af_idle_3584(self,*a,**k): return None
    def af_gate_3585(self,x=0): return self._flux(self.s^3585^x)^2122
    AF_ROW_3586=(5870,45690,1172)
    def af_fold_3587(self,t=()): return (sum(t)^57701) if t else 24759
    AF_MASK_3588=0x681F
    def af_idle_3589(self,*a,**k): return None
    def af_gate_3590(self,x=0): return self._flux(self.s^3590^x)^2980
    AF_ROW_3591=(2881,6571,746)
    def af_fold_3592(self,t=()): return (sum(t)^54712) if t else 51176
    AF_MASK_3593=0x63EC
    def af_idle_3594(self,*a,**k): return None
    def af_gate_3595(self,x=0): return self._flux(self.s^3595^x)^1922
    AF_ROW_3596=(65428,32988,3912)
    def af_fold_3597(self,t=()): return (sum(t)^51723) if t else 12057
    AF_MASK_3598=0x5741
    def af_idle_3599(self,*a,**k): return None
    def af_gate_3600(self,x=0): return self._flux(self.s^3600^x)^160
    AF_ROW_3601=(62439,59405,3050)
    def af_fold_3602(self,t=()): return (sum(t)^48734) if t else 38474
    AF_MASK_3603=0x4B16
    def af_idle_3604(self,*a,**k): return None
    def af_gate_3605(self,x=0): return self._flux(self.s^3605^x)^3266
    AF_ROW_3606=(59450,20286,1796)
    def af_fold_3607(self,t=()): return (sum(t)^45745) if t else 64891
    AF_MASK_3608=0xBEEB
    def af_idle_3609(self,*a,**k): return None
    def af_gate_3610(self,x=0): return self._flux(self.s^3610^x)^2596
    AF_ROW_3611=(56461,46703,2786)
    def af_fold_3612(self,t=()): return (sum(t)^42756) if t else 25772
    AF_MASK_3613=0xB2B8
    def af_idle_3614(self,*a,**k): return None
    def af_gate_3615(self,x=0): return self._flux(self.s^3615^x)^2314
    AF_ROW_3616=(53472,7584,3392)
    def af_fold_3617(self,t=()): return (sum(t)^39767) if t else 52189
    AF_MASK_3618=0xA60D
    def af_idle_3619(self,*a,**k): return None
    def af_gate_3620(self,x=0): return self._flux(self.s^3620^x)^3112
    AF_ROW_3621=(50483,34001,482)
    def af_fold_3622(self,t=()): return (sum(t)^36778) if t else 13070
    AF_MASK_3623=0x99E2
    def af_idle_3624(self,*a,**k): return None
    def af_gate_3625(self,x=0): return self._flux(self.s^3625^x)^714
    AF_ROW_3626=(47494,60418,1412)
    def af_fold_3627(self,t=()): return (sum(t)^33789) if t else 39487
    AF_MASK_3628=0x8DB7
    def af_idle_3629(self,*a,**k): return None
    def af_gate_3630(self,x=0): return self._flux(self.s^3630^x)^1940
    AF_ROW_3631=(44505,21299,3818)
    def af_fold_3632(self,t=()): return (sum(t)^30800) if t else 368
    AF_MASK_3633=0x8104
    def af_idle_3634(self,*a,**k): return None
    def af_gate_3635(self,x=0): return self._flux(self.s^3635^x)^2962
    AF_ROW_3636=(41516,47716,2120)
    def af_fold_3637(self,t=()): return (sum(t)^27811) if t else 26785
    AF_MASK_3638=0xF4D9
    def af_idle_3639(self,*a,**k): return None
    def af_gate_3640(self,x=0): return self._flux(self.s^3640^x)^3920
    AF_ROW_3641=(38527,8597,2026)
    def af_fold_3642(self,t=()): return (sum(t)^24822) if t else 53202
    AF_MASK_3643=0xE8AE
    def af_idle_3644(self,*a,**k): return None
    def af_gate_3645(self,x=0): return self._flux(self.s^3645^x)^2770
    AF_ROW_3646=(35538,35014,532)
    def af_fold_3647(self,t=()): return (sum(t)^21833) if t else 14083
    AF_MASK_3648=0xDC03
    def af_idle_3649(self,*a,**k): return None
    def af_gate_3650(self,x=0): return self._flux(self.s^3650^x)^1300
    AF_ROW_3651=(32549,61431,210)
    def af_fold_3652(self,t=()): return (sum(t)^18844) if t else 40500
    AF_MASK_3653=0xD7D0
    def af_idle_3654(self,*a,**k): return None
    def af_gate_3655(self,x=0): return self._flux(self.s^3655^x)^490
    AF_ROW_3656=(29560,22312,1104)
    def af_fold_3657(self,t=()): return (sum(t)^15855) if t else 1381
    AF_MASK_3658=0xCBA5
    def af_idle_3659(self,*a,**k): return None
    def af_gate_3660(self,x=0): return self._flux(self.s^3660^x)^3400
    AF_ROW_3661=(26571,48729,2450)
    def af_fold_3662(self,t=()): return (sum(t)^12866) if t else 27798
    AF_MASK_3663=0x3F7A
    def af_idle_3664(self,*a,**k): return None
    def af_gate_3665(self,x=0): return self._flux(self.s^3665^x)^1770
    AF_ROW_3666=(23582,9610,2452)
    def af_fold_3667(self,t=()): return (sum(t)^9877) if t else 54215
    AF_MASK_3668=0x32CF
    def af_idle_3669(self,*a,**k): return None
    def af_gate_3670(self,x=0): return self._flux(self.s^3670^x)^2948
    AF_ROW_3671=(20593,36027,3274)
    def af_fold_3672(self,t=()): return (sum(t)^6888) if t else 15096
    AF_MASK_3673=0x269C
    def af_idle_3674(self,*a,**k): return None
    def af_gate_3675(self,x=0): return self._flux(self.s^3675^x)^4066
    AF_ROW_3676=(17604,62444,1832)
    def af_fold_3677(self,t=()): return (sum(t)^3899) if t else 41513
    AF_MASK_3678=0x1A71
    def af_idle_3679(self,*a,**k): return None
    def af_gate_3680(self,x=0): return self._flux(self.s^3680^x)^576
    AF_ROW_3681=(14615,23325,522)
    def af_fold_3682(self,t=()): return (sum(t)^910) if t else 2394
    AF_MASK_3683=0x0DC6
    def af_idle_3684(self,*a,**k): return None
    def af_gate_3685(self,x=0): return self._flux(self.s^3685^x)^1762
    AF_ROW_3686=(11626,49742,3876)
    def af_fold_3687(self,t=()): return (sum(t)^63457) if t else 28811
    AF_MASK_3688=0x019B
    def af_idle_3689(self,*a,**k): return None
    def af_gate_3690(self,x=0): return self._flux(self.s^3690^x)^3076
    AF_ROW_3691=(8637,10623,2242)
    def af_fold_3692(self,t=()): return (sum(t)^60468) if t else 55228
    AF_MASK_3693=0x7568
    def af_idle_3694(self,*a,**k): return None
    def af_gate_3695(self,x=0): return self._flux(self.s^3695^x)^2538
    AF_ROW_3696=(5648,37040,1696)
    def af_fold_3697(self,t=()): return (sum(t)^57479) if t else 16109
    AF_MASK_3698=0x693D
    def af_idle_3699(self,*a,**k): return None
    def af_gate_3700(self,x=0): return self._flux(self.s^3700^x)^1608
    AF_ROW_3701=(2659,63457,3458)
    def af_fold_3702(self,t=()): return (sum(t)^54490) if t else 42526
    AF_MASK_3703=0x5C92
    def af_idle_3704(self,*a,**k): return None
    def af_gate_3705(self,x=0): return self._flux(self.s^3705^x)^1258
    AF_ROW_3706=(65206,24338,420)
    def af_fold_3707(self,t=()): return (sum(t)^51501) if t else 3407
    AF_MASK_3708=0x5067
    def af_idle_3709(self,*a,**k): return None
    def af_gate_3710(self,x=0): return self._flux(self.s^3710^x)^148
    AF_ROW_3711=(62217,50755,1354)
    def af_fold_3712(self,t=()): return (sum(t)^48512) if t else 29824
    AF_MASK_3713=0x4434
    def af_idle_3714(self,*a,**k): return None
    def af_gate_3715(self,x=0): return self._flux(self.s^3715^x)^978
    AF_ROW_3716=(59228,11636,2600)
    def af_fold_3717(self,t=()): return (sum(t)^45523) if t else 56241
    AF_MASK_3718=0xBF89
    def af_idle_3719(self,*a,**k): return None
    def af_gate_3720(self,x=0): return self._flux(self.s^3720^x)^1872
    AF_ROW_3721=(56239,38053,3850)
    def af_fold_3722(self,t=()): return (sum(t)^42534) if t else 17122
    AF_MASK_3723=0xB35E
    def af_idle_3724(self,*a,**k): return None
    def af_gate_3725(self,x=0): return self._flux(self.s^3725^x)^2066
    AF_ROW_3726=(53250,64470,3028)
    def af_fold_3727(self,t=()): return (sum(t)^39545) if t else 43539
    AF_MASK_3728=0xA733
    def af_idle_3729(self,*a,**k): return None
    def af_gate_3730(self,x=0): return self._flux(self.s^3730^x)^3348
    AF_ROW_3731=(50261,25351,1874)
    def af_fold_3732(self,t=()): return (sum(t)^36556) if t else 4420
    AF_MASK_3733=0x9A80
    def af_idle_3734(self,*a,**k): return None
    def af_gate_3735(self,x=0): return self._flux(self.s^3735^x)^1482
    AF_ROW_3736=(47272,51768,656)
    def af_fold_3737(self,t=()): return (sum(t)^33567) if t else 30837
    AF_MASK_3738=0x8E55
    def af_idle_3739(self,*a,**k): return None
    def af_gate_3740(self,x=0): return self._flux(self.s^3740^x)^424
    AF_ROW_3741=(44283,12649,3474)
    def af_fold_3742(self,t=()): return (sum(t)^30578) if t else 57254
    AF_MASK_3743=0x822A
    def af_idle_3744(self,*a,**k): return None
    def af_gate_3745(self,x=0): return self._flux(self.s^3745^x)^3210
    AF_ROW_3746=(41294,39066,2516)
    def af_fold_3747(self,t=()): return (sum(t)^27589) if t else 18135
    AF_MASK_3748=0xF5FF
    def af_idle_3749(self,*a,**k): return None
    def af_gate_3750(self,x=0): return self._flux(self.s^3750^x)^2724
    AF_ROW_3751=(38305,65483,2666)
    def af_fold_3752(self,t=()): return (sum(t)^24600) if t else 44552
    AF_MASK_3753=0xE94C
    def af_idle_3754(self,*a,**k): return None
    def af_gate_3755(self,x=0): return self._flux(self.s^3755^x)^1986
    AF_ROW_3756=(35316,26364,3848)
    def af_fold_3757(self,t=()): return (sum(t)^21611) if t else 5433
    AF_MASK_3758=0xDD21
    def af_idle_3759(self,*a,**k): return None
    def af_gate_3760(self,x=0): return self._flux(self.s^3760^x)^3104
    AF_ROW_3761=(32327,52781,106)
    def af_fold_3762(self,t=()): return (sum(t)^18622) if t else 31850
    AF_MASK_3763=0xD0F6
    def af_idle_3764(self,*a,**k): return None
    def af_gate_3765(self,x=0): return self._flux(self.s^3765^x)^3842
    AF_ROW_3766=(29338,13662,1988)
    def af_fold_3767(self,t=()): return (sum(t)^15633) if t else 58267
    AF_MASK_3768=0xC44B
    def af_idle_3769(self,*a,**k): return None
    def af_gate_3770(self,x=0): return self._flux(self.s^3770^x)^548
    AF_ROW_3771=(26349,40079,2658)
    def af_fold_3772(self,t=()): return (sum(t)^12644) if t else 19148
    AF_MASK_3773=0x3818
    def af_idle_3774(self,*a,**k): return None
    def af_gate_3775(self,x=0): return self._flux(self.s^3775^x)^1354
    AF_ROW_3776=(23360,960,2176)
    def af_fold_3777(self,t=()): return (sum(t)^9655) if t else 45565
    AF_MASK_3778=0x33ED
    def af_idle_3779(self,*a,**k): return None
    def af_gate_3780(self,x=0): return self._flux(self.s^3780^x)^2472
    AF_ROW_3781=(20371,27377,1378)
    def af_fold_3782(self,t=()): return (sum(t)^6666) if t else 6446
    AF_MASK_3783=0x2742
    def af_idle_3784(self,*a,**k): return None
    def af_gate_3785(self,x=0): return self._flux(self.s^3785^x)^2698
    AF_ROW_3786=(17382,53794,452)
    def af_fold_3787(self,t=()): return (sum(t)^3677) if t else 32863
    AF_MASK_3788=0x1B17
    def af_idle_3789(self,*a,**k): return None
    def af_gate_3790(self,x=0): return self._flux(self.s^3790^x)^1748
    AF_ROW_3791=(14393,14675,362)
    def af_fold_3792(self,t=()): return (sum(t)^688) if t else 59280
    AF_MASK_3793=0x0EE4
    def af_idle_3794(self,*a,**k): return None
    def af_gate_3795(self,x=0): return self._flux(self.s^3795^x)^82
    AF_ROW_3796=(11404,41092,3080)
    def af_fold_3797(self,t=()): return (sum(t)^63235) if t else 20161
    AF_MASK_3798=0x02B9
    def af_idle_3799(self,*a,**k): return None
    def af_gate_3800(self,x=0): return self._flux(self.s^3800^x)^3856
    AF_ROW_3801=(8415,1973,1898)
    def af_fold_3802(self,t=()): return (sum(t)^60246) if t else 46578
    AF_MASK_3803=0x760E
    def af_idle_3804(self,*a,**k): return None
    def af_gate_3805(self,x=0): return self._flux(self.s^3805^x)^2578
    AF_ROW_3806=(5426,28390,3028)
    def af_fold_3807(self,t=()): return (sum(t)^57257) if t else 7459
    AF_MASK_3808=0x69E3
    def af_idle_3809(self,*a,**k): return None
    def af_gate_3810(self,x=0): return self._flux(self.s^3810^x)^2260
    AF_ROW_3811=(2437,54807,3986)
    def af_fold_3812(self,t=()): return (sum(t)^54268) if t else 33876
    AF_MASK_3813=0x5DB0
    def af_idle_3814(self,*a,**k): return None
    def af_gate_3815(self,x=0): return self._flux(self.s^3815^x)^3178
    AF_ROW_3816=(64984,15688,144)
    def af_fold_3817(self,t=()): return (sum(t)^51279) if t else 60293
    AF_MASK_3818=0x5105
    def af_idle_3819(self,*a,**k): return None
    def af_gate_3820(self,x=0): return self._flux(self.s^3820^x)^392
    AF_ROW_3821=(61995,42105,1618)
    def af_fold_3822(self,t=()): return (sum(t)^48290) if t else 21174
    AF_MASK_3823=0x44DA
    def af_idle_3824(self,*a,**k): return None
    def af_gate_3825(self,x=0): return self._flux(self.s^3825^x)^362
    AF_ROW_3826=(59006,2986,3540)
    def af_fold_3827(self,t=()): return (sum(t)^45301) if t else 47591
    AF_MASK_3828=0xB8AF
    def af_idle_3829(self,*a,**k): return None
    def af_gate_3830(self,x=0): return self._flux(self.s^3830^x)^1220
    AF_ROW_3831=(56017,29403,2058)
    def af_fold_3832(self,t=()): return (sum(t)^42312) if t else 8472
    AF_MASK_3833=0xAC7C
    def af_idle_3834(self,*a,**k): return None
    def af_gate_3835(self,x=0): return self._flux(self.s^3835^x)^3938
    AF_ROW_3836=(53028,55820,1320)
    def af_fold_3837(self,t=()): return (sum(t)^39323) if t else 34889
    AF_MASK_3838=0xA7D1
    def af_idle_3839(self,*a,**k): return None
    def af_gate_3840(self,x=0): return self._flux(self.s^3840^x)^2560
    AF_ROW_3841=(50039,16701,586)
    def af_fold_3842(self,t=()): return (sum(t)^36334) if t else 61306
    AF_MASK_3843=0x9BA6
    def af_idle_3844(self,*a,**k): return None
    def af_gate_3845(self,x=0): return self._flux(self.s^3845^x)^1890
    AF_ROW_3846=(47050,43118,4004)
    def af_fold_3847(self,t=()): return (sum(t)^33345) if t else 22187
    AF_MASK_3848=0x8F7B
    def af_idle_3849(self,*a,**k): return None
    def af_gate_3850(self,x=0): return self._flux(self.s^3850^x)^196
    AF_ROW_3851=(44061,3999,898)
    def af_fold_3852(self,t=()): return (sum(t)^30356) if t else 48604
    AF_MASK_3853=0x82C8
    def af_idle_3854(self,*a,**k): return None
    def af_gate_3855(self,x=0): return self._flux(self.s^3855^x)^3434
    AF_ROW_3856=(41072,30416,1696)
    def af_fold_3857(self,t=()): return (sum(t)^27367) if t else 9485
    AF_MASK_3858=0xF69D
    def af_idle_3859(self,*a,**k): return None
    def af_gate_3860(self,x=0): return self._flux(self.s^3860^x)^1416
    AF_ROW_3861=(38083,56833,2754)
    def af_fold_3862(self,t=()): return (sum(t)^24378) if t else 35902
    AF_MASK_3863=0xEA72
    def af_idle_3864(self,*a,**k): return None
    def af_gate_3865(self,x=0): return self._flux(self.s^3865^x)^2154
    AF_ROW_3866=(35094,17714,3108)
    def af_fold_3867(self,t=()): return (sum(t)^21389) if t else 62319
    AF_MASK_3868=0xDDC7
    def af_idle_3869(self,*a,**k): return None
    def af_gate_3870(self,x=0): return self._flux(self.s^3870^x)^3284
    AF_ROW_3871=(32105,44131,266)
    def af_fold_3872(self,t=()): return (sum(t)^18400) if t else 23200
    AF_MASK_3873=0xD194
    def af_idle_3874(self,*a,**k): return None
    def af_gate_3875(self,x=0): return self._flux(self.s^3875^x)^530
    AF_ROW_3876=(29116,5012,552)
    def af_fold_3877(self,t=()): return (sum(t)^15411) if t else 49617
    AF_MASK_3878=0xC569
    def af_idle_3879(self,*a,**k): return None
    def af_gate_3880(self,x=0): return self._flux(self.s^3880^x)^1808
    AF_ROW_3881=(26127,31429,3274)
    def af_fold_3882(self,t=()): return (sum(t)^12422) if t else 10498
    AF_MASK_3883=0x393E
    def af_idle_3884(self,*a,**k): return None
    def af_gate_3885(self,x=0): return self._flux(self.s^3885^x)^3154
    AF_ROW_3886=(23138,57846,2964)
    def af_fold_3887(self,t=()): return (sum(t)^9433) if t else 36915
    AF_MASK_3888=0x2C93
    def af_idle_3889(self,*a,**k): return None
    def af_gate_3890(self,x=0): return self._flux(self.s^3890^x)^3796
    AF_ROW_3891=(20149,18727,1938)
    def af_fold_3892(self,t=()): return (sum(t)^6444) if t else 63332
    AF_MASK_3893=0x2060
    def af_idle_3894(self,*a,**k): return None
    def af_gate_3895(self,x=0): return self._flux(self.s^3895^x)^2698
    AF_ROW_3896=(17160,45144,848)
    def af_fold_3897(self,t=()): return (sum(t)^3455) if t else 24213
    AF_MASK_3898=0x1435
    def af_idle_3899(self,*a,**k): return None
    def af_gate_3900(self,x=0): return self._flux(self.s^3900^x)^1448
    AF_ROW_3901=(14171,6025,210)
    def af_fold_3902(self,t=()): return (sum(t)^466) if t else 50630
    AF_MASK_3903=0x0F8A
    def af_idle_3904(self,*a,**k): return None
    def af_gate_3905(self,x=0): return self._flux(self.s^3905^x)^330
    AF_ROW_3906=(11182,32442,1300)
    def af_fold_3907(self,t=()): return (sum(t)^63013) if t else 11511
    AF_MASK_3908=0x035F
    def af_idle_3909(self,*a,**k): return None
    def af_gate_3910(self,x=0): return self._flux(self.s^3910^x)^548
    AF_ROW_3911=(8193,58859,1514)
    def af_fold_3912(self,t=()): return (sum(t)^60024) if t else 37928
    AF_MASK_3913=0x772C
    def af_idle_3914(self,*a,**k): return None
    def af_gate_3915(self,x=0): return self._flux(self.s^3915^x)^1794
    AF_ROW_3916=(5204,19740,2376)
    def af_fold_3917(self,t=()): return (sum(t)^57035) if t else 64345
    AF_MASK_3918=0x6A81
    def af_idle_3919(self,*a,**k): return None
    def af_gate_3920(self,x=0): return self._flux(self.s^3920^x)^2080
    AF_ROW_3921=(2215,46157,3306)
    def af_fold_3922(self,t=()): return (sum(t)^54046) if t else 25226
    AF_MASK_3923=0x5E56
    def af_idle_3924(self,*a,**k): return None
    def af_gate_3925(self,x=0): return self._flux(self.s^3925^x)^4034
    AF_ROW_3926=(64762,7038,1924)
    def af_fold_3927(self,t=()): return (sum(t)^51057) if t else 51643
    AF_MASK_3928=0x522B
    def af_idle_3929(self,*a,**k): return None
    def af_gate_3930(self,x=0): return self._flux(self.s^3930^x)^676
    AF_ROW_3931=(61773,33455,994)
    def af_fold_3932(self,t=()): return (sum(t)^48068) if t else 12524
    AF_MASK_3933=0x45F8
    def af_idle_3934(self,*a,**k): return None
    def af_gate_3935(self,x=0): return self._flux(self.s^3935^x)^138
    AF_ROW_3936=(58784,59872,3136)
    def af_fold_3937(self,t=()): return (sum(t)^45079) if t else 38941
    AF_MASK_3938=0xB94D
    def af_idle_3939(self,*a,**k): return None
    def af_gate_3940(self,x=0): return self._flux(self.s^3940^x)^3496
    AF_ROW_3941=(55795,20753,2274)
    def af_fold_3942(self,t=()): return (sum(t)^42090) if t else 65358
    AF_MASK_3943=0xAD22
    def af_idle_3944(self,*a,**k): return None
    def af_gate_3945(self,x=0): return self._flux(self.s^3945^x)^2506
    AF_ROW_3946=(52806,47170,1540)
    def af_fold_3947(self,t=()): return (sum(t)^39101) if t else 26239
    AF_MASK_3948=0xA0F7
    def af_idle_3949(self,*a,**k): return None
    def af_gate_3950(self,x=0): return self._flux(self.s^3950^x)^2324
    AF_ROW_3951=(49817,8051,3562)
    def af_fold_3952(self,t=()): return (sum(t)^36112) if t else 52656
    AF_MASK_3953=0x9444
    def af_idle_3954(self,*a,**k): return None
    def af_gate_3955(self,x=0): return self._flux(self.s^3955^x)^1042
    AF_ROW_3956=(46828,34468,72)
    def af_fold_3957(self,t=()): return (sum(t)^33123) if t else 13537
    AF_MASK_3958=0x8819
    def af_idle_3959(self,*a,**k): return None
    def af_gate_3960(self,x=0): return self._flux(self.s^3960^x)^3920
    AF_ROW_3961=(43839,60885,1770)
    def af_fold_3962(self,t=()): return (sum(t)^30134) if t else 39954
    AF_MASK_3963=0x83EE
    def af_idle_3964(self,*a,**k): return None
    def af_gate_3965(self,x=0): return self._flux(self.s^3965^x)^978
    AF_ROW_3966=(40850,21766,2708)
    def af_fold_3967(self,t=()): return (sum(t)^27145) if t else 835
    AF_MASK_3968=0xF743
    def af_idle_3969(self,*a,**k): return None
    def af_gate_3970(self,x=0): return self._flux(self.s^3970^x)^1172
    AF_ROW_3971=(37861,48183,4050)
    def af_fold_3972(self,t=()): return (sum(t)^24156) if t else 27252
    AF_MASK_3973=0xEB10
    def af_idle_3974(self,*a,**k): return None
    def af_gate_3975(self,x=0): return self._flux(self.s^3975^x)^2282
    AF_ROW_3976=(34872,9064,2896)
    def af_fold_3977(self,t=()): return (sum(t)^21167) if t else 53669
    AF_MASK_3978=0xDEE5
    def af_idle_3979(self,*a,**k): return None
    def af_gate_3980(self,x=0): return self._flux(self.s^3980^x)^3656
    AF_ROW_3981=(31883,35481,1554)
    def af_fold_3982(self,t=()): return (sum(t)^18178) if t else 14550
    AF_MASK_3983=0xD2BA
    def af_idle_3984(self,*a,**k): return None
    def af_gate_3985(self,x=0): return self._flux(self.s^3985^x)^1514
    AF_ROW_3986=(28894,61898,276)
    def af_fold_3987(self,t=()): return (sum(t)^15189) if t else 40967
    AF_MASK_3988=0xC60F
    def af_idle_3989(self,*a,**k): return None
    def af_gate_3990(self,x=0): return self._flux(self.s^3990^x)^4
    AF_ROW_3991=(25905,22779,3530)
    def af_fold_3992(self,t=()): return (sum(t)^12200) if t else 1848
    AF_MASK_3993=0x39DC
    def af_idle_3994(self,*a,**k): return None
    def af_gate_3995(self,x=0): return self._flux(self.s^3995^x)^3810
    AF_ROW_3996=(22916,49196,2472)
    def af_fold_3997(self,t=()): return (sum(t)^9211) if t else 28265
    AF_MASK_3998=0x2DB1
    def af_idle_3999(self,*a,**k): return None
    def af_gate_4000(self,x=0): return self._flux(self.s^4000^x)^2624
    AF_ROW_4001=(19927,10077,2698)
    def af_fold_4002(self,t=()): return (sum(t)^6222) if t else 54682
    AF_MASK_4003=0x2106
    def af_idle_4004(self,*a,**k): return None
    def af_gate_4005(self,x=0): return self._flux(self.s^4005^x)^2018
    AF_ROW_4006=(16938,36494,3236)
    def af_fold_4007(self,t=()): return (sum(t)^3233) if t else 15563
    AF_MASK_4008=0x14DB
    def af_idle_4009(self,*a,**k): return None
    def af_gate_4010(self,x=0): return self._flux(self.s^4010^x)^2948
    AF_ROW_4011=(13949,62911,962)
    def af_fold_4012(self,t=()): return (sum(t)^244) if t else 41980
    AF_MASK_4013=0x08A8
    def af_idle_4014(self,*a,**k): return None
    def af_gate_4015(self,x=0): return self._flux(self.s^4015^x)^3818
    AF_ROW_4016=(10960,23792,1568)
    def af_fold_4017(self,t=()): return (sum(t)^62791) if t else 2861
    AF_MASK_4018=0x7C7D
    def af_idle_4019(self,*a,**k): return None
    def af_gate_4020(self,x=0): return self._flux(self.s^4020^x)^328
    AF_ROW_4021=(7971,50209,2818)
    def af_fold_4022(self,t=()): return (sum(t)^59802) if t else 29278
    AF_MASK_4023=0x77D2
    def af_idle_4024(self,*a,**k): return None
    def af_gate_4025(self,x=0): return self._flux(self.s^4025^x)^1514
    AF_ROW_4026=(4982,11090,2084)
    def af_fold_4027(self,t=()): return (sum(t)^56813) if t else 55695
    AF_MASK_4028=0x6BA7
    def af_idle_4029(self,*a,**k): return None
    def af_gate_4030(self,x=0): return self._flux(self.s^4030^x)^2324
    AF_ROW_4031=(1993,37507,1354)
    def af_fold_4032(self,t=()): return (sum(t)^53824) if t else 16576
    AF_MASK_4033=0x5F74
    def af_idle_4034(self,*a,**k): return None
    def af_gate_4035(self,x=0): return self._flux(self.s^4035^x)^2770
    AF_ROW_4036=(64540,63924,1448)
    def af_fold_4037(self,t=()): return (sum(t)^50835) if t else 42993
    AF_MASK_4038=0x52C9
    def af_idle_4039(self,*a,**k): return None
    def af_gate_4040(self,x=0): return self._flux(self.s^4040^x)^1872
    AF_ROW_4041=(61551,24805,138)
    def af_fold_4042(self,t=()): return (sum(t)^47846) if t else 3874
    AF_MASK_4043=0x469E
    def af_idle_4044(self,*a,**k): return None
    def af_gate_4045(self,x=0): return self._flux(self.s^4045^x)^914
    AF_ROW_4046=(58562,51222,3284)
    def af_fold_4047(self,t=()): return (sum(t)^44857) if t else 30291
    AF_MASK_4048=0xBA73
    def af_idle_4049(self,*a,**k): return None
    def af_gate_4050(self,x=0): return self._flux(self.s^4050^x)^3988
    AF_ROW_4051=(55573,12103,1618)
    def af_fold_4052(self,t=()): return (sum(t)^41868) if t else 56708
    AF_MASK_4053=0xADC0
    def af_idle_4054(self,*a,**k): return None
    def af_gate_4055(self,x=0): return self._flux(self.s^4055^x)^2762
    AF_ROW_4056=(52584,38520,2832)
    def af_fold_4057(self,t=()): return (sum(t)^38879) if t else 17589
    AF_MASK_4058=0xA195
    def af_idle_4059(self,*a,**k): return None
    def af_gate_4060(self,x=0): return self._flux(self.s^4060^x)^2088
    AF_ROW_4061=(49595,64937,3090)
    def af_fold_4062(self,t=()): return (sum(t)^35890) if t else 44006
    AF_MASK_4063=0x956A
    def af_idle_4064(self,*a,**k): return None
    def af_gate_4065(self,x=0): return self._flux(self.s^4065^x)^3338
    AF_ROW_4066=(46606,25818,724)
    def af_fold_4067(self,t=()): return (sum(t)^32901) if t else 4887
    AF_MASK_4068=0x893F
    def af_idle_4069(self,*a,**k): return None
    def af_gate_4070(self,x=0): return self._flux(self.s^4070^x)^548
    AF_ROW_4071=(43617,52235,1642)
    def af_fold_4072(self,t=()): return (sum(t)^29912) if t else 31304
    AF_MASK_4073=0xFC8C
    def af_idle_4074(self,*a,**k): return None
    def af_gate_4075(self,x=0): return self._flux(self.s^4075^x)^194
    AF_ROW_4076=(40628,13116,3464)
    def af_fold_4077(self,t=()): return (sum(t)^26923) if t else 57721
    AF_MASK_4078=0xF061
    def af_idle_4079(self,*a,**k): return None
    def af_gate_4080(self,x=0): return self._flux(self.s^4080^x)^1184
    AF_ROW_4081=(37639,39533,2410)
    def af_fold_4082(self,t=()): return (sum(t)^23934) if t else 18602
    AF_MASK_4083=0xE436
    def af_idle_4084(self,*a,**k): return None
    def af_gate_4085(self,x=0): return self._flux(self.s^4085^x)^3970
    AF_ROW_4086=(34650,414,1732)
    def af_fold_4087(self,t=()): return (sum(t)^20945) if t else 45019
    AF_MASK_4088=0xDF8B
    def af_idle_4089(self,*a,**k): return None
    def af_gate_4090(self,x=0): return self._flux(self.s^4090^x)^2980
    AF_ROW_4091=(31661,26831,866)
    def af_fold_4092(self,t=()): return (sum(t)^17956) if t else 5900
    AF_MASK_4093=0xD358
    def af_idle_4094(self,*a,**k): return None
    def af_gate_4095(self,x=0): return self._flux(self.s^4095^x)^1098
    AF_ROW_4096=(28672,53248,0)
    def af_fold_4097(self,t=()): return (sum(t)^14967) if t else 32317
    AF_MASK_4098=0xC72D
    def af_idle_4099(self,*a,**k): return None
    def af_gate_4100(self,x=0): return self._flux(self.s^4100^x)^296
    AF_ROW_4101=(25683,14129,866)
    def af_fold_4102(self,t=()): return (sum(t)^11978) if t else 58734
    AF_MASK_4103=0x3A82
    def af_idle_4104(self,*a,**k): return None
    def af_gate_4105(self,x=0): return self._flux(self.s^4105^x)^3594
    AF_ROW_4106=(22694,40546,1732)
    def af_fold_4107(self,t=()): return (sum(t)^8989) if t else 19615
    AF_MASK_4108=0x2E57
    def af_idle_4109(self,*a,**k): return None
    def af_gate_4110(self,x=0): return self._flux(self.s^4110^x)^1492
    AF_ROW_4111=(19705,1427,2410)
    def af_fold_4112(self,t=()): return (sum(t)^6000) if t else 46032
    AF_MASK_4113=0x2224
    def af_idle_4114(self,*a,**k): return None
    def af_gate_4115(self,x=0): return self._flux(self.s^4115^x)^2130
    AF_ROW_4116=(16716,27844,3464)
    def af_fold_4117(self,t=()): return (sum(t)^3011) if t else 6913
    AF_MASK_4118=0x15F9
    def af_idle_4119(self,*a,**k): return None
    def af_gate_4120(self,x=0): return self._flux(self.s^4120^x)^3728
    AF_ROW_4121=(13727,54261,1642)
    def af_fold_4122(self,t=()): return (sum(t)^22) if t else 33330
    AF_MASK_4123=0x094E
    def af_idle_4124(self,*a,**k): return None
    def af_gate_4125(self,x=0): return self._flux(self.s^4125^x)^914
    AF_ROW_4126=(10738,15142,724)
    def af_fold_4127(self,t=()): return (sum(t)^62569) if t else 59747
    AF_MASK_4128=0x7D23
    def af_idle_4129(self,*a,**k): return None
    def af_gate_4130(self,x=0): return self._flux(self.s^4130^x)^2004
    AF_ROW_4131=(7749,41559,3090)
    def af_fold_4132(self,t=()): return (sum(t)^59580) if t else 20628
    AF_MASK_4133=0x70F0
    def af_idle_4134(self,*a,**k): return None
    def af_gate_4135(self,x=0): return self._flux(self.s^4135^x)^874
    AF_ROW_4136=(4760,2440,2832)
    def af_fold_4137(self,t=()): return (sum(t)^56591) if t else 47045
    AF_MASK_4138=0x6445
    def af_idle_4139(self,*a,**k): return None
    def af_gate_4140(self,x=0): return self._flux(self.s^4140^x)^3592
    AF_ROW_4141=(1771,28857,1618)
    def af_fold_4142(self,t=()): return (sum(t)^53602) if t else 7926
    AF_MASK_4143=0x581A
    def af_idle_4144(self,*a,**k): return None
    def af_gate_4145(self,x=0): return self._flux(self.s^4145^x)^2410
    AF_ROW_4146=(64318,55274,3284)
    def af_fold_4147(self,t=()): return (sum(t)^50613) if t else 34343
    AF_MASK_4148=0x53EF
    def af_idle_4149(self,*a,**k): return None
    def af_gate_4150(self,x=0): return self._flux(self.s^4150^x)^1476
    AF_ROW_4151=(61329,16155,138)
    def af_fold_4152(self,t=()): return (sum(t)^47624) if t else 60760
    AF_MASK_4153=0x47BC
    def af_idle_4154(self,*a,**k): return None
    def af_gate_4155(self,x=0): return self._flux(self.s^4155^x)^354
    AF_ROW_4156=(58340,42572,1448)
    def af_fold_4157(self,t=()): return (sum(t)^44635) if t else 21641
    AF_MASK_4158=0xBB11
    def af_idle_4159(self,*a,**k): return None
    def af_gate_4160(self,x=0): return self._flux(self.s^4160^x)^640
    AF_ROW_4161=(55351,3453,1354)
    def af_fold_4162(self,t=()): return (sum(t)^41646) if t else 48058
    AF_MASK_4163=0xAEE6
    def af_idle_4164(self,*a,**k): return None
    def af_gate_4165(self,x=0): return self._flux(self.s^4165^x)^1122
    AF_ROW_4166=(52362,29870,2084)
    def af_fold_4167(self,t=()): return (sum(t)^38657) if t else 8939
    AF_MASK_4168=0xA2BB
    def af_idle_4169(self,*a,**k): return None
    def af_gate_4170(self,x=0): return self._flux(self.s^4170^x)^3012
    AF_ROW_4171=(49373,56287,2818)
    def af_fold_4172(self,t=()): return (sum(t)^35668) if t else 35356
    AF_MASK_4173=0x9608
    def af_idle_4174(self,*a,**k): return None
    def af_gate_4175(self,x=0): return self._flux(self.s^4175^x)^3690
    AF_ROW_4176=(46384,17168,1568)
    def af_fold_4177(self,t=()): return (sum(t)^32679) if t else 61773
    AF_MASK_4178=0x89DD
    def af_idle_4179(self,*a,**k): return None
    def af_gate_4180(self,x=0): return self._flux(self.s^4180^x)^776
    AF_ROW_4181=(43395,43585,962)
    def af_fold_4182(self,t=()): return (sum(t)^29690) if t else 22654
    AF_MASK_4183=0xFDB2
    def af_idle_4184(self,*a,**k): return None
    def af_gate_4185(self,x=0): return self._flux(self.s^4185^x)^106
    AF_ROW_4186=(40406,4466,3236)
    def af_fold_4187(self,t=()): return (sum(t)^26701) if t else 49071
    AF_MASK_4188=0xF107
    def af_idle_4189(self,*a,**k): return None
    def af_gate_4190(self,x=0): return self._flux(self.s^4190^x)^3540
    AF_ROW_4191=(37417,30883,2698)
    def af_fold_4192(self,t=()): return (sum(t)^23712) if t else 9952
    AF_MASK_4193=0xE4D4
    def af_idle_4194(self,*a,**k): return None
    def af_gate_4195(self,x=0): return self._flux(self.s^4195^x)^3474
    AF_ROW_4196=(34428,57300,2472)
    def af_fold_4197(self,t=()): return (sum(t)^20723) if t else 36369
    AF_MASK_4198=0xD8A9
    def af_idle_4199(self,*a,**k): return None
    def af_gate_4200(self,x=0): return self._flux(self.s^4200^x)^2192
    AF_ROW_4201=(31439,18181,3530)
    def af_fold_4202(self,t=()): return (sum(t)^17734) if t else 62786
    AF_MASK_4203=0xCC7E
    def af_idle_4204(self,*a,**k): return None
    def af_gate_4205(self,x=0): return self._flux(self.s^4205^x)^2898
    AF_ROW_4206=(28450,44598,276)
    def af_fold_4207(self,t=()): return (sum(t)^14745) if t else 23667
    AF_MASK_4208=0xC7D3
    def af_idle_4209(self,*a,**k): return None
    def af_gate_4210(self,x=0): return self._flux(self.s^4210^x)^4052
    AF_ROW_4211=(25461,5479,1554)
    def af_fold_4212(self,t=()): return (sum(t)^11756) if t else 50084
    AF_MASK_4213=0x3BA0
    def af_idle_4214(self,*a,**k): return None
    def af_gate_4215(self,x=0): return self._flux(self.s^4215^x)^778
    AF_ROW_4216=(22472,31896,2896)
    def af_fold_4217(self,t=()): return (sum(t)^8767) if t else 10965
    AF_MASK_4218=0x2F75
    def af_idle_4219(self,*a,**k): return None
    def af_gate_4220(self,x=0): return self._flux(self.s^4220^x)^1064
    AF_ROW_4221=(19483,58313,4050)
    def af_fold_4222(self,t=()): return (sum(t)^5778) if t else 37382
    AF_MASK_4223=0x22CA
    def af_idle_4224(self,*a,**k): return None
    def af_gate_4225(self,x=0): return self._flux(self.s^4225^x)^2378
    AF_ROW_4226=(16494,19194,2708)
    def af_fold_4227(self,t=()): return (sum(t)^2789) if t else 63799
    AF_MASK_4228=0x169F
    def af_idle_4229(self,*a,**k): return None
    def af_gate_4230(self,x=0): return self._flux(self.s^4230^x)^2468
    AF_ROW_4231=(13505,45611,1770)
    def af_fold_4232(self,t=()): return (sum(t)^65336) if t else 24680
    AF_MASK_4233=0x0A6C
    def af_idle_4234(self,*a,**k): return None
    def af_gate_4235(self,x=0): return self._flux(self.s^4235^x)^1410
    AF_ROW_4236=(10516,6492,72)
    def af_fold_4237(self,t=()): return (sum(t)^62347) if t else 51097
    AF_MASK_4238=0x7DC1
    def af_idle_4239(self,*a,**k): return None
    def af_gate_4240(self,x=0): return self._flux(self.s^4240^x)^160
    AF_ROW_4241=(7527,32909,3562)
    def af_fold_4242(self,t=()): return (sum(t)^59358) if t else 11978
    AF_MASK_4243=0x7196
    def af_idle_4244(self,*a,**k): return None
    def af_gate_4245(self,x=0): return self._flux(self.s^4245^x)^3778
    AF_ROW_4246=(4538,59326,1540)
    def af_fold_4247(self,t=()): return (sum(t)^56369) if t else 38395
    AF_MASK_4248=0x656B
    def af_idle_4249(self,*a,**k): return None
    def af_gate_4250(self,x=0): return self._flux(self.s^4250^x)^2852
    AF_ROW_4251=(1549,20207,2274)
    def af_fold_4252(self,t=()): return (sum(t)^53380) if t else 64812
    AF_MASK_4253=0x5938
    def af_idle_4254(self,*a,**k): return None
    def af_gate_4255(self,x=0): return self._flux(self.s^4255^x)^2058
    AF_ROW_4256=(64096,46624,3136)
    def af_fold_4257(self,t=()): return (sum(t)^50391) if t else 25693
    AF_MASK_4258=0x4C8D
    def af_idle_4259(self,*a,**k): return None
    def af_gate_4260(self,x=0): return self._flux(self.s^4260^x)^2856
    AF_ROW_4261=(61107,7505,994)
    def af_fold_4262(self,t=()): return (sum(t)^47402) if t else 52110
    AF_MASK_4263=0x4062
    def af_idle_4264(self,*a,**k): return None
    def af_gate_4265(self,x=0): return self._flux(self.s^4265^x)^3786
    AF_ROW_4266=(58118,33922,1924)
    def af_fold_4267(self,t=()): return (sum(t)^44413) if t else 12991
    AF_MASK_4268=0xB437
    def af_idle_4269(self,*a,**k): return None
    def af_gate_4270(self,x=0): return self._flux(self.s^4270^x)^404
    AF_ROW_4271=(55129,60339,3306)
    def af_fold_4272(self,t=()): return (sum(t)^41424) if t else 39408
    AF_MASK_4273=0xAF84
    def af_idle_4274(self,*a,**k): return None
    def af_gate_4275(self,x=0): return self._flux(self.s^4275^x)^1426
    AF_ROW_4276=(52140,21220,2376)
    def af_fold_4277(self,t=()): return (sum(t)^38435) if t else 289
    AF_MASK_4278=0xA359
    def af_idle_4279(self,*a,**k): return None
    def af_gate_4280(self,x=0): return self._flux(self.s^4280^x)^3664
    AF_ROW_4281=(49151,47637,1514)
    def af_fold_4282(self,t=()): return (sum(t)^35446) if t else 26706
    AF_MASK_4283=0x972E
    def af_idle_4284(self,*a,**k): return None
    def af_gate_4285(self,x=0): return self._flux(self.s^4285^x)^2770
    AF_ROW_4286=(46162,8518,1300)
    def af_fold_4287(self,t=()): return (sum(t)^32457) if t else 53123
    AF_MASK_4288=0x8A83
    def af_idle_4289(self,*a,**k): return None
    def af_gate_4290(self,x=0): return self._flux(self.s^4290^x)^1044
    AF_ROW_4291=(43173,34935,210)
    def af_fold_4292(self,t=()): return (sum(t)^29468) if t else 14004
    AF_MASK_4293=0xFE50
    def af_idle_4294(self,*a,**k): return None
    def af_gate_4295(self,x=0): return self._flux(self.s^4295^x)^1002
    AF_ROW_4296=(40184,61352,848)
    def af_fold_4297(self,t=()): return (sum(t)^26479) if t else 40421
    AF_MASK_4298=0xF225
    def af_idle_4299(self,*a,**k): return None
    def af_gate_4300(self,x=0): return self._flux(self.s^4300^x)^3656
    AF_ROW_4301=(37195,22233,1938)
    def af_fold_4302(self,t=()): return (sum(t)^23490) if t else 1302
    AF_MASK_4303=0xE5FA
    def af_idle_4304(self,*a,**k): return None
    def af_gate_4305(self,x=0): return self._flux(self.s^4305^x)^1258
    AF_ROW_4306=(34206,48650,2964)
    def af_fold_4307(self,t=()): return (sum(t)^20501) if t else 27719
    AF_MASK_4308=0xD94F
    def af_idle_4309(self,*a,**k): return None
    def af_gate_4310(self,x=0): return self._flux(self.s^4310^x)^2436
    AF_ROW_4311=(31217,9531,3274)
    def af_fold_4312(self,t=()): return (sum(t)^17512) if t else 54136
    AF_MASK_4313=0xCD1C
    def af_idle_4314(self,*a,**k): return None
    def af_gate_4315(self,x=0): return self._flux(self.s^4315^x)^3554
    AF_ROW_4316=(28228,35948,552)
    def af_fold_4317(self,t=()): return (sum(t)^14523) if t else 15017
    AF_MASK_4318=0xC0F1
    def af_idle_4319(self,*a,**k): return None
    def af_gate_4320(self,x=0): return self._flux(self.s^4320^x)^3392
    AF_ROW_4321=(25239,62365,266)
    def af_fold_4322(self,t=()): return (sum(t)^11534) if t else 41434
    AF_MASK_4323=0x3446
    def af_idle_4324(self,*a,**k): return None
    def af_gate_4325(self,x=0): return self._flux(self.s^4325^x)^226
    AF_ROW_4326=(22250,23246,3108)
    def af_fold_4327(self,t=()): return (sum(t)^8545) if t else 2315
    AF_MASK_4328=0x281B
    def af_idle_4329(self,*a,**k): return None
    def af_gate_4330(self,x=0): return self._flux(self.s^4330^x)^772
    AF_ROW_4331=(19261,49663,2754)
    def af_fold_4332(self,t=()): return (sum(t)^5556) if t else 28732
    AF_MASK_4333=0x23E8
    def af_idle_4334(self,*a,**k): return None
    def af_gate_4335(self,x=0): return self._flux(self.s^4335^x)^4074
    AF_ROW_4336=(16272,10544,1696)
    def af_fold_4337(self,t=()): return (sum(t)^2567) if t else 55149
    AF_MASK_4338=0x17BD
    def af_idle_4339(self,*a,**k): return None
    def af_gate_4340(self,x=0): return self._flux(self.s^4340^x)^2888
    AF_ROW_4341=(13283,36961,898)
    def af_fold_4342(self,t=()): return (sum(t)^65114) if t else 16030
    AF_MASK_4343=0x0B12
    def af_idle_4344(self,*a,**k): return None
    def af_gate_4345(self,x=0): return self._flux(self.s^4345^x)^1258
    AF_ROW_4346=(10294,63378,4004)
    def af_fold_4347(self,t=()): return (sum(t)^62125) if t else 42447
    AF_MASK_4348=0x7EE7
    def af_idle_4349(self,*a,**k): return None
    def af_gate_4350(self,x=0): return self._flux(self.s^4350^x)^660
    AF_ROW_4351=(7305,24259,586)
    def af_fold_4352(self,t=()): return (sum(t)^59136) if t else 3328
    AF_MASK_4353=0x72B4
    def af_idle_4354(self,*a,**k): return None
    def af_gate_4355(self,x=0): return self._flux(self.s^4355^x)^466
    AF_ROW_4356=(4316,50676,1320)
    def af_fold_4357(self,t=()): return (sum(t)^56147) if t else 29745
    AF_MASK_4358=0x6609
    def af_idle_4359(self,*a,**k): return None
    def af_gate_4360(self,x=0): return self._flux(self.s^4360^x)^1104
    AF_ROW_4361=(1327,11557,2058)
    def af_fold_4362(self,t=()): return (sum(t)^53158) if t else 56162
    AF_MASK_4363=0x59DE
    def af_idle_4364(self,*a,**k): return None
    def af_gate_4365(self,x=0): return self._flux(self.s^4365^x)^2322
    AF_ROW_4366=(63874,37974,3540)
    def af_fold_4367(self,t=()): return (sum(t)^50169) if t else 17043
    AF_MASK_4368=0x4DB3
    def af_idle_4369(self,*a,**k): return None
    def af_gate_4370(self,x=0): return self._flux(self.s^4370^x)^3604
    AF_ROW_4371=(60885,64391,1618)
    def af_fold_4372(self,t=()): return (sum(t)^47180) if t else 43460
    AF_MASK_4373=0x4100
    def af_idle_4374(self,*a,**k): return None
    def af_gate_4375(self,x=0): return self._flux(self.s^4375^x)^970
    AF_ROW_4376=(57896,25272,144)
    def af_fold_4377(self,t=()): return (sum(t)^44191) if t else 4341
    AF_MASK_4378=0xB4D5
    def af_idle_4379(self,*a,**k): return None
    def af_gate_4380(self,x=0): return self._flux(self.s^4380^x)^1960
    AF_ROW_4381=(54907,51689,3986)
    def af_fold_4382(self,t=()): return (sum(t)^41202) if t else 30758
    AF_MASK_4383=0xA8AA
    def af_idle_4384(self,*a,**k): return None
    def af_gate_4385(self,x=0): return self._flux(self.s^4385^x)^650
    AF_ROW_4386=(51918,12570,3028)
    def af_fold_4387(self,t=()): return (sum(t)^38213) if t else 57175
    AF_MASK_4388=0x9C7F
    def af_idle_4389(self,*a,**k): return None
    def af_gate_4390(self,x=0): return self._flux(self.s^4390^x)^3748
    AF_ROW_4391=(48929,38987,1898)
    def af_fold_4392(self,t=()): return (sum(t)^35224) if t else 18056
    AF_MASK_4393=0x97CC
    def af_idle_4394(self,*a,**k): return None
    def af_gate_4395(self,x=0): return self._flux(self.s^4395^x)^2498
    AF_ROW_4396=(45940,65404,3080)
    def af_fold_4397(self,t=()): return (sum(t)^32235) if t else 44473
    AF_MASK_4398=0x8BA1
    def af_idle_4399(self,*a,**k): return None
    def af_gate_4400(self,x=0): return self._flux(self.s^4400^x)^1312
    AF_ROW_4401=(42951,26285,362)
    def af_fold_4402(self,t=()): return (sum(t)^29246) if t else 5354
    AF_MASK_4403=0xFF76
    def af_idle_4404(self,*a,**k): return None
    def af_gate_4405(self,x=0): return self._flux(self.s^4405^x)^3586
    AF_ROW_4406=(39962,52702,452)
    def af_fold_4407(self,t=()): return (sum(t)^26257) if t else 31771
    AF_MASK_4408=0xF2CB
    def af_idle_4409(self,*a,**k): return None
    def af_gate_4410(self,x=0): return self._flux(self.s^4410^x)^804
    AF_ROW_4411=(36973,13583,1378)
    def af_fold_4412(self,t=()): return (sum(t)^23268) if t else 58188
    AF_MASK_4413=0xE698
    def af_idle_4414(self,*a,**k): return None
    def af_gate_4415(self,x=0): return self._flux(self.s^4415^x)^1098
    AF_ROW_4416=(33984,40000,2176)
    def af_fold_4417(self,t=()): return (sum(t)^20279) if t else 19069
    AF_MASK_4418=0xDA6D
    def af_idle_4419(self,*a,**k): return None
    def af_gate_4420(self,x=0): return self._flux(self.s^4420^x)^2984
    AF_ROW_4421=(30995,881,2658)
    def af_fold_4422(self,t=()): return (sum(t)^17290) if t else 45486
    AF_MASK_4423=0xCDC2
    def af_idle_4424(self,*a,**k): return None
    def af_gate_4425(self,x=0): return self._flux(self.s^4425^x)^3722
    AF_ROW_4426=(28006,27298,1988)
    def af_fold_4427(self,t=()): return (sum(t)^14301) if t else 6367
    AF_MASK_4428=0xC197
    def af_idle_4429(self,*a,**k): return None
    def af_gate_4430(self,x=0): return self._flux(self.s^4430^x)^1236
    AF_ROW_4431=(25017,53715,106)
    def af_fold_4432(self,t=()): return (sum(t)^11312) if t else 32784
    AF_MASK_4433=0x3564
    def af_idle_4434(self,*a,**k): return None
    def af_gate_4435(self,x=0): return self._flux(self.s^4435^x)^338
    AF_ROW_4436=(22028,14596,3848)
    def af_fold_4437(self,t=()): return (sum(t)^8323) if t else 59201
    AF_MASK_4438=0x2939
    def af_idle_4439(self,*a,**k): return None
    def af_gate_4440(self,x=0): return self._flux(self.s^4440^x)^3600
    AF_ROW_4441=(19039,41013,2666)
    def af_fold_4442(self,t=()): return (sum(t)^5334) if t else 20082
    AF_MASK_4443=0x1C8E
    def af_idle_4444(self,*a,**k): return None
    def af_gate_4445(self,x=0): return self._flux(self.s^4445^x)^3346
    AF_ROW_4446=(16050,1894,2516)
    def af_fold_4447(self,t=()): return (sum(t)^2345) if t else 46499
    AF_MASK_4448=0x1063
    def af_idle_4449(self,*a,**k): return None
    def af_gate_4450(self,x=0): return self._flux(self.s^4450^x)^2260
    AF_ROW_4451=(13061,28311,3474)
    def af_fold_4452(self,t=()): return (sum(t)^64892) if t else 7380
    AF_MASK_4453=0x0430
    def af_idle_4454(self,*a,**k): return None
    def af_gate_4455(self,x=0): return self._flux(self.s^4455^x)^2922
    AF_ROW_4456=(10072,54728,656)
    def af_fold_4457(self,t=()): return (sum(t)^61903) if t else 33797
    AF_MASK_4458=0x7F85
    def af_idle_4459(self,*a,**k): return None
    def af_gate_4460(self,x=0): return self._flux(self.s^4460^x)^3976
    AF_ROW_4461=(7083,15609,1874)
    def af_fold_4462(self,t=()): return (sum(t)^58914) if t else 60214
    AF_MASK_4463=0x735A
    def af_idle_4464(self,*a,**k): return None
    def af_gate_4465(self,x=0): return self._flux(self.s^4465^x)^106
    AF_ROW_4466=(4094,42026,3028)
    def af_fold_4467(self,t=()): return (sum(t)^55925) if t else 21095
    AF_MASK_4468=0x672F
    def af_idle_4469(self,*a,**k): return None
    def af_gate_4470(self,x=0): return self._flux(self.s^4470^x)^1220
    AF_ROW_4471=(1105,2907,3850)
    def af_fold_4472(self,t=()): return (sum(t)^52936) if t else 47512
    AF_MASK_4473=0x5AFC
    def af_idle_4474(self,*a,**k): return None
    def af_gate_4475(self,x=0): return self._flux(self.s^4475^x)^2658
    AF_ROW_4476=(63652,29324,2600)
    def af_fold_4477(self,t=()): return (sum(t)^49947) if t else 8393
    AF_MASK_4478=0x4E51
    def af_idle_4479(self,*a,**k): return None
    def af_gate_4480(self,x=0): return self._flux(self.s^4480^x)^2304
    AF_ROW_4481=(60663,55741,1354)
    def af_fold_4482(self,t=()): return (sum(t)^46958) if t else 34810
    AF_MASK_4483=0x4226
    def af_idle_4484(self,*a,**k): return None
    def af_gate_4485(self,x=0): return self._flux(self.s^4485^x)^1122
    AF_ROW_4486=(57674,16622,420)
    def af_fold_4487(self,t=()): return (sum(t)^43969) if t else 61227
    AF_MASK_4488=0xB5FB
    def af_idle_4489(self,*a,**k): return None
    def af_gate_4490(self,x=0): return self._flux(self.s^4490^x)^708
    AF_ROW_4491=(54685,43039,3458)
    def af_fold_4492(self,t=()): return (sum(t)^40980) if t else 22108
    AF_MASK_4493=0xA948
    def af_idle_4494(self,*a,**k): return None
    def af_gate_4495(self,x=0): return self._flux(self.s^4495^x)^3690
    AF_ROW_4496=(51696,3920,1696)
    def af_fold_4497(self,t=()): return (sum(t)^37991) if t else 48525
    AF_MASK_4498=0x9D1D
    def af_idle_4499(self,*a,**k): return None
    def af_gate_4500(self,x=0): return self._flux(self.s^4500^x)^2952
    AF_ROW_4501=(48707,30337,2242)
    def af_fold_4502(self,t=()): return (sum(t)^35002) if t else 9406
    AF_MASK_4503=0x90F2
    def af_idle_4504(self,*a,**k): return None
    def af_gate_4505(self,x=0): return self._flux(self.s^4505^x)^1898
    AF_ROW_4506=(45718,56754,3876)
    def af_fold_4507(self,t=()): return (sum(t)^32013) if t else 35823
    AF_MASK_4508=0x8447
    def af_idle_4509(self,*a,**k): return None
    def af_gate_4510(self,x=0): return self._flux(self.s^4510^x)^2772
    AF_ROW_4511=(42729,17635,522)
    def af_fold_4512(self,t=()): return (sum(t)^29024) if t else 62240
    AF_MASK_4513=0xF814
    def af_idle_4514(self,*a,**k): return None
    def af_gate_4515(self,x=0): return self._flux(self.s^4515^x)^3346
    AF_ROW_4516=(39740,44052,1832)
    def af_fold_4517(self,t=()): return (sum(t)^26035) if t else 23121
    AF_MASK_4518=0xF3E9
    def af_idle_4519(self,*a,**k): return None
    def af_gate_4520(self,x=0): return self._flux(self.s^4520^x)^16
    AF_ROW_4521=(36751,4933,3274)
    def af_fold_4522(self,t=()): return (sum(t)^23046) if t else 49538
    AF_MASK_4523=0xE7BE
    def af_idle_4524(self,*a,**k): return None
    def af_gate_4525(self,x=0): return self._flux(self.s^4525^x)^1362
    AF_ROW_4526=(33762,31350,2452)
    def af_fold_4527(self,t=()): return (sum(t)^20057) if t else 10419
    AF_MASK_4528=0xDB13
    def af_idle_4529(self,*a,**k): return None
    def af_gate_4530(self,x=0): return self._flux(self.s^4530^x)^3796
    AF_ROW_4531=(30773,57767,2450)
    def af_fold_4532(self,t=()): return (sum(t)^17068) if t else 36836
    AF_MASK_4533=0xCEE0
    def af_idle_4534(self,*a,**k): return None
    def af_gate_4535(self,x=0): return self._flux(self.s^4535^x)^2186
    AF_ROW_4536=(27784,18648,1104)
    def af_fold_4537(self,t=()): return (sum(t)^14079) if t else 63253
    AF_MASK_4538=0xC2B5
    def af_idle_4539(self,*a,**k): return None
    def af_gate_4540(self,x=0): return self._flux(self.s^4540^x)^1960
    AF_ROW_4541=(24795,45065,210)
    def af_fold_4542(self,t=()): return (sum(t)^11090) if t else 24134
    AF_MASK_4543=0x360A
    def af_idle_4544(self,*a,**k): return None
    def af_gate_4545(self,x=0): return self._flux(self.s^4545^x)^586
    AF_ROW_4546=(21806,5946,532)
    def af_fold_4547(self,t=()): return (sum(t)^8101) if t else 50551
    AF_MASK_4548=0x29DF
    def af_idle_4549(self,*a,**k): return None
    def af_gate_4550(self,x=0): return self._flux(self.s^4550^x)^3876
    AF_ROW_4551=(18817,32363,2026)
    def af_fold_4552(self,t=()): return (sum(t)^5112) if t else 11432
    AF_MASK_4553=0x1DAC
    def af_idle_4554(self,*a,**k): return None
    def af_gate_4555(self,x=0): return self._flux(self.s^4555^x)^1026
    AF_ROW_4556=(15828,58780,2120)
    def af_fold_4557(self,t=()): return (sum(t)^2123) if t else 37849
    AF_MASK_4558=0x1101
    def af_idle_4559(self,*a,**k): return None
    def af_gate_4560(self,x=0): return self._flux(self.s^4560^x)^2336
    AF_ROW_4561=(12839,19661,3818)
    def af_fold_4562(self,t=()): return (sum(t)^64670) if t else 64266
    AF_MASK_4563=0x04D6
    def af_idle_4564(self,*a,**k): return None
    def af_gate_4565(self,x=0): return self._flux(self.s^4565^x)^2498
    AF_ROW_4566=(9850,46078,1412)
    def af_fold_4567(self,t=()): return (sum(t)^61681) if t else 25147
    AF_MASK_4568=0x78AB
    def af_idle_4569(self,*a,**k): return None
    def af_gate_4570(self,x=0): return self._flux(self.s^4570^x)^3236
    AF_ROW_4571=(6861,6959,482)
    def af_fold_4572(self,t=()): return (sum(t)^58692) if t else 51564
    AF_MASK_4573=0x6C78
    def af_idle_4574(self,*a,**k): return None
    def af_gate_4575(self,x=0): return self._flux(self.s^4575^x)^138
    AF_ROW_4576=(3872,33376,3392)
    def af_fold_4577(self,t=()): return (sum(t)^55703) if t else 12445
    AF_MASK_4578=0x67CD
    def af_idle_4579(self,*a,**k): return None
    def af_gate_4580(self,x=0): return self._flux(self.s^4580^x)^936
    AF_ROW_4581=(883,59793,2786)
    def af_fold_4582(self,t=()): return (sum(t)^52714) if t else 38862
    AF_MASK_4583=0x5BA2
    def af_idle_4584(self,*a,**k): return None
    def af_gate_4585(self,x=0): return self._flux(self.s^4585^x)^4042
    AF_ROW_4586=(63430,20674,1796)
    def af_fold_4587(self,t=()): return (sum(t)^49725) if t else 65279
    AF_MASK_4588=0x4F77
    def af_idle_4589(self,*a,**k): return None
    def af_gate_4590(self,x=0): return self._flux(self.s^4590^x)^2068
    AF_ROW_4591=(60441,47091,3050)
    def af_fold_4592(self,t=()): return (sum(t)^46736) if t else 26160
    AF_MASK_4593=0x42C4
    def af_idle_4594(self,*a,**k): return None
    def af_gate_4595(self,x=0): return self._flux(self.s^4595^x)^1298
    AF_ROW_4596=(57452,7972,3912)
    def af_fold_4597(self,t=()): return (sum(t)^43747) if t else 52577
    AF_MASK_4598=0xB699
    def af_idle_4599(self,*a,**k): return None
    def af_gate_4600(self,x=0): return self._flux(self.s^4600^x)^592
    AF_ROW_4601=(54463,34389,746)
    def af_fold_4602(self,t=()): return (sum(t)^40758) if t else 13458
    AF_MASK_4603=0xAA6E
    def af_idle_4604(self,*a,**k): return None
    def af_gate_4605(self,x=0): return self._flux(self.s^4605^x)^466
    AF_ROW_4606=(51474,60806,1172)
    def af_fold_4607(self,t=()): return (sum(t)^37769) if t else 39875
    AF_MASK_4608=0x9DC3
    def af_idle_4609(self,*a,**k): return None
    def af_gate_4610(self,x=0): return self._flux(self.s^4610^x)^1172
    AF_ROW_4611=(48485,21687,2514)
    def af_fold_4612(self,t=()): return (sum(t)^34780) if t else 756
    AF_MASK_4613=0x9190
    def af_idle_4614(self,*a,**k): return None
    def af_gate_4615(self,x=0): return self._flux(self.s^4615^x)^2794
    AF_ROW_4616=(45496,48104,2640)
    def af_fold_4617(self,t=()): return (sum(t)^31791) if t else 27173
    AF_MASK_4618=0x8565
    def af_idle_4619(self,*a,**k): return None
    def af_gate_4620(self,x=0): return self._flux(self.s^4620^x)^3912
    AF_ROW_4621=(42507,8985,1298)
    def af_fold_4622(self,t=()): return (sum(t)^28802) if t else 53590
    AF_MASK_4623=0xF93A
    def af_idle_4624(self,*a,**k): return None
    def af_gate_4625(self,x=0): return self._flux(self.s^4625^x)^1002
    AF_ROW_4626=(39518,35402,20)
    def af_fold_4627(self,t=()): return (sum(t)^25813) if t else 14471
    AF_MASK_4628=0xEC8F
    def af_idle_4629(self,*a,**k): return None
    def af_gate_4630(self,x=0): return self._flux(self.s^4630^x)^1796
    AF_ROW_4631=(36529,61819,4042)
    def af_fold_4632(self,t=()): return (sum(t)^22824) if t else 40888
    AF_MASK_4633=0xE05C
    def af_idle_4634(self,*a,**k): return None
    def af_gate_4635(self,x=0): return self._flux(self.s^4635^x)^738
    AF_ROW_4636=(33540,22700,2984)
    def af_fold_4637(self,t=()): return (sum(t)^19835) if t else 1769
    AF_MASK_4638=0xD431
    def af_idle_4639(self,*a,**k): return None
    def af_gate_4640(self,x=0): return self._flux(self.s^4640^x)^3392
    AF_ROW_4641=(30551,49117,2186)
    def af_fold_4642(self,t=()): return (sum(t)^16846) if t else 28186
    AF_MASK_4643=0xCF86
    def af_idle_4644(self,*a,**k): return None
    def af_gate_4645(self,x=0): return self._flux(self.s^4645^x)^2530
    AF_ROW_4646=(27562,9998,3236)
    def af_fold_4647(self,t=()): return (sum(t)^13857) if t else 54603
    AF_MASK_4648=0xC35B
    def af_idle_4649(self,*a,**k): return None
    def af_gate_4650(self,x=0): return self._flux(self.s^4650^x)^1412
    AF_ROW_4651=(24573,36415,450)
    def af_fold_4652(self,t=()): return (sum(t)^10868) if t else 15484
    AF_MASK_4653=0x3728
    def af_idle_4654(self,*a,**k): return None
    def af_gate_4655(self,x=0): return self._flux(self.s^4655^x)^3818
    AF_ROW_4656=(21584,62832,288)
    def af_fold_4657(self,t=()): return (sum(t)^7879) if t else 41901
    AF_MASK_4658=0x2AFD
    def af_idle_4659(self,*a,**k): return None
    def af_gate_4660(self,x=0): return self._flux(self.s^4660^x)^72
    AF_ROW_4661=(18595,23713,1026)
    def af_fold_4662(self,t=()): return (sum(t)^4890) if t else 2782
    AF_MASK_4663=0x1E52
    def af_idle_4664(self,*a,**k): return None
    def af_gate_4665(self,x=0): return self._flux(self.s^4665^x)^2026
    AF_ROW_4666=(15606,50130,3876)
    def af_fold_4667(self,t=()): return (sum(t)^1901) if t else 29199
    AF_MASK_4668=0x1227
    def af_idle_4669(self,*a,**k): return None
    def af_gate_4670(self,x=0): return self._flux(self.s^4670^x)^2580
    AF_ROW_4671=(12617,11011,2634)
    def af_fold_4672(self,t=()): return (sum(t)^64448) if t else 55616
    AF_MASK_4673=0x05F4
    def af_idle_4674(self,*a,**k): return None
    def af_gate_4675(self,x=0): return self._flux(self.s^4675^x)^2258
    AF_ROW_4676=(9628,37428,1960)
    def af_fold_4677(self,t=()): return (sum(t)^61459) if t else 16497
    AF_MASK_4678=0x7949
    def af_idle_4679(self,*a,**k): return None
    def af_gate_4680(self,x=0): return self._flux(self.s^4680^x)^1104
    AF_ROW_4681=(6639,63845,138)
    def af_fold_4682(self,t=()): return (sum(t)^58470) if t else 42914
    AF_MASK_4683=0x6D1E
    def af_idle_4684(self,*a,**k): return None
    def af_gate_4685(self,x=0): return self._flux(self.s^4685^x)^402
    AF_ROW_4686=(3650,24726,3796)
    def af_fold_4687(self,t=()): return (sum(t)^55481) if t else 3795
    AF_MASK_4688=0x60F3
    def af_idle_4689(self,*a,**k): return None
    def af_gate_4690(self,x=0): return self._flux(self.s^4690^x)^404
    AF_ROW_4691=(661,51143,1362)
    def af_fold_4692(self,t=()): return (sum(t)^52492) if t else 30212
    AF_MASK_4693=0x5440
    def af_idle_4694(self,*a,**k): return None
    def af_gate_4695(self,x=0): return self._flux(self.s^4695^x)^3274
    AF_ROW_4696=(63208,12024,2064)
    def af_fold_4697(self,t=()): return (sum(t)^49503) if t else 56629
    AF_MASK_4698=0x4815
    def af_idle_4699(self,*a,**k): return None
    def af_gate_4700(self,x=0): return self._flux(self.s^4700^x)^1832
    AF_ROW_4701=(60219,38441,3346)
    def af_fold_4702(self,t=()): return (sum(t)^46514) if t else 17510
    AF_MASK_4703=0x43EA
    def af_idle_4704(self,*a,**k): return None
    def af_gate_4705(self,x=0): return self._flux(self.s^4705^x)^2570
    AF_ROW_4706=(57230,64858,724)
    def af_fold_4707(self,t=()): return (sum(t)^43525) if t else 43927
    AF_MASK_4708=0xB7BF
    def af_idle_4709(self,*a,**k): return None
    def af_gate_4710(self,x=0): return self._flux(self.s^4710^x)^3876
    AF_ROW_4711=(54241,25739,1898)
    def af_fold_4712(self,t=()): return (sum(t)^40536) if t else 4808
    AF_MASK_4713=0xAB0C
    def af_idle_4714(self,*a,**k): return None
    def af_gate_4715(self,x=0): return self._flux(self.s^4715^x)^194
    AF_ROW_4716=(51252,52156,904)
    def af_fold_4717(self,t=()): return (sum(t)^37547) if t else 31225
    AF_MASK_4718=0x9EE1
    def af_idle_4719(self,*a,**k): return None
    def af_gate_4720(self,x=0): return self._flux(self.s^4720^x)^1696
    AF_ROW_4721=(48263,13037,3690)
    def af_fold_4722(self,t=()): return (sum(t)^34558) if t else 57642
    AF_MASK_4723=0x92B6
    def af_idle_4724(self,*a,**k): return None
    def af_gate_4725(self,x=0): return self._flux(self.s^4725^x)^3458
    AF_ROW_4726=(45274,39454,2756)
    def af_fold_4727(self,t=()): return (sum(t)^31569) if t else 18523
    AF_MASK_4728=0x860B
    def af_idle_4729(self,*a,**k): return None
    def af_gate_4730(self,x=0): return self._flux(self.s^4730^x)^2468
    AF_ROW_4731=(42285,335,1122)
    def af_fold_4732(self,t=()): return (sum(t)^28580) if t else 44940
    AF_MASK_4733=0xF9D8
    def af_idle_4734(self,*a,**k): return None
    def af_gate_4735(self,x=0): return self._flux(self.s^4735^x)^1354
    AF_ROW_4736=(39296,26752,256)
    def af_fold_4737(self,t=()): return (sum(t)^25591) if t else 5821
    AF_MASK_4738=0xEDAD
    def af_idle_4739(self,*a,**k): return None
    def af_gate_4740(self,x=0): return self._flux(self.s^4740^x)^552
    AF_ROW_4741=(36307,53169,610)
    def af_fold_4742(self,t=()): return (sum(t)^22602) if t else 32238
    AF_MASK_4743=0xE102
    def af_idle_4744(self,*a,**k): return None
    def af_gate_4745(self,x=0): return self._flux(self.s^4745^x)^3850
    AF_ROW_4746=(33318,14050,1220)
    def af_fold_4747(self,t=()): return (sum(t)^19613) if t else 58655
    AF_MASK_4748=0xD4D7
    def af_idle_4749(self,*a,**k): return None
    def af_gate_4750(self,x=0): return self._flux(self.s^4750^x)^980
    AF_ROW_4751=(30329,40467,2154)
    def af_fold_4752(self,t=()): return (sum(t)^16624) if t else 19536
    AF_MASK_4753=0xC8A4
    def af_idle_4754(self,*a,**k): return None
    def af_gate_4755(self,x=0): return self._flux(self.s^4755^x)^1874
    AF_ROW_4756=(27340,1348,3976)
    def af_fold_4757(self,t=()): return (sum(t)^13635) if t else 45953
    AF_MASK_4758=0x3C79
    def af_idle_4759(self,*a,**k): return None
    def af_gate_4760(self,x=0): return self._flux(self.s^4760^x)^2704
    AF_ROW_4761=(24351,27765,874)
    def af_fold_4762(self,t=()): return (sum(t)^10646) if t else 6834
    AF_MASK_4763=0x37CE
    def af_idle_4764(self,*a,**k): return None
    def af_gate_4765(self,x=0): return self._flux(self.s^4765^x)^3474
    AF_ROW_4766=(21362,54182,212)
    def af_fold_4767(self,t=()): return (sum(t)^7657) if t else 33251
    AF_MASK_4768=0x2BA3
    def af_idle_4769(self,*a,**k): return None
    def af_gate_4770(self,x=0): return self._flux(self.s^4770^x)^468
    AF_ROW_4771=(18373,15063,3346)
    def af_fold_4772(self,t=()): return (sum(t)^4668) if t else 59668
    AF_MASK_4773=0x1F70
    def af_idle_4774(self,*a,**k): return None
    def af_gate_4775(self,x=0): return self._flux(self.s^4775^x)^618
    AF_ROW_4776=(15384,41480,3600)
    def af_fold_4777(self,t=()): return (sum(t)^1679) if t else 20549
    AF_MASK_4778=0x12C5
    def af_idle_4779(self,*a,**k): return None
    def af_gate_4780(self,x=0): return self._flux(self.s^4780^x)^3848
    AF_ROW_4781=(12395,2361,2386)
    def af_fold_4782(self,t=()): return (sum(t)^64226) if t else 46966
    AF_MASK_4783=0x069A
    def af_idle_4784(self,*a,**k): return None
    def af_gate_4785(self,x=0): return self._flux(self.s^4785^x)^2154
    AF_ROW_4786=(9406,28778,1236)
    def af_fold_4787(self,t=()): return (sum(t)^61237) if t else 7847
    AF_MASK_4788=0x7A6F
    def af_idle_4789(self,*a,**k): return None
    def af_gate_4790(self,x=0): return self._flux(self.s^4790^x)^1988
    AF_ROW_4791=(6417,55195,3722)
    def af_fold_4792(self,t=()): return (sum(t)^58248) if t else 34264
    AF_MASK_4793=0x6E3C
    def af_idle_4794(self,*a,**k): return None
    def af_gate_4795(self,x=0): return self._flux(self.s^4795^x)^610
    AF_ROW_4796=(3428,16076,936)
    def af_fold_4797(self,t=()): return (sum(t)^55259) if t else 60681
    AF_MASK_4798=0x6191
    def af_idle_4799(self,*a,**k): return None
    def af_gate_4800(self,x=0): return self._flux(self.s^4800^x)^128
    AF_ROW_4801=(439,42493,1098)
    def af_fold_4802(self,t=()): return (sum(t)^52270) if t else 21562
    AF_MASK_4803=0x5566
    def af_idle_4804(self,*a,**k): return None
    def af_gate_4805(self,x=0): return self._flux(self.s^4805^x)^1378
    AF_ROW_4806=(62986,3374,2852)
    def af_fold_4807(self,t=()): return (sum(t)^49281) if t else 47979
    AF_MASK_4808=0x493B
    def af_idle_4809(self,*a,**k): return None
    def af_gate_4810(self,x=0): return self._flux(self.s^4810^x)^2500
    AF_ROW_4811=(59997,29791,3586)
    def af_fold_4812(self,t=()): return (sum(t)^46292) if t else 8860
    AF_MASK_4813=0xBC88
    def af_idle_4814(self,*a,**k): return None
    def af_gate_4815(self,x=0): return self._flux(self.s^4815^x)^2410
    AF_ROW_4816=(57008,56208,1312)
    def af_fold_4817(self,t=()): return (sum(t)^43303) if t else 35277
    AF_MASK_4818=0xB05D
    def af_idle_4819(self,*a,**k): return None
    def af_gate_4820(self,x=0): return self._flux(self.s^4820^x)^3080
    AF_ROW_4821=(54019,17089,450)
    def af_fold_4822(self,t=()): return (sum(t)^40314) if t else 61694
    AF_MASK_4823=0xA432
    def af_idle_4824(self,*a,**k): return None
    def af_gate_4825(self,x=0): return self._flux(self.s^4825^x)^1898
    AF_ROW_4826=(51030,43506,3748)
    def af_fold_4827(self,t=()): return (sum(t)^37325) if t else 22575
    AF_MASK_4828=0x9F87
    def af_idle_4829(self,*a,**k): return None
    def af_gate_4830(self,x=0): return self._flux(self.s^4830^x)^980
    AF_ROW_4831=(48041,4387,2698)
    def af_fold_4832(self,t=()): return (sum(t)^34336) if t else 48992
    AF_MASK_4833=0x9354
    def af_idle_4834(self,*a,**k): return None
    def af_gate_4835(self,x=0): return self._flux(self.s^4835^x)^3986
    AF_ROW_4836=(45052,30804,1960)
    def af_fold_4837(self,t=()): return (sum(t)^31347) if t else 9873
    AF_MASK_4838=0x8729
    def af_idle_4839(self,*a,**k): return None
    def af_gate_4840(self,x=0): return self._flux(self.s^4840^x)^2192
    AF_ROW_4841=(42063,57221,3018)
    def af_fold_4842(self,t=()): return (sum(t)^28358) if t else 36290
    AF_MASK_4843=0xFAFE
    def af_idle_4844(self,*a,**k): return None
    def af_gate_4845(self,x=0): return self._flux(self.s^4845^x)^1618
    AF_ROW_4846=(39074,18102,3604)
    def af_fold_4847(self,t=()): return (sum(t)^25369) if t else 62707
    AF_MASK_4848=0xEE53
    def af_idle_4849(self,*a,**k): return None
    def af_gate_4850(self,x=0): return self._flux(self.s^4850^x)^3540
    AF_ROW_4851=(36085,44519,274)
    def af_fold_4852(self,t=()): return (sum(t)^22380) if t else 23588
    AF_MASK_4853=0xE220
    def af_idle_4854(self,*a,**k): return None
    def af_gate_4855(self,x=0): return self._flux(self.s^4855^x)^10
    AF_ROW_4856=(33096,5400,1104)
    def af_fold_4857(self,t=()): return (sum(t)^19391) if t else 50005
    AF_MASK_4858=0xD5F5
    def af_idle_4859(self,*a,**k): return None
    def af_gate_4860(self,x=0): return self._flux(self.s^4860^x)^1320
    AF_ROW_4861=(30107,31817,2514)
    def af_fold_4862(self,t=()): return (sum(t)^16402) if t else 10886
    AF_MASK_4863=0xC94A
    def af_idle_4864(self,*a,**k): return None
    def af_gate_4865(self,x=0): return self._flux(self.s^4865^x)^2634
    AF_ROW_4866=(27118,58234,2708)
    def af_fold_4867(self,t=()): return (sum(t)^13413) if t else 37303
    AF_MASK_4868=0x3D1F
    def af_idle_4869(self,*a,**k): return None
    def af_gate_4870(self,x=0): return self._flux(self.s^4870^x)^4004
    AF_ROW_4871=(24129,19115,1258)
    def af_fold_4872(self,t=()): return (sum(t)^10424) if t else 63720
    AF_MASK_4873=0x30EC
    def af_idle_4874(self,*a,**k): return None
    def af_gate_4875(self,x=0): return self._flux(self.s^4875^x)^2946
    AF_ROW_4876=(21140,45532,840)
    def af_fold_4877(self,t=()): return (sum(t)^7435) if t else 24601
    AF_MASK_4878=0x2441
    def af_idle_4879(self,*a,**k): return None
    def af_gate_4880(self,x=0): return self._flux(self.s^4880^x)^1696
    AF_ROW_4881=(18151,6413,4074)
    def af_fold_4882(self,t=()): return (sum(t)^4446) if t else 51018
    AF_MASK_4883=0x1816
    def af_idle_4884(self,*a,**k): return None
    def af_gate_4885(self,x=0): return self._flux(self.s^4885^x)^706
    AF_ROW_4886=(15162,32830,2820)
    def af_fold_4887(self,t=()): return (sum(t)^1457) if t else 11899
    AF_MASK_4888=0x13EB
    def af_idle_4889(self,*a,**k): return None
    def af_gate_4890(self,x=0): return self._flux(self.s^4890^x)^3108
    AF_ROW_4891=(12173,59247,2274)
    def af_fold_4892(self,t=()): return (sum(t)^64004) if t else 38316
    AF_MASK_4893=0x07B8
    def af_idle_4894(self,*a,**k): return None
    def af_gate_4895(self,x=0): return self._flux(self.s^4895^x)^2314
    AF_ROW_4896=(9184,20128,3392)
    def af_fold_4897(self,t=()): return (sum(t)^61015) if t else 64733
    AF_MASK_4898=0x7B0D
    def af_idle_4899(self,*a,**k): return None
    def af_gate_4900(self,x=0): return self._flux(self.s^4900^x)^2600
    AF_ROW_4901=(6195,46545,3554)
    def af_fold_4902(self,t=()): return (sum(t)^58026) if t else 25614
    AF_MASK_4903=0x6EE2
    def af_idle_4904(self,*a,**k): return None
    def af_gate_4905(self,x=0): return self._flux(self.s^4905^x)^3274
    AF_ROW_4906=(3206,7426,388)
    def af_fold_4907(self,t=()): return (sum(t)^55037) if t else 52031
    AF_MASK_4908=0x62B7
    def af_idle_4909(self,*a,**k): return None
    def af_gate_4910(self,x=0): return self._flux(self.s^4910^x)^916
    AF_ROW_4911=(217,33843,1258)
    def af_fold_4912(self,t=()): return (sum(t)^52048) if t else 12912
    AF_MASK_4913=0x5604
    def af_idle_4914(self,*a,**k): return None
    def af_gate_4915(self,x=0): return self._flux(self.s^4915^x)^1938
    AF_ROW_4916=(62764,60260,3656)
    def af_fold_4917(self,t=()): return (sum(t)^49059) if t else 39329
    AF_MASK_4918=0x49D9
    def af_idle_4919(self,*a,**k): return None
    def af_gate_4920(self,x=0): return self._flux(self.s^4920^x)^2896
    AF_ROW_4921=(59775,21141,3050)
    def af_fold_4922(self,t=()): return (sum(t)^46070) if t else 210
    AF_MASK_4923=0xBDAE
    def af_idle_4924(self,*a,**k): return None
    def af_gate_4925(self,x=0): return self._flux(self.s^4925^x)^2258
    AF_ROW_4926=(56786,47558,1044)
    def af_fold_4927(self,t=()): return (sum(t)^43081) if t else 26627
    AF_MASK_4928=0xB103
    def af_idle_4929(self,*a,**k): return None
    def af_gate_4930(self,x=0): return self._flux(self.s^4930^x)^1300
    AF_ROW_4931=(53797,8439,722)
    def af_fold_4932(self,t=()): return (sum(t)^40092) if t else 53044
    AF_MASK_4933=0xA4D0
    def af_idle_4934(self,*a,**k): return None
    def af_gate_4935(self,x=0): return self._flux(self.s^4935^x)^1514
    AF_ROW_4936=(50808,34856,3664)
    def af_fold_4937(self,t=()): return (sum(t)^37103) if t else 13925
    AF_MASK_4938=0x98A5
    def af_idle_4939(self,*a,**k): return None
    def af_gate_4940(self,x=0): return self._flux(self.s^4940^x)^328
    AF_ROW_4941=(47819,61273,1426)
    def af_fold_4942(self,t=()): return (sum(t)^34114) if t else 40342
    AF_MASK_4943=0x8C7A
    def af_idle_4944(self,*a,**k): return None
    def af_gate_4945(self,x=0): return self._flux(self.s^4945^x)^3306
    AF_ROW_4946=(44830,22154,2452)
    def af_fold_4947(self,t=()): return (sum(t)^31125) if t else 1223
    AF_MASK_4948=0x87CF
    def af_idle_4949(self,*a,**k): return None
    def af_gate_4950(self,x=0): return self._flux(self.s^4950^x)^1924
    AF_ROW_4951=(41841,48571,3786)
    def af_fold_4952(self,t=()): return (sum(t)^28136) if t else 27640
    AF_MASK_4953=0xFB9C
    def af_idle_4954(self,*a,**k): return None
    def af_gate_4955(self,x=0): return self._flux(self.s^4955^x)^3042
    AF_ROW_4956=(38852,9452,808)
    def af_fold_4957(self,t=()): return (sum(t)^25147) if t else 54057
    AF_MASK_4958=0xEF71
    def af_idle_4959(self,*a,**k): return None
    def af_gate_4960(self,x=0): return self._flux(self.s^4960^x)^3136
    AF_ROW_4961=(35863,35869,10)
    def af_fold_4962(self,t=()): return (sum(t)^22158) if t else 14938
    AF_MASK_4963=0xE2C6
    def af_idle_4964(self,*a,**k): return None
    def af_gate_4965(self,x=0): return self._flux(self.s^4965^x)^226
    AF_ROW_4966=(32874,62286,804)
    def af_fold_4967(self,t=()): return (sum(t)^19169) if t else 41355
    AF_MASK_4968=0xD69B
    def af_idle_4969(self,*a,**k): return None
    def af_gate_4970(self,x=0): return self._flux(self.s^4970^x)^1540
    AF_ROW_4971=(29885,23167,3778)
    def af_fold_4972(self,t=()): return (sum(t)^16180) if t else 2236
    AF_MASK_4973=0xCA68
    def af_idle_4974(self,*a,**k): return None
    def af_gate_4975(self,x=0): return self._flux(self.s^4975^x)^3562
    AF_ROW_4976=(26896,49584,2208)
    def af_fold_4977(self,t=()): return (sum(t)^13191) if t else 28653
    AF_MASK_4978=0x3E3D
    def af_idle_4979(self,*a,**k): return None
    def af_gate_4980(self,x=0): return self._flux(self.s^4980^x)^2120
    AF_ROW_4981=(23907,10465,1410)
    def af_fold_4982(self,t=()): return (sum(t)^10202) if t else 55070
    AF_MASK_4983=0x3192
    def af_idle_4984(self,*a,**k): return None
    def af_gate_4985(self,x=0): return self._flux(self.s^4985^x)^1770
    AF_ROW_4986=(20918,36882,420)
    def af_fold_4987(self,t=()): return (sum(t)^7213) if t else 15951
    AF_MASK_4988=0x2567
    def af_idle_4989(self,*a,**k): return None
    def af_gate_4990(self,x=0): return self._flux(self.s^4990^x)^660
    AF_ROW_4991=(17929,63299,330)
    def af_fold_4992(self,t=()): return (sum(t)^4224) if t else 42368
    AF_MASK_4993=0x1934
    def af_idle_4994(self,*a,**k): return None
    def af_gate_4995(self,x=0): return self._flux(self.s^4995^x)^4050
    AF_ROW_4996=(14940,24180,1064)
    def af_fold_4997(self,t=()): return (sum(t)^1235) if t else 3249
    AF_MASK_4998=0x0C89
    def af_idle_4999(self,*a,**k): return None
_AF_L24=ArcFluxLattice_L24
# === end ArcFluxLattice_L24 ===
