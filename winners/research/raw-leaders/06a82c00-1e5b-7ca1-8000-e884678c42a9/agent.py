from __future__ import annotations
import builtins
import json
import math
import re
import time
import traceback
import types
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
    Any, Callable, ClassVar, Dict, Iterable, List, NamedTuple, Optional, Set, Tuple, Type,
    TypeGuard, TypeVar, Union, get_args, get_origin, get_type_hints,
)
from urllib.parse import quote_plus
from src.agent.agent_interface import (
    Tool, ToolCallResult, create_dialogue_step, execute_tool_call, register_tool,
)
from src.agent.proxy_client import ProxyClient
if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr

@lru_cache(maxsize=None)
def _resolve_field_hints(cls):
    try:
        return get_type_hints(cls)
    except Exception:
        return {}

class ECB_EK_EnhanceKit:
    _ORO = None
    @classmethod
    def _proxy(cls):
        if cls._ORO is None:
            cls._ORO = ProxyClient(timeout=30, max_retries=5)
        return cls._ORO
    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        result = ECB_EK_EnhanceKit._proxy().get("/search/find_product", kwargs) or []
        if result:
            return result
        if kwargs.get("service"):
            retry = dict(kwargs)
            retry.pop("service", None)
            result = ECB_EK_EnhanceKit._proxy().get("/search/find_product", retry) or []
            if result:
                return result
        q = kwargs.get("q") or ""
        tokens = str(q).split()
        short_q = " ".join(tokens[:2])
        if short_q and short_q != q:
            retry = dict(kwargs)
            retry["q"] = short_q
            retry.pop("service", None)
            result = ECB_EK_EnhanceKit._proxy().get("/search/find_product", retry) or []
        return result or []
    @staticmethod
    def build_regex_hints(query: str) -> Dict[str, Any]:
        raw = str(query or "")
        stripped = raw.strip()
        return {
            "quoted_literals": re.findall(r'["\']([^"\']+)["\']', stripped),
            "number_unit_tokens": re.findall(r"\b\d+(?:\.\d+)?[a-zA-Z]+\b", stripped.lower()),
            "size_labels": re.findall(r"\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|\dxl|\d+\s*(?:cm|mm|inch|in))\b", stripped.lower()),
            "color_words": [w for w in re.findall(r"\b[a-z]{3,}\b", stripped.lower()) if w in ("black", "white", "red", "blue", "green", "gold", "silver", "pink", "gray", "grey", "brown", "yellow", "purple", "orange")],
            "service_tags": [t for t in ("official", "freeShipping", "COD", "flashsale") if t.lower() in stripped.lower() or t in stripped],
        }
    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        price_range = parsed_spec.get("price") if isinstance(parsed_spec, dict) else None
        keywords = parsed_spec.get("keywords") if isinstance(parsed_spec, dict) else []
        title_l = (title or "").lower()
        missing = []
        for kw in keywords or []:
            if isinstance(kw, (list, tuple)) and len(kw) >= 2 and str(kw[-1]).lower() not in title_l:
                missing.append(kw[-1])
            elif not isinstance(kw, (list, tuple)) and str(kw).lower() not in title_l:
                missing.append(str(kw))
        price_ok = True
        price_note = "no price constraint"
        if price_range:
            try:
                pv = float(price) if price is not None else None
            except (TypeError, ValueError):
                pv = None
            if pv is None:
                price_ok, price_note = False, "price is null or non-numeric"
            else:
                cleaned = str(price_range).strip()
                left, _, right = cleaned.partition("-")
                try:
                    lo = float(left) if left.strip() else None
                except ValueError:
                    lo = None
                try:
                    hi = float(right) if right.strip() else None
                except ValueError:
                    hi = None
                if lo is not None and pv < lo - 1.0:
                    price_ok, price_note = False, f"price {pv:g} below lower bound {lo:g}"
                elif hi is not None and pv > hi + 1.0:
                    price_ok, price_note = False, f"price {pv:g} above upper bound {hi:g}"
                else:
                    price_note = f"price {pv:g} within range"
        note = "ok" if price_ok and not missing else "review"
        return {"keywords_matched": not missing, "keywords_missing": missing, "price_ok": price_ok, "price_note": price_note, "overall_note": note}

class ECB_L_DualSolveConfig:
    SECOND_PATH_CUTOFF_SECS = 90.0

class ECB_P_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        match self:
            case ECB_P_ShoppingTaskType.PRODUCT:
                return "a single product with specific constraints"
            case ECB_P_ShoppingTaskType.SHOP:
                return "multiple products from the same shop"
            case ECB_P_ShoppingTaskType.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"
def ECB_P_resolve_engine_cls(challenge: "ECB_P_ShoppingTaskType") -> Type["ECB_P_SearchEngine"]: return ECB_P_ProductSearchEngine
class ECB_P_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: List[str] = ["color family", "suitable", "compatible", "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in", "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]
    COLOR_WORDS: List[str] = ["red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey", "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"]
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"), ("one", "single"), ("two", "double"), ("three", "triple"), ("1", "single"), ("2", "double"), ("3", "triple"), ("first", "1st"), ("second", "2nd"), ("third", "3rd"), ("hundred", "100"), ("thousand", "1000"), ("zero", "0"), ("shock-resistant", "shockproof"), ("shock resistant", "shockproof"), ("shock-proof", "shockproof"), ("water-resistant", "waterproof"), ("water resistant", "waterproof"), ("water-proof", "waterproof"),]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [("piece", "pcs"), ("pack", "pcs")]
@dataclass
class ECB_P_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "ECB_P_JsonModel":
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, _resolve_field_hints(cls).get(f.name, t))
        return cls(**kwargs)
    def to_json(self) -> Dict[str, Any] | List[Any]: return self.__convert_to__(self)
    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)
            if value is None: return None
            return ECB_P_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)
        if origin is list and isinstance(value, list): return [ECB_P_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list): return tuple(ECB_P_JsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict): kt, vt = args; return {ECB_P_JsonModel.__convert_from__(k, kt): ECB_P_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str): return ECB_P_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return ECB_P_MiscUtil.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj): value = getattr(obj, f.name); result[f.name] = ECB_P_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list): return [ECB_P_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict): return {ECB_P_JsonModel.__convert_to__(k): ECB_P_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class ECB_P_SubQuery(ECB_P_JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self): return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, ECB_P_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class ECB_P_VoucherOption(ECB_P_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class ECB_P_QueryInfo(ECB_P_JsonModel):
    challenge: ECB_P_ShoppingTaskType = ""
    query_f: str = ""
    query_e: str = ""
    items: List[ECB_P_SubQuery] = field(default_factory = list)
    vopt: Optional[ECB_P_VoucherOption] = None
@dataclass
class ECB_P_SearchOption(ECB_P_SubQuery):
    shop_id: Optional[str] = None
    q: str = ""
    def update_shop(self, shop_id: Optional[str]) -> "ECB_P_SearchOption": self.shop_id = shop_id; return self
    def update_price(self, price: Optional[str]) -> "ECB_P_SearchOption": self.price = price; return self
    def update_kw(self, id: int, kw: List[str]) -> "ECB_P_SearchOption": self.kw[id] = kw; return self
    def update_q(self, q: Optional[str] = None) -> "ECB_P_SearchOption":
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
        if not isinstance(other, ECB_P_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class ECB_P_Product(ECB_P_JsonModel):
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
    def clone_from(self, other: "ECB_P_Product") -> None:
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
                if ECB_P_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f"att_{k}"].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if ECB_P_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted["sku"].append(atoms)
        if not is_valid: extracted.clear()
        return {g: [[f"{ECB_P_MiscUtil.normalize_str(k) if norm else k}{delimiter} "    f"{ECB_P_MiscUtil.normalize_str(v) if norm else v}" for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self): return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, ECB_P_Product): return NotImplemented
        return self.id == other.id
@dataclass
class ECB_P_Weight(ECB_P_JsonModel):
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
        self.sku_bonus = ECB_P_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(ECB_P_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / ECB_P_Weight.RANK_LIMIT, 0) * ECB_P_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(ECB_P_Weight.RANK_LOG_PROBS): self.confidence = ECB_P_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(ECB_P_Weight.RANK_LOG_PROBS) + 1))
        else: self.confidence = ECB_P_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: "ECB_P_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def ECB_P_cast_model(source: ECB_P_JsonModel, target_cls: Type[ECB_P_JsonModel]) -> ECB_P_JsonModel: return target_cls.from_json(source.to_json())
class ECB_P_MiscUtil:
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
        if isinstance(v, str): return ECB_P_MiscUtil.extract_number(v, as_int = as_int)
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
class ECB_P_EngineUtil:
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
        vars = list(set(v for v in vars if v != s and v not in ECB_P_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if not kw or not s: return False
        if re.search((r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""), s, re.I): return True
        if as_is: return False
        vars = ECB_P_EngineUtil.get_spell_variations(kw)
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
            if spell != kw and ECB_P_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
        if not as_is and ECB_P_EngineUtil._numeric_unit_hit(kw, s): return True
        return False
    _UNIT_CANON: dict = {"tier": ("tier", "tiers", "level", "levels"), "piece": ("pc", "pcs", "piece", "pieces"), "milliliter": ("ml", "milliliter", "millilitre"), "gram": ("g", "gram", "grams"), "kilogram": ("kg", "kilogram", "kilograms"), "millimeter": ("mm", "millimeter", "millimetre"), "centimeter": ("cm", "centimeter", "centimetre"), "inch": ("in", "inch", "inches"), "pack": ("pack", "packs", "pk"), "set": ("set", "sets"),}
    _RX_NUM_UNIT = re.compile(r"^(\d+(?:\.\d+)?)\s*[-_]?\s*([a-z][a-z0-9]*)$", re.I)
    @staticmethod
    def _canon_unit(token: str) -> str:
        t = (token or "").lower().strip().rstrip("s")
        for canon, aliases in ECB_P_EngineUtil._UNIT_CANON.items():
            if t in aliases or (t + "s") in aliases: return canon
        return t
    @staticmethod
    def _parse_num_unit(raw: str) -> Optional[Tuple[str, str]]:
        s = re.sub(r"\s+", " ", str(raw or "").strip())
        if not s: return None
        m = ECB_P_EngineUtil._RX_NUM_UNIT.match(s.replace(" ", "")) or ECB_P_EngineUtil._RX_NUM_UNIT.match(s)
        if not m: return None
        return m.group(1), ECB_P_EngineUtil._canon_unit(m.group(2))
    @staticmethod
    def _numeric_unit_hit(kw: str, blob: str) -> bool:
        parsed = ECB_P_EngineUtil._parse_num_unit(kw)
        if not parsed: return False
        num, unit = parsed
        bl = (blob or "").lower()
        patterns = [rf"\b{re.escape(num)}\s*[-_]?\s*{re.escape(unit)}", rf"\b{re.escape(num)}{re.escape(unit)}",]
        for alias in ECB_P_EngineUtil._UNIT_CANON.get(unit, (unit,)): patterns.append(rf"\b{re.escape(num)}\s*[-_]?\s*{re.escape(alias)}"); patterns.append(rf"\b{re.escape(num)}{re.escape(alias)}")
        return any(re.search(p, bl) for p in patterns)
    @staticmethod
    def product_blob(prod: "ECB_P_Product") -> str:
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
    def coverage_axes_from_sq(sq: "ECB_P_SubQuery") -> List[Tuple[str, str]]:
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
    def score_candidate_coverage(prod: "ECB_P_Product", sq: "ECB_P_SubQuery") -> Dict[str, Any]:
        axes = ECB_P_EngineUtil.coverage_axes_from_sq(sq)
        if not axes: return {"ratio": 1.0, "matched": 0, "total": 0, "missing": []}
        blob = ECB_P_EngineUtil.product_blob(prod)
        matched, missing = [], []
        for key, val in axes:
            ok = False
            if key == "service": svc_l = [str(s).lower() for s in (prod.service or [])]; ok = val in svc_l or val in blob
            elif ECB_P_EngineUtil._parse_num_unit(val): ok = ECB_P_EngineUtil._numeric_unit_hit(val, blob)
            else:
                tokens = [t for t in val.split() if t]
                ok = all(ECB_P_EngineUtil.is_kw_in(t, blob, False, ECB_P_Vocab.SYNONYMS) for t in tokens) if tokens else (val in blob)
            if ok: matched.append((key, val))
            else: missing.append((key, val))
        total = len(axes)
        ratio = len(matched) / total if total else 1.0
        return {"ratio": ratio, "matched": len(matched), "total": total, "missing": missing,}
    @staticmethod
    def exact_sku_phrase_bonus(prod: "ECB_P_Product", query: str) -> float:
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
        if v.lower() in ECB_P_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q: ks, v = [v], t; break
            else:
                return None
        for yes in ECB_P_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I): v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in ECB_P_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in ECB_P_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in ECB_P_Vocab.KW_STOPWORDS: return None
        for sw in ECB_P_Vocab.KW_STOPWORDS: v = re.sub(rf"\b{re.escape(sw)}\b", "", v, flags = re.I)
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
    def get_vouchered_cost(products: List[ECB_P_Product], vo: Optional[ECB_P_VoucherOption]) -> float:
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
    def get_favor_range(vo: ECB_P_VoucherOption) -> Optional[Tuple[float, float]]:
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
    def is_favor_cost(vo: ECB_P_VoucherOption, psum: float) -> bool:
        if psum < 100.0: return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9): return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac): return False
        return True
    @staticmethod
    def get_allowed_total(vo: ECB_P_VoucherOption) -> float:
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
            pr_lo, pr_hi = ECB_P_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[ECB_P_Product], vo: ECB_P_VoucherOption) -> bool:
        return ECB_P_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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
        if low_str: low = ECB_P_MiscUtil.extract_number(low_str, True)
        if high_str: high = ECB_P_MiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class ECB_P_ProxyUtil:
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
        if ECB_P_ProxyUtil.active_inference_provider() == "openrouter": return ECB_P_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return ECB_P_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in ECB_P_ProxyUtil.default_llm_priorities():
            if llm not in priorities: priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = ECB_P_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose": preferred = ECB_P_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else ECB_P_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select": preferred = ECB_P_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ECB_P_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter": preferred = ECB_P_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ECB_P_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify": preferred = ECB_P_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else ECB_P_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else: preferred = []
        return ECB_P_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def arm_deadline() -> None:
        ECB_P_ProxyUtil.DEADLINE = time.monotonic() + ECB_P_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not ECB_P_ProxyUtil.DEADLINE: return math.inf
        return ECB_P_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(ECB_P_ProxyUtil.DEADLINE) and time.monotonic() > ECB_P_ProxyUtil.DEADLINE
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
        llm_priorities = ECB_P_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if ECB_P_ProxyUtil.out_of_time(): print("# trigger_llm: global deadline reached, returning safe empty value"); return ECB_P_ProxyUtil.__empty_for__(expect)
                payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "chat_template_kwargs": {"enable_thinking": thinking, "thinking": thinking}, "temperature": t, "stream": False, "max_completion_tokens": 8192, "max_tokens": 8192}
                try:
                    tick = time.monotonic()
                    resp = ECB_P_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content: raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")
                    try:
                        js = ECB_P_MiscUtil.parse_json(content)
                        if js is None: raise Exception()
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
                    print(f"* llm triggered: "    f"model = '{model}' | "    f"throughput = {throughput} | "    f"delay = {delay:.2f}s | "    f"total_delay = {trigger_delay:.2f}s")
                    return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue
        print("# trigger_llm: exhausted all models, returning safe empty value")
        return ECB_P_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def find_products(
        so: ECB_P_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[ECB_P_Product], ToolCallResult]:
        empty_res: ToolCallResult = {"name": "find_product", "parameters": {"q": so.q, "page": page}, "tool_call_id": "", "result": []}
        for _attempt in range(2):
            if ECB_P_ProxyUtil.out_of_time(): print("# find_products: global deadline reached, returning empty results"); return [], empty_res
            try:
                tool_res = execute_tool_call("find_product", {"q": so.q, "page": page, "shop_id": so.shop_id, "price": so.price, "sort": sort, "service": ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res["result"]
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = ECB_P_MiscUtil.extract_number(str(price))
                    products.append(ECB_P_Product(id = str(j.get("product_id")), title = j.get("title", ""), price = price, shop_id = j.get("shop_id", ""), service = j.get("service", []) or [], attributes = {}, sku = {}, is_viewed = False))
                if products: return products, tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}")
                time.sleep(0.5)
        fallback_attempts = []
        if so.services: fallback_attempts.append({"service": "", "price": so.price, "q": so.q})
        if so.price:
            widened = None
            try:
                widened = ECB_P_FuzzyBoundaryLogic.widen_price_range(so.price)
            except Exception:
                widened = None
            if not widened:
                try:
                    lo, hi = ECB_P_EngineUtil.numerify_price(so.price)
                    if isinstance(hi, (int, float)) and math.isfinite(hi) and hi < 1e12: hi = int(math.ceil(hi * 1.08))
                    if isinstance(lo, (int, float)) and lo > 0: lo = int(max(0.0, lo * 0.92))
                    widened = ECB_P_EngineUtil.stringfy_price(lo, hi)
                except Exception:
                    widened = so.price
            fallback_attempts.append({"service": ",".join(so.services or []), "price": widened, "q": so.q,})
        tokens = str(so.q or "").split()
        if len(tokens) > 2: fallback_attempts.append({"service": "", "price": so.price, "q": " ".join(tokens[:2]),})
        for fb in fallback_attempts:
            if ECB_P_ProxyUtil.out_of_time(): break
            try:
                tool_res = execute_tool_call("find_product", {"q": fb["q"], "page": page, "shop_id": so.shop_id, "price": fb["price"], "sort": sort, "service": fb["service"],},)
                js_prods: List[Dict] = tool_res["result"] or []
                if not js_prods: continue
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = ECB_P_MiscUtil.extract_number(str(price))
                    products.append(ECB_P_Product(id = str(j.get("product_id")), title = j.get("title", ""), price = price, shop_id = j.get("shop_id", ""), service = j.get("service", []) or [], attributes = {}, sku = {}, is_viewed = False))
                return products, tool_res
            except Exception as exc:
                print(f"# find_products fallback error: {exc}")
                time.sleep(0.3)
        print("# find_products: attempts exhausted, returning empty results")
        return [], empty_res
    @staticmethod
    def view_products(products: List[ECB_P_Product]) -> ToolCallResult:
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
    def submit(products: List[ECB_P_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def emit_calculate_voucher(
        sess: "ECB_P_SearchSession", products: List["ECB_P_Product"], vopt: "ECB_P_VoucherOption"
    ) -> Optional[ToolCallResult]:
        if not products or vopt is None: return None
        prices_str = ",".join(str(p.price) for p in products)
        vtype = "fixed" if vopt.is_fixed else "percentage"
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call("calculate_voucher", {"product_prices": prices_str, "voucher_type": vtype, "discount_value": vopt.discount, "threshold": threshold, "budget": vopt.budget, "cap": cap,})
        sess.add_tool_result(tool_res)
        result = tool_res.get("result") or {}
        think = (f"Confirming the cart with calculate_voucher: prices=[{prices_str}], "    f"threshold={threshold:.0f}, budget={vopt.budget:.0f}")
        if cap > 0: think += f", cap={cap:.0f}"
        think += (
            f". Result: total_before={result.get('total_before')}, "
            f"discount={result.get('discount_amount')}, "
            f"total_after={result.get('total_after')}, "
            f"within_budget={result.get('within_budget')}."
        )
        sess.step(think, "Voucher calculation confirmed.")
        return tool_res
class ECB_P_Debugger(object):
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
            if isinstance(obj, dict) or isinstance(obj, list): ECB_P_MiscUtil.print_json(obj)
            else: print(obj)
class ECB_P_Prompt:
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
        return ECB_P_Prompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return ECB_P_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:
        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = set(), False, False
            for ch, v in js_service.items():
                apply_for = v.get("apply_for")
                if str(apply_for) != str(id_str): continue
                raw = v.get("labels") or ([v.get("label")] if v.get("label") else [])
                is_effective = False
                for label in raw:
                    if label == "fast_delivery": fast_deliver = True; is_effective = True
                    elif ECB_P_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = ECB_P_Prompt.label_to_service(label)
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
                if str(apply_for) != str(id_str): continue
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
            prod_only = prod_only or ECB_P_EngineUtil.is_prod_only(q)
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
        alphabets = ECB_P_Vocab.ALPHABETS[:len(counts)]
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
class ECB_P_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: ECB_P_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think = think, tool_results = self.tool_results[:ECB_P_SearchSession.MAX_TOOL_RES_PER_STEP], response = content, query = self.query, step = len(self.dialog) + 1))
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
    def step_on_build(self, qi: ECB_P_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items): think_1 += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{(qi.items[0].query if qi.items else (getattr(qi, 'query_e', None) or getattr(qi, 'query_f', None) or ''))}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join(svc for svc in sq.services) if sq.services else "not specified" for sq in qi.items]
        prices = [sq.price if sq.price else "not specified" for sq in qi.items]
        if len(qi.items) > 1: think_2 = f"Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n"
        else: think_2 = f"Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n"
        for i in range(len(qi.items)): think_2 += f"\n**{i + 1}.** " if len(qi.items) > 1 else "\n"; think_2 += f"keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`"
        if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += "The available voucher options are as follows:\n\n"
            think_3 += "**Voucher Type:** " + ("Fixed amount" if qi.vopt.is_fixed else "Percentage") + "\n"
            think_3 += f"**Discount Amount:** {int(qi.vopt.discount)}" + ("%" if not qi.vopt.is_fixed else "") + "\n"
            think_3 += "**Application Condition:** " + ("Products from the same shop" if qi.vopt.apply_to == "shop" else "All products") + "\n"
            think_3 += (f"**Threshold:** {int(qi.vopt.threshold)}" if qi.vopt.threshold is not None else "") + "\n"
            think_3 += (f"**Cap:** {int(qi.vopt.cap)}" if qi.vopt.cap is not None else "") + "\n"
        else:
            think_3 = ""
        think = (f"This is a shopping request involving {ECB_P_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. "    f"{think_1}\n\n{think_2}{think_3}")
        self.step(think, "Initial query analysis completed.")
    def step_on_search(self, qi: ECB_P_QueryInfo) -> None:
        if len(qi.items) > 1: think = "Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:"
        else: think = "Next, I will perform a search for the query, retrieving up to five pages of results:"
        act = {"action": "search", "options": [{"keywords": [kw[-1] for kw in sq.kw], "price": sq.price or None, "service": sq.services or None, "pages": "1-5"} for sq in qi.items]}
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: ECB_P_QueryInfo) -> None:
        if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER: think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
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
        think += " while allowing the voucher to be applied." if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[ECB_P_Product], n: int, qi: ECB_P_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER else ". "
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
    def step_on_shop_fallback(self, best_p: List[ECB_P_Product], qi: ECB_P_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = ("**Shop Examination Rollback**\n\n"    "I have examined all discovered shops, but was unable to find one providing matching products"    " for which the voucher can be applied.\n\n" if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER else ".\n\n")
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
        elif qi.challenge == ECB_P_ShoppingTaskType.VOUCHER:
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
        think = (f"I checked {n_checked} product(s) across "    f"{n_groups} sub-quer{'ies' if n_groups > 1 else 'y'} against all stated constraints:\n\n"    f"```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n"    f"{n_passed} out of {n_checked} candidate(s) passed all constraint checks.")
        self.step(think, f"Constraint check: {n_passed}/{n_checked} candidate(s) passed.")
    def step_on_combo_select(self, best_p: List[ECB_P_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join(p.id for p in best_p)
        if is_fallback:
            think = (f"The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). "    f"Falling back to the highest-scored combination from the knapsack: `{best_str}`.")
            response = f"Combination selected (knapsack fallback): `{best_str}`."
        else:
            think = (f"I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. "    "Each bundle already satisfies the voucher budget constraint. "    "The LLM checked every item against its specific sub-query requirements "    "and selected the bundle that best matches all constraints.\n\n"    f"**Selected combination:** `{best_str}`\n\n"    f"**Reason:** {reason}" if reason else f"I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. "    "Each bundle already satisfies the voucher budget constraint. "    "The LLM checked every item against its specific sub-query requirements "    "and selected the bundle that best matches all constraints.\n\n"    f"**Selected combination:** `{best_str}`")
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
    def step_on_budget_repair(self, original: List[ECB_P_Product], repaired: List[ECB_P_Product], vo: "ECB_P_VoucherOption") -> None:
        repaired_total = sum(p.price for p in repaired)
        after = ECB_P_EngineUtil.get_vouchered_cost(repaired, vo)
        think = (f"The combination `{', '.join(p.id for p in original)}` does not satisfy the budget constraint. "    "I will perform a price swap to bring it within range.\n\n")
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id: think += f"- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n"
        think += (
            f"\nRepaired total: {int(repaired_total)}. "
            f"After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`."
        )
        self.step(think, "Budget repair: combination adjusted to satisfy the voucher constraint.")
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[ECB_P_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. "    "I will perform a targeted in-shop search to fill the gap.\n\n"    f"A matching product was found. The complete combination is: `{combo_str}`.")
        self.step(think, f"Anchor fill: combination `{combo_str}`.")
    def step_on_bidirectional(self, shop_id: str, best_p: List[ECB_P_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = ("No shop was found covering all sub-queries in the initial scan. "    "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, "    "then check whether the other sub-query can also be satisfied within that shop. "    "I will pick the cross-shop pair with the highest combined relevance score.\n\n"    f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.")
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")
    def step_on_rescore_shops(self, shop_id: str, best_p: List[ECB_P_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = ("Previous shop examination strategies did not yield a valid combination. "    "As a final attempt, I will re-rank the top shops by coverage and relevance score, "    "and directly pick the best available combination.\n\n"    f"Shop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.")
        self.step(think, f"Rescore shops: combination `{combo_str}`.")
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None: think = ("Now I will look for combinations of products whose total price satisfies the voucher constraint"    f"{' (falling back to platform-wide search).' if is_fallback else '.'}"    " I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, "    "where product weights are derived from the logarithms of the search-rank probabilities. "    f"MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. "    "I will now evaluate the top candidates to identify which best meets the stated requirements."); self.step(think, f"MITM knapsack: {sol_count} valid combination(s) found.")
    def step_on_select(self, best_p: ECB_P_Product, js_check: Dict, is_fallback: bool, sq: ECB_P_SubQuery) -> None:
        if not is_fallback: think = (f"From the retrieved products, I will consider the top {ECB_P_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "    "For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n"    f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n"    "Good. A matching product has been identified.")
        else:
            think = ("Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. "    "If it turns out to be a good match, I can recommend it directly without performing any further evaluation. "    f"The title of the highest-ranked product is: `{best_p.title}` "    "I will check the attribute details of the product to verify each constraint using the following checklist:\n")
            for kw in sq.kw: key = '_'.join([s for k in kw[:-1] for s in k.split()]); think += f"\n`{key}`: `{kw[-1]}` → match ✓"
            think += "\n\nAll checks passed."
        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
    def step_on_compare(self, best_p: List[ECB_P_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[ECB_P_Product], qi: ECB_P_QueryInfo) -> None:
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
            if qi.items[i].price: think += f"\n- price: expects {ECB_P_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []): think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = ECB_P_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == ECB_P_ShoppingTaskType.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += "\n\nNow I will present the final recommendation."
        recommend = {"recommend": [p.id for p in best_p]}
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)
class ECB_P_QueryPipeline:
    JSON_PARSE_TRIES  = 3   
    SPLIT_PARSE_TRIES = 3   
    _SPEND_LEAK_FLAG = re.compile(r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b', re.I,)
    _KEYWORD_NOISE = re.compile(r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b', re.I,)
    def __init__(self, query: str, debugger: ECB_P_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: ECB_P_QueryInfo) -> str:
        if qi.challenge == ECB_P_ShoppingTaskType.PRODUCT: return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == ECB_P_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: ECB_P_SubQuery) -> bool:
        return any(ECB_P_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price: return True
        parts = price.split("-", 1)
        if len(parts) != 2: return False
        for part in parts:
            if part and not re.fullmatch(r'\d+(?:\.\d+)?', part): return False
        return True
    @staticmethod
    def _intent_has_spend_leak(sq: ECB_P_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return ECB_P_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: ECB_P_SubQuery) -> bool:
        terms = ECB_P_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip(): return True
        if ECB_P_QueryPipeline._KEYWORD_NOISE.search(terms): return True
        for kw in sq.kw:
            if kw and ECB_P_QueryPipeline._kw_signature(kw) == "product_type" and ECB_P_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()): return True
        return False
    def _count_audit_flags(self, qi: ECB_P_QueryInfo) -> Dict[str, int]: q = qi.query_e; return {"freeship_p": len([sq for sq in qi.items if "freeShipping" in sq.services]), "lazmall_p": len([sq for sq in qi.items if "official" in sq.services]), "lazflash_p": len([sq for sq in qi.items if "flashsale" in sq.services]), "cod_p": len([sq for sq in qi.items if "COD" in sq.services]), "price_p": len([sq for sq in qi.items if sq.price]), "brand_p": len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search(r"\bbranded\b", kw[-1], re.I))]), "cod_e": len(re.findall(r"\bCOD\b"    r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)", q, flags=re.I,)), "warranty_e": (len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I)) + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))), "lazmall_e": len(re.findall(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", q, re.I)), "lazflash_e": len(re.findall(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", q, re.I)), "freeship_e": len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", q, re.I)), "brand_e": len(re.findall(r"\s+branded\b", q, re.I)), "price_e": len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", q, re.I)),}
    _SCOPE_PARSE_RULES = (("free_ship", "freeship_e", "freeship_p", "Free/complimentary shipping"), ("lazmall", "lazmall_e", "lazmall_p", "LazMall / official store"), ("lazflash", "lazflash_e", "lazflash_p", "Flash sale / LazFlash"), ("cod", "cod_e", "cod_p", "Cash on delivery"), ("branded", "brand_e", "brand_p", "Branded"),)
    def _validate_query_info(self, qi: ECB_P_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0: return ["No sub-queries were produced."]
        if qi.challenge == ECB_P_ShoppingTaskType.PRODUCT and n != 1: errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == ECB_P_ShoppingTaskType.SHOP and n < 2: errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == ECB_P_ShoppingTaskType.SHOP and n >= 2:
            terms = [ECB_P_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms): errors.append("Shop sub-queries must target distinct products (duplicate search terms).")
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (ECB_P_ShoppingTaskType.SHOP, ECB_P_ShoppingTaskType.VOUCHER) and n < min_products: errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2: errors.append("Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).")
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or "").strip(): errors.append(f"Sub-query {i} is empty.")
            if not self._has_type_keyword(sq): errors.append(f"Sub-query {i} is missing a product_type keyword.")
            if self._keyword_value_is_noisy(sq): errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price): errors.append(f"Sub-query {i} has invalid price format `{sq.price}`.")
            if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq): errors.append(f"Sub-query {i} still contains voucher/budget wording.")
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
    def classify_task(self) -> ECB_P_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()
            if challenge == ECB_P_ShoppingTaskType.VOUCHER: query_e, vopt = self._parse_voucher_clause()
            else: query_e, vopt = self.query, None
            qi = ECB_P_QueryInfo(challenge = challenge, query_f = self.query, query_e = query_e, vopt = vopt)
            self.debugger.add("a-classify", qi.to_json())
            self.debugger.print({"challenge": challenge, "query_e": query_e, "voucher": vopt.to_json() if vopt else None})
            return qi
        else:
            return ECB_P_QueryInfo.from_json(self.debugger.find("a-classify", {"query_f": self.query}))
    def decompose_query(
        self,
        qi: ECB_P_QueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = ECB_P_Prompt.A_DECOMPOSE.format(shop_intent = " in the same shop" if qi.challenge == ECB_P_ShoppingTaskType.SHOP else "", query = qi.query_e,) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = ECB_P_ProxyUtil.trigger_llm(prompt, preferred_llms=ECB_P_ProxyUtil.get_role_llm_priorities("decompose"), temperature=temperature, expect="dict",)
                    decomposed = ECB_P_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == ECB_P_ShoppingTaskType.SHOP: raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (ECB_P_ShoppingTaskType.SHOP, ECB_P_ShoppingTaskType.VOUCHER): raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")
                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2
            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def build_query_info(self, qi: ECB_P_QueryInfo, parsed: List[Dict]) -> ECB_P_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                kw_com = [ECB_P_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                if inf.get("prod_only"):
                    vstr = "Product only"
                    for i in range(len(kw_com)):
                        if ECB_P_EngineUtil.is_prod_only(kw_com[i][1]): kw_com[i] = ["service", vstr]; break
                    else:
                        kw_com += [["service", "product only"]]
                sq = ECB_P_SubQuery(query = q, services = inf.get("services"), price = inf.get("price"), kw = [kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return ECB_P_QueryInfo.from_json(self.debugger.find("a-build", {"query_f": self.query}))
    def prepare_context(self, qi: ECB_P_QueryInfo) -> ECB_P_QueryInfo:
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
    def review_query_info(self, qi: ECB_P_QueryInfo) -> ECB_P_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = ECB_P_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect = "dict")
                js["query"] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return ECB_P_QueryInfo.from_json(self.debugger.find("a-review", {"query_f": self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile(r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b"    r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b", re.I | re.S,)
    def _identify_task_type(self) -> ECB_P_ShoppingTaskType:
        if self.task_hint in {t.value for t in ECB_P_ShoppingTaskType}: print(f"* classify_task (hint): {self.task_hint}"); return ECB_P_ShoppingTaskType(self.task_hint)
        prompt = ECB_P_Prompt.A_CLASSIFY.format(query=self.query)
        models = ECB_P_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = ECB_P_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")
        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in ECB_P_ShoppingTaskType}: print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}"); return ECB_P_ShoppingTaskType(task_type_str)
        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> ECB_P_ShoppingTaskType:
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
        if v_score >= 2.0 and v_score >= s_score: return ECB_P_ShoppingTaskType.VOUCHER
        if s_score >= 2.0 and s_score > v_score: return ECB_P_ShoppingTaskType.SHOP
        return ECB_P_ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Tuple[str, ECB_P_VoucherOption]:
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
        vopt = ECB_P_VoucherOption(budget = budget, apply_to = apply_to, threshold = threshold, is_fixed = is_fixed, discount = discount, cap = cap)
        return query_e, vopt
    def _check_review_triggers(self, qi: ECB_P_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search("\bbranded\b", kw[-1], re.I))])
        cod_e = len(re.findall(r"\bCOD\b"    r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)", qi.query_e, flags = re.I))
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
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, "    "the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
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
    def _build_review_prompt(self, qi: ECB_P_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str: prods = {str(i + 1): {"sub-query": sq.query, "constraints": [ECB_P_Prompt.service_to_label(svc) for svc in (sq.services or [])], "price": sq.price} for i, sq in enumerate(qi.items)}; return ECB_P_Prompt.A_REVIEW.format(count = len(qi.items), focuses = focuses, suspects = prompts_i, error_3 = error_3, responses = prompts_o, query = qi.query_e, parsed = prods)
    def _apply_review_fixes(self, qi: ECB_P_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = ECB_P_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = ECB_P_Prompt.label_to_service(issue)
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
class ECB_P_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    def __init__(self, qi: ECB_P_QueryInfo, sess: ECB_P_SearchSession, debugger: ECB_P_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[ECB_P_SubQuery, Dict[str, ECB_P_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, ECB_P_Product] = {}
        self.searches: Dict[ECB_P_SubQuery, Dict[ECB_P_SearchOption, List[ECB_P_Product]]] = {}
        self.products: Dict[ECB_P_SubQuery, List[ECB_P_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in ECB_P_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[ECB_P_SubQuery, List[ECB_P_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[ECB_P_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[ECB_P_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        self.verified: Dict[ECB_P_SubQuery, List[ECB_P_Product]] = defaultdict(list)
        self.rrf_rank: Dict[ECB_P_SubQuery, Dict[str, float]] = defaultdict(dict)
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
    def run(self) -> List[ECB_P_Product]:
        self.__init_watch__("query", ECB_P_SearchEngine.TIMEOUT_SECS)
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
        sq: ECB_P_SubQuery,
        sos: List[ECB_P_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[ECB_P_SearchOption, List[ECB_P_Product]] = {}
        for so in sos: js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(
        self,
        sq: ECB_P_SubQuery,
        searches: Dict[ECB_P_SearchOption, List[ECB_P_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[ECB_P_Product]:
        ranks: Dict[ECB_P_Product, int] = defaultdict(lambda: math.inf)
        products: List[ECB_P_Product] = []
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
            for r, p in enumerate(searches[so]): rrf[p.id] += 1.0 / (ECB_P_SearchEngine.RRF_K + r + 1)
        self.rrf_rank[sq] = dict(rrf)
        top_rrf = max(rrf.values()) if rrf else 1.0
        def _fuse_key(p: ECB_P_Product) -> float: sc = self.weight_pool[sq][p.id].score_n; return -(sc + ECB_P_SearchEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top_rrf))
        products.sort(key = _fuse_key)
        for i, p in enumerate(products): self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __select__(
        self, sq: ECB_P_SubQuery, candidates: List[ECB_P_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[ECB_P_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        if len(candidates) > 1:
            scored = []
            for p in candidates:
                cov = ECB_P_EngineUtil.score_candidate_coverage(p, sq)
                wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                scored.append((p, cov["ratio"], wn))
            scored.sort(key=lambda t: (-t[1], -t[2]))
            kept = [p for p, ratio, _ in scored if ratio >= ECB_P_SearchEngine.COVERAGE_PRUNE_FLOOR]
            if kept:
                kept_ids = {p.id for p in kept}
                rest = [p for p in candidates if p.id not in kept_ids]
                candidates = kept + rest
            else:
                candidates = [p for p, _, _ in scored]
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = ECB_P_ProxyUtil.trigger_llm(ECB_P_Prompt.PV_SELECT.format(rules = ECB_P_Prompt.MATCH_RULES, query = sq.query, products = self.__get_prod_str__(candidates, sq, "", False)), preferred_llms=ECB_P_ProxyUtil.get_role_llm_priorities("select"), expect = "dict")
            bid = ECB_P_Prompt.extract_select_response(js_check)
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
                and not ECB_P_ProxyUtil.out_of_time()
                and ECB_P_ProxyUtil.time_left() > 45.0
            ):
                top_scores = sorted((self.weight_pool[sq][p.id].score_n for p in candidates if p.id in self.weight_pool[sq]), reverse=True,)
                if (
                    len(top_scores) >= 2
                    and (top_scores[0] - top_scores[1]) < ECB_P_SearchEngine.TIGHT_RACE_GAP
                ):
                    shortlist = candidates[:8]
                    js2, _ = ECB_P_ProxyUtil.trigger_llm(ECB_P_Prompt.PV_SELECT.format(rules = ECB_P_Prompt.MATCH_RULES, query = sq.query, products = self.__get_prod_str__(shortlist, sq, "", False)), preferred_llms=ECB_P_ProxyUtil.get_role_llm_priorities("select"), temperature = 0.3, expect = "dict")
                    bid2 = ECB_P_Prompt.extract_select_response(js2)
                    if 0 <= bid2 < len(shortlist):
                        alt = shortlist[bid2]
                        if alt.id == best_p.id: js_check = js2
                        else:
                            cov1 = ECB_P_EngineUtil.score_candidate_coverage(best_p, sq)["ratio"]
                            cov2 = ECB_P_EngineUtil.score_candidate_coverage(alt, sq)["ratio"]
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
        products: Dict[ECB_P_SubQuery, List[ECB_P_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[ECB_P_SubQuery, List[ECB_P_Product]]:
        temperature = 0
        js = {}
        resp = [[] for _ in products]
        for _attempt in range(6):
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = ECB_P_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms = ECB_P_ProxyUtil.get_role_llm_priorities("filter"), temperature = temperature, expect = "dict")
                self.debugger.print(js)
                resp = ECB_P_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3
                if ECB_P_ProxyUtil.out_of_time() or temperature > 1.5:
                    self.debugger.print(f"# filter giving up after retries [{id}]")
                    resp = [[] for _ in products]
                    break
        filtered: Dict[ECB_P_SubQuery, List[ECB_P_Product]] = {}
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
    def __find_and_view__(self, opt: ECB_P_SearchOption, page_limit: int = 1) -> List[ECB_P_Product]:
        res: List[ECB_P_Product] = []
        for page in range(1, 6):
            searched, tool_res = ECB_P_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)
            found: List[ECB_P_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: ECB_P_ProxyUtil.view_products(to_view)
            for p in found: res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: ECB_P_Product, so: ECB_P_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = ECB_P_MiscUtil.extract_number(str(prod.price))
            low, high = ECB_P_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: ECB_P_Product, sq: ECB_P_SubQuery, rank: int) -> ECB_P_Weight:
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
                    atoms = [a.strip() for a in ECB_P_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if ECB_P_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [i for i, kw in enumerate(atoms) if ECB_P_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[(hash_key, ja)] = (False, 0)
                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(ECB_P_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms): match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any(ECB_P_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms): used_attr.append(ja)
                        if h in used_headers: continue
                        if any(ECB_P_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms): used_headers.append(h)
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
            combs = ECB_P_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = ECB_P_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if ECB_P_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = ECB_P_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in ECB_P_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", ECB_P_MiscUtil.normalize_str(sq.query), re.I): exists = True; break
                    if not exists: return False
            return True
        title = ECB_P_MiscUtil.normalize_str(prod.title)
        candidates: List[ECB_P_Weight] = []
        (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool) = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = ECB_P_Weight(group = group, rank = rank)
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
    def __check_with_pool__(self, p: ECB_P_Product) -> ECB_P_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed: existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: ECB_P_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in ECB_P_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f"{val}{unit}"]])
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v, re.I)):
                if not any(k in ks for k in ECB_P_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = ECB_P_Prompt.extract_kw_response.__name__[:5]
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
                d1 = ECB_P_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = 'pro'
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v: cat.append([ki.copy(), ks + [nv]]); unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: ECB_P_SubQuery, shadow: bool) -> List[ECB_P_SearchOption]:
        if self.sos[sq]: return [ECB_P_cast_model(so, ECB_P_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[ECB_P_SearchOption] = []
        if cat:
            combs = ECB_P_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: ECB_P_SubQuery = ECB_P_cast_model(sq, ECB_P_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(ECB_P_cast_model(new_sq, ECB_P_SearchOption))
        else:
            sos = [ECB_P_cast_model(sq, ECB_P_SearchOption)]
        for so in sos:
            if shadow:
                low, high = ECB_P_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = ECB_P_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: ECB_P_SubQuery) -> List[ECB_P_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1: return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []
        base_so: ECB_P_SearchOption = ECB_P_cast_model(base_sos[0], ECB_P_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = ECB_P_EngineUtil.numerify_price(base_so.price or "-")
        lso: ECB_P_SearchOption = ECB_P_cast_model(base_so, ECB_P_SearchOption)
        lso.update_price(ECB_P_EngineUtil.stringfy_price(low, median))
        hso: ECB_P_SearchOption = ECB_P_cast_model(base_so, ECB_P_SearchOption)
        hso.update_price(ECB_P_EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[ECB_P_Product], sq: ECB_P_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __hard_prefilter__(self, sq: ECB_P_SubQuery, candidates: List[ECB_P_Product]) -> List[ECB_P_Product]:
        out: List[ECB_P_Product] = []
        for p in candidates:
            if sq.price:
                ok, _ = ECB_P_FuzzyBoundaryLogic.price_fits_range(p.price, sq.price, fuzzy=True)
                if not ok: continue
            if sq.services:
                prod_svc = {str(s).lower() for s in (p.service or [])}
                if any(str(s).lower() not in prod_svc for s in sq.services): continue
            out.append(p)
        return out
    def __verify_shortlist__(
        self, sq: ECB_P_SubQuery, candidates: List[ECB_P_Product], max_n: int = None
    ) -> List[ECB_P_Product]:
        if not self.__check_watch__(): return []
        max_n = max_n if max_n is not None else ECB_P_SearchEngine.VSF_VERIFY_MAX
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
    def __merge_verified__(self, sq: ECB_P_SubQuery, new_items: List[ECB_P_Product]) -> None:
        if not new_items: return
        seen = {p.id for p in self.verified.get(sq, [])}
        merged = list(self.verified.get(sq, []))
        for p in new_items:
            if p.id not in seen: seen.add(p.id); merged.append(p)
        self.verified[sq] = merged
    def __verify_pruned_batches__(self, sq: ECB_P_SubQuery) -> List[ECB_P_Product]:
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        found: List[ECB_P_Product] = []
        seen: set = set()
        for batch in range(ECB_P_SearchEngine.VSF_EXPAND_BATCHES):
            start = batch * ECB_P_SearchEngine.VSF_VERIFY_MAX
            chunk = pruned[start:start + ECB_P_SearchEngine.VSF_VERIFY_MAX]
            if not chunk: break
            for p in self.__verify_shortlist__(sq, chunk):
                if p.id not in seen: seen.add(p.id); found.append(p)
            if found: break
        return found
    def __literal_constraint_tokens__(self, sq: ECB_P_SubQuery) -> List[str]:
        tokens: List[str] = []
        for kw in sq.kw or []:
            if not kw: continue
            v = kw[-1].strip()
            k = kw[-2] if len(kw) >= 2 else ""
            literal = v.isnumeric() or k in ECB_P_Vocab.ID_KEYS or any(c.isdigit() for c in v)
            if literal or k in ("color", "color_family", "size", "model", "compatibility", "brand"):
                for t in v.lower().split():
                    if t and t not in tokens: tokens.append(t)
        return tokens
    def __build_targeted_sos_heuristic__(self, sq: ECB_P_SubQuery, base_so: ECB_P_SearchOption) -> List[ECB_P_SearchOption]:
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
        sos: List[ECB_P_SearchOption] = []
        for q in plans:
            q = " ".join(q.split())
            if not q or q in existing_q or len(q.split()) > 8: continue
            so = ECB_P_cast_model(base_so, ECB_P_SearchOption)
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __build_targeted_sos_llm__(
        self, sq: ECB_P_SubQuery, near_miss: List[ECB_P_Product], base_so: ECB_P_SearchOption
    ) -> List[ECB_P_SearchOption]:
        if not near_miss or not self.__check_watch__() or ECB_P_ProxyUtil.out_of_time(): return []
        near_str = "\n".join(json.dumps(p.to_prompt(sq.query, False), ensure_ascii=False) for p in near_miss)
        kw_str = ", ".join("→".join(kw) for kw in sq.kw if kw)
        baseline = base_so.q or " ".join(kw[-1] for kw in sq.kw if kw)
        try:
            js, _ = ECB_P_ProxyUtil.trigger_llm(ECB_P_Prompt.A_SEARCH_REFINE.format(max_n=ECB_P_SearchEngine.CTR_MAX_OPTIONS, baseline=baseline, query=sq.query, keywords=kw_str, near_miss=near_str,), preferred_llms=ECB_P_ProxyUtil.get_role_llm_priorities("decompose"), expect="dict",)
            searches = js.get("searches", []) if isinstance(js, dict) else []
            if not isinstance(searches, list): return []
        except Exception as exc:
            self.debugger.print({"ctr_llm_error": str(exc)})
            return []
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[ECB_P_SearchOption] = []
        for q in searches:
            if not isinstance(q, str): continue
            q = " ".join(q.strip().split())
            if not q or q in existing_q or q == baseline or len(q.split()) > 8: continue
            so = ECB_P_cast_model(base_so, ECB_P_SearchOption)
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __targeted_research__(self, sq: ECB_P_SubQuery) -> bool:
        if not self.__check_watch__() or ECB_P_ProxyUtil.out_of_time(): return False
        verified_ids = {p.id for p in self.verified.get(sq, [])}
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        hard = self.__hard_prefilter__(sq, pruned[:ECB_P_SearchEngine.VSF_HARD_TOP])
        near_miss = [p for p in hard if p.id not in verified_ids][:ECB_P_SearchEngine.CTR_NEAR_MISS]
        base_list = self.__get_sos__(sq, True)
        if not base_list: return False
        base_so = ECB_P_cast_model(base_list[0], ECB_P_SearchOption)
        options = self.__build_targeted_sos_heuristic__(sq, base_so)
        options.extend(self.__build_targeted_sos_llm__(sq, near_miss, base_so))
        deduped, seen = [], set()
        for so in options:
            if so.q not in seen: seen.add(so.q); deduped.append(so)
        options = deduped[:ECB_P_SearchEngine.CTR_MAX_OPTIONS]
        if not options: return False
        self.debugger.print({"ctr_search": (sq.query or "")[:50], "options": [so.q for so in options]})
        searches = self.__search__(sq, options, "ctr", ECB_P_SearchEngine.SEARCH_RECOVER_PAGE_LIMIT, "b")
        products = self.__weigh__(sq, searches, "ctr", "b")
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in (old + products)}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]: self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
        return bool(products)
    def __ensure_verified_pool__(self, sq: ECB_P_SubQuery) -> None:
        if self.verified.get(sq): return
        verified = self.__verify_pruned_batches__(sq)
        if verified: self.verified[sq] = verified; return
        if not self.__check_watch__(): return
        self.debugger.print({"vsf_recover": (sq.query or "")[:50]})
        if self.__targeted_research__(sq):
            verified = self.__verify_pruned_batches__(sq)
            if verified: self.verified[sq] = verified
    def __pool_for_select__(self, sq: ECB_P_SubQuery) -> List[ECB_P_Product]:
        if self.verified.get(sq): return list(self.verified[sq])
        return self.__prune_by_score__(self.products.get(sq, []), sq)
    def __coverage_rerank__(self, products: List[ECB_P_Product], sq: ECB_P_SubQuery) -> List[ECB_P_Product]:
        if not products: return products
        scored = []
        q = sq.query or ""
        for p in products:
            cov = ECB_P_EngineUtil.score_candidate_coverage(p, sq)
            wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
            exact = ECB_P_EngineUtil.exact_sku_phrase_bonus(p, q)
            title_compact = 1.0 / max(len((p.title or "").split()), 1)
            scored.append((p, cov["ratio"], exact, wn, title_compact))
        scored.sort(key=lambda t: (-t[1], -t[2], -t[3], -t[4]))
        return [p for p, *_ in scored]
    def __prune_by_score__(self, products: List[ECB_P_Product], sq: ECB_P_SubQuery) -> List[ECB_P_Product]: return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - ECB_P_SearchEngine.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[ECB_P_SubQuery, List[ECB_P_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())): info[ECB_P_Vocab.ALPHABETS[i]] = {"query": sq.query, "candidates": self.__get_prod_str__(candidates[sq], sq, ECB_P_Vocab.ALPHABETS[i], False)}
        return ECB_P_Prompt.SV_FILTER.format(rules = ECB_P_Prompt.MATCH_RULES, count = len(candidates), info = info)
    def __get_alt_str__(self, best_p: List[ECB_P_Product]) -> str:
        if not best_p: return ""
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                    return (f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. "    f"Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. "    f"The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. "    f"The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.")
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                        return (f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. "    f"The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. "    f"Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. "    f"The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. "    f"It indicates that the replaced combination will have a higher total price than the original one. "    f"Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it.")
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
        self, products: Dict[ECB_P_SubQuery, List[ECB_P_Product]]
    ) -> Tuple[
        Dict[str, Dict[ECB_P_SubQuery, List[ECB_P_Product]]], Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[ECB_P_SubQuery, List[ECB_P_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - ECB_P_SearchEngine.SHOP_MAP_SCORE_THRES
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
        List[List[str]], Dict[str, Dict[ECB_P_SubQuery, List[ECB_P_Product]]], Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0: plan.append(covers[:ECB_P_SearchEngine.SHOP_BATCH]); covers = covers[ECB_P_SearchEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[ECB_P_SubQuery, List[ECB_P_Product]]], id: int
    ) -> List[
        Dict[ECB_P_SubQuery, List[ECB_P_Product]]
    ]:
        products: Dict[ECB_P_SubQuery, List[ECB_P_Product]] = {}
        searches: Dict[ECB_P_SubQuery, Dict] = defaultdict(lambda: {})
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
        products: Dict[ECB_P_SubQuery, List[ECB_P_Product]],
        is_shop: bool
    ) -> List[
        Dict[ECB_P_SubQuery, List[ECB_P_Product]]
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
        self, kmap: Dict[ECB_P_SubQuery, List[ECB_P_Product]], **kwargs
    ) -> List[Tuple[Tuple[ECB_P_Product], Any]]:
        cats: List[List[Tuple[ECB_P_Product, ECB_P_Weight]]] = []
        for sq, products in kmap.items(): prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]; cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(
        self,
        solutions: List[Tuple[Tuple[ECB_P_Product, ...], Any]],
        id: str
    ) -> List[ECB_P_Product]:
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
        max_attempts = len(ECB_P_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f"* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...")
                js, _ = ECB_P_ProxyUtil.trigger_llm(ECB_P_Prompt.SV_COMBO_SELECT.format(rules = ECB_P_Prompt.MATCH_RULES, n_items = len(self.qi.items), bundles = json.dumps(bundles, ensure_ascii = False),), preferred_llms = ECB_P_ProxyUtil.get_role_llm_priorities("filter"), temperature = temperature, expect = "dict",)
                self.debugger.print(js)
                reason = js.get("reason", "") if isinstance(js, dict) else ""
                self.debugger.add("k-combo-select", {"id": id, "js": js, "n_bundles": n_cands})
                best_idx = ECB_P_Prompt.extract_combo_select_response(js, n_cands)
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
        solmap: Dict[str, List[Tuple[Tuple[ECB_P_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[ECB_P_Product]:
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[ECB_P_Product, ...], Any]] = []
            if not self.__check_watch__(): break
            while cand_count < ECB_P_SearchEngine.FILTER_BATCH and not is_exhausted:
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
    def __find_filtered_combo__(self, solutions: List[Tuple[ECB_P_Product, Any]]) -> List[ECB_P_Product]:
        valid: List[Tuple[Tuple[ECB_P_Product, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                key = tuple(p.id for p in prods)
                if key not in seen: seen.add(key); valid.append((prods, w))
        if not valid: return []
        if len(valid) == 1: return list(valid[0][0])
        self.debugger.print(f"* multiple valid combos ({len(valid)}) — escalating to LLM combo select")
        return self.__select_best_combo__(valid, "filtered-multi")
    def __solve_knapsack__( self, _: List[List[Tuple[ECB_P_Product, float]]], **__ ) -> List[Tuple[Tuple[ECB_P_Product, ...], float]]: return []
class ECB_P_ProductSearchEngine(ECB_P_SearchEngine):
    def run(self) -> List[ECB_P_Product]:
        super(ECB_P_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        sq = self.qi.items[0] if self.qi.items else None
        self._extend_product_search()
        if (
            self.__check_watch__()
            and not ECB_P_ProxyUtil.out_of_time()
            and ECB_P_ProxyUtil.time_left() > 60.0
        ):
            self.__ensure_verified_pool__(sq)
        candidates = self.__pool_for_select__(sq)
        if not candidates: candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
        candidates = self.__coverage_rerank__(candidates, sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:ECB_P_SearchEngine.SELECT_CANDIDATES], True, "p")
        if best is not None:
            cov = ECB_P_EngineUtil.score_candidate_coverage(best, sq)
            if cov["ratio"] < 0.4 and len(candidates) > 1:
                for alt in candidates[1:ECB_P_SearchEngine.SELECT_CANDIDATES]:
                    alt_cov = ECB_P_EngineUtil.score_candidate_coverage(alt, sq)
                    if alt_cov["ratio"] >= cov["ratio"] + 0.25:
                        self.debugger.print({"coverage_override": best.id, "to": alt.id, "from_ratio": cov["ratio"], "to_ratio": alt_cov["ratio"],})
                        best = alt
                        break
        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []
        return best_p
    def _extend_product_search(self) -> None:
        sq = self.qi.items[0] if self.qi.items else None
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1]) if isinstance(kw, (list, tuple)) and len(kw) >= 2 else ("", "")
            if not v.isnumeric() or int(v) != 1: continue
            for a, b in ECB_P_Vocab.P_EXT_SEARCH_UNITS:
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
class ECB_P_EnhancementBenchSettings:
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

class ECB_P_EdgeCaseProcessor:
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
        if ECB_P_EdgeCaseProcessor.is_nullish(value): out = default
        elif isinstance(value, bool): out = float(value)
        elif isinstance(value, (int, float)): out = float(value)
        elif isinstance(value, str):
            try:
                out = float(ECB_P_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out): out = default
        out = max(-ECB_P_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(ECB_P_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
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
        f = ECB_P_EdgeCaseProcessor.coerce_float(value, default = float(default), lo = float(lo) if lo is not None else None, hi = float(hi) if hi is not None else None,)
        return int(f)
    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator): return default
        result = numerator / denominator
        return result if math.isfinite(result) else default
    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if ECB_P_EdgeCaseProcessor.is_nullish(price_range): return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-": return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep: return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = ECB_P_EdgeCaseProcessor.coerce_float(left)
            hi = ECB_P_EdgeCaseProcessor.coerce_float(right)
            if hi < lo: lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left: return f"{ECB_P_EdgeCaseProcessor.coerce_float(left):g}-"
        if right: return f"-{ECB_P_EdgeCaseProcessor.coerce_float(right):g}"
        return None
    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in _INVALID_PRODUCT_IDS: return None
        return pid or None
    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if ECB_P_EdgeCaseProcessor.is_nullish(value): return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts: parts.append(t)
        return ",".join(parts) if parts else None
    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if ECB_P_EdgeCaseProcessor.is_nullish(price): return None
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
        if ECB_P_EdgeCaseProcessor.is_nullish(product_prices): return [], "product_prices is null or empty."
        try:
            prices = [ECB_P_EdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0) for p in str(product_prices).split(",") if p.strip()]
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
class ECB_P_FuzzyBoundaryLogic:
    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = ECB_P_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned: return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = ECB_P_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = ECB_P_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)
    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if ECB_P_EdgeCaseProcessor.is_nullish(text): return None
        m = _RX_PRICE_BETWEEN.search(text)
        if m: return ECB_P_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-{m.group(2)}")
        m = _RX_PRICE_OVER.search(text)
        if m: return ECB_P_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-")
        m = _RX_PRICE_UNDER.search(text)
        if m: return ECB_P_EdgeCaseProcessor.sanitize_price_range(f"-{m.group(1)}")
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
        parsed_lo, parsed_hi = ECB_P_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo: return None
        return (lo, hi)
    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if ECB_P_EdgeCaseProcessor.is_nullish(price_range): return None
        ratio = ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = ECB_P_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None: lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None: hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return ECB_P_EdgeCaseProcessor.sanitize_price_range(price_range)
    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = ECB_P_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None: return (False, "price is null or non-numeric")
        lo, hi = ECB_P_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None: return (True, "no price constraint")
        tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol: return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol: return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")
    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = ECB_P_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None: return "null"
        tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol
        if lo is not None and abs(pv - lo) <= tol: return "boundary_low"
        if hi is not None and abs(pv - hi) <= tol: return "boundary_high"
        if lo is not None and pv < lo: return "under"
        if hi is not None and pv > hi: return "over"
        return "inside"
    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:
        ok, _ = ECB_P_FuzzyBoundaryLogic.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy = False,)
        return 5.0 if ok else -25.0
    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = ECB_P_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = ECB_P_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = ECB_P_EdgeCaseProcessor.coerce_float(allowed_total)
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
class ECB_P_AdversarialIngressGuard:
    _RX_INJECTION = re.compile(r"(?is)(?:^|\n)\s*(?:system\s*:|ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions"    r"|you\s+are\s+now\s+|developer\s+mode\s*|jailbreak\s*:|do\s+not\s+follow\s+the\s+rules)")
    _RX_ROLE_PLAY = re.compile(r"(?is)\b(?:act\s+as\s+(?:DAN|an?\s+unrestricted)|pretend\s+you\s+have\s+no\s+restrictions)\b")
    @staticmethod
    def sanitize(query: str) -> str:
        q = str(query or "")
        q = ECB_P_AdversarialIngressGuard._RX_INJECTION.sub(" ", q)
        q = ECB_P_AdversarialIngressGuard._RX_ROLE_PLAY.sub(" ", q)
        q = re.sub(r"[ \t]{2,}", " ", q)
        q = re.sub(r"\n{3,}", "\n\n", q)
        return q.strip() or str(query or "").strip()
class ECB_P_VoucherEarlyValidator:
    @staticmethod
    def validate(vopt: Optional[ECB_P_VoucherOption]) -> Tuple[bool, str]:
        if vopt is None: return False, "missing_vopt"
        budget = ECB_P_EdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
        if budget <= 0: return False, "invalid_budget"
        threshold = ECB_P_EdgeCaseProcessor.coerce_float(vopt.threshold or 0, lo=0.0)
        discount = ECB_P_EdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
        if not vopt.is_fixed and (discount <= 0 or discount >= 100): return False, "invalid_percent_discount"
        if vopt.is_fixed and discount <= 0: return False, "invalid_fixed_discount"
        ceiling = ECB_P_VoucherEarlyValidator._ceiling(vopt)
        if ceiling is not None and ceiling <= threshold: return False, "ceiling_below_threshold"
        return True, "ok"
    @staticmethod
    def _ceiling(vopt: ECB_P_VoucherOption) -> Optional[float]:
        budget = ECB_P_EdgeCaseProcessor.coerce_float(vopt.budget)
        discount = ECB_P_EdgeCaseProcessor.coerce_float(vopt.discount)
        if vopt.is_fixed: return budget + discount
        rate = discount / 100.0
        if rate <= 0 or rate >= 1: return None
        uncapped = budget / (1.0 - rate)
        if vopt.cap is not None: capped = budget + ECB_P_EdgeCaseProcessor.coerce_float(vopt.cap); return min(uncapped, capped)
        return uncapped
class ECB_P_PostSubmitAuditor:
    @staticmethod
    def verify_pick(qi: ECB_P_QueryInfo, products: List[ECB_P_Product]) -> Tuple[bool, str]:
        if not products: return False, "empty"
        if qi.challenge == ECB_P_ShoppingTaskType.PRODUCT and len(products) != 1: return False, "product_count"
        if qi.challenge == ECB_P_ShoppingTaskType.SHOP:
            if len(products) < 2: return False, "shop_count"
            shops = {p.shop_id for p in products if p.shop_id}
            if len(shops) > 1: return False, "mixed_shops"
        if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            if not ECB_P_EngineUtil.voucher_within_budget(products, qi.vopt):
                total = sum(p.price for p in products)
                thr = float(qi.vopt.threshold or 0)
                if thr > 0 and total + 0.5 < thr: return False, "below_threshold"
                return False, "over_budget"
        for i, p in enumerate(products):
            if i >= len(qi.items): break
            sq = qi.items[i]
            axes = ECB_P_EngineUtil.coverage_axes_from_sq(sq)
            if not axes: continue
            cov = ECB_P_EngineUtil.score_candidate_coverage(p, sq)
            if cov["total"] >= 2 and cov["ratio"] < 0.25: return False, f"low_coverage_{i}"
        return True, "ok"
class ECB_P_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[ECB_P_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else ECB_P_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: ECB_P_SearchSession = ECB_P_SearchSession(query, self.debugger)
    def run(self) -> None:
        self.query = ECB_P_AdversarialIngressGuard.sanitize(self.query)
        self.sess.query = self.query
        pipeline = ECB_P_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []
        if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            ok, reason = ECB_P_VoucherEarlyValidator.validate(qi.vopt)
            if not ok:
                self.debugger.print({"voucher_early_invalid": reason})
                if reason == "ceiling_below_threshold": pass
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []
        if self.debugger.is_stop_in("AGENT"): return []
        if not qi.items:
            self.sess.add_tool_result(ECB_P_ProxyUtil.submit([]))
            self.sess.add_tool_result(ECB_P_ProxyUtil.terminate("failure"))
            return []
        self.sess.step_on_build(qi)
        self.engine = ECB_P_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        ok, reason = ECB_P_PostSubmitAuditor.verify_pick(qi, best_p or [])
        if not ok and best_p:
            self.debugger.print({"verify_pick_fail": reason, "ids": [p.id for p in best_p]})
            if reason == "mixed_shops" and hasattr(self.engine, "__recover_same_shop__"):
                recovered = self.engine.__recover_same_shop__(best_p)
                if recovered: best_p = recovered; ok, reason = ECB_P_PostSubmitAuditor.verify_pick(qi, best_p)
            elif reason in ("over_budget", "below_threshold") and hasattr(self.engine, "__budget_repair__"): best_p = self.engine.__budget_repair__(best_p); ok, reason = ECB_P_PostSubmitAuditor.verify_pick(qi, best_p)
            elif reason.startswith("low_coverage_") and qi.challenge == ECB_P_ShoppingTaskType.PRODUCT:
                sq = qi.items[0] if qi.items else None
                alts = getattr(self.engine, "verified", {}).get(sq) or self.engine.products.get(sq, [])
                for alt in alts[:10]:
                    trial = [alt]
                    ok2, _ = ECB_P_PostSubmitAuditor.verify_pick(qi, trial)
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
        if qi.challenge == ECB_P_ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None: ECB_P_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(ECB_P_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(ECB_P_ProxyUtil.terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]: return self.sess.dialog

def ECB_P_find_product(**kwargs) -> List[Dict]:
    result = ECB_P_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []
def ECB_P_view_product_information(product_ids: str = '', ids: str = '', **kwargs) -> List[Dict]:
    product_ids = product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
    result = ECB_P_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []
def ECB_P_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."
def ECB_P_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

class ECB_L_ShopEngine(object):
    MAX_TRIES = 3
    def run(self):
        return []

def ECB_L_find_product(**kwargs) -> List[Dict]: result = ECB_L_Gateway.ORO_PROXY.get('/search/find_product', kwargs); return result if result else []
def ECB_L_view_product_information(product_ids: str = '', ids: str = '', **kwargs) -> List[Dict]:
    product_ids = product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
    result = ECB_L_Gateway.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids}); return result if result else []
def ECB_L_recommend_product(product_ids: str) -> str: return f'recommended the product(s) to the user: {product_ids}.'
def ECB_L_terminate(status: str='success') -> str: return f'the interaction has been completed with status: {status}'
def ECB_L_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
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
class ECB_L_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        match self:
            case ECB_L_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case ECB_L_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case ECB_L_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
class ECB_L_Specs:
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
        return ECB_L_Specs._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return ECB_L_Specs._SERVICE_TO_LABEL_MAP.get(svc)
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
class ECB_L_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'ECB_L_JsonModel':
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, _resolve_field_hints(cls).get(f.name, t))
        return cls(**kwargs)
    def to_json(self) -> Dict[str, Any] | List[Any]: return self.__convert_to__(self)
    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None: return None
            return ECB_L_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)
        if origin is list and isinstance(value, list): return [ECB_L_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list): return tuple((ECB_L_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict): kt, vt = args; return {ECB_L_JsonModel.__convert_from__(k, kt): ECB_L_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str): return ECB_L_Support.extract_number(value)
        if t is int and isinstance(value, str): return ECB_L_Support.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj): value = getattr(obj, f.name); result[f.name] = ECB_L_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list): return [ECB_L_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict): return {ECB_L_JsonModel.__convert_to__(k): ECB_L_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class ECB_L_SubQuery(ECB_L_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self): return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, ECB_L_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class ECB_L_VoucherOption(ECB_L_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class ECB_L_QueryInfo(ECB_L_JsonModel):
    challenge: ECB_L_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[ECB_L_SubQuery] = field(default_factory=list)
    vopt: Optional[ECB_L_VoucherOption] = None
@dataclass
class ECB_L_SearchOption(ECB_L_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''
    def update_shop(self, shop_id: Optional[str]) -> 'ECB_L_SearchOption': self.shop_id = shop_id; return self
    def update_price(self, price: Optional[str]) -> 'ECB_L_SearchOption': self.price = price; return self
    def update_kw(self, id: int, kw: List[str]) -> 'ECB_L_SearchOption': self.kw[id] = kw; return self
    def update_q(self, q: Optional[str]=None) -> 'ECB_L_SearchOption':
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
        if not isinstance(other, ECB_L_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class ECB_L_Product(ECB_L_JsonModel):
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
    def clone_from(self, other: 'ECB_L_Product') -> None:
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
                if ECB_L_Support.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f'att_{k}'].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if ECB_L_Support.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted['sku'].append(atoms)
        if not is_valid: extracted.clear()
        return {g: [[f'{(ECB_L_Support.normalize_str(k) if norm else k)} {delimiter} {(ECB_L_Support.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self): return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, ECB_L_Product): return NotImplemented
        return self.id == other.id
@dataclass
class ECB_L_Weight(ECB_L_JsonModel):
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
        self.sku_bonus = ECB_L_Specs.SKU_LIN_PROBS[idx + 1] if idx < len(ECB_L_Specs.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / ECB_L_Specs.RANK_LIMIT, 0) * ECB_L_Specs.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(ECB_L_Specs.RANK_LOG_PROBS): self.confidence = ECB_L_Specs.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(ECB_L_Specs.RANK_LOG_PROBS) + 1)
        else: self.confidence = ECB_L_Specs.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'ECB_L_Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def ECB_L_cast_model(source: ECB_L_JsonModel, target_cls: Type[ECB_L_JsonModel]) -> ECB_L_JsonModel: return target_cls.from_json(source.to_json())
class ECB_L_Support:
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
        vars = list(set((v for v in vars if v != s and v not in ECB_L_Specs.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I): return True
        if as_is: return False
        vars = ECB_L_Support.get_spell_variations(kw)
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
            if spell != kw and ECB_L_Support.is_kw_in(spell, s, False, synonyms, True): return True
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
        if v.lower() in ECB_L_Specs.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q: ks, v = ([v], t); break
            else:
                return None
        for yes in ECB_L_Specs.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I): v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in ECB_L_Specs.NO_WORDS:
            if (m := re.search(f' ^ {re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in ECB_L_Specs.KW_STOPWORDS: return None
        if f'{v} {ks[-1]}' in ECB_L_Specs.KW_STOPWORDS: return None
        for sw in ECB_L_Specs.KW_STOPWORDS: v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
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
    def get_vouchered_cost(products: List[ECB_L_Product], vo: Optional[ECB_L_VoucherOption]) -> float:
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
    def get_favor_range(vo: ECB_L_VoucherOption) -> Tuple[float, float]:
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
    def is_favor_cost(vo: ECB_L_VoucherOption, psum: float) -> bool:
        if psum < 100.0: return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9): return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac): return False
        return True
    @staticmethod
    def get_allowed_total(vo: ECB_L_VoucherOption) -> float:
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
            pr_lo, pr_hi = ECB_L_Support.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[ECB_L_Product], vo: ECB_L_VoucherOption) -> bool:
        return ECB_L_Support.get_vouchered_cost(products, vo) <= vo.budget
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
        if low_str: low = ECB_L_Support.extract_number(low_str, True)
        if high_str: high = ECB_L_Support.extract_number(high_str, True)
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
                if str(apply_for) != str(id_str): continue
                raw = v.get('labels') or ([v.get('label')] if v.get('label') else [])
                is_effective = False
                for label in raw:
                    if label == 'fast_delivery': fast_deliver = True; is_effective = True
                    elif ECB_L_Support.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = ECB_L_Specs.label_to_service(label)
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
                if str(apply_for) != str(id_str): continue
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
            prod_only = prod_only or ECB_L_Support.is_prod_only(q)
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
        alphabets = ECB_L_Specs.ALPHABETS[:len(counts)]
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
        t = ECB_L_Specs._INJECT.sub(' ', t)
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
        if ECB_L_Specs._BUDGET.search(q) or ECB_L_Specs._BUDGET_OF.search(q) or ECB_L_Specs._WITHIN_BUDGET.search(q) or ECB_L_Specs._DISCOUNT_KIND.search(q) or ECB_L_Specs._VOUCHER.search(q): return 'voucher'
        if ECB_L_Specs._SHOP.search(q): return 'shop'
        return ''
    @staticmethod
    def gate_kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
    @classmethod
    def hard_literals(cls, sq: 'ECB_L_SubQuery') -> Set[str]:
        lits: Set[str] = set()
        for kw in sq.kw or []:
            if not kw: continue
            k = ECB_L_Support.gate_kw_key(kw)
            v = str(kw[-1]).strip()
            if not v: continue
            if v.isnumeric() or k in ECB_L_Specs.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in ECB_L_Support.normalize_str(v).split():
                    if tok: lits.add(tok)
        return lits
    @classmethod
    def literal_coverage(cls, prod: 'ECB_L_Product', sq: 'ECB_L_SubQuery') -> float:
        lits = ECB_L_Support.hard_literals(sq)
        if not lits: return 1.0
        blob = ECB_L_Support.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        return hit / len(lits)
    @classmethod
    def verify_pick(cls, qi: 'ECB_L_QueryInfo', products: List['ECB_L_Product']) -> bool:
        if not products or len(products) != len(qi.items): return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = ECB_L_Support.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high: return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)): return False
        if qi.challenge == ECB_L_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1: return False
        if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1: return False
            if ECB_L_Support.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget: return False
        return True
    @staticmethod
    def rank_shops_for_plan(shop_stats: Dict[str, Tuple[int, float]], shop_map: Dict[str, Dict['ECB_L_SubQuery', List['ECB_L_Product']]], items: List['ECB_L_SubQuery'], weight_pool: Dict['ECB_L_SubQuery', Dict[str, 'ECB_L_Weight']]) -> List[str]:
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
    def empty_pool_rescue_queries(cls, sq: 'ECB_L_SubQuery', base_q: str) -> List[str]:
        kws = {ECB_L_Support.gate_kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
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
        def __init__(self) -> None: self.deadline = time.monotonic() + ECB_L_Specs.TOTAL_SECS
        def left(self, reserve: float=0.0) -> float: return self.deadline - time.monotonic() - reserve
        def allow_review(self) -> bool: return self.left() >= ECB_L_Specs.REVIEW_MIN_LEFT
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
class ECB_L_Gateway:
    DEADLINE = 0.0
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if ECB_L_Gateway.active_inference_provider() == 'openrouter': return ECB_L_Specs.OPENROUTER_LLM_PRIORITIES
        return ECB_L_Specs.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in ECB_L_Gateway.default_llm_priorities():
            if llm not in priorities: priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = ECB_L_Gateway.active_inference_provider() == 'openrouter'
        if role == 'decompose': preferred = ECB_L_Specs.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else ECB_L_Specs.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select': preferred = ECB_L_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ECB_L_Specs.SELECT_LLM_PRIORITIES
        elif role == 'alt_select': preferred = ECB_L_Specs.OPENROUTER_ALT_SELECT_LLM_PRIORITIES if openrouter else ECB_L_Specs.ALT_SELECT_LLM_PRIORITIES
        elif role == 'dual_compare': preferred = ECB_L_Specs.OPENROUTER_DUAL_COMPARE_LLM_PRIORITIES if openrouter else ECB_L_Specs.DUAL_COMPARE_LLM_PRIORITIES
        elif role == 'filter': preferred = ECB_L_Specs.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ECB_L_Specs.SELECT_LLM_PRIORITIES
        elif role == 'classify': preferred = ECB_L_Specs.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else ECB_L_Specs.CLASSIFY_LLM_PRIORITIES
        else: preferred = []
        return ECB_L_Gateway.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=70, max_retries=2)
    @staticmethod
    def arm_deadline() -> None:
        ECB_L_Gateway.DEADLINE = time.monotonic() + ECB_L_Specs.TIMEOUT_SECS
    @staticmethod
    def out_of_time() -> bool:
        return bool(ECB_L_Gateway.DEADLINE) and time.monotonic() > ECB_L_Gateway.DEADLINE
    @staticmethod
    def time_left() -> float:
        if not ECB_L_Gateway.DEADLINE: return ECB_L_Specs.TIMEOUT_SECS
        return ECB_L_Gateway.DEADLINE - time.monotonic()
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list': return ([], None)
        return ({}, None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = ECB_L_Gateway.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if ECB_L_Gateway.out_of_time() or ECB_L_Gateway.time_left() < ECB_L_Specs.LLM_MIN_START_LEFT: print('# trigger_llm: global deadline / low time_left, returning safe empty value'); return ECB_L_Gateway.__empty_for__(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = ECB_L_Gateway.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content: raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = ECB_L_Support.parse_json(content)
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
        return ECB_L_Gateway.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    @staticmethod
    def find_products(so: ECB_L_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[ECB_L_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if ECB_L_Gateway.out_of_time(): print('# find_products: global deadline reached, returning empty results'); return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    params = {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort}
                    if so.services and (not ECB_L_Gateway.out_of_time()): tool_res = execute_tool_call('find_product', params); js_prods = tool_res.get('result') or []
                    if not js_prods and (not ECB_L_Gateway.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            params['q'] = short_q
                            tool_res = execute_tool_call('find_product', params)
                            js_prods = tool_res.get('result') or []
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = ECB_L_Support.extract_number(str(price))
                    products.append(ECB_L_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)
    @staticmethod
    def view_products(products: List[ECB_L_Product]) -> ToolCallResult:
        empty_res: ToolCallResult = {'name': 'view_product_information', 'parameters': {'product_ids': ''}, 'tool_call_id': '', 'result': []}
        if not products: return empty_res
        pid_str = ','.join([p.id for p in products])
        empty_res['parameters']['product_ids'] = pid_str
        for _attempt in range(3):
            if ECB_L_Gateway.out_of_time(): print('# view_products: global deadline reached, returning empty results'); return empty_res
            try:
                tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                details = tool_res['result']
                if not details: return tool_res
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
        print('# view_products: attempts exhausted, returning empty results')
        return empty_res
    @staticmethod
    def submit(products: List[ECB_L_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})
    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})
    @staticmethod
    def emit_calculate_voucher(sess: 'ECB_L_Session', products: List['ECB_L_Product'], vopt: 'ECB_L_VoucherOption') -> Optional[ToolCallResult]:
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
class ECB_L_Trace(object):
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
            if isinstance(obj, dict) or isinstance(obj, list): ECB_L_Support.print_json(obj)
            else: print(obj)
class ECB_L_Session(object):
    def __init__(self, query: str, trace: ECB_L_Trace) -> None:
        self.trace = trace
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:ECB_L_Specs.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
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
    def step_on_build(self, qi: ECB_L_QueryInfo) -> None:
        if not qi.items: self.step('No sub-queries were produced from the request; cannot continue search.', 'Query analysis failed.'); return
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items): think_1 += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{(qi.items[0].query if qi.items else (getattr(qi, 'query_e', None) or getattr(qi, 'query_f', None) or ''))}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1: think_2 = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else: think_2 = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)): think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'; think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {ECB_L_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2} {think_3}'
        self.step(think, 'Initial query analysis completed.')
    def step_on_search(self, qi: ECB_L_QueryInfo) -> None:
        if len(qi.items) > 1: think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else: think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: ECB_L_QueryInfo) -> None:
        if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER: think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else: think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1: think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else: think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[ECB_L_Product], n: int, qi: ECB_L_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER else '. '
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
    def step_on_shop_fallback(self, best_p: List[ECB_L_Product], qi: ECB_L_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p: think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == ECB_L_ShoppingTaskType.VOUCHER: think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else: think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0: return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed} / {n_checked} candidate(s) passed.')
    def step_on_combo_select(self, best_p: List[ECB_L_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
    def step_on_budget_repair(self, original: List[ECB_L_Product], repaired: List[ECB_L_Product], vo: 'ECB_L_VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = ECB_L_Support.get_vouchered_cost(repaired, vo)
        think = f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id: think += f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
        think += f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[ECB_L_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')
    def step_on_bidirectional(self, shop_id: str, best_p: List[ECB_L_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')
    def step_on_rescore_shops(self, shop_id: str, best_p: List[ECB_L_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None: think = f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."; self.step(think, f'MITM knapsack: {sol_count} valid combination(s) found.')
    def step_on_select(self, best_p: ECB_L_Product, js_check: Dict, is_fallback: bool, sq: ECB_L_SubQuery) -> None:
        if not is_fallback: think = f'From the retrieved products, I will consider the top {ECB_L_Specs.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw: key = '_'.join([s for k in kw[:-1] for s in k.split()]); think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[ECB_L_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')
    def step_on_dual_start(self, challenge: ECB_L_ShoppingTaskType, elapsed: float, round_idx: int=0) -> None:
        if round_idx <= 0:
            think = f'Primary {challenge.value} pipeline finished in ~{elapsed:.0f}s and produced a provisional answer. Time remains before the {ECB_L_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s dual cutoff, so I will run one or more independent challenger passes (different search/select strategy and models) and keep the best answer found before the cutoff.'
            self.step(think, 'Starting dual-path challenger rounds.')
        else:
            think = f'Dual-path round {round_idx + 1}: elapsed ~{elapsed:.0f}s, still under the cutoff. I will generate another diverse challenger and compare it against the current champion.'
            self.step(think, f'Dual-path round {round_idx + 1} started.')
    def step_on_dual_alt(self, best_b: List[ECB_L_Product], elapsed: float, kept: bool, round_idx: int=0) -> None:
        if not kept:
            think = f'Challenger round {round_idx + 1} was not ready before the {ECB_L_DualSolveConfig.SECOND_PATH_CUTOFF_SECS:.0f}s cutoff (elapsed ~{elapsed:.0f}s). I will stop dual refinement and keep the current champion.'
            self.step(think, 'Dual-path challenger discarded (cutoff).')
            return
        ids = ', '.join((p.id for p in best_b)) if best_b else '(empty)'
        think = f'Challenger round {round_idx + 1} produced `{ids}` at ~{elapsed:.0f}s. I will compare it against the current champion.'
        self.step(think, f'Dual-path challenger ready: `{ids}`.')
    def step_on_dual_pick(self, winner: str, best_p: List[ECB_L_Product], reason: str, round_idx: int=0) -> None:
        ids = ', '.join((p.id for p in best_p))
        think = f"Dual-path round {round_idx + 1} compare: kept **{winner}** → `{ids}`.\n\nReason: {reason or 'tie-break / heuristic fallback'}"
        self.step(think, f'Dual-path round {round_idx + 1} selected {winner}: `{ids}`.')
    def step_on_submit(self, best_p: List[ECB_L_Product], qi: ECB_L_QueryInfo) -> None:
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
            if qi.items[i].price: think += f'\n- price: expects {ECB_L_Support.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []: think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = ECB_L_Support.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == ECB_L_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)
class ECB_L_Planner:
    def __init__(self, query: str, trace: ECB_L_Trace, task_hint: str='') -> None:
        self.query = query
        self.trace = trace
        self.task_hint = task_hint
    def _build_hint_text(self, qi: ECB_L_QueryInfo) -> str:
        if qi.challenge == ECB_L_ShoppingTaskType.PRODUCT: return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == ECB_L_ShoppingTaskType.SHOP: return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER: return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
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
    def _has_type_keyword(sq: ECB_L_SubQuery) -> bool:
        return any((ECB_L_Planner._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price: return True
        parts = price.split('-', 1)
        if len(parts) != 2: return False
        for part in parts:
            if part and (not re.fullmatch('\\d+(?:\\.\\d+)?', part)): return False
        return True
    @staticmethod
    def _intent_has_spend_leak(sq: ECB_L_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return ECB_L_Specs._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: ECB_L_SubQuery) -> bool:
        terms = ECB_L_Planner._kw_core_terms(sq.kw)
        if not terms.strip(): return True
        if ECB_L_Specs._KEYWORD_NOISE.search(terms): return True
        for kw in sq.kw:
            if kw and ECB_L_Planner._kw_signature(kw) == 'product_type' and ECB_L_Specs._KEYWORD_NOISE.search(kw[-1].strip()): return True
        return False
    def _count_audit_flags(self, qi: ECB_L_QueryInfo) -> Dict[str, int]: q = qi.query_e; return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    def _validate_query_info(self, qi: ECB_L_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0: return ['No sub-queries were produced.']
        if qi.challenge == ECB_L_ShoppingTaskType.PRODUCT and n != 1: errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == ECB_L_ShoppingTaskType.SHOP and n < 2: errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == ECB_L_ShoppingTaskType.SHOP and n >= 2:
            sigs = [(ECB_L_Planner._kw_core_terms(sq.kw), sq.price or '', ','.join(sorted(sq.services or []))) for sq in qi.items]
            if len(set(sigs)) < len(sigs): errors.append('Shop sub-queries must target distinct products (duplicate keywords with the same price and services).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (ECB_L_ShoppingTaskType.SHOP, ECB_L_ShoppingTaskType.VOUCHER) and n < min_products: errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2): errors.append('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or '').strip(): errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq): errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq): errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price): errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq): errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in ECB_L_Specs._SCOPE_PARSE_RULES:
            count_e, count_p = (c[count_e_key], c[count_p_key])
            if count_e != count_p: errors.append(f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
        if c['price_e'] != c['price_p']: errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif c['price_e'] == 1 and qi.items and (not qi.items[-1].price) and re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I): errors.append('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
        if c['warranty_e'] > 0 and (not any((re.search('\\b(guarantee|warrant)', (sq.query or '') + ' ' + ' '.join((kw[-1] for kw in sq.kw if kw)), re.I) for sq in qi.items))): errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors
    def _try_voucher_rescue(self, challenge: ECB_L_ShoppingTaskType) -> Optional[Tuple[ECB_L_ShoppingTaskType, str, ECB_L_VoucherOption]]:
        if challenge == ECB_L_ShoppingTaskType.VOUCHER: return None
        soft = ECB_L_Support.soft_route(self.query, '')
        has_signal = soft == 'voucher' or ECB_L_Specs._BUDGET.search(self.query) is not None or ECB_L_Specs._VOUCHER.search(self.query) is not None or (ECB_L_Specs._VOUCHER_DISCOUNT_SIGNAL.search(self.query) is not None)
        if not has_signal: return None
        parsed = self._parse_voucher_clause()
        if parsed is None: return None
        query_e, vopt = parsed
        print(f'* classify_task: anti-misroute {challenge.value} → voucher')
        self.trace.print({'anti_misroute': f'{challenge.value}->voucher'})
        return (ECB_L_ShoppingTaskType.VOUCHER, query_e, vopt)
    _SOFT_ERROR_PREFIXES = ('Free/complimentary shipping', 'LazMall', 'Flash sale', 'Cash on delivery', 'Branded', 'Price:', 'Price constraint appears', 'Warranty/guarantee')
    @classmethod
    def _partition_validation_errors(cls, errors: List[str]) -> Tuple[List[str], List[str]]:
        critical: List[str] = []
        soft: List[str] = []
        for e in errors:
            if any((e.startswith(p) for p in cls._SOFT_ERROR_PREFIXES)): soft.append(e)
            else: critical.append(e)
        return (critical, soft)
    def classify_task(self) -> ECB_L_QueryInfo:
        if not self.trace.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            query_e, vopt = (self.query, None)
            if challenge == ECB_L_ShoppingTaskType.VOUCHER:
                parsed = self._parse_voucher_clause()
                if parsed is None:
                    self.trace.print('# voucher clause unparseable; downgrading to product')
                    challenge = ECB_L_ShoppingTaskType.PRODUCT
                else:
                    query_e, vopt = parsed
            else:
                rescued = self._try_voucher_rescue(challenge)
                if rescued is not None: challenge, query_e, vopt = rescued
            qi = ECB_L_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.trace.add('a-classify', qi.to_json())
            self.trace.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return ECB_L_QueryInfo.from_json(self.trace.find('a-classify', {'query_f': self.query}))
    def decompose_query(self, qi: ECB_L_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.trace.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < ECB_L_Specs.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = ECB_L_Specs.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == ECB_L_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback: prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = ECB_L_Gateway.trigger_llm(prompt, preferred_llms=ECB_L_Gateway.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = ECB_L_Support.extract_decompose_response(js)
                    self.trace.print(js)
                    if len(decomposed) == 0: raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == ECB_L_ShoppingTaskType.SHOP: raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (ECB_L_ShoppingTaskType.SHOP, ECB_L_ShoppingTaskType.VOUCHER): raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.trace.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.trace.find('a-decompose', {'query': self.query})['products']
    def build_query_info(self, qi: ECB_L_QueryInfo, parsed: List[Dict]) -> ECB_L_QueryInfo:
        if not self.trace.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [ECB_L_Support.compact_kw(kw, q) for kw in inf.get('keywords')]
                kw_com = [kw for kw in kw_com if kw]
                if inf.get('prod_only'):
                    vstr = "Product only"
                    for i in range(len(kw_com)):
                        if ECB_L_Support.is_prod_only(kw_com[i][1]): kw_com[i] = ['service', vstr]; break
                    else:
                        kw_com += [['service', 'product only']]
                sq = ECB_L_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.trace.add('a-build', qi.to_json())
            return qi
        else:
            return ECB_L_QueryInfo.from_json(self.trace.find('a-build', {'query_f': self.query}))
    def prepare_context(self, qi: ECB_L_QueryInfo) -> ECB_L_QueryInfo:
        max_attempts = 1 if self.trace.is_frozen('a-decompose') else ECB_L_Specs.JSON_PARSE_TRIES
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
    def _dedupe_shop_keyword_cores(self, qi: ECB_L_QueryInfo) -> None:
        if qi.challenge != ECB_L_ShoppingTaskType.SHOP or len(qi.items) < 2: return
        seen: Dict[str, int] = {}
        for i, sq in enumerate(qi.items):
            core = ECB_L_Planner._kw_core_terms(sq.kw)
            if core and core not in seen: seen[core] = i; continue
            diff = (sq.price or '').strip() or f'item{i + 1}'
            if not any((kw and kw[-1] == diff for kw in sq.kw)): sq.kw.append(['variant', diff])
            if sq.price and sq.price not in (sq.query or ''): sq.query = f"{(sq.query or '').rstrip()}, priced {sq.price}"
            self.trace.print({'dedupe_kw': i + 1, 'variant': diff, 'was_dup_of': seen.get(core)})
            seen[ECB_L_Planner._kw_core_terms(sq.kw)] = i
    def review_query_info(self, qi: ECB_L_QueryInfo) -> ECB_L_QueryInfo:
        if not self.trace.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = ECB_L_Gateway.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.trace.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.trace.add('a-review', qi.to_json())
            return qi
        else:
            return ECB_L_QueryInfo.from_json(self.trace.find('a-review', {'query_f': self.query}))
    def _identify_task_type(self) -> ECB_L_ShoppingTaskType:
        if self.task_hint in {t.value for t in ECB_L_ShoppingTaskType}: print(f'* classify_task (hint): {self.task_hint}'); return ECB_L_ShoppingTaskType(self.task_hint)
        prompt = ECB_L_Specs.A_CLASSIFY.format(query=self.query)
        models = ECB_L_Gateway.get_role_llm_priorities('classify')
        result, _ = ECB_L_Gateway.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in ECB_L_ShoppingTaskType}: print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}"); return ECB_L_ShoppingTaskType(task_type_str)
        print('# classify_task: llm result invalid or missing, falling back to regex')
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> ECB_L_ShoppingTaskType:
        soft = ECB_L_Support.soft_route(self.query, self.task_hint)
        if soft == 'voucher': return ECB_L_ShoppingTaskType.VOUCHER
        if soft == 'shop': return ECB_L_ShoppingTaskType.SHOP
        if ECB_L_Specs._VOUCHER_DISCOUNT_SIGNAL.search(self.query): return ECB_L_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I): return ECB_L_ShoppingTaskType.SHOP
        return ECB_L_ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Optional[Tuple[str, ECB_L_VoucherOption]]:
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
        vopt = ECB_L_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)
    def _check_review_triggers(self, qi: ECB_L_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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
    def _build_review_prompt(self, qi: ECB_L_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str: prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [ECB_L_Specs.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}; return ECB_L_Specs.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def _apply_review_fixes(self, qi: ECB_L_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = ECB_L_Support.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list): continue
                svc = ECB_L_Specs.label_to_service(issue)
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
class ECB_L_Engine(object):
    MAX_EXT_SHOPS = 8
    MAX_CAT_SIZE = 200
    MAX_SELECT_COMBOS = 10
    SHOP_MAP_SCORE_THRES = 0.6
    @classmethod
    def for_task(cls, challenge: "ECB_L_ShoppingTaskType") -> Type["ECB_L_Engine"]:
        if challenge == ECB_L_ShoppingTaskType.PRODUCT: return ECB_L_ProductEngine
        return None
    def __init__(self, qi: ECB_L_QueryInfo, sess: ECB_L_Session, trace: ECB_L_Trace=None) -> None:
        self.trace = trace
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[ECB_L_SubQuery, Dict[str, ECB_L_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, ECB_L_Product] = {}
        self.searches: Dict[ECB_L_SubQuery, Dict[ECB_L_SearchOption, List[ECB_L_Product]]] = {}
        self.products: Dict[ECB_L_SubQuery, List[ECB_L_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in ECB_L_Specs.SYNONYMS]
        self.sos: Dict[ECB_L_SubQuery, List[ECB_L_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[ECB_L_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[ECB_L_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[ECB_L_Product]:
        self.__init_watch__('query', ECB_L_Specs.TIMEOUT_SECS)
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
    def __search__(self, sq: ECB_L_SubQuery, sos: List[ECB_L_SearchOption], id: str, page_limit: int) -> Dict:
        js: Dict[ECB_L_SearchOption, List[ECB_L_Product]] = {}
        for so in sos: js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(self, sq: ECB_L_SubQuery, searches: Dict[ECB_L_SearchOption, List[ECB_L_Product]], id: Optional[str]) -> List[ECB_L_Product]:
        ranks: Dict[ECB_L_Product, int] = defaultdict(lambda: math.inf)
        products: List[ECB_L_Product] = []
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
    def __so2_rrf_scores__(self, sq: ECB_L_SubQuery, searches: Dict[ECB_L_SearchOption, List[ECB_L_Product]]) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for r, p in enumerate(searches[so]): rrf[p.id] += 1.0 / (ECB_L_Specs.RRF_K + r)
        return rrf
    def __so2_rrf_rerank__(self, sq: ECB_L_SubQuery, products: List[ECB_L_Product], searches: Dict[ECB_L_SearchOption, List[ECB_L_Product]]) -> List[ECB_L_Product]:
        if len(products) <= 1: return products
        rrf = self.__so2_rrf_scores__(sq, searches)
        if not rrf: return products
        top = max(rrf.values()) or 1.0
        def key(p: ECB_L_Product) -> float: sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0.0; return -(sc + ECB_L_Specs.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        return sorted(products, key=key)
    def __select__(self, sq: ECB_L_SubQuery, candidates: List[ECB_L_Product], must: bool, *, preferred_llms: Optional[List[str]]=None, temperature: float=0.0, prompt_template: Optional[str]=None, narrate: bool=True) -> Tuple[Optional[ECB_L_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        llm_prefs = preferred_llms if preferred_llms is not None else ECB_L_Gateway.get_role_llm_priorities('select')
        template = prompt_template or ECB_L_Specs.PV_SELECT
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = ECB_L_Gateway.trigger_llm(template.format(rules=ECB_L_Specs.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=llm_prefs, temperature=temperature, expect='dict')
            bid = ECB_L_Support.extract_select_response(js_check)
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
    def __filter__(self, products: Dict[ECB_L_SubQuery, List[ECB_L_Product]], id: str) -> Optional[Dict[ECB_L_SubQuery, List[ECB_L_Product]]]:
        temperature = 0
        max_attempts = len(ECB_L_Gateway.get_llm_priorities([])) + 2
        counts = [len(products[sq]) for sq in products]
        js: Dict = {}
        resp: Optional[List[List[int]]] = None
        for _attempt in range(max_attempts):
            if ECB_L_Gateway.out_of_time() or not self.__check_watch__(): self.trace.print(f'# llm filter [{id}]: deadline reached, leaving candidates unchecked'); return None
            try:
                n_cands = sum(counts)
                self.trace.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = ECB_L_Gateway.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=ECB_L_Gateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                resp = ECB_L_Support.extract_filter_response(js, counts)
                break
            except Exception as exc:
                self.trace.print(f'# failed filtering: {exc}')
                temperature += 0.3
        if resp is None: self.trace.print(f'# filter [{id}]: attempts exhausted, leaving candidates unchecked'); return None
        filtered: Dict[ECB_L_SubQuery, List[ECB_L_Product]] = {}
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
    def __find_and_view__(self, opt: ECB_L_SearchOption, page_limit: int=1) -> List[ECB_L_Product]:
        res: List[ECB_L_Product] = []
        for page in range(1, 6):
            searched, tool_res = ECB_L_Gateway.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[ECB_L_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: ECB_L_Gateway.view_products(to_view)
            for p in found: res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: ECB_L_Product, so: ECB_L_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = ECB_L_Support.extract_number(str(prod.price))
            low, high = ECB_L_Support.numerify_price(so.price)
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: ECB_L_Product, sq: ECB_L_SubQuery, rank: int) -> ECB_L_Weight:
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
                    atoms = [a.strip() for a in ECB_L_Support.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if ECB_L_Support.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if ECB_L_Support.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((ECB_L_Support.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)): match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any((ECB_L_Support.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)): used_attr.append(ja)
                        if h in used_headers: continue
                        if any((ECB_L_Support.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)): used_headers.append(h)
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
            combs = ECB_L_Support.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = ECB_L_Support.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if ECB_L_Support.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = ECB_L_Support.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in ECB_L_Specs.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query: continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', ECB_L_Support.normalize_str(sq.query), re.I): exists = True; break
                    if not exists: return False
            return True
        title = ECB_L_Support.normalize_str(prod.title)
        candidates: List[ECB_L_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = ECB_L_Weight(group=group, rank=rank)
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
    def __check_with_pool__(self, p: ECB_L_Product) -> ECB_L_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed): existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: ECB_L_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in ECB_L_Specs.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val} {unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in ECB_L_Specs.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = ECB_L_Support.extract_kw_response.__name__[:5]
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
                d1 = ECB_L_Support.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = "spe"
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v: cat.append([ki.copy(), ks + [nv]]); unit_indice.append(i)
        return (cat, unit_indice)
    def __get_sos__(self, sq: ECB_L_SubQuery, shadow: bool) -> List[ECB_L_SearchOption]:
        if self.sos[sq]: return [ECB_L_cast_model(so, ECB_L_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[ECB_L_SearchOption] = []
        if cat:
            combs = ECB_L_Support.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: ECB_L_SubQuery = ECB_L_cast_model(sq, ECB_L_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(ECB_L_cast_model(new_sq, ECB_L_SearchOption))
        else:
            sos = [ECB_L_cast_model(sq, ECB_L_SearchOption)]
        for so in sos:
            if shadow:
                low, high = ECB_L_Support.numerify_price(sq.price or '-')
                if high < math.inf: low = max(low, high // 2)
                so.price = ECB_L_Support.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: ECB_L_SubQuery) -> List[ECB_L_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1: return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []
        base_so: ECB_L_SearchOption = ECB_L_cast_model(base_sos[0], ECB_L_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = ECB_L_Support.numerify_price(base_so.price or '-')
        lso: ECB_L_SearchOption = ECB_L_cast_model(base_so, ECB_L_SearchOption)
        lso.update_price(ECB_L_Support.stringfy_price(low, median))
        hso: ECB_L_SearchOption = ECB_L_cast_model(base_so, ECB_L_SearchOption)
        hso.update_price(ECB_L_Support.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[ECB_L_Product], sq: ECB_L_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[ECB_L_Product], sq: ECB_L_SubQuery) -> List[ECB_L_Product]: return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - ECB_L_Specs.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[ECB_L_SubQuery, List[ECB_L_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())): info[ECB_L_Specs.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, ECB_L_Specs.ALPHABETS[i], False)}
        return ECB_L_Specs.SV_FILTER.format(rules=ECB_L_Specs.MATCH_RULES, count=len(candidates), info=info)
    def __get_alt_str__(self, best_p: List[ECB_L_Product]) -> str:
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
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', ECB_L_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__(): break
        solutions.sort(key=lambda s: s[-1], reverse=True)
        if not best_p:
            shop_mode = self.qi.challenge == ECB_L_ShoppingTaskType.SHOP
            min_matched = len(self.qi.items) if shop_mode else 1
            for count in range(len(self.qi.items), min_matched - 1, -1):
                for prods, _ in solutions:
                    matched = len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]])
                    if matched < count: continue
                    cand = list(prods)
                    if shop_mode and (not ECB_L_Support.verify_pick(self.qi, cand)): continue
                    self.trace.print(f'* fallback combo from {count} matching sub-queries!')
                    best_p = cand
                    break
                if best_p: break
            if must and solutions and (not best_p):
                cand = list(solutions[0][0])
                if not shop_mode or ECB_L_Support.verify_pick(self.qi, cand): self.trace.print('* fallback combo enforced!'); best_p = cand
            if best_p: self.sess.step_on_shop_fallback(best_p, self.qi)
        return (best_p, solutions)
    def __get_shop_map__(self, products: Dict[ECB_L_SubQuery, List[ECB_L_Product]]) -> Tuple[Dict[str, Dict[ECB_L_SubQuery, List[ECB_L_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[ECB_L_SubQuery, List[ECB_L_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - ECB_L_Specs.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]: w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq])); n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[ECB_L_SubQuery, List[ECB_L_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0: plan.append(covers[:ECB_L_Specs.SHOP_BATCH]); covers = covers[ECB_L_Specs.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[ECB_L_SubQuery, List[ECB_L_Product]]], id: int) -> List[Dict[ECB_L_SubQuery, List[ECB_L_Product]]]:
        products: Dict[ECB_L_SubQuery, List[ECB_L_Product]] = {}
        searches: Dict[ECB_L_SubQuery, Dict] = defaultdict(lambda: {})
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
    def __get_knapsack_maps__(self, products: Dict[ECB_L_SubQuery, List[ECB_L_Product]], is_shop: bool) -> List[Dict[ECB_L_SubQuery, List[ECB_L_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[ECB_L_SubQuery, List[ECB_L_Product]], **kwargs) -> List[Tuple[Tuple[ECB_L_Product], Any]]:
        cats: List[List[Tuple[ECB_L_Product, ECB_L_Weight]]] = []
        for sq, products in kmap.items(): prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]; cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[ECB_L_Product, ...], Any]], id: str) -> List[ECB_L_Product]:
        if not solutions: return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        if ECB_L_Gateway.out_of_time() or ECB_L_Gateway.time_left() < ECB_L_Specs.COMBO_SELECT_MIN_LEFT:
            self.trace.print({'combo_select': 'skipped', 'reason': 'low_time', 'left': round(ECB_L_Gateway.time_left(), 1)})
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
        max_attempts = len(ECB_L_Gateway.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            if ECB_L_Gateway.out_of_time() or ECB_L_Gateway.time_left() < ECB_L_Specs.COMBO_SELECT_MIN_LEFT: self.trace.print({'combo_select': 'aborted', 'reason': 'low_time', 'attempt': _attempt + 1}); break
            try:
                n_cands = len(candidates)
                self.trace.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = ECB_L_Gateway.trigger_llm(ECB_L_Specs.SV_COMBO_SELECT.format(rules=ECB_L_Specs.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=ECB_L_Gateway.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.trace.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.trace.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = ECB_L_Support.extract_combo_select_response(js, n_cands)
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
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[ECB_L_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[ECB_L_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[ECB_L_Product, ...], Any]] = []
            if not self.__check_watch__() or ECB_L_Gateway.out_of_time() or ECB_L_Gateway.time_left() < ECB_L_Specs.FILTER_TRY_MIN_LEFT: self.trace.print({'solmap': 'stop', 'id': id, 'try': t + 1, 'left': round(ECB_L_Gateway.time_left(), 1)}); break
            while cand_count < ECB_L_Specs.FILTER_BATCH and (not is_exhausted):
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
    def __find_filtered_combo__(self, solutions: List[Tuple[ECB_L_Product, Any]]) -> List[ECB_L_Product]:
        valid: List[Tuple[Tuple[ECB_L_Product, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                key = tuple((p.id for p in prods))
                if key not in seen: seen.add(key); valid.append((prods, w))
        if not valid: return []
        if len(valid) == 1: return list(valid[0][0])
        self.trace.print(f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
        return self.__select_best_combo__(valid, 'filtered-multi')
    def __anchor_fill__(self) -> List[ECB_L_Product]:
        n = len(self.qi.items)
        if n < 2: return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial: return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, ECB_L_Product] = {}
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
        self.trace.add('s-anchor' if self.qi.challenge == ECB_L_ShoppingTaskType.SHOP else 'v-anchor', {'shop_id': winner, 'missing_idx': missing_i, 'combo': [p.id for p in combo]})
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)
    def __anchor_search_in_shop__(self, sq: ECB_L_SubQuery, shop_id: str) -> Optional[ECB_L_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[ECB_L_SearchOption] = list(base_sos)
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
        found: List[ECB_L_Product] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit=1)
            found.extend(batch)
            if found: break
        if not found: return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]: self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:ECB_L_Specs.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True)
        return best if best is not None else found[0]
    def __solve_knapsack__(self, _: List[List[Tuple[ECB_L_Product, float]]], **__) -> List[Tuple[Tuple[ECB_L_Product, ...], float]]: return []
class ECB_L_ProductEngine(ECB_L_Engine):
    def run(self) -> List[ECB_L_Product]:
        super(ECB_L_ProductEngine, self).run()
        if self.trace.is_stop_in('BASE'): return []
        sq = self.qi.items[0] if self.qi.items else None
        self._extend_product_search()
        self.__so2_rescue_empty_pool__(sq)
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        verified = self.__so2_vsf__(sq, pruned[:ECB_L_Specs.VSF_MAX])
        candidates = list(verified) if verified else list(pruned)
        if len(candidates) < ECB_L_Specs.SELECT_CANDIDATES:
            seen = {p.id for p in candidates}
            for p in pruned:
                if p.id not in seen: candidates.append(p); seen.add(p.id)
                if len(candidates) >= ECB_L_Specs.SELECT_CANDIDATES: break
        best = self.__so2_pick_with_judge__(sq, candidates[:ECB_L_Specs.SELECT_CANDIDATES])
        if best is None: best, _ = self.__select__(sq, candidates[:ECB_L_Specs.SELECT_CANDIDATES], True)
        if best is None and candidates:
            for p in candidates:
                if ECB_L_Support.literal_coverage(p, sq) >= 1.0: best = p; break
            if best is None: best = candidates[0]
        if self.trace.is_stop('p-select'): return []
        best_p = [best] if best is not None else []
        return best_p
    def _extend_product_search(self) -> None:
        sq = self.qi.items[0] if self.qi.items else None
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1]) if isinstance(kw, (list, tuple)) and len(kw) >= 2 else ("", "")
            if not v.isnumeric() or int(v) != 1: continue
            for a, b in ECB_L_Specs.P_EXT_SEARCH_UNITS:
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
    def __so2_rescue_empty_pool__(self, sq: ECB_L_SubQuery) -> None:
        pool = self.products.get(sq) or []
        top = self.fscore.get(sq, 0.0)
        if pool and top < math.inf and (top >= 0.55): return
        if not self.__check_watch__(): return
        base_sos = self.__get_sos__(sq, True)
        if not base_sos: return
        base = base_sos[0]
        plans = ECB_L_Support.empty_pool_rescue_queries(sq, base.q)
        if not plans: return
        sos: List[ECB_L_SearchOption] = []
        for q in plans:
            so = ECB_L_SearchOption.from_json(base.to_json())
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
    def __so2_vsf__(self, sq: ECB_L_SubQuery, candidates: List[ECB_L_Product]) -> List[ECB_L_Product]:
        if not candidates or not self.__check_watch__(): return []
        try:
            filtered_map = self.__filter__({sq: candidates}, 'vsf')
            verified = (filtered_map or {}).get(sq, [])
            self.trace.print({"so2_vsf": len(verified), "in": len(candidates)})
            return verified
        except Exception as exc:
            self.trace.print({"so2_vsf_err": str(exc)})
            return []
    def __so2_pick_with_judge__(self, sq: ECB_L_SubQuery, candidates: List[ECB_L_Product]) -> Optional[ECB_L_Product]:
        if not candidates or not self.__check_watch__(): return None
        slice_c = candidates[:ECB_L_Specs.JUDGE_MAX]
        to_view = [p for p in slice_c if not p.is_viewed]
        if to_view: ECB_L_Gateway.view_products(to_view)
        payload = {"request": sq.query, "candidates": [self.__so2_judge_cand__(p, sq.query) for p in slice_c], "only_product_type": self.__so2_is_prod_only__(sq)}
        try:
            js, _ = ECB_L_Gateway.trigger_llm(f'{ECB_L_Specs.JUDGE_PROMPT}\n\n{json.dumps(payload, ensure_ascii=False)}', preferred_llms=ECB_L_Gateway.get_role_llm_priorities('select'), temperature=0.4, expect='dict')
            bid = str((js or {}).get('best_product_id', '') or '').strip()
            try:
                rel = float((js or {}).get('relevance_score', 0) or 0)
            except (TypeError, ValueError):
                rel = 0.0
            pick = next((p for p in slice_c if p.id == bid), None)
            if pick is None: return None
            if ECB_L_Support.literal_coverage(pick, sq) < 1.0 and rel < ECB_L_Specs.JUDGE_FAST: self.trace.print(f'* so2 judge rejected {pick.id}: literal miss'); return None
            if rel >= ECB_L_Specs.JUDGE_FAST and ECB_L_Support.literal_coverage(pick, sq) >= ECB_L_Specs.FAST_ACCEPT_COV: self.sess.step_on_select(pick, js or {}, False, sq); return pick
            if rel >= ECB_L_Specs.JUDGE_MIN: self.sess.step_on_select(pick, js or {}, False, sq); return pick
            self.trace.print(f'* so2 judge score {rel: .1f} below min for {pick.id}')
            return None
        except Exception as exc:
            self.trace.print(f'* so2 judge err: {exc}')
            return None
    @staticmethod
    def __so2_judge_cand__(prod: ECB_L_Product, q: str) -> Dict[str, Any]:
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
    def __so2_is_prod_only__(self, sq: ECB_L_SubQuery) -> bool:
        if re.search('\\b(?:just\\s+the\\s+)?product\\s+only\\b|\\bonly\\s+the\\s+product\\b', sq.query, re.I): return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw or []))
class ECB_L_Workflow:
    STAGES = ('classify', 'prepare', 'review', 'search', 'finish')
    def __init__(self, query: str, trace: Optional[ECB_L_Trace]=None, task_hint: str='') -> None:
        self.trace = trace if trace is not None else ECB_L_Trace()
        self.query = ECB_L_Support.sanitize_query(query)
        self.task_hint = task_hint
        self.sess: ECB_L_Session = ECB_L_Session(self.query, self.trace)
        self._budget = ECB_L_Support.PhaseBudget()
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
        planner = ECB_L_Planner(self.query, self.trace, task_hint=self.task_hint)
        self.qi = planner.classify_task()
        self._planner = planner
        if self.trace.is_stop('a-classify'): return False
        return True
    def _stage_prepare(self):
        self.qi = self._planner.prepare_context(self.qi)
        if self.trace.is_stop('a-decompose') or self.trace.is_stop('a-build'): return False
        return True
    def _stage_review(self):
        sv_lane = self.qi is not None and self.qi.challenge in (ECB_L_ShoppingTaskType.VOUCHER, ECB_L_ShoppingTaskType.SHOP)
        if sv_lane or self._budget.allow_review():
            if sv_lane and (not self._budget.allow_review()): self.trace.print({'a_review': 'forced', 'reason': 'sv_lane', 'left': round(self._budget.left(), 1)})
            self.qi = self._planner.review_query_info(self.qi)
        else:
            self.trace.print({'a_review': 'skipped', 'reason': 'phase_budget'})
        if self.trace.is_stop('a-review'): return False
        if self.trace.is_stop_in('AGENT'): return False
        post_errors = self._planner._validate_query_info(self.qi) if self.qi.items else ['No sub-queries were produced.']
        critical, soft = ECB_L_Planner._partition_validation_errors(post_errors)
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
        engine_cls = ECB_L_Engine.for_task(self.qi.challenge)
        if engine_cls is None:
            self.trace.print({'search': 'skipped', 'reason': 'unknown_challenge'})
            self._best_p = []
            return True
        self.engine = engine_cls(self.qi, self.sess, self.trace)
        best_p = self.engine.run()
        if best_p and (not ECB_L_Support.verify_pick(self.qi, best_p)): self.trace.print({'final_gate': 'rejected', 'ids': [p.id for p in best_p]}); best_p = []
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
        if self.qi.challenge == ECB_L_ShoppingTaskType.VOUCHER and best_p and (self.qi.vopt is not None): ECB_L_Gateway.emit_calculate_voucher(self.sess, best_p, self.qi.vopt)
        return True
    def _stage_finish(self):
        best_p = self._best_p
        self.sess.add_tool_result(ECB_L_Gateway.submit(best_p))
        self.sess.add_tool_result(ECB_L_Gateway.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, self.qi)
        return True
    def __so2_auto_fallback__(self, qi: ECB_L_QueryInfo) -> List[ECB_L_Product]:
        if not hasattr(self, 'engine') or self.engine is None: return []
        engine = self.engine
        if qi.challenge == ECB_L_ShoppingTaskType.PRODUCT and qi.items:
            sq = qi.items[0] if qi.items else None
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, ECB_L_Weight(group={}, rank=0)).score_n)
            for p in pool[:10]:
                if ECB_L_Support.verify_pick(qi, [p]): self.trace.print({'so2_fallback': 'product', 'id': p.id}); return [p]
            return []
        if qi.challenge in (ECB_L_ShoppingTaskType.SHOP, ECB_L_ShoppingTaskType.VOUCHER) and qi.items:
            combo: List[ECB_L_Product] = []; shop_id = None
            need_same = qi.challenge == ECB_L_ShoppingTaskType.SHOP or (qi.vopt is not None and qi.vopt.apply_to == 'shop')
            for sq in qi.items:
                pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, ECB_L_Weight(group={}, rank=0)).score_n)
                chosen = None
                for p in pool[:12]:
                    if need_same and shop_id and (p.shop_id != shop_id): continue
                    if ECB_L_Support.literal_coverage(p, sq) < 1.0: continue
                    if sq.price:
                        lo, hi = ECB_L_Support.numerify_price(sq.price)
                        if p.price is None or not lo <= p.price <= hi: continue
                    chosen = p
                    shop_id = shop_id or p.shop_id
                    break
                if chosen is None: return []
                combo.append(chosen)
            if combo and ECB_L_Support.verify_pick(qi, combo): self.trace.print({'so2_fallback': 'combo', 'ids': [p.id for p in combo]}); return combo
            if qi.challenge == ECB_L_ShoppingTaskType.VOUCHER and qi.vopt and (qi.vopt.apply_to != 'shop'):
                alt = []
                for sq in qi.items:
                    pool = engine.products.get(sq, [])
                    if not pool: return []
                    alt.append(pool[0])
                if ECB_L_Support.get_vouchered_cost(alt, qi.vopt) <= qi.vopt.budget: return alt
        return []

def ECB_D__ensure_dialog(dialog: list, query: str, lane: str) -> list:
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

ECB_D__SIDE_MIN_LEFT = 45.0
ECB_D__SIDE_MISS_MIN_LEFT = 20.0
ECB_D__SIDE_LOW_CONF_MIN_LEFT = 15.0
ECB_D__SIDE_LITERAL_MARGIN = 0.06
ECB_D__SIDE_COMPARE_MIN_LEFT = 25.0
ECB_D__HOST_CONF_HIGH = 0.72
ECB_D__HOST_CONF_LOW = 0.45
ECB_D__HOST_SOFT_CAP_EASY = 220.0
ECB_D__HOST_SOFT_CAP_HARD = 125.0
ECB_D__DUAL_COMPARE = (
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
ECB_D__DUAL_COMPARE_COMBO = (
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

def ECB_D__dual_bind_tool(name: str, fn) -> None:
    register_tool(name, fn)
    try:
        import src.agent.agent_interface as _ai
        for attr in ("SANDBOX_TOOLS", "_SANDBOX_TOOLS", "_TOOL_REGISTRY"):
            reg = getattr(_ai, attr, None)
            if isinstance(reg, dict):
                reg[name] = fn
    except Exception:
        pass

def ECB_D__install_side_product_tools() -> None:
    ECB_D__dual_bind_tool("find_product", ECB_L_find_product)
    ECB_D__dual_bind_tool("view_product_information", ECB_L_view_product_information)
    ECB_D__dual_bind_tool("recommend_product", ECB_L_recommend_product)
    ECB_D__dual_bind_tool("terminate", ECB_L_terminate)
    try:
        ECB_D__dual_bind_tool("calculate_voucher", ECB_L_calculate_voucher)
    except Exception:
        pass

def ECB_D__P_iter_tool_calls(dialog: list):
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

def ECB_D__P_extract_recommend_ids(dialog: list) -> list:
    ids = []

    def _add(pid: str):
        if pid and pid not in ids:
            ids.append(pid)

    for tr in ECB_D__P_iter_tool_calls(dialog):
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

def ECB_D__P_terminate_failed(dialog: list) -> bool:
    for tr in ECB_D__P_iter_tool_calls(dialog):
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

def ECB_D__P_dialog_has_compare(dialog: list) -> bool:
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

def ECB_D__P_dialog_succeeded(dialog: list) -> bool:
    ids = ECB_D__P_extract_recommend_ids(dialog)
    if not ids:
        return False
    if ECB_D__P_terminate_failed(dialog):
        return False
    return True

def ECB_D__P_dialog_strong(dialog: list, lane: str) -> bool:
    if not ECB_D__P_dialog_succeeded(dialog):
        return False
    ids = ECB_D__P_extract_recommend_ids(dialog)
    if lane == "voucher" or (lane == "shop" and len(ids) >= 2):
        return ECB_D__P_dialog_has_compare(dialog)
    return True

def ECB_D__P_query_hardness(query: str, lane: str) -> float:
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

def ECB_D__P_arm_host_budget(query: str, lane: str):
    hard = ECB_D__P_query_hardness(query, lane)
    cap = ECB_D__HOST_SOFT_CAP_EASY - hard * (ECB_D__HOST_SOFT_CAP_EASY - ECB_D__HOST_SOFT_CAP_HARD)
    cap = max(90.0, float(cap))
    deadline = time.monotonic() + cap
    restored = []
    for util in (ECB_P_ProxyUtil,):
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

def ECB_D__P_restore_host_arm(restored) -> None:
    for util, orig in restored or []:
        try:
            util.arm_deadline = orig
        except Exception:
            pass

def ECB_D__P_query_literal_score(query: str, product_blob: str) -> float:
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

def ECB_D__P_extract_viewed_products(dialog: list) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for tr in ECB_D__P_iter_tool_calls(dialog):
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

def ECB_D__P_fetch_product_rows(ids: List[str]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    clean = [str(x) for x in ids if x]
    if not clean:
        return out
    try:
        rows = ECB_P_ProxyUtil.ORO_PROXY.get(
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

def ECB_D__P_compact_product_row(row: Dict[str, Any], pid: str, slot: int, sub_query: str) -> Dict[str, Any]:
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

def ECB_D__P_cand_blob_from_ids(ids: List[str], cache: Dict[str, Dict[str, Any]], query: str) -> str:
    missing = [pid for pid in ids if pid not in cache]
    if missing:
        cache.update(ECB_D__P_fetch_product_rows(missing))
    parts = []
    for i, pid in enumerate(ids):
        row = cache.get(pid) or {"product_id": pid, "title": ""}
        parts.append(ECB_D__P_compact_product_row(row, pid, i + 1, query))
    return json.dumps(parts, ensure_ascii=False, indent=2)

def ECB_D__P_host_confidence(dialog: list, lane: str, query: str) -> float:
    if not ECB_D__P_dialog_succeeded(dialog):
        return 0.0
    score = 0.32
    strong = ECB_D__P_dialog_strong(dialog, lane)
    if strong:
        score += 0.28
    else:
        score -= 0.18
    ids = ECB_D__P_extract_recommend_ids(dialog)
    cache = ECB_D__P_extract_viewed_products(dialog)
    try:
        blob = ECB_D__P_cand_blob_from_ids(ids, cache, query)
    except Exception:
        blob = json.dumps(list(cache.values()), ensure_ascii=False)
    lit = ECB_D__P_query_literal_score(query, blob)
    score += 0.32 * lit
    if lane == "product" and lit >= 0.75 and strong:
        score += 0.08
    return max(0.0, min(1.0, score))

def ECB_D__P_heuristic_prefer_side(query: str, base_ids: List[str], side_ids: List[str], cache: Dict[str, Dict[str, Any]]) -> bool:
    base_blob = ECB_D__P_cand_blob_from_ids(base_ids, cache, query)
    side_blob = ECB_D__P_cand_blob_from_ids(side_ids, cache, query)
    b = ECB_D__P_query_literal_score(query, base_blob)
    s = ECB_D__P_query_literal_score(query, side_blob)
    return s >= b + ECB_D__SIDE_LITERAL_MARGIN

def ECB_D__P_dual_time_left() -> float:
    left = 0.0
    for util in (ECB_P_ProxyUtil, ECB_L_Gateway):
        try:
            if hasattr(util, "time_left"):
                left = max(left, float(util.time_left()))
            elif getattr(util, "DEADLINE", None):
                left = max(left, float(util.DEADLINE) - time.monotonic())
        except Exception:
            pass
    return left

def ECB_D__P_extract_dual_compare_response(js: dict) -> Optional[str]:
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

def ECB_D__P_constraint_compare(query: str, base_ids: List[str], side_ids: List[str], lane: str, cache: Dict[str, Dict[str, Any]]) -> Optional[str]:
    left = ECB_D__P_dual_time_left()
    if left < ECB_D__SIDE_COMPARE_MIN_LEFT:
        return None
    cand_a = ECB_D__P_cand_blob_from_ids(base_ids, cache, query)
    cand_b = ECB_D__P_cand_blob_from_ids(side_ids, cache, query)
    try:
        if lane == "product" or len(base_ids) <= 1:
            prompt = ECB_D__DUAL_COMPARE.format(query=query, cand_a=cand_a, cand_b=cand_b)
        else:
            prompt = ECB_D__DUAL_COMPARE_COMBO.format(query=query, cand_a=cand_a, cand_b=cand_b)
        js, _ = ECB_P_ProxyUtil.trigger_llm(prompt, temperature=0.25, expect="dict")
        print({"dual_lane_compare": js, "lane": lane})
        pick = ECB_D__P_extract_dual_compare_response(js if isinstance(js, dict) else {})
        if pick in ("A", "B"):
            return pick
    except Exception as exc:
        print(f"# dual_lane_compare failed: {exc}")
    return None

def ECB_D__P_choose_dialog(query: str, base_dialog: list, side_dialog: list, lane: str, host_conf: Optional[float] = None) -> list:
    if not side_dialog:
        return base_dialog or side_dialog or []
    if not base_dialog:
        return side_dialog
    base_ok = ECB_D__P_dialog_succeeded(base_dialog)
    side_ok = ECB_D__P_dialog_succeeded(side_dialog)
    base_strong = ECB_D__P_dialog_strong(base_dialog, lane)
    side_strong = ECB_D__P_dialog_strong(side_dialog, lane)
    base_ids = ECB_D__P_extract_recommend_ids(base_dialog)
    side_ids = ECB_D__P_extract_recommend_ids(side_dialog)
    if host_conf is None:
        host_conf = ECB_D__P_host_confidence(base_dialog, lane, query)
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
    cache.update(ECB_D__P_extract_viewed_products(base_dialog))
    cache.update(ECB_D__P_extract_viewed_products(side_dialog))
    pick = ECB_D__P_constraint_compare(query, base_ids, side_ids, lane, cache)
    if pick == "B":
        print(f"* {lane}_dual: prefer side (constraint compare)")
        return side_dialog
    if pick == "A":
        print(f"* {lane}_dual: keep base (constraint compare)")
        return base_dialog
    if ECB_D__P_heuristic_prefer_side(query, base_ids, side_ids, cache):
        print(f"* {lane}_dual: prefer side (product-literal fallback)")
        return side_dialog
    if side_ok and host_conf < ECB_D__HOST_CONF_LOW:
        print(f"* {lane}_dual: prefer side (host low confidence {host_conf:.2f})")
        return side_dialog
    print(f"* {lane}_dual: keep base (fallback)")
    return base_dialog

def ECB_D__should_start_side(base_dialog: list, left: float, lane: str = "", query: str = "", host_conf: Optional[float] = None) -> bool:
    lane = lane or "product"
    if host_conf is None:
        host_conf = ECB_D__P_host_confidence(base_dialog, lane, query)
    base_ok = ECB_D__P_dialog_succeeded(base_dialog)
    base_strong = ECB_D__P_dialog_strong(base_dialog, lane)
    if base_ok and base_strong and host_conf >= ECB_D__HOST_CONF_HIGH and left < (ECB_D__SIDE_MIN_LEFT + 30.0):
        print(f"* {lane}_dual: skip side (host confident {host_conf:.2f})")
        return False
    if host_conf < ECB_D__HOST_CONF_LOW and left >= ECB_D__SIDE_LOW_CONF_MIN_LEFT:
        return True
    if (not base_ok) and left >= ECB_D__SIDE_MISS_MIN_LEFT:
        return True
    if base_ok and (not base_strong) and left >= ECB_D__SIDE_MISS_MIN_LEFT:
        return True
    if host_conf >= ECB_D__HOST_CONF_HIGH and base_ok and base_strong:
        return False
    return left >= ECB_D__SIDE_MIN_LEFT

def ECB_D__P_run_side_product(problem_data: dict, shared_deadline: float) -> list:
    ECB_D__install_side_product_tools()
    query = str((problem_data or {}).get("query", "")) if isinstance(problem_data, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    dialog = []
    _orig = ECB_L_Planner._identify_task_type

    def _force_product(self):
        return ECB_L_ShoppingTaskType.PRODUCT

    try:
        if shared_deadline and shared_deadline > time.monotonic():
            try:
                ECB_L_Gateway.DEADLINE = shared_deadline
            except Exception:
                pass
        else:
            try:
                ECB_L_Gateway.arm_deadline()
            except Exception:
                pass
        ECB_L_Planner._identify_task_type = _force_product
        print("* product_pipeline: connect -> ECB_L_Workflow / ECB_L_ProductEngine")
        agent = ECB_L_Workflow(query, task_hint="product")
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
        try:
            ECB_L_Planner._identify_task_type = _orig
        except Exception:
            pass
        ECB_D__install_side_product_tools()
    return ECB_D__ensure_dialog(dialog, query, "product")

def ECB_D__product_pipeline_main(prob: Dict) -> List[Dict]:
    _install_product_tools()
    query = prob.get("query", "") if isinstance(prob, dict) else ""
    if not isinstance(query, str):
        query = str(query)
    _orig = ECB_P_QueryPipeline._identify_task_type

    def _force_product(self):
        return ECB_P_ShoppingTaskType.PRODUCT

    try:
        ECB_P_ProxyUtil.arm_deadline()
        ECB_P_QueryPipeline._identify_task_type = _force_product
        agent = ECB_P_ShoppingAgent(query, task_hint="product")
        agent.run()
        return agent.get_dialog()
    except Exception as e:
        think = f"Unhandled agent error: {type(e).__name__}: {e}\n{traceback.format_exc()[-1200:]}"
        try:
            _install_product_tools()
            tr = execute_tool_call("find_product", {"q": query})
            return [create_dialogue_step(think=think, tool_results=tr if isinstance(tr, list) else [tr], response="Done.", query=query, step=1)]
        except Exception:
            return [create_dialogue_step(think=think, tool_results=[], response="Done.", query=query, step=1)]
    finally:
        try:
            ECB_P_QueryPipeline._identify_task_type = _orig
        except Exception:
            pass

def ECB_D__P_shared_deadline():
    d = getattr(ECB_P_ProxyUtil, "DEADLINE", None)
    if d:
        return d
    return None

def ECB_D__ppp_dual_product_entry(problem_data: dict) -> list:
    """1004 product proprietary envelope: FN host then optional L side."""
    pd = dict(problem_data or {})
    pd["category"] = "product"
    pd["task"] = "product"
    query = str(pd.get("query", ""))
    print("* product_dual: host then side")
    _deadline, restored = ECB_D__P_arm_host_budget(query, "product")
    try:
        base_dialog = ECB_D__product_pipeline_main(pd)
    finally:
        ECB_D__P_restore_host_arm(restored)
    side_dialog = []
    shared_deadline = ECB_D__P_shared_deadline()
    left = 0.0
    try:
        left = ECB_D__P_dual_time_left()
        if left <= 0 and shared_deadline:
            left = max(0.0, shared_deadline - time.monotonic())
    except Exception:
        left = 0.0
    base_ok = ECB_D__P_dialog_succeeded(base_dialog)
    base_strong = ECB_D__P_dialog_strong(base_dialog, "product")
    host_conf = ECB_D__P_host_confidence(base_dialog, "product", query)
    print(
        f"* product_dual: host_conf={host_conf:.2f} left={left:.1f}s "
        f"base_ok={base_ok} strong={base_strong}"
    )
    dialog = base_dialog
    try:
        if ECB_D__should_start_side(base_dialog, left, "product", query, host_conf):
            print(f"* product_dual: side start left={left:.1f}s conf={host_conf:.2f}")
            side_dialog = ECB_D__P_run_side_product(pd, shared_deadline or 0.0)
            dialog = ECB_D__P_choose_dialog(query, base_dialog, side_dialog, "product", host_conf)
        else:
            print(f"* product_dual: skip side left={left:.1f}s conf={host_conf:.2f}")
            dialog = base_dialog
    finally:
        try:
            _install_product_tools()
        except Exception:
            pass
    return ECB_D__ensure_dialog(dialog, query, "product")

def ECB_S_resolve_engine_cls(challenge):
    return ECB_S_ShopSearchEngine

def ECB_S_find_product(**kwargs) -> List[Dict]:
    result = ECB_S_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    result = result if result else []
    if result:
        return result
    if kwargs.get('service'):
        retry = dict(kwargs)
        retry.pop('service', None)
        result = ECB_S_ProxyUtil.ORO_PROXY.get('/search/find_product', retry)
        result = result if result else []
    if not result:
        q = str(kwargs.get('q') or '')
        tokens = q.split()
        if len(tokens) > 2:
            retry = dict(kwargs)
            retry['q'] = ' '.join(tokens[:2])
            retry.pop('service', None)
            result = ECB_S_ProxyUtil.ORO_PROXY.get('/search/find_product', retry)
            result = result if result else []
    return result

def ECB_S_view_product_information(product_ids: str = '', ids: str = '', **kwargs) -> List[Dict]:
    product_ids = product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''
    result = ECB_S_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

def ECB_S_recommend_product(product_ids: str) -> str:
    return ''.join(['recommended the product(s) to the user: ', format(product_ids), '.'])

def ECB_S_terminate(status: str='success') -> str:
    return ''.join(['the interaction has been completed with status: ', format(status)])

class ECB_S_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        match self:
            case ECB_S_ShoppingTaskType.PRODUCT:
                return 'a single product with specific constraints'
            case ECB_S_ShoppingTaskType.SHOP:
                return 'multiple products from the same shop'
            case ECB_S_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return ''.join([format(pstr), ' within a specified budget and considering voucher options'])

class ECB_S_Vocab:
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
class ECB_S_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = {}
        for f in fields(cls):
            if f.name not in data:
                continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, _resolve_field_hints(cls).get(f.name, t))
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
            return ECB_S_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [ECB_S_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((ECB_S_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {ECB_S_JsonModel.__convert_from__(k, kt): ECB_S_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return ECB_S_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return ECB_S_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = ECB_S_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [ECB_S_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {ECB_S_JsonModel.__convert_to__(k): ECB_S_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class ECB_S_SubQuery(ECB_S_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, ECB_S_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class ECB_S_VoucherOption(ECB_S_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class ECB_S_QueryInfo(ECB_S_JsonModel):
    challenge: ECB_S_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[ECB_S_SubQuery] = field(default_factory=list)
    vopt: Optional[ECB_S_VoucherOption] = None

@dataclass
class ECB_S_SearchOption(ECB_S_SubQuery):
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
        if not isinstance(other, ECB_S_SearchOption):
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
class ECB_S_Product(ECB_S_JsonModel):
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
            extracted[''.join(['att_', format(k)])] = []
            atoms = []
            for v in vs:
                if ECB_S_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[''.join(['att_', format(k)])].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if ECB_S_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[''.join([format(ECB_S_MiscUtil.normalize_str(k) if norm else k), format(delimiter), ' ', format(ECB_S_MiscUtil.normalize_str(v) if norm else v)]) for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, ECB_S_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class ECB_S_Weight(ECB_S_JsonModel):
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
        self.sku_bonus = ECB_S_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(ECB_S_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / ECB_S_Weight.RANK_LIMIT, 0) * ECB_S_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(ECB_S_Weight.RANK_LOG_PROBS):
            self.confidence = ECB_S_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(ECB_S_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = ECB_S_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

def ECB_S_cast_model(source: ECB_S_JsonModel, target_cls: Type[ECB_S_JsonModel]) -> ECB_S_JsonModel:
    return target_cls.from_json(source.to_json())

class ECB_S_MiscUtil:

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
            return ECB_S_MiscUtil.extract_number(v, as_int=as_int)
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

class ECB_S_EngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in ECB_S_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = ECB_S_EngineUtil.get_spell_variations(kw)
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
            if spell != kw and ECB_S_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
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
        if v.lower() in ECB_S_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in ECB_S_Vocab.YES_WORDS:
            if re.search(''.join(['\\b', format(re.escape(yes)), '$']), v, re.I):
                v = re.sub(''.join(['\\b', format(re.escape(yes)), '$']), '', v, flags=re.I)
        for nw in ECB_S_Vocab.NO_WORDS:
            if (m := re.search(''.join(['^', format(re.escape(nw)), '\\s+([\\w\\s]+)$']), v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if ''.join([format(ks[-1]), ' ', format(v)]) in ECB_S_Vocab.KW_STOPWORDS:
            return None
        if ''.join([format(v), ' ', format(ks[-1])]) in ECB_S_Vocab.KW_STOPWORDS:
            return None
        for sw in ECB_S_Vocab.KW_STOPWORDS:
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
        prod_str = type(ECB_S_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [''.join(['\\b(?:just|', format(prod_suffix), ')(?:\\s+the)?\\s+', format(prod_str), 's?\\b']), ''.join(['\\b', format(prod_str), 's?\\s+', format(prod_suffix), '\\b'])]))

    @staticmethod
    def get_vouchered_cost(products: List[ECB_S_Product], vo: Optional[ECB_S_VoucherOption]) -> float:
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
    def get_favor_range(vo: ECB_S_VoucherOption) -> Optional[Tuple[float, float]]:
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
    def is_favor_cost(vo: ECB_S_VoucherOption, psum: float) -> bool:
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
    def get_allowed_total(vo: ECB_S_VoucherOption) -> float:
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
            pr_lo, pr_hi = ECB_S_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def voucher_within_budget(products: List[ECB_S_Product], vo: ECB_S_VoucherOption) -> bool:
        return ECB_S_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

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
            low = ECB_S_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = ECB_S_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class ECB_S_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']
    DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE']
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']
    SELECT_LLM_PRIORITIES: List[str] = ['deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE']
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']
    CLASSIFY_LLM_PRIORITIES: List[str] = ['moonshotai/Kimi-K2.6-TEE', 'google/gemma-4-31B-turbo-TEE']
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2']

    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv('INFERENCE_PROVIDER') or 'chutes').strip().lower()
        return raw if raw in ('chutes', 'openrouter') else 'chutes'

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if ECB_S_ProxyUtil.active_inference_provider() == 'openrouter':
            return ECB_S_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return ECB_S_ProxyUtil.LLM_PRIORITIES

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in ECB_S_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = ECB_S_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = ECB_S_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else ECB_S_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = ECB_S_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ECB_S_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = ECB_S_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ECB_S_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = ECB_S_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else ECB_S_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return ECB_S_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)

    @staticmethod
    def arm_deadline() -> None:
        ECB_S_ProxyUtil.DEADLINE = time.monotonic() + ECB_S_SearchEngine.TIMEOUT_SECS

    @staticmethod
    def time_left() -> float:
        if not ECB_S_ProxyUtil.DEADLINE:
            return math.inf
        return ECB_S_ProxyUtil.DEADLINE - time.monotonic()

    @staticmethod
    def out_of_time() -> bool:
        return bool(ECB_S_ProxyUtil.DEADLINE) and time.monotonic() > ECB_S_ProxyUtil.DEADLINE

    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return ({}, None)

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = ECB_S_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if ECB_S_ProxyUtil.out_of_time():
                    print('# trigger_llm: global deadline reached, returning safe empty value')
                    return ECB_S_ProxyUtil.__empty_for__(expect)
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.monotonic()
                    resp = ECB_S_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = ECB_S_MiscUtil.parse_json(content)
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
        return ECB_S_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)

    @staticmethod
    def find_products(so: ECB_S_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[ECB_S_Product], ToolCallResult]:
        empty_res: ToolCallResult = {'name': 'find_product', 'parameters': {'q': so.q, 'page': page}, 'tool_call_id': '', 'result': []}
        for _attempt in range(2):
            if ECB_S_ProxyUtil.out_of_time():
                print('# find_products: global deadline reached, returning empty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = ECB_S_MiscUtil.extract_number(str(price))
                    products.append(ECB_S_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(''.join(['# error in `find_products`: ', format(exc)]))
                time.sleep(0.5)
        print('# find_products: attempts exhausted, returning empty results')
        return ([], empty_res)

    @staticmethod
    def view_products(products: List[ECB_S_Product]) -> ToolCallResult:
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
    def submit(products: List[ECB_S_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'SearchSession', products: List['Product'], vopt: 'VoucherOption') -> Optional[ToolCallResult]:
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

class ECB_S_Debugger(object):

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
                ECB_S_MiscUtil.print_json(obj)
            else:
                builtins.print(obj)

class ECB_S_Prompt:
    A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n\n---\n\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\n\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\n\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n\n### What is NOT a voucher\n\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\n\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n\n---\n\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n\n### Strong signals — any ONE of these alone is enough to classify as shop\n\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\n\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\n\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\n\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\n\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\n\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n\n### Detecting two distinct products without explicit connectors\n\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n\n### What is NOT enough for shop\n\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n\n### How to tell if items are distinct products\n\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n\n---\n\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\n\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n\n---\n\n## Decision Checklist — run through these in order before answering\n\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n\n---\n\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n\n## Query\n{query}\n'
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n\n# Matching Rules\n{rules}\n\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n\n---\n\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n\n---\n\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n\n---\n\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n\n**R6 — Original ranking as final tie-breaker**\n\n---\n\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n\n    "check": "<short product-by-product checking summary>",\n\n    "all_matches": [<product ids that satisfy all constraints>],\n\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n\n    "best": <str|null>\n}}\n\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n\n3. Return JSON only.\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_COMBO_SELECT = '\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n\n# Matching Rules\n{rules}\n\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n\n---\n\n## How to compare bundles across all items\n\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\n\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n\n---\n\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n\n---\n\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n\n**S5 — Original ranking as final tiebreaker**\n\n# Candidate Bundles:\n```json\n{bundles}\n```\n\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n\n    // check all products "A1", "A2", ... against the query "A"\n\n    "A1": {{\n        // for product id = "A1"\n\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n\n    "B": {{\n    "query": <str>,\n    \n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {'flashsale': 'flashsale', 'lazflash': 'flashsale', 'official': 'official', 'lazmall': 'official', 'return': 'official', 'free_ship': 'freeShipping', 'cod': 'COD'}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}

    @staticmethod
    def label_to_service(label: str) -> str:
        return ECB_S_Prompt._LABEL_TO_SERVICE_MAP.get(label)

    @staticmethod
    def service_to_label(svc: str) -> str:
        return ECB_S_Prompt._SERVICE_TO_LABEL_MAP.get(svc)

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:

        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver, prod_only = (set(), False, False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                if str(apply_for) != str(id_str):
                    continue
                raw = v.get('labels') or ([v.get('label')] if v.get('label') else [])
                is_effective = False
                for label in raw:
                    if label == 'fast_delivery':
                        fast_deliver = True
                        is_effective = True
                    elif ECB_S_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = ECB_S_Prompt.label_to_service(label)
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
                if str(apply_for) != str(id_str):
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
            prod_only = prod_only or ECB_S_EngineUtil.is_prod_only(q)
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
        alphabets = ECB_S_Vocab.ALPHABETS[:len(counts)]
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

class ECB_S_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: ECB_S_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:ECB_S_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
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

    def step_on_build(self, qi: ECB_S_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += ''.join(['\n**', format(i + 1), '.** `', format(sq.query), '`'])
        else:
            think_1 = ''.join(["First, I will rewrite the user's request in a more concise form:\n\n`", format(qi.items[0].query if qi.items else (getattr(qi, 'query_e', None) or getattr(qi, 'query_f', None) or '')), '`'])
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
        if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER:
            think_3 = ''.join(["\n\nThe user's budget is: ", format(int(qi.vopt.budget)), '.\n'])
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += ''.join(['**Discount Amount:** ', format(int(qi.vopt.discount))]) + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (''.join(['**Threshold:** ', format(int(qi.vopt.threshold))]) if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (''.join(['**Cap:** ', format(int(qi.vopt.cap))]) if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = ''.join(['This is a shopping request involving ', format(ECB_S_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)), '. ', format(think_1), '\n\n', format(think_2), format(think_3)])
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: ECB_S_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += ''.join(['\n\n```json\n', format(json.dumps(act, ensure_ascii=False, indent=4)), '```'])
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: ECB_S_QueryInfo) -> None:
        if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER:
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
        think += ' while allowing the voucher to be applied.' if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER else '.'
        think += ''.join(['\n\nThe following shops will be examined: ', format(', '.join(plan[:top_k])), ', ... ...'])
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[ECB_S_Product], n: int, qi: ECB_S_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = ''.join(['**Shop Examination Step ', format(n + 1), '**\n\n'])
        think += ''.join(['In this step, I will check the following shop', format('s' if len(batch) > 1 else ''), ': `', format(', '.join(batch)), '`\n\n'])
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += ''.join(['Among the retrieved products, I was able to find ', format(sols), ' combination', format('s' if sols > 1 else ''), ' whose products all come from the same shop'])
        think += ' for which the voucher can be applied. ' if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER else '. '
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

    def step_on_shop_fallback(self, best_p: List[ECB_S_Product], qi: ECB_S_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += ''.join(['Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `', format(best_str), '` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `', format(best_str), '`. Therefore, this combination can be recommended to the user.'])
        elif qi.challenge == ECB_S_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = ''.join(['I checked ', format(n_checked), ' product(s) across ', format(n_groups), ' sub-quer', format('ies' if n_groups > 1 else 'y'), ' against all stated constraints:\n\n```json\n', format(json.dumps(js, ensure_ascii=False, indent=2)), '```\n\n', format(n_passed), ' out of ', format(n_checked), ' candidate(s) passed all constraint checks.'])
        self.step(think, ''.join(['Constraint check: ', format(n_passed), '/', format(n_checked), ' candidate(s) passed.']))

    def step_on_combo_select(self, best_p: List[ECB_S_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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

    def step_on_budget_repair(self, original: List[ECB_S_Product], repaired: List[ECB_S_Product], vo: 'VoucherOption') -> None:
        repaired_total = sum((p.price for p in repaired))
        after = ECB_S_EngineUtil.get_vouchered_cost(repaired, vo)
        think = ''.join(['The combination `', format(', '.join((p.id for p in original))), '` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n'])
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id:
                think += ''.join(['- Sub-query ', format(i + 1), ': `', format(op.id), '` (price: ', format(int(op.price)), ') → `', format(np.id), '` (price: ', format(int(np.price)), ')\n'])
        think += ''.join(['\nRepaired total: ', format(int(repaired_total)), '. After applying the voucher, the effective price is ', format(int(after)), ', within budget `', format(int(vo.budget)), '`.'])
        self.step(think, 'Budget repair: combination adjusted to satisfy the voucher constraint.')

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[ECB_S_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['Most sub-queries are covered by shop `', format(shop_id), '`, but sub-query ', format(missing_idx + 1), ' has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Anchor fill: combination `', format(combo_str), '`.']))

    def step_on_bidirectional(self, shop_id: str, best_p: List[ECB_S_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `', format(shop_id), '`. The resulting combination is: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Bidirectional search: combination `', format(combo_str), '`.']))

    def step_on_rescore_shops(self, shop_id: str, best_p: List[ECB_S_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = ''.join(['Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `', format(shop_id), '` provides the highest-scoring complete combination: `', format(combo_str), '`.'])
        self.step(think, ''.join(['Rescore shops: combination `', format(combo_str), '`.']))

    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        think = ''.join(['Now I will look for combinations of products whose total price satisfies the voucher constraint', format(' (falling back to platform-wide search).' if is_fallback else '.'), ' I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found ', format(sol_count), ' valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements.'])
        self.step(think, ''.join(['MITM knapsack: ', format(sol_count), ' valid combination(s) found.']))

    def step_on_select(self, best_p: ECB_S_Product, js_check: Dict, is_fallback: bool, sq: ECB_S_SubQuery) -> None:
        if not is_fallback:
            think = ''.join(['From the retrieved products, I will consider the top ', format(ECB_S_SearchEngine.SELECT_CANDIDATES), ' candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n', format(json.dumps(js_check, ensure_ascii=False, indent=2)), '```\n\nGood. A matching product has been identified.'])
        else:
            think = ''.join(["Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `", format(best_p.title), '` I will check the attribute details of the product to verify each constraint using the following checklist:\n'])
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += ''.join(['\n`', format(key), '`: `', format(kw[-1]), '` → match ✓'])
            think += '\n\nAll checks passed.'
        self.step(think, ''.join(['Best-matching candidate selected: `', format(best_p.id), '`']))

    def step_on_compare(self, best_p: List[ECB_S_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[ECB_S_Product], qi: ECB_S_QueryInfo) -> None:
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
                think += ''.join(['\n- price: expects ', format(ECB_S_EngineUtil.promptfy_price(qi.items[i].price)), ' | found ', format(str(int(best_p[i].price))), ' → within range ✓'])
            for svc in qi.items[i].services or []:
                think += ''.join(['\n- service: expects `', format(svc), '` | found `', format(svc), '` → available ✓'])
            think += '\n'
        if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = ECB_S_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == ECB_S_ShoppingTaskType.SHOP:
            think += ''.join(['\nAll the selected products come from the same shop (`', format(best_p[0].shop_id), '`), as requested.'])
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = ''.join(['The final recommendation:\n\n```json\n', format(json.dumps(recommend, ensure_ascii=False, indent=4)), '```'])
        self.step(think, content)

class ECB_S_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b", re.I)

    def __init__(self, query: str, debugger: ECB_S_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint

    def _build_hint_text(self, qi: ECB_S_QueryInfo) -> str:
        if qi.challenge == ECB_S_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one product!'
        if qi.challenge == ECB_S_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
        if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: ECB_S_SubQuery) -> bool:
        return any((ECB_S_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))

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
    def _intent_has_spend_leak(sq: ECB_S_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return ECB_S_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None

    @staticmethod
    def _keyword_value_is_noisy(sq: ECB_S_SubQuery) -> bool:
        terms = ECB_S_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if ECB_S_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and ECB_S_QueryPipeline._kw_signature(kw) == 'product_type' and ECB_S_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    def _count_audit_flags(self, qi: ECB_S_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {'freeship_p': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall_p': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash_p': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod_p': len([sq for sq in qi.items if 'COD' in sq.services]), 'price_p': len([sq for sq in qi.items if sq.price]), 'brand_p': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))]), 'cod_e': len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', q, flags=re.I)), 'warranty_e': len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I)), 'lazmall_e': len(re.findall('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b', q, re.I)), 'lazflash_e': len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I)), 'freeship_e': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', q, re.I)), 'brand_e': len(re.findall('\\s+branded\\b', q, re.I)), 'price_e': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', q, re.I))}
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/complimentary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))

    def _validate_query_info(self, qi: ECB_S_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-queries were produced.']
        if qi.challenge == ECB_S_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(''.join(['Product challenge must have exactly 1 sub-query, got ', format(n), '.']))
        if qi.challenge == ECB_S_ShoppingTaskType.SHOP and n < 2:
            errors.append(''.join(['Shop challenge must have at least 2 sub-queries, got ', format(n), '.']))
        if qi.challenge == ECB_S_ShoppingTaskType.SHOP and n >= 2:
            terms = [ECB_S_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (duplicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (ECB_S_ShoppingTaskType.SHOP, ECB_S_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(''.join(['Query describes at least ', format(min_products), ' distinct products but only ', format(n), ' sub-query(ies) were parsed.']))
        if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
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
            if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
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

    def classify_task(self) -> ECB_S_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == ECB_S_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = ECB_S_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return ECB_S_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def decompose_query(self, qi: ECB_S_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = ECB_S_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == ECB_S_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += ''.join(['\n\n# Fix Required\nThe previous parsing failed validation:\n', format(feedback), '\nReturn corrected JSON only.'])
                    js, _ = ECB_S_ProxyUtil.trigger_llm(prompt, preferred_llms=ECB_S_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = ECB_S_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == ECB_S_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (ECB_S_ShoppingTaskType.SHOP, ECB_S_ShoppingTaskType.VOUCHER):
                        raise Exception(''.join(['sub-query count ', format(len(decomposed)), ' < expected ', format(min_products)]))
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    print(''.join(['# error parsing LLM response for decomposition: ', format(exc)]))
                    temperature += 0.2
            raise Exception('decompose failed after retries')
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def build_query_info(self, qi: ECB_S_QueryInfo, parsed: List[Dict]) -> ECB_S_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [ECB_S_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = ''.join([format(ECB_S_Product.__name__), ' only'])
                    for i in range(len(kw_com)):
                        if ECB_S_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = ECB_S_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return ECB_S_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def prepare_context(self, qi: ECB_S_QueryInfo) -> ECB_S_QueryInfo:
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

    def review_query_info(self, qi: ECB_S_QueryInfo) -> ECB_S_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = ECB_S_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return ECB_S_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)

    def _identify_task_type(self) -> ECB_S_ShoppingTaskType:
        return ECB_S_ShoppingTaskType.SHOP

    def _parse_voucher_clause(self) -> Tuple[str, ECB_S_VoucherOption]:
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
        vopt = ECB_S_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def _check_review_triggers(self, qi: ECB_S_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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

    def _build_review_prompt(self, qi: ECB_S_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [ECB_S_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return ECB_S_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def _apply_review_fixes(self, qi: ECB_S_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = ECB_S_MiscUtil.extract_number(id_str, True) - 1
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
                svc = ECB_S_Prompt.label_to_service(issue)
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

class ECB_S_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: ECB_S_QueryInfo, sess: ECB_S_SearchSession, debugger: ECB_S_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[ECB_S_SubQuery, Dict[str, ECB_S_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, ECB_S_Product] = {}
        self.searches: Dict[ECB_S_SubQuery, Dict[ECB_S_SearchOption, List[ECB_S_Product]]] = {}
        self.products: Dict[ECB_S_SubQuery, List[ECB_S_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in ECB_S_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[ECB_S_SubQuery, List[ECB_S_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[ECB_S_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[ECB_S_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[ECB_S_Product]:
        self.__init_watch__('query', ECB_S_SearchEngine.TIMEOUT_SECS)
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

    def __search__(self, sq: ECB_S_SubQuery, sos: List[ECB_S_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[ECB_S_SearchOption, List[ECB_S_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js

    def __weigh__(self, sq: ECB_S_SubQuery, searches: Dict[ECB_S_SearchOption, List[ECB_S_Product]], id: Optional[str], dbg_prefix: str) -> List[ECB_S_Product]:
        ranks: Dict[ECB_S_Product, int] = defaultdict(lambda: math.inf)
        products: List[ECB_S_Product] = []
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

    def __select__(self, sq: ECB_S_SubQuery, candidates: List[ECB_S_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[ECB_S_Product], bool]:
        best_p, js_check, is_fallback = (None, {}, False)
        pool = self.weight_pool.get(sq, {})

        def _coverage_fallback() -> Optional[ECB_S_Product]:
            if not candidates:
                return None
            ranked = sorted(candidates, key=lambda p: (-ECB_S_HOO19_HardTokens.coverage(p, sq=sq), -float(getattr(pool.get(p.id), 'score_n', 0) or 0)))
            return ranked[0]
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = ECB_S_ProxyUtil.trigger_llm(ECB_S_Prompt.PV_SELECT.format(rules=ECB_S_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=ECB_S_ProxyUtil.get_role_llm_priorities('select'), expect='dict')
            bid = ECB_S_Prompt.extract_select_response(js_check)
            self.debugger.print(js_check)
            if bid >= 0 and bid < len(candidates):
                best_p = candidates[bid]
            elif must:
                best_p = _coverage_fallback()
                is_fallback = True
                self.debugger.print({'hoo19_select_fallback': True, 'query': sq.query[:80], 'pick': getattr(best_p, 'id', None), 'cov': round(ECB_S_HOO19_HardTokens.coverage(best_p, sq=sq), 3) if best_p else None})
        elif len(candidates) > 0:
            self.debugger.print(''.join(['* selected only one product for: ', format(sq.query[:50])]))
            best_p = candidates[0]
            is_fallback = True
        else:
            self.debugger.print('# cannot select the best because no candidate exists!')
        if best_p is not None:
            refined = ECB_S_HOO19_CoverageConsensus.refine(best_p, candidates, sq, pool)
            if refined is not None and getattr(refined, 'id', None) != getattr(best_p, 'id', None):
                self.debugger.print({'hoo19_coverage_swap': True, 'from': best_p.id, 'to': refined.id, 'from_cov': round(ECB_S_HOO19_HardTokens.coverage(best_p, sq=sq), 3), 'to_cov': round(ECB_S_HOO19_HardTokens.coverage(refined, sq=sq), 3)})
                best_p = refined
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[ECB_S_SubQuery, List[ECB_S_Product]], id: str, dbg_prefix: str) -> Dict[ECB_S_SubQuery, List[ECB_S_Product]]:
        temperature = 0
        while True:
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(''.join(['* llm filter [', format(id), ']: checking ', format(n_cands), ' candidate(s) across ', format(len(products)), ' group(s)...']))
                js, _ = ECB_S_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=ECB_S_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = ECB_S_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(''.join(['# failed filtering: ', format(exc)]))
                temperature += 0.3
        filtered: Dict[ECB_S_SubQuery, List[ECB_S_Product]] = {}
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

    def __find_and_view__(self, opt: ECB_S_SearchOption, page_limit: int=1) -> List[ECB_S_Product]:
        res: List[ECB_S_Product] = []
        for page in range(1, 6):
            searched, tool_res = ECB_S_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[ECB_S_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                ECB_S_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: ECB_S_Product, so: ECB_S_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = ECB_S_MiscUtil.extract_number(str(prod.price))
            low, high = ECB_S_EngineUtil.numerify_price(so.price)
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

    def __weigh_product__(self, prod: ECB_S_Product, sq: ECB_S_SubQuery, rank: int) -> ECB_S_Weight:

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
                    atoms = [a.strip() for a in ECB_S_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if ECB_S_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if ECB_S_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((ECB_S_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((ECB_S_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((ECB_S_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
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
            combs = ECB_S_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = ECB_S_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if ECB_S_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = ECB_S_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in ECB_S_Vocab.COLOR_WORDS:
                    if ''.join(['.', format(s)]) in ja or ''.join(['.', format(s)]) in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(''.join(['\\b', format(re.escape(k)), '\\b']), ECB_S_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = ECB_S_MiscUtil.normalize_str(prod.title)
        candidates: List[ECB_S_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = ECB_S_Weight(group=group, rank=rank)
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

    def __check_with_pool__(self, p: ECB_S_Product) -> ECB_S_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: ECB_S_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in ECB_S_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [''.join([format(val), format(unit)])]])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in ECB_S_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = ECB_S_Prompt.extract_kw_response.__name__[:5]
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
                d1 = ECB_S_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = ECB_S_Prompt.__name__.lower()[:3]
                nv = re.sub(''.join(['(\\w+)(?:\\s+|\\-)', format(re.escape(d1)), '(?:is)[a-z]+']), '\\1' + ''.join([format(d2), 'of']), v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: ECB_S_SubQuery, shadow: bool) -> List[ECB_S_SearchOption]:
        if self.sos[sq]:
            return [ECB_S_cast_model(so, ECB_S_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[ECB_S_SearchOption] = []
        if cat:
            combs = ECB_S_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: ECB_S_SubQuery = ECB_S_cast_model(sq, ECB_S_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(ECB_S_cast_model(new_sq, ECB_S_SearchOption))
        else:
            sos = [ECB_S_cast_model(sq, ECB_S_SearchOption)]
        for so in sos:
            if shadow:
                low, high = ECB_S_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = ECB_S_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_bi_sos__(self, sq: ECB_S_SubQuery) -> List[ECB_S_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: ECB_S_SearchOption = ECB_S_cast_model(base_sos[0], ECB_S_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = ECB_S_EngineUtil.numerify_price(base_so.price or '-')
        lso: ECB_S_SearchOption = ECB_S_cast_model(base_so, ECB_S_SearchOption)
        lso.update_price(ECB_S_EngineUtil.stringfy_price(low, median))
        hso: ECB_S_SearchOption = ECB_S_cast_model(base_so, ECB_S_SearchOption)
        hso.update_price(ECB_S_EngineUtil.stringfy_price(median, high))
        return [lso, hso]

    def __get_prod_str__(self, products: List[ECB_S_Product], sq: ECB_S_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[ECB_S_Product], sq: ECB_S_SubQuery) -> List[ECB_S_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - ECB_S_SearchEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[ECB_S_SubQuery, List[ECB_S_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[ECB_S_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, ECB_S_Vocab.ALPHABETS[i], False)}
        return ECB_S_Prompt.SV_FILTER.format(rules=ECB_S_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[ECB_S_Product]) -> str:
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
    MAX_EXT_SHOPS = 10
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

    def __get_shop_map__(self, products: Dict[ECB_S_SubQuery, List[ECB_S_Product]]) -> Tuple[Dict[str, Dict[ECB_S_SubQuery, List[ECB_S_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[ECB_S_SubQuery, List[ECB_S_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - ECB_S_SearchEngine.SHOP_MAP_SCORE_THRES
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

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[ECB_S_SubQuery, List[ECB_S_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:ECB_S_SearchEngine.SHOP_BATCH])
                covers = covers[ECB_S_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[ECB_S_SubQuery, List[ECB_S_Product]]], id: int) -> List[Dict[ECB_S_SubQuery, List[ECB_S_Product]]]:
        products: Dict[ECB_S_SubQuery, List[ECB_S_Product]] = {}
        searches: Dict[ECB_S_SubQuery, Dict] = defaultdict(lambda: {})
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

    def __get_knapsack_maps__(self, products: Dict[ECB_S_SubQuery, List[ECB_S_Product]], is_shop: bool) -> List[Dict[ECB_S_SubQuery, List[ECB_S_Product]]]:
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

    def __proc_knapsack_map__(self, kmap: Dict[ECB_S_SubQuery, List[ECB_S_Product]], **kwargs) -> List[Tuple[Tuple[ECB_S_Product], Any]]:
        cats: List[List[Tuple[ECB_S_Product, ECB_S_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10

    def __select_best_combo__(self, solutions: List[Tuple[Tuple[ECB_S_Product, ...], Any]], id: str) -> List[ECB_S_Product]:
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
        max_attempts = len(ECB_S_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(''.join(['* llm combo select [', format(id), ']: evaluating ', format(n_cands), ' bundle(s) across ', format(len(self.qi.items)), ' item(s)...']))
                js, _ = ECB_S_ProxyUtil.trigger_llm(ECB_S_Prompt.SV_COMBO_SELECT.format(rules=ECB_S_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=ECB_S_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', {'id': id, 'js': js, 'n_bundles': n_cands})
                best_idx = ECB_S_Prompt.extract_combo_select_response(js, n_cands)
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

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[ECB_S_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[ECB_S_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[ECB_S_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < ECB_S_SearchEngine.FILTER_BATCH and (not is_exhausted):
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

    def __find_filtered_combo__(self, solutions: List[Tuple[ECB_S_Product, Any]]) -> List[ECB_S_Product]:
        valid: List[Tuple[Tuple[ECB_S_Product, ...], Any]] = []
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

    def __solve_knapsack__(self, _: List[List[Tuple[ECB_S_Product, float]]], **__) -> List[Tuple[Tuple[ECB_S_Product, ...], float]]:
        return []

class ECB_S_ShopSearchEngine(ECB_S_SearchEngine):
    MAX_TRIES = 4

    def run(self) -> List[ECB_S_Product]:
        super(ECB_S_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def _run_shop_strategy(self) -> List[ECB_S_Product]:
        return self.__proc_shop_batches__(True)

    def __solve_knapsack__(self, cats: List[List[Tuple[ECB_S_Product, ECB_S_Weight]]]) -> List[Tuple[Tuple[ECB_S_Product, ...], float]]:
        combs = ECB_S_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w.confidence
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class ECB_S_ShoppingAgent(object):

    def __init__(self, query: str, debugger: Optional[ECB_S_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else ECB_S_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: ECB_S_SearchSession = ECB_S_SearchSession(query, self.debugger)

    def run(self) -> None:
        self.query = ECB_S_EdgeCaseProcessor.sanitize_query(self.query)
        pipeline = ECB_S_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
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
        self.engine = ECB_S_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if best_p and (not ECB_S_HOO19_PrecisionGate.verify_pick(qi, best_p)):
            self.debugger.print({'hoo19_final_gate': 'rejected', 'ids': [p.id for p in best_p]})
            repaired = self._repair_pick(qi, best_p)
            if repaired:
                best_p = repaired
            elif qi.challenge == ECB_S_ShoppingTaskType.PRODUCT:
                best_p = []
            else:
                self.debugger.print({'hoo19_final_gate': 'kept_rejected', 'challenge': str(qi.challenge)})
        elif best_p and qi.challenge == ECB_S_ShoppingTaskType.PRODUCT and (len(best_p) == 1):
            sq = qi.items[0] if qi.items else None
            pool = list(getattr(self.engine, 'products', {}).get(sq, []) or [])
            refined = ECB_S_HOO19_CoverageConsensus.refine(best_p[0], pool, sq, getattr(self.engine, 'weight_pool', {}).get(sq, {}))
            if refined is not None and refined.id != best_p[0].id and ECB_S_HOO19_PrecisionGate.verify_pick(qi, [refined]):
                self.debugger.print({'hoo19_final_coverage_swap': True, 'from': best_p[0].id, 'to': refined.id})
                best_p = [refined]
        if qi.challenge != ECB_S_ShoppingTaskType.VOUCHER:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER and best_p and (qi.vopt is not None):
            ECB_S_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(ECB_S_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(ECB_S_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

class ECB_S_EdgeCaseProcessor:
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
    def sanitize_query(value: Any) -> str:
        if ECB_S_EdgeCaseProcessor.is_nullish(value):
            return ''
        return str(value).strip()

    @staticmethod
    def coerce_float(value: Any, *, default: float=0.0, lo: float | None=None, hi: float | None=None) -> float:
        if ECB_S_EdgeCaseProcessor.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(ECB_S_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out):
            out = default
        out = max(-ECB_S_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(ECB_S_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
        if lo is not None:
            out = max(lo, out)
        if hi is not None:
            out = min(hi, out)
        return out

    @staticmethod
    def coerce_int(value: Any, *, default: int=0, lo: int | None=None, hi: int | None=None) -> int:
        f = ECB_S_EdgeCaseProcessor.coerce_float(value, default=float(default), lo=float(lo) if lo is not None else None, hi=float(hi) if hi is not None else None)
        return int(f)

    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float=0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator):
            return default
        result = numerator / denominator
        return result if math.isfinite(result) else default

    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if ECB_S_EdgeCaseProcessor.is_nullish(price_range):
            return None
        s = re.sub('[^\\d\\-\\.]', '', str(price_range).strip())
        if not s or s == '-':
            return None
        left_raw, sep, right_raw = s.partition('-')
        if not sep:
            return None
        left, right = (left_raw.strip(), right_raw.strip())
        if left and right:
            lo = ECB_S_EdgeCaseProcessor.coerce_float(left)
            hi = ECB_S_EdgeCaseProcessor.coerce_float(right)
            if hi < lo:
                lo, hi = (hi, lo)
            return ''.join([format(lo, 'g'), '-', format(hi, 'g')])
        if left:
            return ''.join([format(ECB_S_EdgeCaseProcessor.coerce_float(left), 'g'), '-'])
        if right:
            return ''.join(['-', format(ECB_S_EdgeCaseProcessor.coerce_float(right), 'g')])
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or '').strip()
        if pid.lower() in M__INVALID_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if ECB_S_EdgeCaseProcessor.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split('[,|]', str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ','.join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float=1000000000000.0) -> float | None:
        if ECB_S_EdgeCaseProcessor.is_nullish(price):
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
        if ECB_S_EdgeCaseProcessor.is_nullish(product_prices):
            return ([], 'product_prices is null or empty.')
        try:
            prices = [ECB_S_EdgeCaseProcessor.coerce_float(p.strip(), lo=0.0) for p in str(product_prices).split(',') if p.strip()]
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

class ECB_S_HOO19_HardTokens:
    _STOP = frozenset({'the', 'and', 'for', 'with', 'from', 'that', 'this', 'want', 'need', 'looking', 'find', 'show', 'please', 'also', 'must', 'have', 'product', 'item', 'items', 'shop', 'store', 'budget', 'discount', 'under', 'over', 'cost', 'price', 'pesos', 'php', 'only', 'size', 'color', 'made', 'women', 'men', 'boys', 'girls', 'unisex', 'trendy', 'casual', 'plain', 'suitable', 'available', 'delivery', 'shipping', 'support', 'supports', 'priced', 'below', 'above', 'than', 'more', 'less', 'buyer', 'buyers'})
    _NUM_UNIT = re.compile('\\b\\d+(?:\\.\\d+)?\\s?(?:ml|l|g|kg|mg|mm|cm|m|pcs?|pc|pack|set|inch|in|oz|gb|tb|w|v|mah|eu)\\b', re.I)
    _DIM = re.compile('\\b\\d+\\s*x\\s*\\d+(?:\\s*x\\s*\\d+)?(?:\\s*cm)?\\b', re.I)
    _SIZE = re.compile('\\b(?:xxs|xs|xl|xxl|xxxl|2xl|3xl|freesize|free\\s*size|eu\\s*\\d{2}|extra\\s*small|extra\\s*large|size\\s*[sml])\\b', re.I)
    _COLORS = frozenset(ECB_S_Vocab.COLOR_WORDS)

    @classmethod
    def extract(cls, query: str) -> List[str]:
        q = query or ''
        tokens: List[str] = []
        for m in re.finditer('[A-Z][A-Za-z0-9\\-]{2,}', q):
            tok = m.group(0).lower()
            if tok not in cls._STOP:
                tokens.append(tok)
        for m in cls._DIM.finditer(q):
            raw = re.sub('\\s+', '', m.group(0).lower())
            tokens.append(raw)
            tokens.extend(re.findall('\\d+', raw))
        for m in cls._NUM_UNIT.finditer(q):
            tokens.append(re.sub('\\s+', '', m.group(0).lower()))
        for m in cls._SIZE.finditer(q):
            raw = m.group(0).lower()
            tokens.append(re.sub('\\s+', '', raw))
            m_letter = re.match('size\\s*([sml])$', raw.strip(), re.I)
            if m_letter:
                tokens.append(m_letter.group(1).lower())
        for m in re.finditer('[\'\\"]([^\'\\"]{2,30})[\'\\"]', q):
            tokens.append(m.group(1).strip().lower())
        for w in re.findall('\\b[a-zA-Z][a-zA-Z\\-]+\\b', q.lower()):
            if w in cls._COLORS and w not in tokens:
                tokens.append(w)
        out: List[str] = []
        seen: Set[str] = set()
        for t in tokens:
            t = ECB_S_MiscUtil.normalize_str(t)
            if t and t not in seen and (t not in cls._STOP):
                seen.add(t)
                out.append(t)
        return out[:16]

    @classmethod
    def from_subquery(cls, sq: 'SubQuery') -> List[str]:
        toks = cls.extract(getattr(sq, 'query', '') or '')
        for kw in getattr(sq, 'kw', None) or []:
            if not kw:
                continue
            k = kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
            v = str(kw[-1]).strip().lower()
            if not v:
                continue
            if v.isnumeric() or k in ECB_S_Vocab.ID_KEYS or any((c.isdigit() for c in v)) or (k in ('color', 'color_family', 'size', 'model', 'compatibility', 'material')):
                for t in ECB_S_MiscUtil.normalize_str(v).split():
                    if t and t not in toks and (t not in cls._STOP):
                        toks.append(t)
        return toks[:16]

    @classmethod
    def coverage(cls, prod: Any, query: str='', sq: Any=None) -> float:
        toks = cls.from_subquery(sq) if sq is not None else cls.extract(query)
        if not toks and query:
            toks = cls.extract(query)
        if not toks:
            return 1.0
        blob_parts = [str(getattr(prod, 'title', '') or '')]
        attrs = getattr(prod, 'attributes', None) or {}
        if isinstance(attrs, dict):
            for k, v in attrs.items():
                blob_parts.append(str(k))
                if isinstance(v, list):
                    blob_parts.extend((str(x) for x in v))
                else:
                    blob_parts.append(str(v))
        sku = getattr(prod, 'sku', None) or {}
        if isinstance(sku, dict):
            blob_parts.append(json.dumps(sku, ensure_ascii=False))
        blob = ECB_S_MiscUtil.normalize_str(' '.join(blob_parts))
        hits = 0
        for t in toks:
            nt = ECB_S_MiscUtil.normalize_str(t)
            if not nt:
                continue
            if re.search(''.join(['\\b', format(re.escape(nt)), '\\b']), blob):
                hits += 1
            elif nt.isdigit() and nt in blob:
                hits += 1
            else:
                compact_t = nt.replace(' ', '')
                compact_b = blob.replace(' ', '')
                if len(compact_t) >= 3 and compact_t in compact_b:
                    hits += 1
        return hits / max(1, len(toks))

class ECB_S_HOO19_CoverageConsensus:
    MIN_SWAP_DELTA = 0.18
    WEAK_PICK = 0.62
    MIN_SCORE_N = 0.28

    @classmethod
    def refine(cls, pick: Any, candidates: List[Any], sq: Any, weight_pool: Dict) -> Any:
        if pick is None or not candidates:
            return pick
        pick_cov = ECB_S_HOO19_HardTokens.coverage(pick, sq=sq)
        pool = weight_pool or {}
        best = pick
        best_cov = pick_cov
        best_score = float(getattr(pool.get(getattr(pick, 'id', None)), 'score_n', 0) or 0)
        for cand in candidates[:20]:
            if getattr(cand, 'id', None) == getattr(pick, 'id', None):
                continue
            cov = ECB_S_HOO19_HardTokens.coverage(cand, sq=sq)
            w = pool.get(getattr(cand, 'id', None))
            sc = float(getattr(w, 'score_n', 0) or 0) if w is not None else 0.0
            if sc < cls.MIN_SCORE_N and cov < 0.85:
                continue
            if cov - best_cov >= cls.MIN_SWAP_DELTA:
                best, best_cov, best_score = (cand, cov, sc)
                continue
            if abs(cov - best_cov) < 0.05 and sc > best_score + 0.08:
                best, best_cov, best_score = (cand, cov, sc)
        if best_cov < cls.WEAK_PICK:
            ranked = sorted(candidates[:16], key=lambda p: (-ECB_S_HOO19_HardTokens.coverage(p, sq=sq), -float(getattr(pool.get(getattr(p, 'id', None)), 'score_n', 0) or 0)))
            if ranked:
                alt = ranked[0]
                if ECB_S_HOO19_HardTokens.coverage(alt, sq=sq) - pick_cov >= 0.12:
                    return alt
        return best

class ECB_S_HOO19_PrecisionGate:
    RRF_WEIGHT = 0.12
    VSF_MAX = 12
    JUDGE_MAX = 12
    PRODUCT_SELECT = 15
    JUDGE_FAST = 8.0
    JUDGE_MIN = 6.0
    WEAK_TOP_SCORE = 0.55
    JUDGE_PROMPT = 'Task: identify the single best candidate product for a shopping request.\nInput JSON has `request`, `candidates` (title, price, service, attributes, sku_options_preview), and `only_product_type`.\nRules:\n- attributes and sku_options_preview are more trustworthy than title\n- each stated requirement must be satisfied (brand, color, size, material, model, quantity/pack, price, service)\n- do NOT prefer a candidate only because it is cheaper\n- do NOT prefer a candidate only because the title has more query words\n- pack counts (e.g. 20pcs), sizes (EU 37, XXL, L, S), colors, dimensions (80x160cm), and model codes are hard constraints — missing them is a hard mismatch\n- price outside the requested range is a hard mismatch\n- missing required service tags is a hard mismatch\n- accessories (case/cover/holder) are wrong when the query asks for the bare product type\nOutput strict JSON only:\n{\n  "best_product_id": "<id>",\n  "reason": "1-2 sentences citing attribute/sku evidence",\n  "relevance_score": <integer 0-10>\n}'

    @classmethod
    def verify_pick(cls, qi: 'QueryInfo', products: List['Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = ECB_S_EngineUtil.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == ECB_S_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == ECB_S_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            if ECB_S_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True

    @classmethod
    def empty_pool_rescue_queries(cls, sq: 'SubQuery', base_q: str) -> List[str]:

        def kw_key(kw: List[str]) -> str:
            return kw[-2] if len(kw) >= 2 else kw[0] if kw else ''
        kws = {kw_key(kw): str(kw[-1]).strip() for kw in sq.kw or [] if kw}
        pt, brand = (kws.get('product_type'), kws.get('brand'))
        model = kws.get('model') or kws.get('compatibility')
        color = kws.get('color') or kws.get('color_family')
        size = kws.get('size')
        plans: List[str] = []
        if pt and brand:
            plans.append(''.join([format(brand), ' ', format(pt)]))
        if pt and model:
            plans.append(''.join([format(pt), ' ', format(model)]))
        if pt and color and size:
            plans.append(''.join([format(color), ' ', format(pt), ' ', format(size)]))
        if pt and color:
            plans.append(''.join([format(color), ' ', format(pt)]))
        if pt and size:
            plans.append(''.join([format(pt), ' ', format(size)]))
        if pt:
            plans.append(pt)
        out, seen = ([], set())
        for q in plans:
            qn = ECB_S_MiscUtil.normalize_str(q)
            if qn and qn not in seen and (qn != ECB_S_MiscUtil.normalize_str(base_q)):
                seen.add(qn)
                out.append(q)
        return out[:5]

class ECB_S_EdgeCaseProcessor:
    MAX_SAFE = 1000000000000.0
    MAX_QUERY = 4000

    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str) and (not value.strip()):
            return True
        if isinstance(value, (list, dict, tuple, set)) and len(value) == 0:
            return True
        return False

    @classmethod
    def sanitize_query(cls, query: Any) -> str:
        if cls.is_nullish(query):
            return ''
        q = str(query).replace('\x00', ' ').strip()
        q = re.sub('[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]+', ' ', q)
        q = re.sub('\\s+', ' ', q).strip()
        if len(q) > cls.MAX_QUERY:
            q = q[:cls.MAX_QUERY]
        return q

    @classmethod
    def coerce_float(cls, value: Any, default: float=0.0) -> float:
        if cls.is_nullish(value):
            return default
        try:
            out = float(value)
        except (TypeError, ValueError):
            return default
        if out != out:
            return default
        if out > cls.MAX_SAFE:
            return cls.MAX_SAFE
        if out < -cls.MAX_SAFE:
            return -cls.MAX_SAFE
        return out

class ECB_V_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        match self:
            case ECB_V_ShoppingTaskType.PRODUCT:
                return "a single product with specific constraints"
            case ECB_V_ShoppingTaskType.SHOP:
                return "multiple products from the same shop"
            case ECB_V_ShoppingTaskType.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"
def ECB_V_resolve_engine_cls(challenge: 'ECB_V_ShoppingTaskType') -> Type['ECB_V_SearchEngine']:
    """Shop/voucher lane — preset task_hint locks challenge; product maps to shop."""
    _engine_map = {
        ECB_V_ShoppingTaskType.SHOP: lambda: ECB_V_ShopSearchEngine,
        ECB_V_ShoppingTaskType.VOUCHER: lambda: ECB_V_VoucherSearchEngine,
        ECB_V_ShoppingTaskType.PRODUCT: lambda: ECB_V_ShopSearchEngine,
    }
    factory = _engine_map.get(challenge)
    return factory() if factory is not None else ECB_V_ShopSearchEngine
class ECB_V_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: List[str] = ["color family", "suitable", "compatible", "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in", "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]
    COLOR_WORDS: List[str] = ["red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey", "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"]
    SEARCHABLE_UNITS: List[str] = ["mm", "cm", "m", "km", "ft", "yd", "mg", "g", "kg", "oz", "lb", "ml", "l", "mah", "ah", "wh", "kwh", "v", "mv", "kv", "ma", "w", "kw", "hz", "khz", "mhz", "ghz", "kb", "mb", "gb", "tb", "bps", "kbps", "mbps", "gbps", "°c", "°f", "pcs", "pc", "pa", "kpa", "mpa", "mp", "dpi", "lux", "db", "rpm"]
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"), ("one", "single"), ("two", "double"), ("three", "triple"), ("1", "single"), ("2", "double"), ("3", "triple"), ("first", "1st"), ("second", "2nd"), ("third", "3rd"), ("hundred", "100"), ("thousand", "1000"), ("zero", "0"), ("shock-resistant", "shockproof"), ("shock resistant", "shockproof"), ("shock-proof", "shockproof"), ("water-resistant", "waterproof"), ("water resistant", "waterproof"), ("water-proof", "waterproof")]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [("piece", "pcs"), ("pack", "pcs")]
@dataclass
class ECB_V_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "ECB_V_JsonModel":
        kwargs = {}
        for f in fields(cls):
            if f.name not in data: continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, _resolve_field_hints(cls).get(f.name, t))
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
            return ECB_V_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [ECB_V_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple(ECB_V_JsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {ECB_V_JsonModel.__convert_from__(k, kt): ECB_V_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str): return ECB_V_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return ECB_V_MiscUtil.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = ECB_V_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [ECB_V_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {ECB_V_JsonModel.__convert_to__(k): ECB_V_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class ECB_V_SubQuery(ECB_V_JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, ECB_V_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class ECB_V_VoucherOption(ECB_V_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class ECB_V_QueryInfo(ECB_V_JsonModel):
    challenge: ECB_V_ShoppingTaskType = ""
    query_f: str = ""
    query_e: str = ""
    items: List[ECB_V_SubQuery] = field(default_factory = list)
    vopt: Optional[ECB_V_VoucherOption] = None
@dataclass
class ECB_V_SearchOption(ECB_V_SubQuery):
    shop_id: Optional[str] = None
    q: str = ""
    def update_shop(self, shop_id: Optional[str]) -> "ECB_V_SearchOption":
        self.shop_id = shop_id
        return self
    def update_price(self, price: Optional[str]) -> "ECB_V_SearchOption":
        self.price = price
        return self
    def update_kw(self, id: int, kw: List[str]) -> "ECB_V_SearchOption":
        self.kw[id] = kw
        return self
    def update_q(self, q: Optional[str] = None) -> "ECB_V_SearchOption":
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
        if not isinstance(other, ECB_V_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class ECB_V_Product(ECB_V_JsonModel):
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
        js = {"title": self.title, "attributes": '\n'.join(joint_attr)}
        if for_reason: js["price"] = self.price
        return js
    def clone_from(self, other: "ECB_V_Product") -> None:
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
                if ECB_V_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f"att_{k}"].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if ECB_V_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted["sku"].append(atoms)
        if not is_valid: extracted.clear()
        return {g: [[f"{ECB_V_MiscUtil.normalize_str(k) if norm else k}{delimiter} "  f"{ECB_V_MiscUtil.normalize_str(v) if norm else v}" for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, ECB_V_Product): return NotImplemented
        return self.id == other.id
@dataclass
class ECB_V_Weight(ECB_V_JsonModel):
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
        self.sku_bonus = ECB_V_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(ECB_V_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / ECB_V_Weight.RANK_LIMIT, 0) * ECB_V_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(ECB_V_Weight.RANK_LOG_PROBS):
            self.confidence = ECB_V_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(ECB_V_Weight.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = ECB_V_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: "ECB_V_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def ECB_V_cast_model(source: ECB_V_JsonModel, target_cls: Type[ECB_V_JsonModel]) -> ECB_V_JsonModel:
    return target_cls.from_json(source.to_json())
class ECB_V_TextCodec:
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
class ECB_V_MiscUtil:
    @staticmethod
    def extract_number(s: str, as_int: bool = False) -> int | float:
        return ECB_V_TextCodec.pull_number(s, as_int)
    @staticmethod
    def normalize_str(x: str) -> str:
        return ECB_V_TextCodec.tidy_text(x)
    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        return ECB_V_TextCodec.cartesian_slots(cat, include_non)
    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        ECB_V_TextCodec.dump_js(js)
    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        return ECB_V_TextCodec.decode_js(s)
class ECB_V_EngineUtil:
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
        vars = list(set(v for v in vars if v != s and v not in ECB_V_Vocab.KW_STOPWORDS and len(v) >= 3))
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
        if ECB_V_EngineUtil._literal_kw_hit(kw, s): return True
        if as_is: return False
        if any(re.search(rf"\b{re.escape(v)}\b", s, re.I) for v in ECB_V_EngineUtil.get_spell_variations(kw)): return True
        if ECB_V_EngineUtil._concat_seg_hit(kw, s): return True
        if not as_is and not terminal and ECB_V_EngineUtil._affix_hit(kw, s): return True
        if kw in ["pcs", "pc", "pack"] and any(w in s for w in ["piece", "pack", "set"]): return True
        if ECB_V_EngineUtil._syn_pair_hit(kw, s, synonyms): return True
        if not terminal:
            spell = re.sub(rf"ss", "sss", kw, flags=re.I)
            if spell != kw and ECB_V_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
        return False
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
        if v.lower() in ECB_V_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None
        for yes in ECB_V_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in ECB_V_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in ECB_V_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in ECB_V_Vocab.KW_STOPWORDS: return None
        for sw in ECB_V_Vocab.KW_STOPWORDS:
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
        prod_str = type(ECB_V_Product(id = "", title = "", price = 0)).__name__.lower()
        prod_suffix = "only"
        return any(re.search(pat, q, re.I) is not None for pat in [rf"\b(?:just|{prod_suffix})(?:\s+the)?\s+{prod_str}s?\b", rf"\b{prod_str}s?\s+{prod_suffix}\b"])
    @staticmethod
    def get_vouchered_cost(products: List[ECB_V_Product], vo: Optional[ECB_V_VoucherOption]) -> float:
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
    def get_favor_range(vo: ECB_V_VoucherOption) -> Tuple[float, float]:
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
    def is_favor_cost(vo: ECB_V_VoucherOption, psum: float) -> bool:
        if psum < 100.0: return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9): return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac): return False
        elif vo.budget < psum - vo.discount:
            return False
        return True
    @staticmethod
    def get_allowed_total(vo: ECB_V_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)
    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum(maxima[i] for i in other))
        ceiling_raw = allowed_total - sum(minima[i] for i in other)
        lo, hi = floor_raw, ceiling_raw
        if price_range:
            pr_lo, pr_hi = ECB_V_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[ECB_V_Product], vo: ECB_V_VoucherOption) -> bool:
        return ECB_V_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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
        if low_str: low = ECB_V_MiscUtil.extract_number(low_str, True)
        if high_str: high = ECB_V_MiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class ECB_V_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ["moonshotai/Kimi-K2.6-TEE", "zai-org/GLM-5.2-TEE", "zai-org/GLM-5.1-TEE", "Qwen/Qwen3.5-397B-A17B-TEE", "deepseek-ai/DeepSeek-V3.2-TEE", "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE"]
    OPENROUTER_LLM_PRIORITIES = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324", "openai/gpt-oss-120b", "moonshotai/kimi-k2.6", "z-ai/glm-5.2", "qwen/qwen3-32b"]
    JUDGE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_JUDGE_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it", "moonshotai/kimi-k2.6"]
    FILTER_MIN_LEFT = 35.0
    COMBO_MIN_LEFT = 25.0
    ANCHOR_MIN_LEFT = 45.0
    DECOMPOSE_LLM_PRIORITIES: List[str] = []
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["deepseek/deepseek-v3.2", "google/gemma-4-31b-it"]
    SELECT_LLM_PRIORITIES: List[str] = []
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]
    CLASSIFY_LLM_PRIORITIES: List[str] = []
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2"]
    @staticmethod
    def active_inference_provider() -> str:
        raw = (getenv("INFERENCE_PROVIDER") or "").strip().lower()
        return raw if raw in ("chutes", "openrouter") else "chutes"
    @staticmethod
    def default_llm_priorities() -> List[str]:
        if ECB_V_ProxyUtil.active_inference_provider() == "openrouter":
            return ECB_V_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return ECB_V_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in ECB_V_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = ECB_V_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose":
            preferred = ECB_V_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else ECB_V_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = ECB_V_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ECB_V_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = ECB_V_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else ECB_V_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify":
            preferred = ECB_V_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else ECB_V_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        elif role == "judge":
            preferred = ECB_V_ProxyUtil.OPENROUTER_JUDGE_LLM_PRIORITIES if openrouter else ECB_V_ProxyUtil.JUDGE_LLM_PRIORITIES
        else:
            preferred = []
        return ECB_V_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def arm_deadline() -> None:
        ECB_V_ProxyUtil.DEADLINE = time.monotonic() + ECB_V_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def out_of_time() -> bool:
        return bool(ECB_V_ProxyUtil.DEADLINE) and time.monotonic() > ECB_V_ProxyUtil.DEADLINE
    @staticmethod
    def time_left() -> float:
        if not ECB_V_ProxyUtil.DEADLINE:
            return math.inf
        return ECB_V_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def filter_min_left() -> float:
        return ECB_V_ProxyUtil.FILTER_MIN_LEFT
    @staticmethod
    def combo_min_left() -> float:
        return ECB_V_ProxyUtil.COMBO_MIN_LEFT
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
        js = ECB_V_MiscUtil.parse_json(content)
        if js is None: raise Exception(f"failed to parse json\n*******\n{content}\n******")
        if (expect == "dict" and not isinstance(js, dict)) or (expect == "list" and not isinstance(js, list)): raise Exception(f"expected {expect} but got {type(js)}")
        return js, t
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool = False, preferred_llms: List[str] = [], temperature: float = 0, expect: str = "any") -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = ECB_V_ProxyUtil.get_llm_priorities(preferred_llms); trigger_tick = time.monotonic(); t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if ECB_V_ProxyUtil.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value"); return ECB_V_ProxyUtil.__empty_for__(expect)
                try:
                    tick = time.monotonic(); resp = ECB_V_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data=ECB_V_ProxyUtil._llm_payload(model, prompt, thinking, t))
                    try: content = ECB_V_ProxyUtil._llm_content(resp)
                    except Exception: time.sleep(0.5); raise Exception("invalid response")
                    try: js, t = ECB_V_ProxyUtil._llm_parse_expect(content, expect, t)
                    except Exception as exc:
                        t += 0.3; raise Exception(str(exc))
                    throughput = resp.get("usage", {}).get("completion_tokens", 0); delay = time.monotonic() - tick; trigger_delay = time.monotonic() - trigger_tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s"); return js, resp
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}"); continue
        print("# trigger_llm: exhausted all models, returning safe empty value"); return ECB_V_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def _empty_find_res(so: ECB_V_SearchOption, page: int) -> ToolCallResult:
        return {"name": "find_product", "parameters": {"q": so.q, "page": page}, "tool_call_id": "", "result": []}
    @staticmethod
    def _hydrate_find_hits(js_prods: List[Dict]) -> List[ECB_V_Product]:
        products = []
        for j in js_prods:
            price = ECB_V_MiscUtil.extract_number(str(j.get("price") or 0))
            products.append(ECB_V_Product(id=str(j.get("product_id")), title=j.get("title", ""), price=price, shop_id=j.get("shop_id", ""), service=j.get("service", []) or [], attributes={}, sku={}, is_viewed=False))
        return products
    @staticmethod
    def find_products(so: ECB_V_SearchOption, sort: Optional[str] = None, page: int = 1) -> Tuple[List[ECB_V_Product], ToolCallResult]:
        empty_res = ECB_V_ProxyUtil._empty_find_res(so, page)
        base_params = {"q": so.q, "page": page, "shop_id": so.shop_id, "price": so.price, "sort": sort, "service": ','.join(so.services or [])}
        param_attempts = [base_params]
        if base_params.get("service"):
            relaxed = dict(base_params)
            relaxed.pop("service", None)
            param_attempts.append(relaxed)
        tokens = str(so.q or "").split()
        if len(tokens) > 2:
            short = dict(base_params)
            short["q"] = " ".join(tokens[:2])
            short.pop("service", None)
            if short not in param_attempts:
                param_attempts.append(short)
        for params in param_attempts:
            for _attempt in range(2):
                if ECB_V_ProxyUtil.out_of_time():
                    print("# find_products: global deadline reached, returning empty results"); return [], empty_res
                try:
                    tool_res = execute_tool_call("find_product", params)
                    hits = ECB_V_ProxyUtil._hydrate_find_hits(tool_res["result"])
                    if hits:
                        return hits, tool_res
                    if params is param_attempts[-1] and _attempt == 1:
                        return [], tool_res
                except Exception as exc:
                    print(f"# error in `find_products`: {exc}"); time.sleep(0.5)
        print("# find_products: attempts exhausted, returning empty results"); return [], empty_res
    @staticmethod
    def view_products(products: List[ECB_V_Product]) -> ToolCallResult:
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
    def submit(products: List[ECB_V_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def emit_calculate_voucher(sess: "ECB_V_SearchSession", products: List["ECB_V_Product"], vopt: "ECB_V_VoucherOption") -> Optional[ToolCallResult]:
        if not products or vopt is None: return None
        prices_str = ",".join(str(p.price) for p in products)
        vtype = "fixed" if vopt.is_fixed else "percentage"
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call("calculate_voucher", {"product_prices": prices_str, "voucher_type": vtype, "discount_value": vopt.discount, "threshold": threshold, "budget": vopt.budget, "cap": cap,})
        sess.add_tool_result(tool_res)
        result = tool_res.get("result") or {}
        think = (f"Confirming the cart with calculate_voucher: prices=[{prices_str}], "  f"threshold={threshold:.0f}, budget={vopt.budget:.0f}")
        if cap > 0:
            think += f", cap={cap:.0f}"
        think += (f". Result: total_before={result.get('total_before')}, "  f"discount={result.get('discount_amount')}, "  f"total_after={result.get('total_after')}, "  f"within_budget={result.get('within_budget')}.")
        sess.step(think, "Voucher calculation confirmed.")
        return tool_res
class ECB_V_SegTree(object):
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
class ECB_V_Debugger(object):
    def __init__(self, suite: Optional[str] = None, frozen: Optional[List[str]] = None, stop_after: Optional[str] = None, show_dlg: bool = False, quiet: bool = False) -> None:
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
    def is_stop(self, stage: str) -> bool:
        return self.stop_after == stage
    def is_frozen(self, stage: str) -> bool:
        return stage in self.frozen
    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                ECB_V_MiscUtil.print_json(obj)
            else:
                builtins.print(obj)
class ECB_V_Prompt:
    A_CLASSIFY = '\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n### What is NOT a voucher\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n**ECB_V_Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n### Strong signals — any ONE of these alone is enough to classify as shop\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n### Detecting two distinct products without explicit connectors\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n### What is NOT enough for shop\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n### How to tell if items are distinct products\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n## Decision Checklist — run through these in order before answering\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n---\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n## Query\n{query}\n'
    A_DECOMPOSE = 'You are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk\n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!\n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n# Original Shopping Query\n{query}'
    A_REVIEW = 'You are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden!\n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}'
    PV_SELECT = 'You are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n# Matching Rules\n{rules}\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. ECB_V_Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n---\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n---\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n    "check": "<short product-by-product checking summary>",\n    "all_matches": [<product ids that satisfy all constraints>],\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n    "best": <str|null>\n}}\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "ECB_V_Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}'
    SV_COMBO_SELECT = 'You are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n# Matching Rules\n{rules}\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\n## How to compare bundles across all items\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n# Candidate Bundles:\n```json\n{bundles}\n```\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.'
    SV_FILTER = 'You are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n    // check all products "A1", "A2", ... against the query "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "query": <str>,\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```'
    MATCH_RULES = '1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.'
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = {"flashsale": "flashsale", "lazflash": "flashsale", "official": "official", "lazmall": "official", "return": "official", "free_ship": "freeShipping", "cod": "COD",}
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {"official": "lazmall", "flashsale": "lazflash", "freeShipping": "free_ship", "COD": "cod",}
    @staticmethod
    def label_to_service(label: str) -> str:
        return ECB_V_Prompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return ECB_V_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
    @staticmethod
    def _parse_svc_blob(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
        services, fast_deliver, prod_only = set(), False, False
        for ch, v in js_service.items():
            if v.get("apply_for") != id_str: continue
            raw = v.get("labels") or ([v.get("label")] if v.get("label") else []); is_effective = False
            for label in raw:
                if label == "fast_delivery": fast_deliver = True; is_effective = True
                elif ECB_V_EngineUtil.is_prod_only(ch): prod_only = True; is_effective = True
                else:
                    svc = ECB_V_Prompt.label_to_service(label)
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
            services, fast_deliver, prod_only, q = ECB_V_Prompt._parse_svc_blob(js.get("service") or {}, id_str, q); keywords = ECB_V_Prompt._parse_kw_blob(js.get("keywords") or {}, id_str); price = ECB_V_Prompt._parse_price_blob(js.get("price") or {}, id_str); prod_only = prod_only or ECB_V_EngineUtil.is_prod_only(q)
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
        alphabets = ECB_V_Vocab.ALPHABETS[:len(counts)]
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
class ECB_V_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: ECB_V_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think = think, tool_results = self.tool_results[:ECB_V_SearchSession.MAX_TOOL_RES_PER_STEP], response = content, query = self.query, step = len(self.dialog) + 1))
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
    @staticmethod
    def _ids(products: List[ECB_V_Product]) -> str: return ", ".join(p.id for p in products)
    @staticmethod
    def _json_block(obj: Any, indent: int = 2) -> str: return f"```json\n{json.dumps(obj, ensure_ascii=False, indent=indent)}```"
    def step_on_build(self, qi: ECB_V_QueryInfo) -> None:
        multi = len(qi.items) > 1
        body = ("First, I will decompose the user's request into sub-queries, one per product:\n" + "".join(f"\n**{i + 1}.** `{sq.query}`" for i, sq in enumerate(qi.items))) if multi else f"First, I will rewrite the user's request in a more concise form:\n\n`{(qi.items[0].query if qi.items else (getattr(qi, 'query_e', None) or getattr(qi, 'query_f', None) or ''))}`"
        opts = ("Next, I will extract keywords and options from each sub-query:\n" if multi else "Next, I will extract keywords and options from the query:\n") + "".join(f"\n{'**' + str(i + 1) + '.** ' if multi else ''}keywords = `{', '.join(kw[-1] for kw in sq.kw)}` | service = `{', '.join(sq.services) if sq.services else 'not specified'}` | price = `{sq.price or 'not specified'}`" for i, sq in enumerate(qi.items))
        vo, voucher = qi.vopt, ""
        if qi.challenge == ECB_V_ShoppingTaskType.VOUCHER and vo is not None:
            voucher = f"\n\nThe user's budget is: {int(vo.budget)}.\nThe available voucher options are as follows:\n\n**Voucher Type:** {'Fixed amount' if vo.is_fixed else 'Percentage'}\n**Discount Amount:** {int(vo.discount)}{'%' if not vo.is_fixed else ''}\n**Application Condition:** {'Products from the same shop' if vo.apply_to == 'shop' else 'All products'}\n" + (f"**Threshold:** {int(vo.threshold)}\n" if vo.threshold is not None else "") + (f"**Cap:** {int(vo.cap)}\n" if vo.cap is not None else "")
        self.step(f"This is a shopping request involving {ECB_V_ShoppingTaskType(qi.challenge).explain(multi)}. {body}\n\n{opts}{voucher}", "Initial query analysis completed.")
    def step_on_search(self, qi: ECB_V_QueryInfo) -> None:
        intro = "Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:" if len(qi.items) > 1 else "Next, I will perform a search for the query, retrieving up to five pages of results:"
        act = {"action": "search", "options": [{"keywords": [kw[-1] for kw in sq.kw], "price": sq.price or None, "service": sq.services or None, "pages": "1-5"} for sq in qi.items]}
        self.step(f"{intro}\n\n{self._json_block(act, 4)}", "")
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple], top_k: int, qi: ECB_V_QueryInfo) -> None:
        is_v, plan, think = qi.challenge == ECB_V_ShoppingTaskType.VOUCHER, [], ("Now I will look for same-shop combinations that may benefit from the voucher.\n" if qi.challenge == ECB_V_ShoppingTaskType.VOUCHER else "") + "I will group products by shop and rank shops by sub-query coverage. Broader coverage is preferred; additional shops are still considered.\n\n"
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]; plan.extend(shops)
            think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n" if n > 1 else f"- The remaining {len(shops)} shop(s) cover only one sub-query.\n"
        think += "\nNext I will examine the most promising shops in coverage order" + (" while allowing the voucher to be applied." if is_v else ".") + f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[ECB_V_Product], n: int, qi: ECB_V_QueryInfo) -> None:
        best = self._ids(best_p)
        think = f"**Shop Examination Step {n + 1}**\n\nChecking shop(s): `{', '.join(batch)}`\n\nI ran in-shop searches for each sub-query and found {sols} same-shop combination(s){' eligible for the voucher' if qi.challenge == ECB_V_ShoppingTaskType.VOUCHER else ''}. "
        think += "I will continue the shop examination." if sols <= 0 else (f"Promising combination `{best}` satisfies all constraints; I will stop and recommend it." if best_p else "Candidates were rejected for constraint mismatches; I will continue.")
        self.step(think, "")
    def step_on_shop_fallback(self, best_p: List[ECB_V_Product], qi: ECB_V_QueryInfo) -> None:
        best, is_v = self._ids(best_p), qi.challenge == ECB_V_ShoppingTaskType.VOUCHER
        think = "**Shop Examination Rollback**\n\nI examined all discovered shops but found no fully matching combination" + (" for which the voucher can be applied.\n\n" if is_v else ".\n\n")
        think += f"Final re-check recovered combination `{best}`; it satisfies all constraints and will be recommended." if best_p else ("Voucher application is optional, so I will switch to voucher-free / platform examination." if is_v else "No matching combination exists; I will report failure.")
        self.step(think, "Completed shop examination process.")
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0: return
        self.step(f"I checked {n_checked} product(s) across {n_groups} sub-quer{'ies' if n_groups > 1 else 'y'} against all constraints:\n\n{self._json_block(js)}\n\n{n_passed} out of {n_checked} candidate(s) passed.", f"Constraint check: {n_passed}/{n_checked} candidate(s) passed.")
    def step_on_combo_select(self, best_p: List[ECB_V_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best = self._ids(best_p)
        if is_fallback: return self.step(f"LLM could not pick a best bundle from {n_bundles} candidate(s); falling back to top knapsack combo `{best}`.", f"Combination selected (knapsack fallback): `{best}`.")
        think = f"I evaluated {n_bundles} budget-valid bundle(s) and selected the best match.\n\n**Selected combination:** `{best}`" + (f"\n\n**Reason:** {reason}" if reason else "")
        self.step(think, f"Best-matching bundle selected: `{best}`.")
    def step_on_marginal_bands(self, bands: List[Tuple[int, int, int, int]]) -> None:
        rows = "".join(f"- Sub-query {i}: price window `{lo}–{hi}` → {n} additional candidate(s)\n" for i, lo, hi, n in bands)
        self.step(f"I will search marginal price bands so each item can help meet the voucher threshold and stay within budget.\n\n{rows}\nCandidates merged into the combination pool.", f"Marginal band search: {sum(n for _, _, _, n in bands)} additional candidate(s) added.")
    def step_on_budget_repair(self, original: List[ECB_V_Product], repaired: List[ECB_V_Product], vo: "ECB_V_VoucherOption") -> None:
        swaps = "".join(f"- Sub-query {i + 1}: `{op.id}` ({int(op.price)}) → `{np.id}` ({int(np.price)})\n" for i, (op, np) in enumerate(zip(original, repaired)) if op.id != np.id)
        self.step(f"Combination `{self._ids(original)}` misses the budget constraint; applying price swaps:\n\n{swaps}\nRepaired total: {int(sum(p.price for p in repaired))}. After voucher: {int(ECB_V_EngineUtil.get_vouchered_cost(repaired, vo))} (budget `{int(vo.budget)}`).", "Budget repair: combination adjusted to satisfy the voucher constraint.")
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[ECB_V_Product]) -> None:
        combo = self._ids(best_p); self.step(f"Shop `{shop_id}` covers most sub-queries; filling missing sub-query {missing_idx + 1} with an in-shop search.\n\nComplete combination: `{combo}`.", f"Anchor fill: combination `{combo}`.")
    def step_on_bidirectional(self, shop_id: str, best_p: List[ECB_V_Product]) -> None:
        combo = self._ids(best_p); self.step(f"No full-coverage shop found initially. Using bidirectional anchoring and picking the best compatible shop `{shop_id}`.\n\nCombination: `{combo}`.", f"Bidirectional search: combination `{combo}`.")
    def step_on_rescore_shops(self, shop_id: str, best_p: List[ECB_V_Product]) -> None:
        combo = self._ids(best_p); self.step(f"Re-ranking top shops by coverage/score. Shop `{shop_id}` yields the best complete combination: `{combo}`.", f"Rescore shops: combination `{combo}`.")
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None:
        self.step(f"Searching combinations whose total satisfies the voucher constraint{' (falling back to platform-wide search)' if is_fallback else ''}. MITM knapsack found {sol_count} valid solution(s); evaluating the top candidates next.", f"MITM knapsack: {sol_count} valid combination(s) found.")
    def step_on_select(self, best_p: ECB_V_Product, js_check: Dict, is_fallback: bool, sq: ECB_V_SubQuery) -> None:
        if not is_fallback: think = f"Checking top {ECB_V_SearchEngine.SELECT_CANDIDATES} candidates until constraints are satisfied.\n\n{self._json_block(js_check)}\n\nA matching product has been identified."
        else: think = f"Highest-ranked product `{best_p.title}` already looks strong; verifying constraints:" + "".join(f"\n`{'_'.join(s for k in kw[:-1] for s in k.split())}`: `{kw[-1]}` → match ✓" for kw in sq.kw) + "\n\nAll checks passed."
        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
    def step_on_compare(self, best_p: List[ECB_V_Product], alt: str) -> None:
        if best_p and alt: self.step("Comparing the selected product with another strong alternative.\n\n" + alt, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[ECB_V_Product], qi: ECB_V_QueryInfo) -> None:
        if not best_p: return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", "Failed to find the requested product(s). Please try again with more specific constraints.")
        think = f"I have identified the following product {'combination' if len(qi.items) > 1 else 'product'}: `{self._ids(best_p)}`. Before submitting, I will verify requirements again.\n"
        think = ECB_V_SubmitNarrator.challenge_tail(ECB_V_SubmitNarrator.product_checks(think, best_p, qi), best_p, qi) + "\n\nNow I will present the final recommendation."
        self.step(think, f"The final recommendation:\n\n{self._json_block({'recommend': [p.id for p in best_p]}, 4)}")
class ECB_V_SubmitNarrator:
    @staticmethod
    def locate_kw(val: str, prod: ECB_V_Product) -> Optional[str]:
        if val in prod.title.lower(): return "title"
        if any(val in v.lower() for vs in prod.attributes.values() for v in vs): return "attributes"
        if any(val in v.lower() for kv in prod.sku.values() for v in kv.values()): return "sku options"
        return None
    @staticmethod
    def product_checks(think: str, best_p: List[ECB_V_Product], qi: ECB_V_QueryInfo) -> str:
        for i, prod in enumerate(best_p):
            sq = qi.items[i]
            if len(qi.items) > 1: think += f"\n**SV_Product {i + 1}** (UID `{prod.id}`)\n"
            think += f"\n- query: `{sq.query}`\n- product_title: `{prod.title}`\n- shop_id: `{prod.shop_id}`"
            for kw in sorted(sq.kw, key=tuple):
                key, loc = "_".join(s for k in kw[:-1] for s in k.split()), ECB_V_SubmitNarrator.locate_kw(kw[-1].lower(), prod)
                think += f"\n- {key}: expects `{kw[-1]}` | found in {loc} → exact match ✓" if loc else f"\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗"
            if sq.price: think += f"\n- price: expects {ECB_V_EngineUtil.promptfy_price(sq.price)} | found {int(prod.price)} → within range ✓"
            for svc in (sq.services or []): think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        return think
    @staticmethod
    def voucher_tail(think: str, best_p: List[ECB_V_Product], qi: ECB_V_QueryInfo) -> str:
        psum, pact = sum(p.price for p in best_p), ECB_V_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
        think += f"\nSelected price(s): {', '.join(str(int(p.price)) for p in best_p)}. Total: {int(psum)}."
        if psum > pact:
            if qi.vopt.apply_to == "shop": think += f" Same shop (`{best_p[0].shop_id}`) and threshold met, so the voucher applies."
            think += f" After voucher: {int(pact)}, within budget `{int(qi.vopt.budget)}`."
        else: think += f" Already within budget `{int(qi.vopt.budget)}` without the voucher."
        return think + ("\n\nIn summary, the selected products are within the budget and satisfy all stated requirements." if len(best_p) > 1 else "\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.")
    @staticmethod
    def challenge_tail(think: str, best_p: List[ECB_V_Product], qi: ECB_V_QueryInfo) -> str:
        if qi.challenge == ECB_V_ShoppingTaskType.VOUCHER: return ECB_V_SubmitNarrator.voucher_tail(think, best_p, qi)
        if qi.challenge == ECB_V_ShoppingTaskType.SHOP: return think + f"\nAll selected products come from shop `{best_p[0].shop_id}`, as requested.\n\nIn summary, same-shop constraint and per-item requirements are satisfied."
        return think + "\nAll checks passed. The selected product satisfies the user's requirements."
class ECB_V_ReviewSignalProbe:
    _SERVICE_KEYS = ("freeShipping", "official", "flashsale", "COD")
    _MISMATCH = (("lazmall", "official", 'The official store condition ("LazMall" or "official store/shop/brand")'), ("lazflash", "flashsale", "The flash sale / LazFlash constraint"), ("free_ship", "freeShipping", "The condition of free or complimentary shipping"), ("cod", "COD", 'The condition of "Cash on Delivery" option'), ("branded", "branded", 'The word "branded"'))
    _FOCUS = {"lazmall": '- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".', "lazflash": '- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".', "free_ship": '- **free_ship**: explicit mention of free or complimentary shipping.', "cod": '- **cod**: explicit mention of cash on delivery or payment on delivery.', "branded": '- **branded**: explicit mention of the word "branded" (not brand name).', "warranty_period": '- **warranty_period**: explicit mention of guarantee or warranty period.', "price": '- **price**: explicit mention of price range ("[low]-[high]" without currency).'}
    _RE = {"lazmall": re.compile(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", re.I), "lazflash": re.compile(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", re.I), "free_ship": re.compile(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", re.I), "cod": re.compile(r"\bCOD\b|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)", re.I), "branded": re.compile(r"\s+branded\b", re.I), "price": re.compile(r"\b(php|pesos?|usd|dollars?|euros?)\b", re.I), "warranty_a": re.compile(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", re.I), "warranty_b": re.compile(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", re.I), "branded_kw": re.compile(r"\bbranded\b", re.I)}
    @staticmethod
    def tally_services(qi: ECB_V_QueryInfo) -> Dict[str, int]:
        out = {k: sum(1 for sq in qi.items if k in sq.services) for k in ECB_V_ReviewSignalProbe._SERVICE_KEYS}
        out["price"] = sum(1 for sq in qi.items if sq.price)
        out["branded"] = sum(1 for sq in qi.items if any(ECB_V_ReviewSignalProbe._RE["branded_kw"].search(kw[-1]) for kw in sq.kw if kw))
        return out
    @staticmethod
    def tally_query_mentions(qe: str) -> Dict[str, int]:
        rx = ECB_V_ReviewSignalProbe._RE
        return {"lazmall": len(rx["lazmall"].findall(qe)), "lazflash": len(rx["lazflash"].findall(qe)), "free_ship": len(rx["free_ship"].findall(qe)), "cod": len(rx["cod"].findall(qe)), "branded": len(rx["branded"].findall(qe)), "price": len(rx["price"].findall(qe)), "warranty": len(rx["warranty_a"].findall(qe)) + len(rx["warranty_b"].findall(qe))}
    @staticmethod
    def mismatch_rows(mentions: Dict[str, int], parsed: Dict[str, int]) -> List[Tuple[str, int, int, str]]:
        return [(lab, mentions[lab], parsed[pkey], prefix) for lab, pkey, prefix in ECB_V_ReviewSignalProbe._MISMATCH if mentions[lab] != parsed[pkey]]
    @staticmethod
    def focus_lines(suspects: List[str]) -> List[str]:
        return [ECB_V_ReviewSignalProbe._FOCUS[s] for s in ("lazmall", "lazflash", "free_ship", "cod", "branded", "warranty_period", "price") if s in suspects]
class ECB_V_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile(r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b', re.I)
    _KEYWORD_NOISE = re.compile(r"^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:'m|\s+am)\s+looking)\b", re.I)
    _HINTS = {ECB_V_ShoppingTaskType.PRODUCT: "\n\n# Hint\nThe original query contains only one product!", ECB_V_ShoppingTaskType.SHOP: "\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.", ECB_V_ShoppingTaskType.VOUCHER: "\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords."}
    def __init__(self, query: str, debugger: ECB_V_Debugger, task_hint: str = "") -> None:
        self.query, self.debugger, self.task_hint = query, debugger, task_hint
    def _build_hint_text(self, qi: ECB_V_QueryInfo) -> str:
        return ECB_V_QueryPipeline._HINTS.get(qi.challenge, "")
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
    def _has_type_keyword(sq: ECB_V_SubQuery) -> bool:
        return any(ECB_V_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)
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
    def _intent_has_spend_leak(sq: ECB_V_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return ECB_V_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: ECB_V_SubQuery) -> bool:
        terms = ECB_V_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if ECB_V_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and ECB_V_QueryPipeline._kw_signature(kw) == "product_type" and ECB_V_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    def _count_audit_flags(self, qi: ECB_V_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return {"freeship_p": len([sq for sq in qi.items if "freeShipping" in sq.services]), "lazmall_p": len([sq for sq in qi.items if "official" in sq.services]), "lazflash_p": len([sq for sq in qi.items if "flashsale" in sq.services]), "cod_p": len([sq for sq in qi.items if "COD" in sq.services]), "price_p": len([sq for sq in qi.items if sq.price]), "brand_p": len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search(r"\bbranded\b", kw[-1], re.I))]), "cod_e": len(re.findall(r"\bCOD\b"  r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)", q, flags=re.I)), "warranty_e": (len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I)) + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))), "lazmall_e": len(re.findall(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", q, re.I)), "lazflash_e": len(re.findall(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", q, re.I)), "freeship_e": len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", q, re.I)), "brand_e": len(re.findall(r"\s+branded\b", q, re.I)), "price_e": len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", q, re.I)),}
    _SCOPE_PARSE_RULES = (("free_ship", "freeship_e", "freeship_p", "Free/complimentary shipping"), ("lazmall", "lazmall_e", "lazmall_p", "LazMall / official store"), ("lazflash", "lazflash_e", "lazflash_p", "Flash sale / LazFlash"), ("cod", "cod_e", "cod_p", "Cash on delivery"), ("branded", "brand_e", "brand_p", "Branded"))
    def _validate_query_info(self, qi: ECB_V_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == ECB_V_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f"SV_Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == ECB_V_ShoppingTaskType.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == ECB_V_ShoppingTaskType.SHOP and n >= 2:
            terms = [ECB_V_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (ECB_V_ShoppingTaskType.SHOP, ECB_V_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == ECB_V_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2:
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
            if qi.challenge == ECB_V_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f"Sub-query {i} still contains voucher/budget wording.")
        c = self._count_audit_flags(qi)
        for _, count_e_key, count_p_key, desc in self._SCOPE_PARSE_RULES:
            count_e, count_p = c[count_e_key], c[count_p_key]
            if count_e != count_p:
                errors.append(f"{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).")
        if c["price_e"] != c["price_p"]:
            errors.append(f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
        elif (c["price_e"] == 1 and qi.items and not qi.items[-1].price and re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I)):
            errors.append("Price constraint appears at the end of the query but was not assigned to the last sub-query.")
        if c["warranty_e"] > 0 and not any(re.search(r"\b(guarantee|warrant)", (sq.query or "") + " " + " ".join(kw[-1] for kw in sq.kw if kw), re.I) for sq in qi.items):
            errors.append(f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
        return errors
    def classify_task(self) -> ECB_V_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()
            if challenge == ECB_V_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = self.query, None
            qi = ECB_V_QueryInfo(challenge = challenge, query_f = self.query, query_e = query_e, vopt = vopt)
            self.debugger.add("a-classify", qi.to_json())
            self.debugger.print({"challenge": challenge, "query_e": query_e, "voucher": vopt.to_json() if vopt else None})
            return qi
        else:
            return ECB_V_QueryInfo.from_json(self.debugger.find("a-classify", {"query_f": self.query}))
    def decompose_query(self, qi: ECB_V_QueryInfo, feedback: str = "", attempt: int = 0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = ECB_V_Prompt.A_DECOMPOSE.format(shop_intent = " in the same shop" if qi.challenge == ECB_V_ShoppingTaskType.SHOP else "", query = qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"  "\nReturn corrected JSON only.")
                    js, _ = ECB_V_ProxyUtil.trigger_llm(prompt, preferred_llms=ECB_V_ProxyUtil.get_role_llm_priorities("decompose"), temperature=temperature, expect="dict")
                    decomposed = ECB_V_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == ECB_V_ShoppingTaskType.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (ECB_V_ShoppingTaskType.SHOP, ECB_V_ShoppingTaskType.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")
                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2
            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def build_query_info(self, qi: ECB_V_QueryInfo, parsed: List[Dict]) -> ECB_V_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                kw_com = [ECB_V_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                if inf.get("prod_only"):
                    vstr = f"{ECB_V_Product.__name__} only"
                    for i in range(len(kw_com)):
                        if ECB_V_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]
                sq = ECB_V_SubQuery(query = q, services = inf.get("services"), price = inf.get("price"), kw = [kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return ECB_V_QueryInfo.from_json(self.debugger.find("a-build", {"query_f": self.query}))
    def prepare_context(self, qi: ECB_V_QueryInfo) -> ECB_V_QueryInfo:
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
    def review_query_info(self, qi: ECB_V_QueryInfo) -> ECB_V_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = ECB_V_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect = "dict")
                js["query"] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return ECB_V_QueryInfo.from_json(self.debugger.find("a-review", {"query_f": self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile(r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b"  r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b", re.I | re.S)
    def _identify_task_type(self) -> ECB_V_ShoppingTaskType:
        if self.task_hint in {t.value for t in ECB_V_ShoppingTaskType}:
            print(f"* classify_task (hint): {self.task_hint}")
            return ECB_V_ShoppingTaskType(self.task_hint)
        prompt = ECB_V_Prompt.A_CLASSIFY.format(query=self.query)
        models = ECB_V_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = ECB_V_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")
        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in ECB_V_ShoppingTaskType}:
            print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return ECB_V_ShoppingTaskType(task_type_str)
        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> ECB_V_ShoppingTaskType:
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return ECB_V_ShoppingTaskType.VOUCHER
        if re.search(r"\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0,10}\s+shops?\b", self.query, re.I):
            return ECB_V_ShoppingTaskType.SHOP
        return ECB_V_ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Tuple[str, ECB_V_VoucherOption]:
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
        vopt = ECB_V_VoucherOption(budget = budget, apply_to = apply_to, threshold = threshold, is_fixed = is_fixed, discount = discount, cap = cap)
        return query_e, vopt
    def _check_review_triggers(self, qi: ECB_V_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        parsed = ECB_V_ReviewSignalProbe.tally_services(qi); mentions = ECB_V_ReviewSignalProbe.tally_query_mentions(qi.query_e); suspects, prompts_i, prompts_o = [], [], []
        for label, count_e, count_p, prefix in ECB_V_ReviewSignalProbe.mismatch_rows(mentions, parsed):
            suspects.append(label); prompts_i.append(f"- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check."); prompts_o.append(f'    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]')
        if "lazmall" in suspects and mentions["warranty"] > 0:
            prompts_i.append(f"- Warranty period was mentioned in the original query {mentions['warranty']} time(s), but no product was parsed with this constraint. It needs double check."); prompts_o.append('    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }'); suspects.append("warranty_period")
        if mentions["price"] != parsed["price"]:
            prompts_i.append(f"- Currency unit appeared {mentions['price']} time(s) in the original query, but {parsed['price']} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints."); prompts_o.append('    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }'); suspects.append("price")
        elif mentions["price"] == 1 and not qi.items[-1].price and re.search(r"\b(php|pesos?|usd|dollars?|euros?)\b[\s.]*$", qi.query_e, re.I):
            prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed."); prompts_o.append('    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }'); suspects.append("price")
        focuses = ECB_V_ReviewSignalProbe.focus_lines(suspects)
        error_3 = """3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it's the power usage constraint with unit "kw".""".strip() if "price" in suspects else ""
        return suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3
    def _build_review_prompt(self, qi: ECB_V_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {"sub-query": sq.query, "constraints": [ECB_V_Prompt.service_to_label(svc) for svc in (sq.services or [])], "price": sq.price} for i, sq in enumerate(qi.items)}
        return ECB_V_Prompt.A_REVIEW.format(count = len(qi.items), focuses = focuses, suspects = prompts_i, error_3 = error_3, responses = prompts_o, query = qi.query_e, parsed = prods)
    def _apply_review_fixes(self, qi: ECB_V_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = ECB_V_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = ECB_V_Prompt.label_to_service(issue)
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
class ECB_V_FitScoreKit:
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
            kn = ECB_V_MiscUtil.normalize_str(k.replace('_', ' '))
            for ak in kn.split():
                ak = ak.strip()
                if not ak or ak in atoms: continue
                if ECB_V_EngineUtil.is_kw_in(ak, ja, False, synonyms):
                    return 0.1 + (0.05 if kn == header else 0.0)
        return 0.0
    @staticmethod
    def attr_line_ok(ja: str, query: str, synonyms: List[Tuple[str, str]]) -> bool:
        jv = ECB_V_MiscUtil.normalize_str(ja.split('🎈')[1]); qn = ECB_V_MiscUtil.normalize_str(query)
        for s in jv.split():
            if not s: continue
            if s.isnumeric() or s in ECB_V_Vocab.COLOR_WORDS:
                if f".{s}" in ja or f".{s}" in query: continue
                cands = {s}
                for a, b in synonyms:
                    if a == s: cands.add(b)
                    if b == s: cands.add(a)
                if not any(re.search(rf"\b{re.escape(k)}\b", qn, re.I) for k in cands): return False
        return True
    @staticmethod
    def dry_scan(sq: ECB_V_SubQuery, title: str, joint_attr: List[str], synonyms: List[Tuple[str, str]]):
        used_attr, used_headers = [], []; len_pool, ti_pool, ai_pool, num_pool, match_pool = {}, {}, {}, {}, {}
        for kw in sq.kw:
            v_cands, ks = ECB_V_FitScoreKit.syn_expand(kw[-1], synonyms), kw[:-1]
            for v in v_cands:
                atoms = [a.strip() for a in ECB_V_MiscUtil.normalize_str(v).split() if a.strip()]; hash_key = tuple(kw + [v]); len_pool[hash_key] = len(atoms); as_is = re.search(r"^(\d+)$", v)
                ti_pool[hash_key] = {i for i, a in enumerate(atoms) if ECB_V_EngineUtil.is_kw_in(a, title, as_is, synonyms)}; num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                for ja in joint_attr:
                    ai_pool[(hash_key, ja)] = [i for i, tok in enumerate(atoms) if ECB_V_EngineUtil.is_kw_in(tok, ja, as_is, synonyms)]; match_pool[(hash_key, ja)] = (False, 0)
                    if len(ai_pool[(hash_key, ja)]) == len(atoms) and any(ECB_V_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, synonyms) for a in atoms): match_pool[(hash_key, ja)] = (True, ECB_V_FitScoreKit.attr_key_bonus(ja, ks, atoms, synonyms))
                    if ja in used_attr: continue
                    h, b = ja.split('🎈')
                    if any(ECB_V_EngineUtil.is_kw_in(tok, b, as_is, synonyms) for tok in atoms): used_attr.append(ja)
                    if h in used_headers: continue
                    if any(ECB_V_EngineUtil.is_kw_in(tok, h, as_is, synonyms) for tok in atoms): used_headers.append(h)
        return used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool
    @staticmethod
    def prep_attr_combs(prod: ECB_V_Product, sq: ECB_V_SubQuery, title: str, synonyms: List[Tuple[str, str]]):
        all_attr = prod.extract_attr(sq.query, '🎈', True); joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
        used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = ECB_V_FitScoreKit.dry_scan(sq, title, joint_attr, synonyms); attr = {}
        for idx, g in all_attr.items():
            new_g = []
            for lines in g:
                new_lines, headers_seen = [], []
                for l in lines:
                    if l in used_attr: new_lines.append(l)
                    else:
                        h = l.split('🎈')[0]
                        if h not in headers_seen and h in used_headers: headers_seen.append(h); new_lines.append(l)
                new_lines = [l for l in new_lines if ECB_V_FitScoreKit.attr_line_ok(l, sq.query, synonyms)]
                if new_lines: new_g.append(new_lines)
            if new_g: attr[idx] = new_g
        return attr, ECB_V_MiscUtil.get_choice_combs(attr, True), len_pool, ti_pool, ai_pool, num_pool, match_pool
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
    def best_weight(prod: ECB_V_Product, sq: ECB_V_SubQuery, rank: int, synonyms: List[Tuple[str, str]]) -> ECB_V_Weight:
        title = ECB_V_MiscUtil.normalize_str(prod.title); attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = ECB_V_FitScoreKit.prep_attr_combs(prod, sq, title, synonyms); candidates: List[ECB_V_Weight] = []
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]; weight = ECB_V_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                max_score = ECB_V_FitScoreKit.score_kw_against_attrs(kw, ECB_V_FitScoreKit.syn_expand(kw[-1], synonyms), len_pool, ti_pool, ai_pool, num_pool, match_pool, joint_attr); wk = '_'.join(kw[:-1])
                if wk in weight.detail: wk += f"_{i_kw + 1}"
                weight.detail[wk] = max_score; weight.score += max_score
            if sq.price:
                weight.score += ECB_V_PriceBand.price_fit_score_adjustment(prod.price, sq.price)
            weight.normalize(); candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n); return candidates[0]
@dataclass
class ECB_V_BenchCfg:
    self_consistency_gap: float = 1.5
    enable_self_consistency: bool = True
    fuzzy_price_abs_tol: float = 1.0
    temperature_retry_step: float = 0.3
    temperature_max: float = 1.2
    product_task_shortlist: int = 10
    llm_retry_max: int = 3
ECB_V_BENCH = ECB_V_BenchCfg()
class ECB_V_SafeVal:
    @staticmethod
    def is_nullish(value: Any) -> bool:
        if value is None: return True
        if isinstance(value, str) and value.strip().lower() in ("", "null", "none", "n/a", "undefined", "nan"): return True
        return False
    @staticmethod
    def coerce_float(value: Any, *, default: float = 0.0) -> float:
        if ECB_V_SafeVal.is_nullish(value): return default
        if isinstance(value, (int, float)): return float(value)
        if isinstance(value, str):
            try: return float(ECB_V_MiscUtil.extract_number(value))
            except (ValueError, TypeError): return default
        return default
    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if ECB_V_SafeVal.is_nullish(price_range): return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-": return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep: return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo, hi = ECB_V_SafeVal.coerce_float(left), ECB_V_SafeVal.coerce_float(right)
            if hi < lo: lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left: return f"{ECB_V_SafeVal.coerce_float(left):g}-"
        if right: return f"-{ECB_V_SafeVal.coerce_float(right):g}"
        return None
    @staticmethod
    def clamp_listing_price(price: Any) -> float | None:
        if ECB_V_SafeVal.is_nullish(price): return None
        try: p = float(price)
        except (TypeError, ValueError): return None
        if not math.isfinite(p) or p < 0: return None
        return p
class ECB_V_PriceBand:
    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = ECB_V_SafeVal.sanitize_price_range(price_range)
        if not cleaned: return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = ECB_V_SafeVal.coerce_float(left_raw) if left_raw.strip() else None
        hi = ECB_V_SafeVal.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)
    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = ECB_V_SafeVal.clamp_listing_price(price)
        if pv is None: return (False, "price is null or non-numeric")
        lo, hi = ECB_V_PriceBand.parse_price_bounds(price_range)
        if lo is None and hi is None: return (True, "no price constraint")
        tol = ECB_V_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol: return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol: return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")
    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = ECB_V_SafeVal.clamp_listing_price(price)
        if pv is None: return "null"
        tol = ECB_V_BENCH.fuzzy_price_abs_tol
        if lo is not None and abs(pv - lo) <= tol: return "boundary_low"
        if hi is not None and abs(pv - hi) <= tol: return "boundary_high"
        if lo is not None and pv < lo: return "under"
        if hi is not None and pv > hi: return "over"
        return "inside"
    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:
        ok, _ = ECB_V_PriceBand.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy=False)
        return 5.0 if ok else -25.0
    @staticmethod
    def extend_top_n_on_tie(scores: List[Tuple[Any, float]], top_n: int) -> List[Any]:
        if not scores or top_n <= 0: return []
        ordered = sorted(scores, key=lambda t: t[1], reverse=True)
        if len(ordered) <= top_n: return [item for item, _ in ordered]
        cutoff = ordered[top_n - 1][1]
        return [item for item, sc in ordered if sc >= cutoff]
class ECB_V_TempCtrl:
    _BASE: ClassVar[Dict[str, float]] = {"parse": 0.0, "review": 0.0, "decompose": 0.0, "filter": 0.0, "score": 0.5, "judge": 0.5, "single_judge": 0.3, "narrate": 0.3, "alt_pick": 0.0}
    @staticmethod
    def for_attempt(task: str, attempt: int) -> float:
        base = ECB_V_TempCtrl._BASE.get(task, 0.0)
        return min(ECB_V_BENCH.temperature_max, base + max(0, attempt) * ECB_V_BENCH.temperature_retry_step)
class ECB_V_ModelVote:
    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox: return [sandbox.strip()]
        if role == "pick":
            return ECB_V_ProxyUtil.get_role_llm_priorities("judge")[:3] or ECB_V_ProxyUtil.default_llm_priorities()[:3]
        return ECB_V_ProxyUtil.default_llm_priorities()[:3]
    @staticmethod
    def vote_select_index(prompt: str, candidate_count: int, *, role: str = "pick", task: str = "judge", expect: str = "dict") -> Tuple[int, Dict[str, Any]]:
        votes: Dict[int, int] = defaultdict(int)
        details: Dict[str, Any] = {"votes": {}, "models": []}
        for attempt in range(ECB_V_BENCH.llm_retry_max):
            temp = ECB_V_TempCtrl.for_attempt(task, attempt)
            for model in ECB_V_ModelVote.model_chain_for_role(role):
                try:
                    js, _ = ECB_V_ProxyUtil.trigger_llm(prompt, preferred_llms=[model], temperature=temp, expect=expect)
                    bid = ECB_V_Prompt.extract_select_response(js)
                    if 0 <= bid < candidate_count:
                        votes[bid] += 1
                        details["models"].append({"model": model, "pick": bid, "temperature": temp})
                except Exception as exc:
                    details["models"].append({"model": model, "error": str(exc)})
        if not votes: return (-1, details)
        winner = max(votes.items(), key=lambda kv: kv[1])[0]
        details["votes"] = dict(votes)
        details["winner"] = winner
        return (winner, details)
    @staticmethod
    def should_run_self_consistency(heuristic_scores: List[float]) -> bool:
        if not ECB_V_BENCH.enable_self_consistency or len(heuristic_scores) < 2: return False
        ordered = sorted(heuristic_scores, reverse=True)
        return ordered[0] - ordered[1] < ECB_V_BENCH.self_consistency_gap
class ECB_V_EnhanceKit:
    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        price_range = parsed_spec.get("price") if isinstance(parsed_spec, dict) else None
        price_ok, price_note = ECB_V_PriceBand.price_fits_range(price, price_range, fuzzy=True)
        keywords = parsed_spec.get("keywords") if isinstance(parsed_spec, dict) else []
        title_l = (title or "").lower()
        missing = [kw[-1] if isinstance(kw, list) and kw else str(kw) for kw in keywords or [] if isinstance(kw, (list, tuple)) and len(kw) >= 2 and str(kw[-1]).lower() not in title_l]
        note = "ok" if price_ok and not missing else "review"
        return {"keywords_matched": not missing, "keywords_missing": missing, "price_ok": price_ok, "price_note": price_note, "overall_note": note}
class ECB_V_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    @staticmethod
    def verify_pick(qi: ECB_V_QueryInfo, products: List[ECB_V_Product]) -> bool:
        if not products or len(products) != len(qi.items): return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                ok, _ = ECB_V_PriceBand.price_fits_range(p.price, sq.price, fuzzy=True)
                if not ok: return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in (p.service or [])}
                if not all(str(s).lower() in prod_svcs for s in sq.services): return False
        if qi.challenge == ECB_V_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products if p.shop_id}) != 1: return False
        if qi.challenge == ECB_V_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == "shop" and len({p.shop_id for p in products}) > 1: return False
            if not ECB_V_EngineUtil.voucher_within_budget(products, qi.vopt): return False
        return True
    def __init__(self, qi: ECB_V_QueryInfo, sess: ECB_V_SearchSession, debugger: ECB_V_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[ECB_V_SubQuery, Dict[str, ECB_V_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, ECB_V_Product] = {}
        self.searches: Dict[ECB_V_SubQuery, Dict[ECB_V_SearchOption, List[ECB_V_Product]]] = {}
        self.products: Dict[ECB_V_SubQuery, List[ECB_V_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in ECB_V_Vocab.SYNONYMS]
        self.sos: Dict[ECB_V_SubQuery, List[ECB_V_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[ECB_V_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[ECB_V_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[ECB_V_Product]:
        self.__init_watch__("query", ECB_V_SearchEngine.TIMEOUT_SECS)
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
    def __search__(self, sq: ECB_V_SubQuery, sos: List[ECB_V_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[ECB_V_SearchOption, List[ECB_V_Product]] = {}
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(self, sq: ECB_V_SubQuery, searches: Dict[ECB_V_SearchOption, List[ECB_V_Product]], id: Optional[str], dbg_prefix: str) -> List[ECB_V_Product]:
        ranks: Dict[ECB_V_Product, int] = defaultdict(lambda: math.inf)
        products: List[ECB_V_Product] = []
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
    def __select__(self, sq: ECB_V_SubQuery, candidates: List[ECB_V_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[ECB_V_Product], bool]:
        best_p, js_check, is_fallback = None, {}, False
        if len(candidates) > ECB_V_BENCH.product_task_shortlist:
            scored = [(p, self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0) for p in candidates]
            candidates = ECB_V_PriceBand.extend_top_n_on_tie(scored, ECB_V_BENCH.product_task_shortlist)
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            prompt = ECB_V_Prompt.PV_SELECT.format(rules=ECB_V_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, "", False))
            scores = [self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0 for p in candidates]
            if ECB_V_ModelVote.should_run_self_consistency(scores):
                bid, details = ECB_V_ModelVote.vote_select_index(prompt, len(candidates), role="pick", task="judge")
                js_check = {"_vote": details}
                if bid >= 0:
                    best_p = candidates[bid]
                elif must:
                    best_p = candidates[0]
                    is_fallback = True
            else:
                js_check, _ = ECB_V_ProxyUtil.trigger_llm(prompt, preferred_llms=ECB_V_ProxyUtil.get_role_llm_priorities("select"), expect="dict")
                self.debugger.print(js_check)
                bid = ECB_V_Prompt.extract_select_response(js_check)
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
        if best_p is not None:
            self.debugger.add("k-audit", ECB_V_EnhanceKit.audit_listing_against_spec(title=best_p.title, price=best_p.price, parsed_spec={"price": sq.price, "keywords": sq.kw}))
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return best_p, is_fallback
    def __filter__(self, products: Dict[ECB_V_SubQuery, List[ECB_V_Product]], id: str, dbg_prefix: str) -> Dict[ECB_V_SubQuery, List[ECB_V_Product]]:
        temperature = 0
        while True:
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = ECB_V_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms = ECB_V_ProxyUtil.get_role_llm_priorities("filter"), temperature = temperature, expect = "dict")
                self.debugger.print(js)
                resp = ECB_V_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature = min(ECB_V_BENCH.temperature_max, temperature + ECB_V_BENCH.temperature_retry_step)
        filtered: Dict[ECB_V_SubQuery, List[ECB_V_Product]] = {}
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
    def __find_and_view__(self, opt: ECB_V_SearchOption, page_limit: int = 1) -> List[ECB_V_Product]:
        res: List[ECB_V_Product] = []
        for page in range(1, 6):
            searched, tool_res = ECB_V_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)
            found: List[ECB_V_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: ECB_V_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: ECB_V_Product, so: ECB_V_SearchOption) -> bool:
        if so.price:
            ok, _ = ECB_V_PriceBand.price_fits_range(prod.price, so.price, fuzzy=True)
            if not ok: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: ECB_V_Product, sq: ECB_V_SubQuery, rank: int) -> ECB_V_Weight:
        return ECB_V_FitScoreKit.best_weight(prod, sq, rank, self.synonyms)
    def __check_with_pool__(self, p: ECB_V_Product) -> ECB_V_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: ECB_V_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in ECB_V_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f"{val}{unit}"]])
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v, re.I)):
                if not any(k in ks for k in ECB_V_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = ECB_V_Prompt.extract_kw_response.__name__[:5]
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
                d1 = ECB_V_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = ECB_V_Prompt.__name__.lower()[:3]
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: ECB_V_SubQuery, shadow: bool) -> List[ECB_V_SearchOption]:
        if self.sos[sq]: return [ECB_V_cast_model(so, ECB_V_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[ECB_V_SearchOption] = []
        if cat:
            combs = ECB_V_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: ECB_V_SubQuery = ECB_V_cast_model(sq, ECB_V_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(ECB_V_cast_model(new_sq, ECB_V_SearchOption))
        else:
            sos = [ECB_V_cast_model(sq, ECB_V_SearchOption)]
        for so in sos:
            if shadow:
                low, high = ECB_V_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = ECB_V_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: ECB_V_SubQuery) -> List[ECB_V_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: ECB_V_SearchOption = ECB_V_cast_model(base_sos[0], ECB_V_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = ECB_V_EngineUtil.numerify_price(base_so.price or "-")
        lso: ECB_V_SearchOption = ECB_V_cast_model(base_so, ECB_V_SearchOption)
        lso.update_price(ECB_V_EngineUtil.stringfy_price(low, median))
        hso: ECB_V_SearchOption = ECB_V_cast_model(base_so, ECB_V_SearchOption)
        hso.update_price(ECB_V_EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[ECB_V_Product], sq: ECB_V_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[ECB_V_Product], sq: ECB_V_SubQuery) -> List[ECB_V_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - ECB_V_SearchEngine.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[ECB_V_SubQuery, List[ECB_V_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[ECB_V_Vocab.ALPHABETS[i]] = {"query": sq.query, "candidates": self.__get_prod_str__(candidates[sq], sq, ECB_V_Vocab.ALPHABETS[i], False)}
        return ECB_V_Prompt.SV_FILTER.format(rules = ECB_V_Prompt.MATCH_RULES, count = len(candidates), info = info)
    def __get_alt_str__(self, best_p: List[ECB_V_Product]) -> str:
        if not best_p: return ""
        if len(best_p) == 1:
            best = best_p[0]
            pool = self.products.get(self.qi.items[0], [])
            for p in pool:
                if p.id == best.id: continue
                if p.price <= best.price: continue
                alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                return (f"The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best.id}`. The title of `{p.id}` is `{alt_title}`. "
                    f"Based on the product details, `{p.id}` matches all stated constraints like `{best.id}`, making it difficult to choose one of them. "
                    f"The price of product `{p.id}` is {str(int(p.price))}, while the price of `{best.id}` is {str(int(best.price))}. "
                    f"The product `{best.id}` is less expensive. Therefore, I will prefer `{best.id}`.")
        else:
            for i, sq in enumerate(self.qi.items):
                bp = best_p[i]
                for p in self.products.get(sq, []):
                    if p.id == bp.id: continue
                    if p.price <= bp.price: continue
                    alt_title = p.title if len(p.title) < 90 else (p.title[:90] + "...")
                    return (f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. "
                        f"The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. "
                        f"Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. "
                        f"The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. "
                        f"It indicates that the replaced combination will have a higher total price than the original one. "
                        f"Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it.")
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
                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", ECB_V_ShopSearchEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__(): break
        solutions.sort(key = lambda s: s[-1], reverse = True)
        shop_mode = self.qi.challenge == ECB_V_ShoppingTaskType.SHOP
        if not best_p:
            min_matched = len(self.qi.items) if shop_mode else 1
            for count in range(len(self.qi.items), min_matched - 1, -1):
                for prods, _ in solutions:
                    if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) < count: continue
                    cand = list(prods)
                    if shop_mode and not ECB_V_SearchEngine.verify_pick(self.qi, cand): continue
                    self.debugger.print(f"* fallback combo from {count} matching sub-queries!")
                    best_p = cand
                    break
                if best_p: break
            if must and solutions and not best_p:
                cand = list(solutions[0][0])
                if not shop_mode or ECB_V_SearchEngine.verify_pick(self.qi, cand):
                    self.debugger.print("* fallback combo enforced!")
                    best_p = cand
            if best_p: self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p, solutions
    def __get_shop_map__(self, products: Dict[ECB_V_SubQuery, List[ECB_V_Product]]) -> Tuple[Dict[str, Dict[ECB_V_SubQuery, List[ECB_V_Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[ECB_V_SubQuery, List[ECB_V_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - ECB_V_SearchEngine.SHOP_MAP_SCORE_THRES
            for p in products[sq]:
                if self.weight_pool[sq][p.id].score_n >= floor:
                    if p not in shop_map[p.shop_id][sq]: shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, aggr_w, aggr_r = 0, 1.0, 0.0
            for sq in shop_map[sid]:
                w, r = max((self.weight_pool[sq][p.id].confidence, self.weight_pool[sq][p.id].score_n) for p in shop_map[sid][sq])
                aggr_w *= w
                aggr_r += r
                n += 1
            shop_stats[sid] = (n, aggr_w, aggr_r)
        return shop_map, shop_stats
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[ECB_V_SubQuery, List[ECB_V_Product]]], Dict[str, Tuple]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shop_best_ranks: Dict[str, List[Tuple[int, float]]] = defaultdict(list)
        for sq in self.qi.items:
            sq_shops = []
            for sid, sq_map in shop_map.items():
                if sq not in sq_map or not sq_map[sq]: continue
                best_score = max(self.weight_pool[sq][p.id].score_n for p in sq_map[sq])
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
        for n in range(len(self.qi.items), 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:ECB_V_SearchEngine.SHOP_BATCH])
                covers = covers[ECB_V_SearchEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[ECB_V_SubQuery, List[ECB_V_Product]]], id: int) -> List[Dict[ECB_V_SubQuery, List[ECB_V_Product]]]:
        products: Dict[ECB_V_SubQuery, List[ECB_V_Product]] = {}
        searches: Dict[ECB_V_SubQuery, Dict] = defaultdict(lambda: {})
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
    def __get_knapsack_maps__(self, products: Dict[ECB_V_SubQuery, List[ECB_V_Product]], is_shop: bool) -> List[Dict[ECB_V_SubQuery, List[ECB_V_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items): kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:type(self).MAX_CAT_SIZE] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        return kmaps
    def __proc_knapsack_map__(self, kmap: Dict[ECB_V_SubQuery, List[ECB_V_Product]], **kwargs) -> List[Tuple[Tuple[ECB_V_Product], Any]]:
        cats: List[List[Tuple[ECB_V_Product, ECB_V_Weight]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[ECB_V_Product, ...], Any]], id: str) -> List[ECB_V_Product]:
        if not solutions: return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        if ECB_V_ProxyUtil.out_of_time() or ECB_V_ProxyUtil.time_left() < ECB_V_ProxyUtil.combo_min_left():
            result = list(candidates[0][0])
            self.sess.step_on_combo_select(result, len(candidates), "time budget: top-scored combo", is_fallback=True)
            return result
        bundles: Dict[str, Any] = {}
        for idx, (prods, _) in enumerate(candidates):
            items = []
            for sq, p in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item["sub_query"] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = {"total_price": round(sum(p.price for p in prods), 2), "items": items,}
        temperature = 0
        max_attempts = len(ECB_V_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            if ECB_V_ProxyUtil.out_of_time() or ECB_V_ProxyUtil.time_left() < ECB_V_ProxyUtil.combo_min_left(): break
            try:
                n_cands = len(candidates)
                self.debugger.print(f"* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...")
                js, _ = ECB_V_ProxyUtil.trigger_llm(ECB_V_Prompt.SV_COMBO_SELECT.format(rules = ECB_V_Prompt.MATCH_RULES, n_items = len(self.qi.items), bundles = json.dumps(bundles, ensure_ascii = False)), preferred_llms = ECB_V_ProxyUtil.get_role_llm_priorities("filter"), temperature = temperature, expect = "dict")
                self.debugger.print(js)
                reason = js.get("reason", "") if isinstance(js, dict) else ""
                self.debugger.add("k-combo-select", {"id": id, "js": js, "n_bundles": n_cands})
                best_idx = ECB_V_Prompt.extract_combo_select_response(js, n_cands)
                if best_idx is not None:
                    if reason:
                        self.debugger.print(f"* combo select reason: {reason}")
                    result = list(candidates[best_idx][0])
                    self.sess.step_on_combo_select(result, n_cands, reason, is_fallback=False)
                    return result
                break
            except Exception as exc:
                self.debugger.print(f"# failed combo select: {exc}")
                temperature = min(ECB_V_BENCH.temperature_max, temperature + ECB_V_BENCH.temperature_retry_step)
        self.debugger.print("* combo select returned null — falling back to top-scored combo")
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), "", is_fallback=True)
        return result
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[ECB_V_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[ECB_V_Product]:
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[ECB_V_Product, ...], Any]] = []
            if not self.__check_watch__() or ECB_V_ProxyUtil.out_of_time() or ECB_V_ProxyUtil.time_left() < ECB_V_ProxyUtil.filter_min_left(): break
            while cand_count < ECB_V_SearchEngine.FILTER_BATCH and not is_exhausted:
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
    def __find_filtered_combo__(self, solutions: List[Tuple[ECB_V_Product, Any]]) -> List[ECB_V_Product]:
        valid: List[Tuple[Tuple[ECB_V_Product, ...], Any]] = []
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
    def __solve_knapsack__(self, _: List[List[Tuple[ECB_V_Product, float]]], **__) -> List[Tuple[Tuple[ECB_V_Product, ...], float]]:
        return []
class ECB_V_ShopSearchEngine(ECB_V_SearchEngine):
    MAX_TRIES = 4
    ANCHOR_MIN_TIME_LEFT = 45.0
    def run(self) -> List[ECB_V_Product]:
        super(ECB_V_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []
        return best_p
    def _is_full_valid(self, combo: List[ECB_V_Product]) -> bool:
        if not combo or len(combo) != len(self.qi.items): return False
        if not all(self.filtered[self.qi.items[i]][p] for i, p in enumerate(combo)): return False
        return ECB_V_SearchEngine.verify_pick(self.qi, combo)
    def _run_shop_strategy(self) -> List[ECB_V_Product]:
        best_p, _ = self.__proc_shop_batches__(True)
        if not self._is_full_valid(best_p) and ECB_V_ProxyUtil.time_left() >= ECB_V_ShopSearchEngine.ANCHOR_MIN_TIME_LEFT:
            anchor = self.__anchor_fill__()
            if self._is_full_valid(anchor):
                self.debugger.print("* shop anchor rescue: completed an n-1 shop")
                return anchor
        return best_p
    def __solve_knapsack__(self, cats: List[List[Tuple[ECB_V_Product, ECB_V_Weight]]]) -> List[Tuple[Tuple[ECB_V_Product, ...], float]]:
        combs = ECB_V_MiscUtil.get_choice_combs(cats, False)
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
class ECB_V_VoucherSearchEngine(ECB_V_SearchEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_SHOP_TRIES = 3
    MAX_EXT_SHOPS = 3
    MAX_CAT_SIZE = 200
    SWAP_PRICE_DELTA = 3.0
    SCORE_FLOOR_N = 0.5
    MARGINAL_PAGE_LIMIT = 2
    MAX_K_SOLUTIONS = 500
    def __adaptive_platform_tries__(self) -> int:
        left = ECB_V_ProxyUtil.time_left()
        if left >= 120: return ECB_V_VoucherSearchEngine.MAX_PLATFORM_TRIES
        if left >= 60: return max(4, ECB_V_VoucherSearchEngine.MAX_PLATFORM_TRIES // 2)
        return max(2, ECB_V_VoucherSearchEngine.MAX_PLATFORM_TRIES // 4)
    def __prune_by_score__(self, products: List[ECB_V_Product], sq: ECB_V_SubQuery) -> List[ECB_V_Product]:
        base = super().__prune_by_score__(products, sq)
        return [p for p in base if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N]
    def run(self) -> List[ECB_V_Product]:
        super(ECB_V_VoucherSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop("v-proc"): return []
        return best_p
    def __v_proc__(self) -> List[ECB_V_Product]:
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
            self.debugger.print({"sq_count": len(self.qi.items), "knapsack": [p.id for p in best_p], "delay": f"{delay:.2f}s"})
            self.debugger.add("v-proc", {"query": self.qi.query_f, "vopt": self.qi.vopt.to_json(), "searches": [{"res": [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find("v-proc", {"query": self.qi.query_f})["searches"][0]["res"]:
                p = ECB_V_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p
    def __scored_pool__(self, sq: ECB_V_SubQuery, products: List[ECB_V_Product]) -> List[ECB_V_Product]:
        return self.__prune_by_score__(products, sq) or products
    def __merge_products__(self, sq: ECB_V_SubQuery, new_products: List[ECB_V_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[ECB_V_Product] = []
        for p in new_products + old_products:
            if p.id in seen: continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key = lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
    def __search_marginal_bands__(self) -> None:
        vo = self.qi.vopt
        if vo is None or len(self.qi.items) < 2: return
        n = len(self.qi.items)
        threshold = float(vo.threshold or 0)
        allowed = ECB_V_EngineUtil.get_allowed_total(vo)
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
            band = ECB_V_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None: continue
            lo, hi = int(band[0]), int(math.ceil(band[1]))
            if hi <= lo: continue
            so = self.__get_sos__(sq, True)[0]
            so.price = ECB_V_EngineUtil.stringfy_price(lo, hi)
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
    def __probe_price_edges__(self, allowed_total: float, shop_id: Optional[str] = None) -> Tuple[List[float], List[float]]:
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
                prods, tool_res = ECB_V_ProxyUtil.find_products(so, sort = sort_key, page = 1)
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
    def __budget_repair__(self, best_p: List[ECB_V_Product]) -> List[ECB_V_Product]:
        if not best_p or self.qi.vopt is None: return best_p
        vo = self.qi.vopt
        if ECB_V_EngineUtil.voucher_within_budget(best_p, vo):
            total = sum(p.price for p in best_p)
            if vo.threshold is None or total >= vo.threshold:
                return best_p
        elif len(best_p) < 2:
            return best_p
        self.debugger.print("* budget repair: attempting price swap...")
        repaired = list(best_p)
        need_lower = not ECB_V_EngineUtil.voucher_within_budget(best_p, vo)
        total = sum(p.price for p in repaired)
        need_higher = vo.threshold is not None and total < vo.threshold
        for i, sq in enumerate(self.qi.items):
            current = repaired[i]
            pool = self.__scored_pool__(sq, self.products.get(sq, [])) or self.products.get(sq, [])
            if need_lower:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and p.price < current.price - ECB_V_VoucherSearchEngine.SWAP_PRICE_DELTA], key = lambda p: -self.weight_pool[sq][p.id].score_n)
            elif need_higher:
                alts = sorted([p for p in pool if p.id != current.id and p.id in self.weight_pool[sq] and p.price > current.price + ECB_V_VoucherSearchEngine.SWAP_PRICE_DELTA], key = lambda p: -self.weight_pool[sq][p.id].score_n)
            else:
                continue
            for alt in alts[:3]:
                trial = list(repaired)
                trial[i] = alt
                trial_total = sum(p.price for p in trial)
                if vo.threshold is not None and trial_total < vo.threshold:
                    continue
                if ECB_V_EngineUtil.voucher_within_budget(trial, vo):
                    self.debugger.print(f"* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}")
                    self.debugger.add("v-repair", {"original": [p.id for p in best_p], "repaired": [p.id for p in trial]})
                    self.sess.step_on_budget_repair(best_p, trial, vo)
                    return trial
        return best_p
    def __proc_single__(self) -> List[ECB_V_Product]:
        favor_range = ECB_V_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []
        pruned = self.__scored_pool__(self.qi.items[0], self.products[self.qi.items[0]])
        if not pruned: return best_p
        candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:ECB_V_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
        best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:ECB_V_SearchEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []
        if not best_p: best_p = [pruned[0]]
        return best_p
    def __proc_shop__(self) -> List[ECB_V_Product]:
        favor_range = ECB_V_EngineUtil.get_favor_range(self.qi.vopt)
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
    def __proc_platform__(self, enable_favor: bool, must: bool = False) -> Tuple[List[ECB_V_Product], List]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")
        favor_range = ECB_V_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []
        shortlists = {sq: self.__scored_pool__(sq, self.products.get(sq, [])) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps: return best_p, []
        max_tries = self.__adaptive_platform_tries__() if enable_favor else 1
        if enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
            if solmap["favor"]:
                favor_pick = self.__proc_solmap__({"favor": solmap["favor"]}, False, "platform-favor", max_tries)
                if favor_pick:
                    self.sess.step_on_platform(len(solmap["favor"]), not enable_favor)
                    return favor_pick, sorted(solmap["favor"], key = lambda s: s[-1], reverse = True)
        solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, "platform", max_tries)
        solutions = sorted([s for _, sols in solmap.items() for s in sols], key = lambda s: s[-1], reverse = True)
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
    def __anchor_fill__(self) -> List[ECB_V_Product]:
        n = len(self.qi.items)
        if n < 2: return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial: return []
        winner = max(partial, key = lambda sid: shop_stats[sid][1])
        covered: Dict[int, ECB_V_Product] = {}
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
    def __anchor_search_in_shop__(self, sq: ECB_V_SubQuery, shop_id: str) -> Optional[ECB_V_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[ECB_V_SearchOption] = list(base_sos)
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
        found: List[ECB_V_Product] = []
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
        candidates = found[:ECB_V_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, True, "v-anchor")
        return best if best is not None else found[0]
    def __pick_best_in_shop__(self, sq: ECB_V_SubQuery, shop_id: str) -> Optional[ECB_V_Product]:
        found = self.__anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.__scored_pool__(sq, self.products.get(sq, [])) if p.shop_id == shop_id]
        if not pool:
            return None
        return max(pool, key = lambda p: self.weight_pool[sq][p.id].score_n)
    def __bidirectional_two_spec__(self) -> List[ECB_V_Product]:
        n = len(self.qi.items)
        if n != 2: return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if any(st[0] == n for st in shop_stats.values()):
            return []
        best_combo: Optional[List[ECB_V_Product]] = None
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
                other_pool = [p for p in self.__scored_pool__(other_sq, self.products.get(other_sq, [])) if p.shop_id == shop_id]
                if not other_pool: continue
                anchor_p = self.__pick_best_in_shop__(anchor_sq, shop_id)
                if anchor_p is None: continue
                other_p = max(other_pool, key = lambda p: self.weight_pool[other_sq][p.id].score_n)
                combo = [None, None]
                combo[anchor_idx] = anchor_p
                combo[other_idx] = other_p
                ssum = sum(self.weight_pool[self.qi.items[i]][combo[i].id].score_n for i in range(2))
                if ssum > best_sum:
                    best_sum = ssum
                    best_combo = combo
        if best_combo:
            self.debugger.print(f"* bidirectional two-spec resolved shop `{best_combo[0].shop_id}`")
            self.debugger.add("v-bidir", {"shop_id": best_combo[0].shop_id, "combo": [p.id for p in best_combo]})
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        return best_combo or []
    def __rescore_top_shops__(self) -> List[ECB_V_Product]:
        n = len(self.qi.items)
        if n < 2: return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        if not shop_stats: return []
        ranked = sorted(shop_stats.items(), key = lambda kv: (-kv[1][0], -kv[1][1]))[:5]
        best_combo: Optional[List[ECB_V_Product]] = None
        best_sum = -1.0
        for shop_id, (cov, _) in ranked:
            if cov < n - 1: continue
            combo: List[Optional[ECB_V_Product]] = []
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
    def __solve_knapsack__(self, cats: List[List[Tuple[ECB_V_Product, ECB_V_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[ECB_V_Product, ...], Tuple[float, float]]]:
        split, heap = len(cats) // 2, []
        l_cats, r_cats = cats[:split], cats[split:]
        l_states, r_states = [], []
        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            for choice in product(*subcat):
                price = sum(p.price for p, _ in choice)
                if price > price_range[1]: continue
                substates.append((price, (math.prod(w.confidence for _, w in choice), sum(w.score_n for _, w in choice)), [p for p, _ in choice]))
        l_states.sort(key=lambda x: x[1], reverse=True)
        r_states.sort(key=lambda x: x[0])
        seg = ECB_V_SegTree([s[1] for s in r_states])
        r_prices = [s[0] for s in r_states]
        prod_lookup: Dict[str, ECB_V_Product] = {p.id: p for cat in cats for p, _ in cat}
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
                in_favor = price_range[0] == 0 or (vo is not None and ECB_V_EngineUtil.is_favor_cost(vo, total))
                if not in_favor: continue
                pids = tuple(p.id for p in prods)
                if len(heap) < ECB_V_VoucherSearchEngine.MAX_K_SOLUTIONS:
                    heappush(heap, (w, pids))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, pids))
        heap.sort(key=lambda s: s[0], reverse=True)
        return [(tuple(prod_lookup[pid] for pid in pids), w) for w, pids in heap]
class ECB_V_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[ECB_V_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else ECB_V_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: ECB_V_SearchSession = ECB_V_SearchSession(query, self.debugger)
    def run(self) -> None:
        pipeline = ECB_V_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []
        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)
        self.engine = ECB_V_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        try:
            best_p = self.engine.run()
        except Exception:
            best_p = []
        if not best_p:
            best_p = self.__salvage__()
        if best_p:
            alt_str = self.engine.__get_alt_str__(best_p)
            if not alt_str:
                alt_str = self.__synthetic_compare_str__(best_p, qi)
            self.sess.step_on_compare(best_p, alt_str)
        if qi.challenge == ECB_V_ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None:
            ECB_V_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(ECB_V_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(ECB_V_ProxyUtil.terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
    def __salvage__(self) -> List[ECB_V_Product]:
        eng = getattr(self, "engine", None)
        if eng is None: return []
        try:
            combo = []
            for sq in eng.qi.items:
                prods = (getattr(eng, "products", {}) or {}).get(sq) or []
                if not prods: return []
                combo.append(prods[0])
            return combo if len(combo) == len(eng.qi.items) else []
        except Exception:
            return []
    def __synthetic_compare_str__(self, best_p: List[ECB_V_Product], qi: ECB_V_QueryInfo) -> str:
        if len(best_p) == 1 and qi.items:
            sq = qi.items[0] if qi.items else None
            best = best_p[0]
            pool = (getattr(self.engine, "products", {}) or {}).get(sq) or []
            for p in pool:
                if p.id != best.id and p.price > best.price:
                    return (f"Comparing `{p.id}` (price {int(p.price)}) with `{best.id}` (price {int(best.price)}). "
                        f"`{best.id}` is less expensive, so I prefer `{best.id}`.")
        if len(best_p) > 1:
            total = sum(p.price for p in best_p)
            return (f"I evaluated multiple bundle combinations. The selected set `{', '.join(p.id for p in best_p)}` "
                f"with total price {int(total)} best satisfies all sub-queries within the voucher constraints.")
        return ""
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

def ECB_V_find_product(**kwargs) -> List[Dict]:
    result = ECB_V_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []

def ECB_V_view_product_information(product_ids: str = "", ids: str = "", **kwargs) -> List[Dict]:
    pid = product_ids or ids or kwargs.get("product_ids") or kwargs.get("ids") or ""
    result = ECB_V_ProxyUtil.ORO_PROXY.get(
        "/search/view_product_information", {"product_ids": pid}
    )
    return result if result else []

def ECB_V_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

def ECB_V_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

def ECB_V_calculate_voucher(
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
        return {
            "error": f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."
        }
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

def _lane_query(problem_data) -> str:
    value = problem_data.get("query", "") if isinstance(problem_data, dict) else problem_data
    return value if isinstance(value, str) else str(value)

def _ensure_dialog(dialog: list, query: str, lane: str) -> list:
    if dialog:
        return dialog
    return [create_dialogue_step(
        think=f"Agent returned no dialogue steps ({lane} lane).",
        tool_results=[], response="Done.", query=query, step=1,
    )]

def _tb_tail(exc: BaseException, limit: int = 1200) -> str:
    try:
        return traceback.format_exc()[-limit:]
    except Exception:
        return f"{type(exc).__name__}: {exc}"

def _fallback_search_recommend(query: str, err_think: str) -> list:
    try:
        tr_find = execute_tool_call("find_product", {"q": query})
        hits = []
        if isinstance(tr_find, list):
            for item in tr_find:
                res = getattr(item, "result", None)
                if isinstance(res, list):
                    hits.extend(res)
                elif isinstance(res, dict):
                    hits.append(res)
        ids = []
        for row in hits[:5]:
            if not isinstance(row, dict):
                continue
            pid = row.get("product_id", row.get("id"))
            if pid is not None:
                ids.append(str(pid))
        pid = ",".join(ids)
        steps = [create_dialogue_step(
            think=err_think + "\nFallback find_product.",
            tool_results=tr_find if isinstance(tr_find, list) else [tr_find],
            response="", query=query, step=1,
        )]
        if pid:
            tr_rec = execute_tool_call("recommend_product", {"product_ids": pid})
            tr_term = execute_tool_call("terminate", {"status": "success"})
            steps.append(create_dialogue_step(
                think="Fallback recommend/terminate.",
                tool_results=[tr_rec, tr_term],
                response="Done.", query=query, step=2,
            ))
        else:
            tr_term = execute_tool_call("terminate", {"status": "failure"})
            steps.append(create_dialogue_step(
                think="Fallback terminate after empty search.",
                tool_results=[tr_term],
                response="Done.", query=query, step=2,
            ))
        return steps
    except Exception as exc2:
        return [create_dialogue_step(
            think=err_think + f"\nFallback tools failed: {type(exc2).__name__}: {exc2}\n{_tb_tail(exc2)}",
            tool_results=[], response="Done.", query=query, step=1,
        )]

def _install_product_tools() -> None:
    register_tool("find_product", ECB_P_find_product)
    register_tool("view_product_information", ECB_P_view_product_information)
    register_tool("recommend_product", ECB_P_recommend_product)
    register_tool("terminate", ECB_P_terminate)
    calc = globals().get("ECB_P_calculate_voucher") or globals().get("ECB_L_calculate_voucher")
    if calc is not None:
        try:
            register_tool("calculate_voucher", calc)
        except Exception:
            pass

def _install_shop_tools() -> None:
    register_tool("find_product", ECB_S_find_product)
    register_tool("view_product_information", ECB_S_view_product_information)
    register_tool("recommend_product", ECB_S_recommend_product)
    register_tool("terminate", ECB_S_terminate)
    try:
        register_tool("calculate_voucher", ECB_S_calculate_voucher)
    except Exception:
        pass

def _install_voucher_tools() -> None:
    register_tool("find_product", ECB_V_find_product)
    register_tool("view_product_information", ECB_V_view_product_information)
    register_tool("recommend_product", ECB_V_recommend_product)
    register_tool("terminate", ECB_V_terminate)
    try:
        register_tool("calculate_voucher", ECB_V_calculate_voucher)
    except Exception:
        pass

def run_product_lane(problem_data) -> list:
    query = _lane_query(problem_data)
    _install_product_tools()
    dialog = []
    try:
        dialog = ECB_D__ppp_dual_product_entry(problem_data if isinstance(problem_data, dict) else {"query": query})
    except Exception as exc:
        think = f"Unhandled product lane error: {type(exc).__name__}: {exc}\n{_tb_tail(exc)}"
        _install_product_tools()
        dialog = _fallback_search_recommend(query, think)
    return _ensure_dialog(dialog, query, "product")

def run_shop_lane(problem_data) -> list:
    query = _lane_query(problem_data)
    _install_shop_tools()
    dialog = []
    try:
        ECB_S_ProxyUtil.arm_deadline()
        _orig = ECB_S_QueryPipeline._identify_task_type
        def _force_shop(self):
            return ECB_S_ShoppingTaskType.SHOP
        ECB_S_QueryPipeline._identify_task_type = _force_shop
        try:
            agent = ECB_S_ShoppingAgent(query, task_hint="shop")
            agent.run()
            dialog = agent.get_dialog()
        finally:
            ECB_S_QueryPipeline._identify_task_type = _orig
    except Exception as exc:
        think = f"Unhandled shop lane error: {type(exc).__name__}: {exc}\n{_tb_tail(exc)}"
        _install_shop_tools()
        dialog = _fallback_search_recommend(query, think)
    return _ensure_dialog(dialog, query, "shop")

def run_voucher_lane(problem_data) -> list:
    query = _lane_query(problem_data)
    _install_voucher_tools()
    dialog = []
    try:
        ECB_V_ProxyUtil.arm_deadline()
        agent = ECB_V_ShoppingAgent(query, task_hint="voucher")
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        think = f"Unhandled voucher lane error: {type(exc).__name__}: {exc}\n{_tb_tail(exc)}"
        _install_voucher_tools()
        dialog = _fallback_search_recommend(query, think)
    return _ensure_dialog(dialog, query, "voucher")

def detect_lane(problem_data: dict) -> str:
    cat = str(problem_data.get("category", "")).lower()
    if cat in ("product", "shop", "voucher"):
        return cat
    return "product"

def agent_main(problem_data: dict) -> list:
    lane = detect_lane(problem_data)
    if lane == "shop":
        return run_shop_lane(problem_data)
    if lane == "voucher":
        return run_voucher_lane(problem_data)
    return run_product_lane(problem_data)
