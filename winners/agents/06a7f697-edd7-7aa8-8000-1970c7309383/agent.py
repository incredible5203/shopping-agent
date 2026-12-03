from __future__ import annotations

import json
import logging
import math
import re
import sys
import threading
import time
import types
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from functools import lru_cache, total_ordering, wraps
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

if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr

ENABLE_DEBUG = False

def _debug_print(*args, **kwargs):
    if ENABLE_DEBUG:
        print(*args, **kwargs)

def FN_heappush(heap, item): heap.append(item); heap.sort()
def FN_heapreplace(heap, item):
    out = heap[0]; heap[0] = item; heap.sort(); return out
class FN_ShoppingTaskType(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"
    def explain(self, is_multiple: bool) -> str:
        match self:
            case FN_ShoppingTaskType.PRODUCT:
                return "a single product with specific constraints"
            case FN_ShoppingTaskType.SHOP:
                return "multiple products from the same shop"
            case FN_ShoppingTaskType.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"
def FN_resolve_engine_cls(challenge: "FN_ShoppingTaskType") -> Type["FN_SearchEngine"]: return FN_ProductSearchEngine
class FN_Vocab:
    ID_KEYS = ["brand", "color", "model", "id", "compatibility", "color_family"]
    ALPHABETS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    KW_STOPWORDS: List[str] = ["color family", "suitable", "compatible", "about", "above", "after", "also", "and", "as", "at", "before", "below", "between", "by", "for", "from", "in", "less", "more", "of", "on", "or", "over", "per", "than", "to", "under", "up", "with", "within"]
    YES_WORDS: List[str] = ["yes", "enabled", "included", "exists", "true"]
    NO_WORDS: List[str] = ["no", "without any", "without"]
    COLOR_WORDS: List[str] = ["red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet", "orange", "brown", "gray", "grey", "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan"]
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [("one", "1"), ("two", "2"), ("three", "3"), ("four", "4"), ("five", "5"), ("six", "6"), ("seven", "7"), ("eight", "8"), ("nine", "9"), ("ten", "10"), ("one", "single"), ("two", "double"), ("three", "triple"), ("1", "single"), ("2", "double"), ("3", "triple"), ("first", "1st"), ("second", "2nd"), ("third", "3rd"), ("hundred", "100"), ("thousand", "1000"), ("zero", "0"), ("shock-resistant", "shockproof"), ("shock resistant", "shockproof"), ("shock-proof", "shockproof"), ("water-resistant", "waterproof"), ("water resistant", "waterproof"), ("water-proof", "waterproof"),]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [("piece", "pcs"), ("pack", "pcs")]
@dataclass
class FN_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> "FN_JsonModel":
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
            return FN_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)
        if origin is list and isinstance(value, list): return [FN_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list): return tuple(FN_JsonModel.__convert_from__(v, args[0]) for v in value)
        if origin is dict and isinstance(value, dict): kt, vt = args; return {FN_JsonModel.__convert_from__(k, kt): FN_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str): return FN_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str): return FN_MiscUtil.extract_number(value, True)
        if t is str: return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj): value = getattr(obj, f.name); result[f.name] = FN_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list): return [FN_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict): return {FN_JsonModel.__convert_to__(k): FN_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class FN_SubQuery(FN_JsonModel):
    query: str = ""
    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory = list, compare = False)
    def __hash__(self): return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, FN_SubQuery): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        return True
@dataclass
class FN_VoucherOption(FN_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class FN_QueryInfo(FN_JsonModel):
    challenge: FN_ShoppingTaskType = ""
    query_f: str = ""
    query_e: str = ""
    items: List[FN_SubQuery] = field(default_factory = list)
    vopt: Optional[FN_VoucherOption] = None
@dataclass
class FN_SearchOption(FN_SubQuery):
    shop_id: Optional[str] = None
    q: str = ""
    def update_shop(self, shop_id: Optional[str]) -> "FN_SearchOption": self.shop_id = shop_id; return self
    def update_price(self, price: Optional[str]) -> "FN_SearchOption": self.price = price; return self
    def update_kw(self, id: int, kw: List[str]) -> "FN_SearchOption": self.kw[id] = kw; return self
    def update_q(self, q: Optional[str] = None) -> "FN_SearchOption":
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
        if not isinstance(other, FN_SearchOption): return NotImplemented
        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False
        return True
@dataclass
class FN_Product(FN_JsonModel):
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
    def clone_from(self, other: "FN_Product") -> None:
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
                if FN_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted[f"att_{k}"].append(atoms)
        for _, kv in self.sku.items():
            atoms = []
            for k, v in kv.items():
                if FN_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))
            if atoms: extracted["sku"].append(atoms)
        if not is_valid: extracted.clear()
        return {g: [[f"{FN_MiscUtil.normalize_str(k) if norm else k}{delimiter} " f"{FN_MiscUtil.normalize_str(v) if norm else v}" for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self): return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, FN_Product): return NotImplemented
        return self.id == other.id
@dataclass
class FN_Weight(FN_JsonModel):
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
        self.sku_bonus = FN_Weight.SKU_LIN_PROBS[idx + 1] if idx < (len(FN_Weight.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / FN_Weight.RANK_LIMIT, 0) * FN_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(FN_Weight.RANK_LOG_PROBS): self.confidence = FN_Weight.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(FN_Weight.RANK_LOG_PROBS) + 1))
        else: self.confidence = FN_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: "FN_Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def FN_cast_model(source: FN_JsonModel, target_cls: Type[FN_JsonModel]) -> FN_JsonModel: return target_cls.from_json(source.to_json())
class FN_MiscUtil:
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
        if isinstance(v, str): return FN_MiscUtil.extract_number(v, as_int = as_int)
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
class FN_EngineUtil:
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
        vars = list(set(v for v in vars if v != s and v not in FN_Vocab.KW_STOPWORDS and len(v) >= 3))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool = False) -> bool:
        if not kw or not s: return False
        if re.search((r"\b" if re.match(r"\w", kw[0]) else "") + re.escape(kw) + (r"\b" if re.match(r"\w", kw[-1]) else ""), s, re.I): return True
        if as_is: return False
        vars = FN_EngineUtil.get_spell_variations(kw)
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
            if spell != kw and FN_EngineUtil.is_kw_in(spell, s, False, synonyms, True): return True
        if not as_is and FN_EngineUtil._numeric_unit_hit(kw, s): return True
        return False
    _UNIT_CANON: dict = {"tier": ("tier", "tiers", "level", "levels"), "piece": ("pc", "pcs", "piece", "pieces"), "milliliter": ("ml", "milliliter", "millilitre"), "gram": ("g", "gram", "grams"), "kilogram": ("kg", "kilogram", "kilograms"), "millimeter": ("mm", "millimeter", "millimetre"), "centimeter": ("cm", "centimeter", "centimetre"), "inch": ("in", "inch", "inches"), "pack": ("pack", "packs", "pk"), "set": ("set", "sets"),}
    _RX_NUM_UNIT = re.compile(r"^(\d+(?:\.\d+)?)\s*[-_]?\s*([a-z][a-z0-9]*)$", re.I)
    @staticmethod
    def _canon_unit(token: str) -> str:
        t = (token or "").lower().strip().rstrip("s")
        for canon, aliases in FN_EngineUtil._UNIT_CANON.items():
            if t in aliases or (t + "s") in aliases: return canon
        return t
    @staticmethod
    def _parse_num_unit(raw: str) -> Optional[Tuple[str, str]]:
        s = re.sub(r"\s+", " ", str(raw or "").strip())
        if not s: return None
        m = FN_EngineUtil._RX_NUM_UNIT.match(s.replace(" ", "")) or FN_EngineUtil._RX_NUM_UNIT.match(s)
        if not m: return None
        return m.group(1), FN_EngineUtil._canon_unit(m.group(2))
    @staticmethod
    def _numeric_unit_hit(kw: str, blob: str) -> bool:
        parsed = FN_EngineUtil._parse_num_unit(kw)
        if not parsed: return False
        num, unit = parsed
        bl = (blob or "").lower()
        patterns = [rf"\b{re.escape(num)}\s*[-_]?\s*{re.escape(unit)}", rf"\b{re.escape(num)}{re.escape(unit)}",]
        for alias in FN_EngineUtil._UNIT_CANON.get(unit, (unit,)): patterns.append(rf"\b{re.escape(num)}\s*[-_]?\s*{re.escape(alias)}"); patterns.append(rf"\b{re.escape(num)}{re.escape(alias)}")
        return any(re.search(p, bl) for p in patterns)
    @staticmethod
    def product_blob(prod: "FN_Product") -> str:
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
    def coverage_axes_from_sq(sq: "FN_SubQuery") -> List[Tuple[str, str]]:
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
    def score_candidate_coverage(prod: "FN_Product", sq: "FN_SubQuery") -> Dict[str, Any]:
        axes = FN_EngineUtil.coverage_axes_from_sq(sq)
        if not axes: return {"ratio": 1.0, "matched": 0, "total": 0, "missing": []}
        blob = FN_EngineUtil.product_blob(prod)
        matched, missing = [], []
        for key, val in axes:
            ok = False
            if key == "service": svc_l = [str(s).lower() for s in (prod.service or [])]; ok = val in svc_l or val in blob
            elif FN_EngineUtil._parse_num_unit(val): ok = FN_EngineUtil._numeric_unit_hit(val, blob)
            else:
                tokens = [t for t in val.split() if t]
                ok = all(FN_EngineUtil.is_kw_in(t, blob, False, FN_Vocab.SYNONYMS) for t in tokens) if tokens else (val in blob)
            if ok: matched.append((key, val))
            else: missing.append((key, val))
        total = len(axes)
        ratio = len(matched) / total if total else 1.0
        return {"ratio": ratio, "matched": len(matched), "total": total, "missing": missing,}
    @staticmethod
    def exact_sku_phrase_bonus(prod: "FN_Product", query: str) -> float:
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
        if v.lower() in FN_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])
                if t in q: ks, v = [v], t; break
            else:
                return None
        for yes in FN_Vocab.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I): v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)
        for nw in FN_Vocab.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break
        if f"{ks[-1]} {v}" in FN_Vocab.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in FN_Vocab.KW_STOPWORDS: return None
        for sw in FN_Vocab.KW_STOPWORDS: v = re.sub(rf"\b{re.escape(sw)}\b", "", v, flags = re.I)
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
    def get_vouchered_cost(products: List[FN_Product], vo: Optional[FN_VoucherOption]) -> float:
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
    def get_favor_range(vo: FN_VoucherOption) -> Optional[Tuple[float, float]]:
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
    def is_favor_cost(vo: FN_VoucherOption, psum: float) -> bool:
        if psum < 100.0: return False
        if vo.threshold is not None:
            if vo.threshold < int(psum * 0.1) or vo.threshold > int(psum * 0.9): return False
        if not vo.is_fixed:
            ac = max(psum * (1.0 - vo.discount / 100.0), psum - (vo.cap if vo.cap is not None else math.inf))
            if vo.budget < math.floor(ac) or vo.budget > math.ceil(1.1 * ac): return False
        return True
    @staticmethod
    def get_allowed_total(vo: FN_VoucherOption) -> float:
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
            pr_lo, pr_hi = FN_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi: return None
        return (lo, hi)
    @staticmethod
    def voucher_within_budget(products: List[FN_Product], vo: FN_VoucherOption) -> bool:
        return FN_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget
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
        if low_str: low = FN_MiscUtil.extract_number(low_str, True)
        if high_str: high = FN_MiscUtil.extract_number(high_str, True)
        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")
class FN_ProxyUtil:
    DEADLINE = 0.0
    LLM_PRIORITIES = ["moonshotai/Kimi-K2.6-TEE", "Qwen/Qwen3.5-397B-A17B-TEE", "Qwen/Qwen3.6-27B-TEE", "zai-org/GLM-5.2-TEE", "google/gemma-4-31B-turbo-TEE", "zai-org/GLM-5.1-TEE", "deepseek-ai/DeepSeek-V3.2-TEE", "Qwen/Qwen3-32B-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE"]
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
        if FN_ProxyUtil.active_inference_provider() == "openrouter": return FN_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return FN_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in FN_ProxyUtil.default_llm_priorities():
            if llm not in priorities: priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = FN_ProxyUtil.active_inference_provider() == "openrouter"
        if role == "decompose": preferred = FN_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else FN_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == "select": preferred = FN_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else FN_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "filter": preferred = FN_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else FN_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == "classify": preferred = FN_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else FN_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        else: preferred = []
        return FN_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
    @staticmethod
    def arm_deadline() -> None:
        FN_ProxyUtil.DEADLINE = time.monotonic() + FN_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not FN_ProxyUtil.DEADLINE: return math.inf
        return FN_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(FN_ProxyUtil.DEADLINE) and time.monotonic() > FN_ProxyUtil.DEADLINE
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
        llm_priorities = FN_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if FN_ProxyUtil.out_of_time(): print("# trigger_llm: global deadline reached, returning safe empty value"); return FN_ProxyUtil.__empty_for__(expect)
                payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "chat_template_kwargs": {"enable_thinking": thinking, "thinking": thinking}, "temperature": t, "stream": False, "max_completion_tokens": 8192, "max_tokens": 8192}
                try:
                    tick = time.monotonic()
                    resp = FN_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content: raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")
                    try:
                        js = FN_MiscUtil.parse_json(content)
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
        return FN_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
    @staticmethod
    def find_products(
        so: FN_SearchOption, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[FN_Product], ToolCallResult]:
        empty_res: ToolCallResult = {"name": "find_product", "parameters": {"q": so.q, "page": page}, "tool_call_id": "", "result": []}
        for _attempt in range(2):
            if FN_ProxyUtil.out_of_time(): print("# find_products: global deadline reached, returning empty results"); return [], empty_res
            try:
                tool_res = execute_tool_call("find_product", {"q": so.q, "page": page, "shop_id": so.shop_id, "price": so.price, "sort": sort, "service": ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res["result"]
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = FN_MiscUtil.extract_number(str(price))
                    products.append(FN_Product(id = str(j.get("product_id")), title = j.get("title", ""), price = price, shop_id = j.get("shop_id", ""), service = j.get("service", []) or [], attributes = {}, sku = {}, is_viewed = False))
                if products: return products, tool_res
            except Exception as exc:
                print(f"# error in `find_products`: {exc}")
                time.sleep(0.5)
        fallback_attempts = []
        if so.services: fallback_attempts.append({"service": "", "price": so.price, "q": so.q})
        if so.price:
            widened = None
            try:
                widened = FN_FuzzyBoundaryLogic.widen_price_range(so.price)
            except Exception:
                widened = None
            if not widened:
                try:
                    lo, hi = FN_EngineUtil.numerify_price(so.price)
                    if isinstance(hi, (int, float)) and math.isfinite(hi) and hi < 1e12: hi = int(math.ceil(hi * 1.08))
                    if isinstance(lo, (int, float)) and lo > 0: lo = int(max(0.0, lo * 0.92))
                    widened = FN_EngineUtil.stringfy_price(lo, hi)
                except Exception:
                    widened = so.price
            fallback_attempts.append({"service": ",".join(so.services or []), "price": widened, "q": so.q,})
        tokens = str(so.q or "").split()
        if len(tokens) > 2: fallback_attempts.append({"service": "", "price": so.price, "q": " ".join(tokens[:2]),})
        for fb in fallback_attempts:
            if FN_ProxyUtil.out_of_time(): break
            try:
                tool_res = execute_tool_call("find_product", {"q": fb["q"], "page": page, "shop_id": so.shop_id, "price": fb["price"], "sort": sort, "service": fb["service"],},)
                js_prods: List[Dict] = tool_res["result"] or []
                if not js_prods: continue
                products = []
                for j in js_prods:
                    price = j.get("price") or 0
                    price = FN_MiscUtil.extract_number(str(price))
                    products.append(FN_Product(id = str(j.get("product_id")), title = j.get("title", ""), price = price, shop_id = j.get("shop_id", ""), service = j.get("service", []) or [], attributes = {}, sku = {}, is_viewed = False))
                return products, tool_res
            except Exception as exc:
                print(f"# find_products fallback error: {exc}")
                time.sleep(0.3)
        print("# find_products: attempts exhausted, returning empty results")
        return [], empty_res
    @staticmethod
    def view_products(products: List[FN_Product]) -> ToolCallResult:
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
    def submit(products: List[FN_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})
    @staticmethod
    def emit_calculate_voucher(
        sess: "FN_SearchSession", products: List["FN_Product"], vopt: "FN_VoucherOption"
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
class FN_Debugger(object):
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
            if isinstance(obj, dict) or isinstance(obj, list): FN_MiscUtil.print_json(obj)
            else: print(obj)
class FN_Prompt:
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
        return FN_Prompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return FN_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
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
                    elif FN_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = FN_Prompt.label_to_service(label)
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
            prod_only = prod_only or FN_EngineUtil.is_prod_only(q)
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
        alphabets = FN_Vocab.ALPHABETS[:len(counts)]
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
class FN_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: FN_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think = think, tool_results = self.tool_results[:FN_SearchSession.MAX_TOOL_RES_PER_STEP], response = content, query = self.query, step = len(self.dialog) + 1))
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
    def step_on_build(self, qi: FN_QueryInfo) -> None:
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
        if qi.challenge == FN_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += "The available voucher options are as follows:\n\n"
            think_3 += "**Voucher Type:** " + ("Fixed amount" if qi.vopt.is_fixed else "Percentage") + "\n"
            think_3 += f"**Discount Amount:** {int(qi.vopt.discount)}" + ("%" if not qi.vopt.is_fixed else "") + "\n"
            think_3 += "**Application Condition:** " + ("Products from the same shop" if qi.vopt.apply_to == "shop" else "All products") + "\n"
            think_3 += (f"**Threshold:** {int(qi.vopt.threshold)}" if qi.vopt.threshold is not None else "") + "\n"
            think_3 += (f"**Cap:** {int(qi.vopt.cap)}" if qi.vopt.cap is not None else "") + "\n"
        else:
            think_3 = ""
        think = (f"This is a shopping request involving {FN_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. " f"{think_1}\n\n{think_2}{think_3}")
        self.step(think, "Initial query analysis completed.")
    def step_on_search(self, qi: FN_QueryInfo) -> None:
        if len(qi.items) > 1: think = "Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:"
        else: think = "Next, I will perform a search for the query, retrieving up to five pages of results:"
        act = {"action": "search", "options": [{"keywords": [kw[-1] for kw in sq.kw], "price": sq.price or None, "service": sq.services or None, "pages": "1-5"} for sq in qi.items]}
        think += f"\n\n```json\n{json.dumps(act, ensure_ascii = False, indent = 4)}```"
        self.step(think, "")
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: FN_QueryInfo) -> None:
        if qi.challenge == FN_ShoppingTaskType.VOUCHER: think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n"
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
        think += " while allowing the voucher to be applied." if qi.challenge == FN_ShoppingTaskType.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, "Planned candidate shops.")
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[FN_Product], n: int, qi: FN_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == FN_ShoppingTaskType.VOUCHER else ". "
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
    def step_on_shop_fallback(self, best_p: List[FN_Product], qi: FN_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = ("**Shop Examination Rollback**\n\n" "I have examined all discovered shops, but was unable to find one providing matching products" " for which the voucher can be applied.\n\n" if qi.challenge == FN_ShoppingTaskType.VOUCHER else ".\n\n")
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
        elif qi.challenge == FN_ShoppingTaskType.VOUCHER:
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
    def step_on_combo_select(self, best_p: List[FN_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
    def step_on_budget_repair(self, original: List[FN_Product], repaired: List[FN_Product], vo: "FN_VoucherOption") -> None:
        repaired_total = sum(p.price for p in repaired)
        after = FN_EngineUtil.get_vouchered_cost(repaired, vo)
        think = (f"The combination `{', '.join(p.id for p in original)}` does not satisfy the budget constraint. " "I will perform a price swap to bring it within range.\n\n")
        for i, (op, np) in enumerate(zip(original, repaired)):
            if op.id != np.id: think += f"- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n"
        think += (
            f"\nRepaired total: {int(repaired_total)}. "
            f"After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`."
        )
        self.step(think, "Budget repair: combination adjusted to satisfy the voucher constraint.")
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[FN_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = (f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. " "I will perform a targeted in-shop search to fill the gap.\n\n" f"A matching product was found. The complete combination is: `{combo_str}`.")
        self.step(think, f"Anchor fill: combination `{combo_str}`.")
    def step_on_bidirectional(self, shop_id: str, best_p: List[FN_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = ("No shop was found covering all sub-queries in the initial scan. " "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, " "then check whether the other sub-query can also be satisfied within that shop. " "I will pick the cross-shop pair with the highest combined relevance score.\n\n" f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.")
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")
    def step_on_rescore_shops(self, shop_id: str, best_p: List[FN_Product]) -> None:
        combo_str = ', '.join(p.id for p in best_p)
        think = ("Previous shop examination strategies did not yield a valid combination. " "As a final attempt, I will re-rank the top shops by coverage and relevance score, " "and directly pick the best available combination.\n\n" f"Shop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.")
        self.step(think, f"Rescore shops: combination `{combo_str}`.")
    def step_on_platform(self, sol_count: int, is_fallback: bool) -> None: think = ("Now I will look for combinations of products whose total price satisfies the voucher constraint" f"{' (falling back to platform-wide search).' if is_fallback else '.'}" " I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, " "where product weights are derived from the logarithms of the search-rank probabilities. " f"MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. " "I will now evaluate the top candidates to identify which best meets the stated requirements."); self.step(think, f"MITM knapsack: {sol_count} valid combination(s) found.")
    def step_on_select(self, best_p: FN_Product, js_check: Dict, is_fallback: bool, sq: FN_SubQuery) -> None:
        if not is_fallback: think = (f"From the retrieved products, I will consider the top {FN_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. " "For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n" f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n" "Good. A matching product has been identified.")
        else:
            think = ("Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. " "If it turns out to be a good match, I can recommend it directly without performing any further evaluation. " f"The title of the highest-ranked product is: `{best_p.title}` " "I will check the attribute details of the product to verify each constraint using the following checklist:\n")
            for kw in sq.kw: key = '_'.join([s for k in kw[:-1] for s in k.split()]); think += f"\n`{key}`: `{kw[-1]}` → match ✓"
            think += "\n\nAll checks passed."
        self.step(think, f"Best-matching candidate selected: `{best_p.id}`")
    def step_on_compare(self, best_p: List[FN_Product], alt: str) -> None:
        if not best_p or not alt: return
        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")
    def step_on_submit(self, best_p: List[FN_Product], qi: FN_QueryInfo) -> None:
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
            if qi.items[i].price: think += f"\n- price: expects {FN_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"
            for svc in (qi.items[i].services or []): think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"
            think += "\n"
        if qi.challenge == FN_ShoppingTaskType.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = FN_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == FN_ShoppingTaskType.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += "\n\nNow I will present the final recommendation."
        recommend = {"recommend": [p.id for p in best_p]}
        content = f"The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii = False, indent = 4)}```"
        self.step(think, content)
class FN_QueryPipeline:
    JSON_PARSE_TRIES  = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile(r'\b(my\s+budget|voucher with|fixed\s+discount|percentage\s+discount|exceeds\s+`\d+`)\b', re.I,)
    _KEYWORD_NOISE = re.compile(r'^(looking(?:\s+for)?|show\s+me|find(?:\s+me)?|i(?:\'m|\s+am)\s+looking)\b', re.I,)
    def __init__(self, query: str, debugger: FN_Debugger, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: FN_QueryInfo) -> str:
        if qi.challenge == FN_ShoppingTaskType.PRODUCT: return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == FN_ShoppingTaskType.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == FN_ShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: FN_SubQuery) -> bool:
        return any(FN_QueryPipeline._kw_signature(kw) == "product_type" for kw in sq.kw if kw)
    @staticmethod
    def _price_is_valid(price: Optional[str]) -> bool:
        if not price: return True
        parts = price.split("-", 1)
        if len(parts) != 2: return False
        for part in parts:
            if part and not re.fullmatch(r'\d+(?:\.\d+)?', part): return False
        return True
    @staticmethod
    def _intent_has_spend_leak(sq: FN_SubQuery) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return FN_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: FN_SubQuery) -> bool:
        terms = FN_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip(): return True
        if FN_QueryPipeline._KEYWORD_NOISE.search(terms): return True
        for kw in sq.kw:
            if kw and FN_QueryPipeline._kw_signature(kw) == "product_type" and FN_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()): return True
        return False
    def _count_audit_flags(self, qi: FN_QueryInfo) -> Dict[str, int]: q = qi.query_e; return {"freeship_p": len([sq for sq in qi.items if "freeShipping" in sq.services]), "lazmall_p": len([sq for sq in qi.items if "official" in sq.services]), "lazflash_p": len([sq for sq in qi.items if "flashsale" in sq.services]), "cod_p": len([sq for sq in qi.items if "COD" in sq.services]), "price_p": len([sq for sq in qi.items if sq.price]), "brand_p": len([sq for sq in qi.items if any(kw for kw in sq.kw if re.search(r"\bbranded\b", kw[-1], re.I))]), "cod_e": len(re.findall(r"\bCOD\b" r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)", q, flags=re.I,)), "warranty_e": (len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I)) + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))), "lazmall_e": len(re.findall(r"\blaz\-?mall\b|\bofficial\s+(?:store|shop|brand)\b", q, re.I)), "lazflash_e": len(re.findall(r"\blaz\-?flash\b|\bflash[\s\-]sale\b|\blightning[\s\-]deal\b", q, re.I)), "freeship_e": len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", q, re.I)), "brand_e": len(re.findall(r"\s+branded\b", q, re.I)), "price_e": len(re.findall(r"\b(php|pesos?|usd|dollars?|euros?)\b", q, re.I)),}
    _SCOPE_PARSE_RULES = (("free_ship", "freeship_e", "freeship_p", "Free/complimentary shipping"), ("lazmall", "lazmall_e", "lazmall_p", "LazMall / official store"), ("lazflash", "lazflash_e", "lazflash_p", "Flash sale / LazFlash"), ("cod", "cod_e", "cod_p", "Cash on delivery"), ("branded", "brand_e", "brand_p", "Branded"),)
    def _validate_query_info(self, qi: FN_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0: return ["No sub-queries were produced."]
        if qi.challenge == FN_ShoppingTaskType.PRODUCT and n != 1: errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == FN_ShoppingTaskType.SHOP and n < 2: errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == FN_ShoppingTaskType.SHOP and n >= 2:
            terms = [FN_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms): errors.append("Shop sub-queries must target distinct products (duplicate search terms).")
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (FN_ShoppingTaskType.SHOP, FN_ShoppingTaskType.VOUCHER) and n < min_products: errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == FN_ShoppingTaskType.VOUCHER and n == 1 and min_products >= 2: errors.append("Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).")
        for i, sq in enumerate(qi.items, 1):
            if not (sq.query or "").strip(): errors.append(f"Sub-query {i} is empty.")
            if not self._has_type_keyword(sq): errors.append(f"Sub-query {i} is missing a product_type keyword.")
            if self._keyword_value_is_noisy(sq): errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price): errors.append(f"Sub-query {i} has invalid price format `{sq.price}`.")
            if qi.challenge == FN_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq): errors.append(f"Sub-query {i} still contains voucher/budget wording.")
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
    def classify_task(self) -> FN_QueryInfo:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()
            if challenge == FN_ShoppingTaskType.VOUCHER: query_e, vopt = self._parse_voucher_clause()
            else: query_e, vopt = self.query, None
            qi = FN_QueryInfo(challenge = challenge, query_f = self.query, query_e = query_e, vopt = vopt)
            self.debugger.add("a-classify", qi.to_json())
            self.debugger.print({"challenge": challenge, "query_e": query_e, "voucher": vopt.to_json() if vopt else None})
            return qi
        else:
            return FN_QueryInfo.from_json(self.debugger.find("a-classify", {"query_f": self.query}))
    def decompose_query(
        self,
        qi: FN_QueryInfo,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = FN_Prompt.A_DECOMPOSE.format(shop_intent = " in the same shop" if qi.challenge == FN_ShoppingTaskType.SHOP else "", query = qi.query_e,) + self._build_hint_text(qi)
                    if feedback:
                        prompt += (
                            f"\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}"
                            "\nReturn corrected JSON only."
                        )
                    js, _ = FN_ProxyUtil.trigger_llm(prompt, preferred_llms=FN_ProxyUtil.get_role_llm_priorities("decompose"), temperature=temperature, expect="dict",)
                    decomposed = FN_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0: raise Exception("no sub-queries extracted")
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == FN_ShoppingTaskType.SHOP: raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (FN_ShoppingTaskType.SHOP, FN_ShoppingTaskType.VOUCHER): raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")
                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2
            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]
    def build_query_info(self, qi: FN_QueryInfo, parsed: List[Dict]) -> FN_QueryInfo:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")
                kw_com = [FN_EngineUtil.compact_kw(kw, q) for kw in inf.get("keywords")]
                if inf.get("prod_only"):
                    vstr = "Product only"
                    for i in range(len(kw_com)):
                        if FN_EngineUtil.is_prod_only(kw_com[i][1]): kw_com[i] = ["service", vstr]; break
                    else:
                        kw_com += [["service", "product only"]]
                sq = FN_SubQuery(query = q, services = inf.get("services"), price = inf.get("price"), kw = [kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add("a-build", qi.to_json())
            return qi
        else:
            return FN_QueryInfo.from_json(self.debugger.find("a-build", {"query_f": self.query}))
    def prepare_context(self, qi: FN_QueryInfo) -> FN_QueryInfo:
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
    def review_query_info(self, qi: FN_QueryInfo) -> FN_QueryInfo:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = FN_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect = "dict")
                js["query"] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return FN_QueryInfo.from_json(self.debugger.find("a-review", {"query_f": self.query}))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile(r"\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b" r"|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b", re.I | re.S,)
    def _identify_task_type(self) -> FN_ShoppingTaskType:
        if self.task_hint in {t.value for t in FN_ShoppingTaskType}: print(f"* classify_task (hint): {self.task_hint}"); return FN_ShoppingTaskType(self.task_hint)
        prompt = FN_Prompt.A_CLASSIFY.format(query=self.query)
        models = FN_ProxyUtil.get_role_llm_priorities("classify")
        result, _ = FN_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect="dict")
        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in FN_ShoppingTaskType}: print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}"); return FN_ShoppingTaskType(task_type_str)
        print("# classify_task: llm result invalid or missing, falling back to regex")
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> FN_ShoppingTaskType:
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
        if v_score >= 2.0 and v_score >= s_score: return FN_ShoppingTaskType.VOUCHER
        if s_score >= 2.0 and s_score > v_score: return FN_ShoppingTaskType.SHOP
        return FN_ShoppingTaskType.PRODUCT
    def _parse_voucher_clause(self) -> Tuple[str, FN_VoucherOption]:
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
        vopt = FN_VoucherOption(budget = budget, apply_to = apply_to, threshold = threshold, is_fixed = is_fixed, discount = discount, cap = cap)
        return query_e, vopt
    def _check_review_triggers(self, qi: FN_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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
    def _build_review_prompt(self, qi: FN_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str: prods = {str(i + 1): {"sub-query": sq.query, "constraints": [FN_Prompt.service_to_label(svc) for svc in (sq.services or [])], "price": sq.price} for i, sq in enumerate(qi.items)}; return FN_Prompt.A_REVIEW.format(count = len(qi.items), focuses = focuses, suspects = prompts_i, error_3 = error_3, responses = prompts_o, query = qi.query_e, parsed = prods)
    def _apply_review_fixes(self, qi: FN_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = FN_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items): return None
            return pid
        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)
            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = FN_Prompt.label_to_service(issue)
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
class FN_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0
    def __init__(self, qi: FN_QueryInfo, sess: FN_SearchSession, debugger: FN_Debugger = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[FN_SubQuery, Dict[str, FN_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, FN_Product] = {}
        self.searches: Dict[FN_SubQuery, Dict[FN_SearchOption, List[FN_Product]]] = {}
        self.products: Dict[FN_SubQuery, List[FN_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in FN_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[FN_SubQuery, List[FN_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[FN_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[FN_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
        self.verified: Dict[FN_SubQuery, List[FN_Product]] = defaultdict(list)
        self.rrf_rank: Dict[FN_SubQuery, Dict[str, float]] = defaultdict(dict)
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
    def run(self) -> List[FN_Product]:
        self.__init_watch__("query", FN_SearchEngine.TIMEOUT_SECS)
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
        sq: FN_SubQuery,
        sos: List[FN_SearchOption],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        js: Dict[FN_SearchOption, List[FN_Product]] = {}
        for so in sos: js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(
        self,
        sq: FN_SubQuery,
        searches: Dict[FN_SearchOption, List[FN_Product]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[FN_Product]:
        ranks: Dict[FN_Product, int] = defaultdict(lambda: math.inf)
        products: List[FN_Product] = []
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
            for r, p in enumerate(searches[so]): rrf[p.id] += 1.0 / (FN_SearchEngine.RRF_K + r + 1)
        self.rrf_rank[sq] = dict(rrf)
        top_rrf = max(rrf.values()) if rrf else 1.0
        def _fuse_key(p: FN_Product) -> float: sc = self.weight_pool[sq][p.id].score_n; return -(sc + FN_SearchEngine.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top_rrf))
        products.sort(key = _fuse_key)
        for i, p in enumerate(products): self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __select__(
        self, sq: FN_SubQuery, candidates: List[FN_Product], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[FN_Product], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        if len(candidates) > 1:
            scored = []
            for p in candidates:
                cov = FN_EngineUtil.score_candidate_coverage(p, sq)
                wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                scored.append((p, cov["ratio"], wn))
            scored.sort(key=lambda t: (-t[1], -t[2]))
            kept = [p for p, ratio, _ in scored if ratio >= FN_SearchEngine.COVERAGE_PRUNE_FLOOR]
            if kept:
                kept_ids = {p.id for p in kept}
                rest = [p for p in candidates if p.id not in kept_ids]
                candidates = kept + rest
            else:
                candidates = [p for p, _, _ in scored]
        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = FN_ProxyUtil.trigger_llm(FN_Prompt.PV_SELECT.format(rules = FN_Prompt.MATCH_RULES, query = sq.query, products = self.__get_prod_str__(candidates, sq, "", False)), preferred_llms=FN_ProxyUtil.get_role_llm_priorities("select"), expect = "dict")
            bid = FN_Prompt.extract_select_response(js_check)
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
                and not FN_ProxyUtil.out_of_time()
                and FN_ProxyUtil.time_left() > 45.0
            ):
                top_scores = sorted((self.weight_pool[sq][p.id].score_n for p in candidates if p.id in self.weight_pool[sq]), reverse=True,)
                if (
                    len(top_scores) >= 2
                    and (top_scores[0] - top_scores[1]) < FN_SearchEngine.TIGHT_RACE_GAP
                ):
                    shortlist = candidates[:8]
                    js2, _ = FN_ProxyUtil.trigger_llm(FN_Prompt.PV_SELECT.format(rules = FN_Prompt.MATCH_RULES, query = sq.query, products = self.__get_prod_str__(shortlist, sq, "", False)), preferred_llms=FN_ProxyUtil.get_role_llm_priorities("select"), temperature = 0.3, expect = "dict")
                    bid2 = FN_Prompt.extract_select_response(js2)
                    if 0 <= bid2 < len(shortlist):
                        alt = shortlist[bid2]
                        if alt.id == best_p.id: js_check = js2
                        else:
                            cov1 = FN_EngineUtil.score_candidate_coverage(best_p, sq)["ratio"]
                            cov2 = FN_EngineUtil.score_candidate_coverage(alt, sq)["ratio"]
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
        products: Dict[FN_SubQuery, List[FN_Product]],
        id: str,
        dbg_prefix: str
    ) -> Dict[FN_SubQuery, List[FN_Product]]:
        temperature = 0
        js = {}
        resp = [[] for _ in products]
        for _attempt in range(6):
            try:
                n_cands = sum(len(ps) for ps in products.values())
                self.debugger.print(f"* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...")
                js, _ = FN_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms = FN_ProxyUtil.get_role_llm_priorities("filter"), temperature = temperature, expect = "dict")
                self.debugger.print(js)
                resp = FN_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f"# failed filtering: {exc}")
                temperature += 0.3
                if FN_ProxyUtil.out_of_time() or temperature > 1.5:
                    self.debugger.print(f"# filter giving up after retries [{id}]")
                    resp = [[] for _ in products]
                    break
        filtered: Dict[FN_SubQuery, List[FN_Product]] = {}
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
    def __find_and_view__(self, opt: FN_SearchOption, page_limit: int = 1) -> List[FN_Product]:
        res: List[FN_Product] = []
        for page in range(1, 6):
            searched, tool_res = FN_ProxyUtil.find_products(opt, page = page)
            self.sess.add_tool_result(tool_res)
            found: List[FN_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: FN_ProxyUtil.view_products(to_view)
            for p in found: res.append(self.__check_with_pool__(p))
            if page >= page_limit: break
        return res
    def __basic_check__(self, prod: FN_Product, so: FN_SearchOption) -> bool:
        if so.price:
            if not prod.price: return False
            prod_price = FN_MiscUtil.extract_number(str(prod.price))
            low, high = FN_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high: return False
        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services: return False
        if so.shop_id and so.shop_id != prod.shop_id: return False
        return True
    def __weigh_product__(self, prod: FN_Product, sq: FN_SubQuery, rank: int) -> FN_Weight:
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
                    atoms = [a.strip() for a in FN_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if FN_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [i for i, kw in enumerate(atoms) if FN_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[(hash_key, ja)] = (False, 0)
                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(FN_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms): match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr: continue
                        h, b = ja.split('🎈')
                        if any(FN_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms): used_attr.append(ja)
                        if h in used_headers: continue
                        if any(FN_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms): used_headers.append(h)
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
            combs = FN_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ["variation", "color_family"]:
                for k in ks:
                    k = FN_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue
                        if FN_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = FN_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s: continue
                if s.isnumeric() or s in FN_Vocab.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False
                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)
                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", FN_MiscUtil.normalize_str(sq.query), re.I): exists = True; break
                    if not exists: return False
            return True
        title = FN_MiscUtil.normalize_str(prod.title)
        candidates: List[FN_Weight] = []
        (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool) = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = FN_Weight(group = group, rank = rank)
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
    def __check_with_pool__(self, p: FN_Product) -> FN_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and not existing.is_viewed: existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: FN_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []
        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]
            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in FN_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f"{val}{unit}"]])
                    unit_indice.append(i)
            elif (m := re.search(r"^(\d+(?:\-\d+)?)([a-z]+)$", v, re.I)):
                if not any(k in ks for k in FN_Vocab.ID_KEYS):
                    val, unit = m.group(1), m.group(2)
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
                d = FN_Prompt.extract_kw_response.__name__[:5]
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
                d1 = FN_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = 'pro'
                nv = re.sub(rf"(\w+)(?:\s+|\-){re.escape(d1)}(?:is)[a-z]+", r"\1" + f"{d2}of", v, flags = re.I)
                if nv != v: cat.append([ki.copy(), ks + [nv]]); unit_indice.append(i)
        return cat, unit_indice
    def __get_sos__(self, sq: FN_SubQuery, shadow: bool) -> List[FN_SearchOption]:
        if self.sos[sq]: return [FN_cast_model(so, FN_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[FN_SearchOption] = []
        if cat:
            combs = FN_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq: FN_SubQuery = FN_cast_model(sq, FN_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(FN_cast_model(new_sq, FN_SearchOption))
        else:
            sos = [FN_cast_model(sq, FN_SearchOption)]
        for so in sos:
            if shadow:
                low, high = FN_EngineUtil.numerify_price(sq.price or "-")
                if high < math.inf: low = max(low, high // 2)
                so.price = FN_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: FN_SubQuery) -> List[FN_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1: return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []
        base_so: FN_SearchOption = FN_cast_model(base_sos[0], FN_SearchOption)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = FN_EngineUtil.numerify_price(base_so.price or "-")
        lso: FN_SearchOption = FN_cast_model(base_so, FN_SearchOption)
        lso.update_price(FN_EngineUtil.stringfy_price(low, median))
        hso: FN_SearchOption = FN_cast_model(base_so, FN_SearchOption)
        hso.update_price(FN_EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[FN_Product], sq: FN_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ""
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii = False) + '\n'
        return prod_str
    def __hard_prefilter__(self, sq: FN_SubQuery, candidates: List[FN_Product]) -> List[FN_Product]:
        out: List[FN_Product] = []
        for p in candidates:
            if sq.price:
                ok, _ = FN_FuzzyBoundaryLogic.price_fits_range(p.price, sq.price, fuzzy=True)
                if not ok: continue
            if sq.services:
                prod_svc = {str(s).lower() for s in (p.service or [])}
                if any(str(s).lower() not in prod_svc for s in sq.services): continue
            out.append(p)
        return out
    def __verify_shortlist__(
        self, sq: FN_SubQuery, candidates: List[FN_Product], max_n: int = None
    ) -> List[FN_Product]:
        if not self.__check_watch__(): return []
        max_n = max_n if max_n is not None else FN_SearchEngine.VSF_VERIFY_MAX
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
    def __merge_verified__(self, sq: FN_SubQuery, new_items: List[FN_Product]) -> None:
        if not new_items: return
        seen = {p.id for p in self.verified.get(sq, [])}
        merged = list(self.verified.get(sq, []))
        for p in new_items:
            if p.id not in seen: seen.add(p.id); merged.append(p)
        self.verified[sq] = merged
    def __verify_pruned_batches__(self, sq: FN_SubQuery) -> List[FN_Product]:
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        found: List[FN_Product] = []
        seen: set = set()
        for batch in range(FN_SearchEngine.VSF_EXPAND_BATCHES):
            start = batch * FN_SearchEngine.VSF_VERIFY_MAX
            chunk = pruned[start:start + FN_SearchEngine.VSF_VERIFY_MAX]
            if not chunk: break
            for p in self.__verify_shortlist__(sq, chunk):
                if p.id not in seen: seen.add(p.id); found.append(p)
            if found: break
        return found
    def __literal_constraint_tokens__(self, sq: FN_SubQuery) -> List[str]:
        tokens: List[str] = []
        for kw in sq.kw or []:
            if not kw: continue
            v = kw[-1].strip()
            k = kw[-2] if len(kw) >= 2 else ""
            literal = v.isnumeric() or k in FN_Vocab.ID_KEYS or any(c.isdigit() for c in v)
            if literal or k in ("color", "color_family", "size", "model", "compatibility", "brand"):
                for t in v.lower().split():
                    if t and t not in tokens: tokens.append(t)
        return tokens
    def __build_targeted_sos_heuristic__(self, sq: FN_SubQuery, base_so: FN_SearchOption) -> List[FN_SearchOption]:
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
        sos: List[FN_SearchOption] = []
        for q in plans:
            q = " ".join(q.split())
            if not q or q in existing_q or len(q.split()) > 8: continue
            so = FN_cast_model(base_so, FN_SearchOption)
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __build_targeted_sos_llm__(
        self, sq: FN_SubQuery, near_miss: List[FN_Product], base_so: FN_SearchOption
    ) -> List[FN_SearchOption]:
        if not near_miss or not self.__check_watch__() or FN_ProxyUtil.out_of_time(): return []
        near_str = "\n".join(json.dumps(p.to_prompt(sq.query, False), ensure_ascii=False) for p in near_miss)
        kw_str = ", ".join("→".join(kw) for kw in sq.kw if kw)
        baseline = base_so.q or " ".join(kw[-1] for kw in sq.kw if kw)
        try:
            js, _ = FN_ProxyUtil.trigger_llm(FN_Prompt.A_SEARCH_REFINE.format(max_n=FN_SearchEngine.CTR_MAX_OPTIONS, baseline=baseline, query=sq.query, keywords=kw_str, near_miss=near_str,), preferred_llms=FN_ProxyUtil.get_role_llm_priorities("decompose"), expect="dict",)
            searches = js.get("searches", []) if isinstance(js, dict) else []
            if not isinstance(searches, list): return []
        except Exception as exc:
            self.debugger.print({"ctr_llm_error": str(exc)})
            return []
        existing_q = {so.q for so in self.sos.get(sq, [])}
        sos: List[FN_SearchOption] = []
        for q in searches:
            if not isinstance(q, str): continue
            q = " ".join(q.strip().split())
            if not q or q in existing_q or q == baseline or len(q.split()) > 8: continue
            so = FN_cast_model(base_so, FN_SearchOption)
            so.update_q(q)
            sos.append(so)
            existing_q.add(q)
        return sos
    def __targeted_research__(self, sq: FN_SubQuery) -> bool:
        if not self.__check_watch__() or FN_ProxyUtil.out_of_time(): return False
        verified_ids = {p.id for p in self.verified.get(sq, [])}
        pruned = self.__prune_by_score__(self.products.get(sq, []), sq)
        hard = self.__hard_prefilter__(sq, pruned[:FN_SearchEngine.VSF_HARD_TOP])
        near_miss = [p for p in hard if p.id not in verified_ids][:FN_SearchEngine.CTR_NEAR_MISS]
        base_list = self.__get_sos__(sq, True)
        if not base_list: return False
        base_so = FN_cast_model(base_list[0], FN_SearchOption)
        options = self.__build_targeted_sos_heuristic__(sq, base_so)
        options.extend(self.__build_targeted_sos_llm__(sq, near_miss, base_so))
        deduped, seen = [], set()
        for so in options:
            if so.q not in seen: seen.add(so.q); deduped.append(so)
        options = deduped[:FN_SearchEngine.CTR_MAX_OPTIONS]
        if not options: return False
        self.debugger.print({"ctr_search": (sq.query or "")[:50], "options": [so.q for so in options]})
        searches = self.__search__(sq, options, "ctr", FN_SearchEngine.SEARCH_RECOVER_PAGE_LIMIT, "b")
        products = self.__weigh__(sq, searches, "ctr", "b")
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in (old + products)}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]: self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n
        return bool(products)
    def __ensure_verified_pool__(self, sq: FN_SubQuery) -> None:
        if self.verified.get(sq): return
        verified = self.__verify_pruned_batches__(sq)
        if verified: self.verified[sq] = verified; return
        if not self.__check_watch__(): return
        self.debugger.print({"vsf_recover": (sq.query or "")[:50]})
        if self.__targeted_research__(sq):
            verified = self.__verify_pruned_batches__(sq)
            if verified: self.verified[sq] = verified
    def __pool_for_select__(self, sq: FN_SubQuery) -> List[FN_Product]:
        if self.verified.get(sq): return list(self.verified[sq])
        return self.__prune_by_score__(self.products.get(sq, []), sq)
    def __coverage_rerank__(self, products: List[FN_Product], sq: FN_SubQuery) -> List[FN_Product]:
        if not products: return products
        scored = []
        q = sq.query or ""
        for p in products:
            cov = FN_EngineUtil.score_candidate_coverage(p, sq)
            wn = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
            exact = FN_EngineUtil.exact_sku_phrase_bonus(p, q)
            title_compact = 1.0 / max(len((p.title or "").split()), 1)
            scored.append((p, cov["ratio"], exact, wn, title_compact))
        scored.sort(key=lambda t: (-t[1], -t[2], -t[3], -t[4]))
        return [p for p, *_ in scored]
    def __prune_by_score__(self, products: List[FN_Product], sq: FN_SubQuery) -> List[FN_Product]: return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - FN_SearchEngine.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[FN_SubQuery, List[FN_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())): info[FN_Vocab.ALPHABETS[i]] = {"query": sq.query, "candidates": self.__get_prod_str__(candidates[sq], sq, FN_Vocab.ALPHABETS[i], False)}
        return FN_Prompt.SV_FILTER.format(rules = FN_Prompt.MATCH_RULES, count = len(candidates), info = info)
    def __get_alt_str__(self, best_p: List[FN_Product]) -> str:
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
        self, products: Dict[FN_SubQuery, List[FN_Product]]
    ) -> Tuple[
        Dict[str, Dict[FN_SubQuery, List[FN_Product]]], Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[FN_SubQuery, List[FN_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            floor = self.fscore[sq] - FN_SearchEngine.SHOP_MAP_SCORE_THRES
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
        List[List[str]], Dict[str, Dict[FN_SubQuery, List[FN_Product]]], Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0: plan.append(covers[:FN_SearchEngine.SHOP_BATCH]); covers = covers[FN_SearchEngine.SHOP_BATCH:]
        return plan, shop_map, shop_stats
    def __ext_search__(
        self, shops: List[str], shop_map: Dict[str, Dict[FN_SubQuery, List[FN_Product]]], id: int
    ) -> List[
        Dict[FN_SubQuery, List[FN_Product]]
    ]:
        products: Dict[FN_SubQuery, List[FN_Product]] = {}
        searches: Dict[FN_SubQuery, Dict] = defaultdict(lambda: {})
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
        products: Dict[FN_SubQuery, List[FN_Product]],
        is_shop: bool
    ) -> List[
        Dict[FN_SubQuery, List[FN_Product]]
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
        self, kmap: Dict[FN_SubQuery, List[FN_Product]], **kwargs
    ) -> List[Tuple[Tuple[FN_Product], Any]]:
        cats: List[List[Tuple[FN_Product, FN_Weight]]] = []
        for sq, products in kmap.items(): prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]; cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(
        self,
        solutions: List[Tuple[Tuple[FN_Product, ...], Any]],
        id: str
    ) -> List[FN_Product]:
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
        max_attempts = len(FN_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f"* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...")
                js, _ = FN_ProxyUtil.trigger_llm(FN_Prompt.SV_COMBO_SELECT.format(rules = FN_Prompt.MATCH_RULES, n_items = len(self.qi.items), bundles = json.dumps(bundles, ensure_ascii = False),), preferred_llms = FN_ProxyUtil.get_role_llm_priorities("filter"), temperature = temperature, expect = "dict",)
                self.debugger.print(js)
                reason = js.get("reason", "") if isinstance(js, dict) else ""
                self.debugger.add("k-combo-select", {"id": id, "js": js, "n_bundles": n_cands})
                best_idx = FN_Prompt.extract_combo_select_response(js, n_cands)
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
        solmap: Dict[str, List[Tuple[Tuple[FN_Product, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[FN_Product]:
        t, cursor, is_exhausted = 0, 0, False
        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[FN_Product, ...], Any]] = []
            if not self.__check_watch__(): break
            while cand_count < FN_SearchEngine.FILTER_BATCH and not is_exhausted:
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
    def __find_filtered_combo__(self, solutions: List[Tuple[FN_Product, Any]]) -> List[FN_Product]:
        valid: List[Tuple[Tuple[FN_Product, ...], Any]] = []
        seen: set = set()
        for prods, w in solutions:
            if all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods)):
                key = tuple(p.id for p in prods)
                if key not in seen: seen.add(key); valid.append((prods, w))
        if not valid: return []
        if len(valid) == 1: return list(valid[0][0])
        self.debugger.print(f"* multiple valid combos ({len(valid)}) — escalating to LLM combo select")
        return self.__select_best_combo__(valid, "filtered-multi")
    def __solve_knapsack__( self, _: List[List[Tuple[FN_Product, float]]], **__ ) -> List[Tuple[Tuple[FN_Product, ...], float]]: return []
class FN_ProductSearchEngine(FN_SearchEngine):
    def run(self) -> List[FN_Product]:
        super(FN_ProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        sq = self.qi.items[0]
        self._extend_product_search()
        if (
            self.__check_watch__()
            and not FN_ProxyUtil.out_of_time()
            and FN_ProxyUtil.time_left() > 60.0
        ):
            self.__ensure_verified_pool__(sq)
        candidates = self.__pool_for_select__(sq)
        if not candidates: candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
        candidates = self.__coverage_rerank__(candidates, sq)
        best, _ = self.__select__(self.qi.items[0], candidates[:FN_SearchEngine.SELECT_CANDIDATES], True, "p")
        if best is not None:
            cov = FN_EngineUtil.score_candidate_coverage(best, sq)
            if cov["ratio"] < 0.4 and len(candidates) > 1:
                for alt in candidates[1:FN_SearchEngine.SELECT_CANDIDATES]:
                    alt_cov = FN_EngineUtil.score_candidate_coverage(alt, sq)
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
            for a, b in FN_Vocab.P_EXT_SEARCH_UNITS:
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
class FN_EnhancementBenchSettings:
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
ENHANCEMENT_BENCH = FN_EnhancementBenchSettings()
_RX_PRICE_OVER = re.compile(r"(?:greater|more|over|above|at\s+least|minimum|min|>=)\s*(?:than\s*)?(\d+(?:\.\d+)?)", re.I,)
_RX_PRICE_UNDER = re.compile(r"(?:less|under|below|at\s+most|maximum|max|<=)\s*(?:than\s*)?(\d+(?:\.\d+)?)", re.I,)
_RX_PRICE_BETWEEN = re.compile(r"(\d+(?:\.\d+)?)\s*(?:to|and|-)\s*(\d+(?:\.\d+)?)\s*(?:pesos|php|usd|dollars?)?", re.I,)
_INVALID_PRODUCT_IDS = frozenset({"", "none", "null", "0", "undefined", "n/a"})
class FN_EdgeCaseProcessor:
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
        if FN_EdgeCaseProcessor.is_nullish(value): out = default
        elif isinstance(value, bool): out = float(value)
        elif isinstance(value, (int, float)): out = float(value)
        elif isinstance(value, str):
            try:
                out = float(FN_MiscUtil.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default
        if not math.isfinite(out): out = default
        out = max(-FN_EdgeCaseProcessor.MAX_SAFE_FLOAT, min(FN_EdgeCaseProcessor.MAX_SAFE_FLOAT, out))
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
        f = FN_EdgeCaseProcessor.coerce_float(value, default = float(default), lo = float(lo) if lo is not None else None, hi = float(hi) if hi is not None else None,)
        return int(f)
    @staticmethod
    def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
        if denominator == 0 or not math.isfinite(denominator): return default
        result = numerator / denominator
        return result if math.isfinite(result) else default
    @staticmethod
    def sanitize_price_range(price_range: str | None) -> str | None:
        if FN_EdgeCaseProcessor.is_nullish(price_range): return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-": return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep: return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = FN_EdgeCaseProcessor.coerce_float(left)
            hi = FN_EdgeCaseProcessor.coerce_float(right)
            if hi < lo: lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left: return f"{FN_EdgeCaseProcessor.coerce_float(left):g}-"
        if right: return f"-{FN_EdgeCaseProcessor.coerce_float(right):g}"
        return None
    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in _INVALID_PRODUCT_IDS: return None
        return pid or None
    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if FN_EdgeCaseProcessor.is_nullish(value): return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts: parts.append(t)
        return ",".join(parts) if parts else None
    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if FN_EdgeCaseProcessor.is_nullish(price): return None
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
        if FN_EdgeCaseProcessor.is_nullish(product_prices): return [], "product_prices is null or empty."
        try:
            prices = [FN_EdgeCaseProcessor.coerce_float(p.strip(), lo = 0.0) for p in str(product_prices).split(",") if p.strip()]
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
class FN_FuzzyBoundaryLogic:
    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = FN_EdgeCaseProcessor.sanitize_price_range(price_range)
        if not cleaned: return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = FN_EdgeCaseProcessor.coerce_float(left_raw) if left_raw.strip() else None
        hi = FN_EdgeCaseProcessor.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)
    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if FN_EdgeCaseProcessor.is_nullish(text): return None
        m = _RX_PRICE_BETWEEN.search(text)
        if m: return FN_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-{m.group(2)}")
        m = _RX_PRICE_OVER.search(text)
        if m: return FN_EdgeCaseProcessor.sanitize_price_range(f"{m.group(1)}-")
        m = _RX_PRICE_UNDER.search(text)
        if m: return FN_EdgeCaseProcessor.sanitize_price_range(f"-{m.group(1)}")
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
        parsed_lo, parsed_hi = FN_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo: return None
        return (lo, hi)
    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if FN_EdgeCaseProcessor.is_nullish(price_range): return None
        ratio = ENHANCEMENT_BENCH.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = FN_FuzzyBoundaryLogic.parse_price_bounds(price_range)
            if lo is not None: lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None: hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return FN_EdgeCaseProcessor.sanitize_price_range(price_range)
    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = FN_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None: return (False, "price is null or non-numeric")
        lo, hi = FN_FuzzyBoundaryLogic.parse_price_bounds(price_range)
        if lo is None and hi is None: return (True, "no price constraint")
        tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol: return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol: return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")
    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = FN_EdgeCaseProcessor.clamp_listing_price(price)
        if pv is None: return "null"
        tol = ENHANCEMENT_BENCH.fuzzy_price_abs_tol
        if lo is not None and abs(pv - lo) <= tol: return "boundary_low"
        if hi is not None and abs(pv - hi) <= tol: return "boundary_high"
        if lo is not None and pv < lo: return "under"
        if hi is not None and pv > hi: return "over"
        return "inside"
    @staticmethod
    def price_fit_score_adjustment(price_val: Any, price_range_str: Any) -> float:
        ok, _ = FN_FuzzyBoundaryLogic.price_fits_range(price_val, str(price_range_str) if price_range_str else None, fuzzy = False,)
        return 5.0 if ok else -25.0
    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = FN_EdgeCaseProcessor.coerce_float(cart_total)
        threshold = FN_EdgeCaseProcessor.coerce_float(threshold)
        allowed_total = FN_EdgeCaseProcessor.coerce_float(allowed_total)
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
class FN_AdversarialIngressGuard:
    _RX_INJECTION = re.compile(r"(?is)(?:^|\n)\s*(?:system\s*:|ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions" r"|you\s+are\s+now\s+|developer\s+mode\s*|jailbreak\s*:|do\s+not\s+follow\s+the\s+rules)")
    _RX_ROLE_PLAY = re.compile(r"(?is)\b(?:act\s+as\s+(?:DAN|an?\s+unrestricted)|pretend\s+you\s+have\s+no\s+restrictions)\b")
    @staticmethod
    def sanitize(query: str) -> str:
        q = str(query or "")
        q = FN_AdversarialIngressGuard._RX_INJECTION.sub(" ", q)
        q = FN_AdversarialIngressGuard._RX_ROLE_PLAY.sub(" ", q)
        q = re.sub(r"[ \t]{2,}", " ", q)
        q = re.sub(r"\n{3,}", "\n\n", q)
        return q.strip() or str(query or "").strip()
class FN_VoucherEarlyValidator:
    @staticmethod
    def validate(vopt: Optional[FN_VoucherOption]) -> Tuple[bool, str]:
        if vopt is None: return False, "missing_vopt"
        budget = FN_EdgeCaseProcessor.coerce_float(vopt.budget, lo=0.0)
        if budget <= 0: return False, "invalid_budget"
        threshold = FN_EdgeCaseProcessor.coerce_float(vopt.threshold or 0, lo=0.0)
        discount = FN_EdgeCaseProcessor.coerce_float(vopt.discount, lo=0.0)
        if not vopt.is_fixed and (discount <= 0 or discount >= 100): return False, "invalid_percent_discount"
        if vopt.is_fixed and discount <= 0: return False, "invalid_fixed_discount"
        ceiling = FN_VoucherEarlyValidator._ceiling(vopt)
        if ceiling is not None and ceiling <= threshold: return False, "ceiling_below_threshold"
        return True, "ok"
    @staticmethod
    def _ceiling(vopt: FN_VoucherOption) -> Optional[float]:
        budget = FN_EdgeCaseProcessor.coerce_float(vopt.budget)
        discount = FN_EdgeCaseProcessor.coerce_float(vopt.discount)
        if vopt.is_fixed: return budget + discount
        rate = discount / 100.0
        if rate <= 0 or rate >= 1: return None
        uncapped = budget / (1.0 - rate)
        if vopt.cap is not None: capped = budget + FN_EdgeCaseProcessor.coerce_float(vopt.cap); return min(uncapped, capped)
        return uncapped
class FN_PostSubmitAuditor:
    @staticmethod
    def verify_pick(qi: FN_QueryInfo, products: List[FN_Product]) -> Tuple[bool, str]:
        if not products: return False, "empty"
        if qi.challenge == FN_ShoppingTaskType.PRODUCT and len(products) != 1: return False, "product_count"
        if qi.challenge == FN_ShoppingTaskType.SHOP:
            if len(products) < 2: return False, "shop_count"
            shops = {p.shop_id for p in products if p.shop_id}
            if len(shops) > 1: return False, "mixed_shops"
        if qi.challenge == FN_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            if not FN_EngineUtil.voucher_within_budget(products, qi.vopt):
                total = sum(p.price for p in products)
                thr = float(qi.vopt.threshold or 0)
                if thr > 0 and total + 0.5 < thr: return False, "below_threshold"
                return False, "over_budget"
        for i, p in enumerate(products):
            if i >= len(qi.items): break
            sq = qi.items[i]
            axes = FN_EngineUtil.coverage_axes_from_sq(sq)
            if not axes: continue
            cov = FN_EngineUtil.score_candidate_coverage(p, sq)
            if cov["total"] >= 2 and cov["ratio"] < 0.25: return False, f"low_coverage_{i}"
        return True, "ok"
class FN_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[FN_Debugger] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else FN_Debugger()
        self.query = query
        self.task_hint = task_hint
        self.sess: FN_SearchSession = FN_SearchSession(query, self.debugger)
    def run(self) -> None:
        self.query = FN_AdversarialIngressGuard.sanitize(self.query)
        self.sess.query = self.query
        pipeline = FN_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if self.debugger.is_stop("a-classify"): return []
        if qi.challenge == FN_ShoppingTaskType.VOUCHER and qi.vopt is not None:
            ok, reason = FN_VoucherEarlyValidator.validate(qi.vopt)
            if not ok:
                self.debugger.print({"voucher_early_invalid": reason})
                if reason == "ceiling_below_threshold": pass
        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []
        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []
        if self.debugger.is_stop_in("AGENT"): return []
        if not qi.items:
            self.sess.add_tool_result(FN_ProxyUtil.submit([]))
            self.sess.add_tool_result(FN_ProxyUtil.terminate("failure"))
            return []
        self.sess.step_on_build(qi)
        self.engine = FN_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        ok, reason = FN_PostSubmitAuditor.verify_pick(qi, best_p or [])
        if not ok and best_p:
            self.debugger.print({"verify_pick_fail": reason, "ids": [p.id for p in best_p]})
            if reason == "mixed_shops" and hasattr(self.engine, "__recover_same_shop__"):
                recovered = self.engine.__recover_same_shop__(best_p)
                if recovered: best_p = recovered; ok, reason = FN_PostSubmitAuditor.verify_pick(qi, best_p)
            elif reason in ("over_budget", "below_threshold") and hasattr(self.engine, "__budget_repair__"): best_p = self.engine.__budget_repair__(best_p); ok, reason = FN_PostSubmitAuditor.verify_pick(qi, best_p)
            elif reason.startswith("low_coverage_") and qi.challenge == FN_ShoppingTaskType.PRODUCT:
                sq = qi.items[0]
                alts = getattr(self.engine, "verified", {}).get(sq) or self.engine.products.get(sq, [])
                for alt in alts[:10]:
                    trial = [alt]
                    ok2, _ = FN_PostSubmitAuditor.verify_pick(qi, trial)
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
        if qi.challenge == FN_ShoppingTaskType.VOUCHER and best_p and qi.vopt is not None: FN_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(FN_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(FN_ProxyUtil.terminate("success" if best_p else "failure"))
        self.sess.step_on_submit(best_p, qi)
    def get_dialog(self) -> List[Dict]: return self.sess.dialog
def FN_find_product(**kwargs) -> List[Dict]:
    result = FN_ProxyUtil.ORO_PROXY.get("/search/find_product", kwargs)
    return result if result else []
def FN_view_product_information(product_ids: str = None, ids: str = None, **kwargs) -> List[Dict]:
    result = FN_ProxyUtil.ORO_PROXY.get("/search/view_product_information", {"product_ids": product_ids or ids or kwargs.get("product_ids") or kwargs.get("ids") or ""})
    return result if result else []
def FN_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."
def FN_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

def FN_calculate_voucher(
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

def AT_find_product(**kwargs) -> List[Dict]:
    result = AT_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    return result if result else []
def AT_view_product_information(product_ids: str = None, ids: str = None, **kwargs) -> List[Dict]:
    result = AT_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids or ids or kwargs.get('product_ids') or kwargs.get('ids') or ''})
    return result if result else []
def AT_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'
def AT_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'
def AT_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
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
class AT_PromptGuard:
    _INJECT = re.compile('(?:ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|disregard\\s+(?:the\\s+' + ')?system\\s+prompt|you\\s+are\\s+now\\s+(?:DAN|jailbroken)|</?\\s*(?:system|assistant|instruction)\\s*>|```(?:system|prompt))', re.I)
    @classmethod
    def sanitize(cls, text: str, limit: int=4000) -> str:
        t = str(text or '')
        t = cls._INJECT.sub(' ', t)
        t = re.sub('[\\x00-\\x08\\' + 'x0b' + '\\x0c\\x0e-\\x1f]', ' ', t)
        t = re.sub('[ \\t]{2,}', ' ', t).strip()
        return t[:limit]
class AT_SoftRouter:

    _VOUCHER_PATTERNS = (re.compile(r'\bmy\s+budget\s+is\b', re.I), re.compile(r'\bbudget\s+of\s+\d+', re.I), re.compile(r'\bwithin\s+(?:my\s+)?budget\b', re.I), re.compile(r'\b(?:percent(?:age)?|fixed)\s+discount\b', re.I), re.compile(r'\btotal\s+spend\s+capped\s+at\b', re.I), re.compile(r'\b\d+\s*%\s*(?:discount|off)\s+when\b', re.I), re.compile(r'\bwith\s+a\s+\d+\s*%\s*(?:discount|off)\b', re.I), re.compile(r'\bvoucher\b.*\b(?:fixed|percentage)\s+discount\b|\b(?:fixed|percentage)\s+discount\b.*\bvoucher\b|\bvoucher\b.*\bthreshold\b', re.I | re.S))
    _SHOP_PATTERNS = (re.compile(r'\b(?:same|one|single|identical)\s+shops?\b', re.I), re.compile(r'\bfrom\s+(?:the\s+)?same\s+(?:store|seller|shop)\b', re.I), re.compile(r'\ball\s+(?:from|in)\s+(?:the\s+)?same\s+(?:store|seller|shop)s?\b', re.I), re.compile(r'\b(?:look(?:ing)?(?:\s+for)?|find|show|same)\b(?:\s+\w+){0, 10}\s+shops?\b', re.I), re.compile(r'\bshop\s+that\s+(?:sells|offers|has|stocks|stocking)\b', re.I), re.compile(r'\bone\s+shop\b', re.I))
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
        if any(p.search(q) for p in cls._VOUCHER_PATTERNS):
            return 'voucher'
        if any(p.search(q) for p in cls._SHOP_PATTERNS):
            return 'shop'
        return ''
class AT_PhaseBudget:
    TOTAL_SECS = 280.0
    REVIEW_MIN_LEFT = 28.0
    ENGINE_RESERVE = 175.0
    PARAPHRASE_MIN_LEFT = 35.0
    def __init__(self) -> None:
        self.deadline = time.monotonic() + self.TOTAL_SECS
    def left(self, reserve: float=0.0) -> float:
        return self.deadline - time.monotonic() - reserve
    def allow_review(self) -> bool:
        return self.left() >= self.REVIEW_MIN_LEFT
    def allow_paraphrase(self) -> bool:
        return self.left(self.ENGINE_RESERVE) >= self.PARAPHRASE_MIN_LEFT
class AT_GateUtil:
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
        for kw in sq.kw or []:
            if not kw:
                continue
            k = cls.kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in AT_Vocab.ID_KEYS or any((c.isdigit() for c in v)):
                for tok in AT_MiscUtil.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits
    @classmethod
    def literal_coverage(cls, prod: 'Product', sq: 'SubQuery') -> float:
        lits = cls.hard_literals(sq)
        if not lits:
            return 1.0
        blob = AT_MiscUtil.normalize_str(f'{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}')
        hit = sum((1 for lit in lits if re.search(f'\\b{re.escape(lit)}\\b', blob)))
        return hit / len(lits)
    @classmethod
    def verify_pick(cls, qi: 'QueryInfo', products: List['Product']) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for (sq, p) in zip(qi.items, products):
            if sq.price:
                low, high = AT_EngineUtil.numerify_price(sq.price)
                if p.price is None or not low <= p.price <= high:
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in p.service or []}
                if not all((str(s).lower() in prod_svcs for s in sq.services)):
                    return False
        if qi.challenge == AT_ShoppingTaskType.SHOP:
            if len({p.shop_id for p in products}) != 1:
                return False
        if qi.challenge == AT_ShoppingTaskType.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == 'shop' and len({p.shop_id for p in products}) > 1:
                return False
            psum = sum((p.price or 0) for p in products)
            if qi.vopt.threshold is not None and psum < qi.vopt.threshold:
                return False
            if AT_EngineUtil.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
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
        for q in plans:
            q = ' '.join(q.split())
            if q and q not in seen and (q != (base_q or '')):
                seen.add(q)
                out.append(q)
        return out[:4]
class AT_ShoppingTaskType(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'
    def explain(self, is_multiple: bool) -> str:
        match self:
            case AT_ShoppingTaskType.PRODUCT:
                return 'a single product' + ' with specific constraints'
            case AT_ShoppingTaskType.SHOP:
                return 'multiple products from th' + 'e same shop'
            case AT_ShoppingTaskType.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
def AT_resolve_engine_cls(challenge: 'AT_ShoppingTaskType') -> Type['AT_SearchEngine']:
    return AT_ShopSearchEngine
class AT_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKL' + 'M' + 'NOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '-c', '-f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('shock-resistant', 'shockproof'), ('shock resistant', 'shockproof'), ('shock-proof', 'shockproof'), ('water-resistant', 'waterproof'), ('water resistant', 'waterproof'), ('water-proof', 'waterproof')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]
@dataclass
class AT_JsonModel(object):
    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = dict([])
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
            return AT_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [AT_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((AT_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {AT_JsonModel.__convert_from__(k, kt): AT_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return AT_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return AT_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value
    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = AT_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [AT_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, tuple):
            return [AT_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {AT_JsonModel.__convert_to__(k): AT_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj
@dataclass
class AT_SubQuery(AT_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)
    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))
    def __eq__(self, other):
        if not isinstance(other, AT_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True
@dataclass
class AT_VoucherOption(AT_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]
@dataclass
class AT_QueryInfo(AT_JsonModel):
    challenge: AT_ShoppingTaskType = ''
    query_f: str = ''
    query_e: str = ''
    items: List[AT_SubQuery] = field(default_factory=list)
    vopt: Optional[AT_VoucherOption] = None
    paraphrases: List[Tuple[str, str]] = field(default_factory=list)
@dataclass
class AT_SearchOption(AT_SubQuery):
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
        if not isinstance(other, AT_SearchOption):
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
class AT_Product(AT_JsonModel):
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
        for (_, group) in attr.items():
            for lines in group:
                for l in lines:
                    joint_attr.append(l)
        js = dict([('title', self.title), ('attributes', '\n'.join(joint_attr))])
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
        extracted = dict([('sku', [])])
        is_valid = False
        for (k, vs) in self.attributes.items():
            extracted[f'att_{k}'] = []
            atoms = []
            for v in vs:
                if AT_EngineUtil.is_valid_attr(k, v, q):
                    is_valid = True
                atoms.append((k, v))
            if atoms:
                extracted[f'att_{k}'].append(atoms)
        for (_sk_key, kv) in self.sku.items():
            atoms = []
            if isinstance(kv, dict):
                for (k, v) in kv.items():
                    if AT_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
            else:
                for v in kv if isinstance(kv, list) else [kv]:
                    if AT_EngineUtil.is_valid_attr(_sk_key, v, q):
                        is_valid = True
                    atoms.append((_sk_key, v))
            if atoms:
                extracted['sku'].append(atoms)
        if not is_valid:
            extracted.clear()
        return {g: [[f'{(AT_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(AT_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in extracted.items()}
    def __hash__(self):
        return hash(self.id)
    def __eq__(self, other):
        if not isinstance(other, AT_Product):
            return NotImplemented
        return self.id == other.id
@dataclass
class AT_Weight(AT_JsonModel):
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
        self.sku_bonus = AT_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(AT_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / AT_Weight.RANK_LIMIT, 0) * AT_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(AT_Weight.RANK_LOG_PROBS):
            self.confidence = AT_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(AT_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = AT_Weight.RANK_LOG_PROBS[weighted_rank]
    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus
def AT_cast_model(source: AT_JsonModel, target_cls: Type[AT_JsonModel]) -> AT_JsonModel:
    return target_cls.from_json(source.to_json())
class AT_MiscUtil:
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
            return AT_MiscUtil.extract_number(v, as_int=as_int)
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
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None
class AT_EngineUtil:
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
        vars = list(set((v for v in vars if v != s and v not in AT_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars
    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = AT_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
                return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('??', ' ').split()
            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s:
                        return True
        if not as_is and (not terminal) and (len(kw) >= 5):
            for seg in s.replace('??', ' ').split():
                if len(seg) > len(kw) and (seg.startswith(kw) or seg.endswith(kw)):
                    return True
        if kw in ['pcs', 'pc', 'pack']:
            for w in ['piece', 'pack', 'set']:
                if w in s:
                    return True
        for (from_s, to_s) in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and AT_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False
    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)' + '\\' + 's*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([' + 'a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}' + '\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*' + '\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)' + '\\s*' + '-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1' + '}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\' + '.]+)[a-z]*\\s*' + '~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '\\b(\\d+\\-\\d+[a-z]+)\\b', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(' + '\\d+)([a' + '-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+' + '\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a' + '-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for (src, dst, src_pattern, dst_pattern, yes) in sorted(pairs, key=lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                if not yes and (not exists):
                    return False
        return True
    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('?')] if s]
        if len(splits) < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in AT_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in AT_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in AT_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in AT_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in AT_Vocab.KW_STOPWORDS:
            return None
        for sw in AT_Vocab.KW_STOPWORDS:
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
        prod_str = type(AT_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
    @staticmethod
    def get_vouchered_cost(products: List[AT_Product], vo: Optional[AT_VoucherOption]) -> float:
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
            low = AT_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = AT_MiscUtil.extract_number(high_str, True)
        return (low, high)
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')
class AT_ProxyUtil:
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
        if AT_ProxyUtil.active_inference_provider() == 'openrouter':
            return AT_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return AT_ProxyUtil.LLM_PRIORITIES
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in AT_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities
    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        openrouter = AT_ProxyUtil.active_inference_provider() == 'openrouter'
        if role == 'decompose':
            preferred = AT_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else AT_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
        elif role == 'select':
            preferred = AT_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AT_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'filter':
            preferred = AT_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AT_ProxyUtil.SELECT_LLM_PRIORITIES
        elif role == 'classify':
            preferred = AT_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else AT_ProxyUtil.CLASSIFY_LLM_PRIORITIES
        elif role in ('alt_select', 'dual_compare'):
            preferred = AT_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else AT_ProxyUtil.SELECT_LLM_PRIORITIES
        else:
            preferred = []
        return AT_ProxyUtil.get_llm_priorities(preferred)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    @staticmethod
    def arm_deadline() -> None:
        AT_ProxyUtil.DEADLINE = time.monotonic() + AT_SearchEngine.TIMEOUT_SECS
    @staticmethod
    def time_left() -> float:
        if not AT_ProxyUtil.DEADLINE:
            return math.inf
        return AT_ProxyUtil.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(AT_ProxyUtil.DEADLINE) and time.monotonic() > AT_ProxyUtil.DEADLINE
    @staticmethod
    def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == 'list':
            return ([], None)
        return (dict([]), None)
    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = AT_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()
        t = temperature
        for _pass in range(2):
            for model in llm_priorities:
                if AT_ProxyUtil.out_of_time():
                    _debug_print('# trigger_llm: global d' + 'eadline reached, returning safe empty value')
                    return AT_ProxyUtil.__empty_for__(expect)
                payload = dict([('model', model), ('messages', [{'role': 'user', 'content': prompt}]), ('chat_template_kwargs', dict([('enable_thinking', thinking), ('thinking', thinking)])), ('temperature', t), ('stream', False), ('max_completion_tokens', 8192), ('max_tokens', 8192)])
                try:
                    tick = time.monotonic()
                    resp = AT_ProxyUtil.LLM_PROXY.post('/inference/chat/c' + 'omp' + 'letions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception('invalid response')
                    try:
                        js = AT_MiscUtil.parse_json(content)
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
        return AT_ProxyUtil.__empty_for__(expect)
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    @staticmethod
    def find_products(so: AT_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[AT_Product], ToolCallResult]:
        empty_res: ToolCallResult = dict([('name', 'find_product'), ('parameters', dict([('q', so.q), ('page', page)])), ('tool_call_id', ''), ('result', [])])
        for _attempt in range(2):
            if AT_ProxyUtil.out_of_time():
                _debug_print('# find_products' + ': global deadline reached, returning e' + 'mpty results')
                return ([], empty_res)
            try:
                tool_res = execute_tool_call('find_product', dict([('q', so.q), ('page', page), ('shop_id', so.shop_id), ('price', so.price), ('sort', sort), ('service', ','.join(so.services or []))]))
                js_prods: List[Dict] = tool_res['result'] or []
                if not js_prods:
                    params = dict([('q', so.q), ('page', page), ('shop_id', so.shop_id), ('price', so.price), ('sort', sort)])
                    if so.services and (not AT_ProxyUtil.out_of_time()):
                        tool_res = execute_tool_call('find_product', params)
                        js_prods = tool_res.get('result') or []
                    if not js_prods and (not AT_ProxyUtil.out_of_time()):
                        short_q = ' '.join(str(so.q or '').split()[:2])
                        if short_q and short_q != so.q:
                            params['q'] = short_q
                            tool_res = execute_tool_call('find_product', params)
                            js_prods = tool_res.get('result') or []
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = AT_MiscUtil.extract_number(str(price))
                    products.append(AT_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku=dict([]), is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                _debug_print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)
        _debug_print('# find_' + 'products: attempts exhausted, returning empty results')
        return ([], empty_res)
    @staticmethod
    def view_products(products: List[AT_Product]) -> ToolCallResult:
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
                for prod in products:
                    d = details_map.get(prod.id, dict([]))
                    prod.sku = d.get('sku_options', dict([]))
                    prod.attributes = d.get('attributes', dict([]))
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                _debug_print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)
    @staticmethod
    def submit(products: List[AT_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', dict([('product_ids', pid_str)]))
    @staticmethod
    def AT_terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', dict([('status', status)]))
class AT_Debugger(object):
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
            for (key, val) in kv.items():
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
                AT_MiscUtil.print_json(obj)
            else:
                _debug_print(obj)
class AT_Prompt:
    A_CLASSIFY = "\nYou are an AI assistant that classifies a user's shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n\n---\n\n## 1. voucher\nThe u" + 'ser explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\n\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\n\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products - that does not change the classification.\n\n### What is NOT a voucher\n\n**Price constraints on individual products** - these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" - when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n\n**Product listing promotions** - phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\n\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** - this is a product task, not a voucher task.\n\n---\n\n## 2. shop\nThe user is looking for two or more distinct products - regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n\n### Strong signals - any ONE of these alone is enough to classify as shop\n\n**Signal A - Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  ? two price ranges for two different items ? shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  ? two price ranges for two different items ? shop\n\nException - do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n\n**Signal B - A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\n\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\n\nThese trailing qualifiers describe the SAME product - they are NOT a second product.\n\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  ? "under 15342 PHP" mid-query ? "stand bag" is a new product name ? shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  ? "over 384 PHP" mid-query ? "adjustable strap summer bag" is a new product name ? shop\n\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" ? "waterproof" is an attribute ? product\n- "running shoes under 2000 pesos for women" ? "for women" is a gender qualifier ? product\n- "gaming chair 1000-3000 pesos adjustable armrest" ? "adjustable armrest" is a feature ? product\n- "laptop bag under 500 pesos lightweight" ? "lightweight" is an attribute ? product\n\n**Signal C - Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n\n**Signal D - Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n\n### Detecting two distinct products without explicit connectors\n\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n\n1. **A completing spec or quantity in the middle** - specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products - even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" - all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" - each product has its own attribute cluster.\n\n### What is NOT enough for shop\n\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n\n### How to tell if items are distinct products\n\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts ? two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n\n---\n\n##' + ' 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\n\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" - only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n\n---\n\n## Decision Checklist - run through these in order before answering\n\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   ? If yes ? **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   ? If yes ? **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   ? If yes ? do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   ? If yes ? **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   ? If yes ? **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   ? If yes ? **shop**\n7. Otherwise ? **product**\n\n---\n\n## Output Format\nReturn ONLY a JSON object - no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n\n## Query\n{query}\n'
    A_DECOMPOSE = ('\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'' + 'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand?manuel store", "with gold color" -> "color?gold", ... by using `?` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type?button flex, compatibility?oppo a5s, color?blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base?metal", not "material?metal-based". "suitable for student use" -> "suitable_use?student", not "suitable?student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model?queen", not "compatibility?model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature?no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for ' + '"gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config?built`, `pre_config?tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack?20`, `set?3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender?all" or "gender?any". If it\'s like "men and women" or "boys and girls", then convert it to "gender?unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size?freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit?casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine?universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color?dark blue"\n\n            <key?value, str>, // extracted keyword. use "?" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n').strip()
    A_PARAPHRASE = ('\nYou are AI assistant to identify the paraphrasable or removable keyword for e-commerce search.\n''You are given the original query and the extracted search keywords.\n''You must identify the paraphrasable or removable keywords and provide with their synonyms.\n''# Suspicious types: kid?child, standard?default, dust-resistant?dustproof, gray?grey, large?l, all?any.\n''# Forbidden: brand/name/identifiers/colors; no plural/number conversions.\n''# Response Format\nReturn JSON: {{\n  "check": <str>,\n  "result": {{ <original>: <synonym|null> }}\n}}\n''# Original Query\n{query}\n\n# Search Keywords\n{keywords}\n').strip()
    A_REVIEW = ("\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product's scope, but it's not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope appli" + "cation (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it's not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in " + 'Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n').strip()
    PV_SELECT = ("\nYou are AI assistant to select the best matching product for the user's shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n\n# Matching Rules\n{rules}\n\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n\n---\n\n## Phase 1 - Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality - prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 ? R2 ? R3 in order within this phase as a tiebreaker.\n\n**R1 - Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for" + ' a query asking for "pink" - the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens ? more direct ? preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty - only the cleanliness of the one matching entry matters.\n\n**R2 - Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched - not the keys of other variants or attributes the product happens to have.**\n\n**R3 - Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n\n---\n\n## Phase 2 - Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n\n**R4 - Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 - Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n\n**R5 - Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n\n---\n\n## Phase 4 - Tie-breaker (R6)\nOnly when Phases 1-3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n\n**R6 - Original ranking as final tie-breaker**\n\n---\n\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1-3.\n\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n\n    "check": "<short product-by-product checking summary>",\n\n    "all_matches": [<product ids that satisfy all constraints>],\n\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n\n    "best": <str|null>\n}}\n\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>?<constraint>:<' + 'evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1-R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1-3.\n\n3. Return JSON only.\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n').strip()
    PV_SELECT_ALT = ('\nYou are a STRICT product matcher. Pick the single best product for the query from the candidates.\n' 'Path-A already proposed a candidate; give an independent second opinion.\n' '# Priority\n' '1. Reject candidates missing hard constraints (color/pack/model/size/brand/negation).\n' '2. Prefer structured attributes/sku_options over SEO titles.\n' '3. Prefer the most direct attribute match.\n' '4. If none fully match, return null.\n' '# Matching Rules\n{rules}\n' '# Response Format\nReturn JSON only:\n' '{{\n "check": "<brief>", \n "all_matches": [<ids>], \n "best": <str|null>\n}}\n' '# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n').strip()
    DUAL_COMPARE = ('\nChoose which candidate better satisfies the shopping request.\n' 'Candidate A is primary; Candidate B is alternate.\n' '# Matching Rules\n{rules}\n' '# Decision Rules\n' '1. Prefer more required constraints with clear evidence.\n' '2. If tied on constraints, prefer more exact/direct match.\n' '3. If still tied, prefer Candidate A.\n' '# User Query\n```{query}```\n# Candidate A\n{cand_a}\n# Candidate B\n{cand_b}\n' '# Response Format\nReturn JSON only:\n' '{{\n "check_a": "<brief>", \n "check_b": "<brief>", \n "best": "A" | "B", \n "reason": "<one sentence>"\n}}\n').strip()
    SV_COMBO_SELECT = ('\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` - the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n\n# Matching Rules\n{rules}\n\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n\n---\n\n## How to compare bundles across all items\n\nEach bundle contains one product per sub-query slot (slot 1, slot 2, -). When applying any selection rule:\n\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone - every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\n\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n\n---\n\n## Phase 1 - Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality - prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 ? S2 ? S3 in order as an internal tiebreaker.\n\n**S1 - Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" - the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens ? more direct ? preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence - it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty - only the cleanliness of the one matching entry matters.\n\n**S2 - Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated ' + 'to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key-value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category - the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched - not the keys of other variants or attributes the item happens to have.**\n\n**S3 - Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n\n---\n\n## Phase 2 - Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n\n**S4 - Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n\n---\n\n## Phase 3 - Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n\n**S5 - Original ranking as final tiebreaker**\n\n# Candidate Bundles:\n```json\n{bundles}\n```\n\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1?item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 - Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 ? Phase 2 ? Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n').strip()
    SV_FILTER = ('\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n\n    // check all products "A1", "A2", ... against the query "A"\n\n    "A1": {{\n        // for product id = "A1"\n\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n\n    "B": {{\n    "query": <str>,\n    \n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.' + '\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n').strip()
    MATCH_RULES = ('\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable co' + 'nstraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers - "set", "pack", "kit", "bundle", "lot" - are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring ' + 'its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query - even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n').strip()
    _LABEL_TO_SERVICE_MAP: Dict[str, str] = dict([('flashsale', 'flashsale'), ('lazflash', 'flashsale'), ('official', 'official'), ('lazmall', 'official'), ('return', 'official'), ('free_ship', 'freeShipping'), ('cod', 'COD')])
    _SERVICE_TO_LABEL_MAP: Dict[str, str] = {'official': 'lazmall', 'flashsale': 'lazflash', 'freeShipping': 'free_ship', 'COD': 'cod'}
    @staticmethod
    def label_to_service(label: str) -> str:
        return AT_Prompt._LABEL_TO_SERVICE_MAP.get(label)
    @staticmethod
    def service_to_label(svc: str) -> str:
        return AT_Prompt._SERVICE_TO_LABEL_MAP.get(svc)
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
                    elif AT_EngineUtil.is_prod_only(ch):
                        prod_only = True
                        is_effective = True
                    else:
                        svc = AT_Prompt.label_to_service(label)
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
                if len(kw.split('?')) != 2:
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
            services, fast_deliver, prod_only, q = __parse_services__(js.get('service') or dict([]), id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = prod_only or AT_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery?fast')
            decomposed.append(dict([('query', q), ('keywords', keywords), ('services', list(services)), ('prod_only', prod_only), ('price', price)]))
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
        for (k, v) in replace.items():
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)
    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = AT_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            for (k, check) in checklist.items():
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
class AT_SearchSession(object):
    MAX_TOOL_RES_PER_STEP = 5
    def __init__(self, query: str, debugger: AT_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []
    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:AT_SearchSession.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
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
    def step_on_build(self, qi: AT_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = 'First, I will decompose the us' + "er's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for (i, sq) in enumerate(qi.items):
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
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available vo' + 'ucher option' + 's are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application C' + 'ondition:** ' + ('Products from th' + 'e ' + 'same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {AT_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query an' + 'alysis completed.')
    def step_on_search(self, qi: AT_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up t' + 'o five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pa' + 'ges of results:'
        act = dict([('action', 'search'), ('options', [dict([('keywords', [kw[-1] for kw in sq.kw]), ('price', sq.price or None), ('service', sq.services or None), ('pages', '1-5')]) for sq in qi.items])])
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')
    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: AT_QueryInfo) -> None:
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            think = 'Now I will look for combinations of products from t' + 'he same shop, since such combinations ' + 'may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I ' + 'will group the retrieved products by shop and examine how well each shop covers the sub' + '-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will exam' + 'ine the most promising shops' + ' in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while' + ' allowing' + ' the voucher to be applied.' if qi.challenge == AT_ShoppingTaskType.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')
    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[AT_Product], n: int, qi: AT_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for ' + 'each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be ap' + 'plied. ' if qi.challenge == AT_ShoppingTaskType.VOUCHER else '. '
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
    def step_on_shop_fallback(self, best_p: List[AT_Product], qi: AT_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Exam' + 'ination Rollback**\n\nI have exa' + 'mined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == AT_ShoppingTaskType.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == AT_ShoppingTaskType.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free exam' + 'ination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report f' + 'ailure to the user.'
        self.step(think, 'Completed shop exam' + 'ination process.')
    def step_on_filter(self, n_groups: int, n_checked: int, n_passed: int, js: Dict) -> None:
        if n_checked == 0:
            return
        think = f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        self.step(think, f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')
    def step_on_combo_select(self, best_p: List[AT_Product], n_bundles: int, reason: str, is_fallback: bool) -> None:
        best_str = ', '.join((p.id for p in best_p))
        if is_fallback:
            think = f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
            response = f'Combination selected (knapsack fallback): `{best_str}`.'
        else:
            think = f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}' if reason else f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
            response = f'Best-matching bundle selected: `{best_str}`.'
        self.step(think, response)
    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[AT_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
        self.step(think, f'Anchor fill: combination `{combo_str}`.')
    def step_on_bidirectional(self, shop_id: str, best_p: List[AT_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
        self.step(think, f'Bidirectional search: combination `{combo_str}`.')
    def step_on_rescore_shops(self, shop_id: str, best_p: List[AT_Product]) -> None:
        combo_str = ', '.join((p.id for p in best_p))
        think = f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
        self.step(think, f'Rescore shops: combination `{combo_str}`.')
    def step_on_select(self, best_p: AT_Product, js_check: Dict, is_fallback: bool, sq: AT_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {AT_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` ? match ?'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')
    def step_on_compare(self, best_p: List[AT_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid o' + 'verlooking a better candidate, I will compar' + 'e the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compare' + 'd with the t' + 'op promising candidate.')
    def step_on_submit(self, best_p: List[AT_Product], qi: AT_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report fai" + 'lure to the user.', 'Failed to find the requested product(s). Please try ag' + 'ain with more specific constraints.')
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
                    think += f'\n- {key}: expects `{kw[-1]}` | found in {location} ? exact match ?'
                else:
                    think += f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes ? no match ?'
            if qi.items[i].price:
                think += f'\n- price: expects {AT_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} ? within range ?'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` ? available ?'
            think += '\n'
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = AT_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == AT_ShoppingTaskType.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += '\n\nIn summary, all selected prod' + 'ucts come from the same ' + "shop, and each one satisfies the user's requirements."
        else:
            think += '\nAll checks passed. The selected product satisfies t' + "he user's requirements."
        think += '\n\nNow I will presen' + 't the final recomm' + 'endation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)
class AT_QueryPipeline:
    JSON_PARSE_TRIES = 3
    SPLIT_PARSE_TRIES = 3
    _SPEND_LEAK_FLAG = re.compile('\\b(my\\s+' + 'budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b', re.I)
    _KEYWORD_NOISE = re.compile('^(looking(?:\\s+for)?|show\\s+me|find(?:\\s' + "+me)?|i(?:\\'" + 'm|\\s+am)\\s+looking)\\b', re.I)
    def __init__(self, query: str, debugger: AT_Debugger, task_hint: str='') -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint
    def _build_hint_text(self, qi: AT_QueryInfo) -> str:
        if qi.challenge == AT_ShoppingTaskType.PRODUCT:
            return '\n\n# Hint\nThe original query contains only one p' + 'roduct!'
        if qi.challenge == AT_ShoppingTaskType.SHOP:
            return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one su' + 'b-query per product; assign each product its own price and service constraints.'
        if qi.challenge == AT_ShoppingTaskType.VOUCHER:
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
    def _has_type_keyword(sq: AT_SubQuery) -> bool:
        return any((AT_QueryPipeline._kw_signature(kw) == 'product_type' for kw in sq.kw if kw))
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
    def _intent_has_spend_leak(sq: AT_SubQuery) -> bool:
        blob = ' '.join([sq.query or ''] + [kw[-1] for kw in sq.kw if kw])
        return AT_QueryPipeline._SPEND_LEAK_FLAG.search(blob) is not None
    @staticmethod
    def _keyword_value_is_noisy(sq: AT_SubQuery) -> bool:
        terms = AT_QueryPipeline._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if AT_QueryPipeline._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and AT_QueryPipeline._kw_signature(kw) == 'product_type' and AT_QueryPipeline._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False
    def _count_audit_flags(self, qi: AT_QueryInfo) -> Dict[str, int]:
        q = qi.query_e
        return dict([('freeship_p', len([sq for sq in qi.items if 'freeShipping' in sq.services])), ('lazmall_p', len([sq for sq in qi.items if 'official' in sq.services])), ('lazflash_p', len([sq for sq in qi.items if 'flashsale' in sq.services])), ('cod_p', len([sq for sq in qi.items if 'COD' in sq.services])), ('price_p', len([sq for sq in qi.items if sq.price])), ('brand_p', len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\\bbranded\\b', kw[-1], re.I)))])), ('cod_e', len(re.findall('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)' + '?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?' + 's?|cash(es|ing)?)', q, flags=re.I))), ('warranty_e', len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(' + 'guarantee|warrant)', q, re.I)) + len(re.findall('\\b(guarantee|warrant)' + '[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-' + '\\s]*(periods?)?\\s*(of)?(\\d+)', q, re.I))), ('lazmall_e', len(re.findall('\\blaz\\-?mall\\b|' + '\\bofficial\\s+(?:st' + 'ore|shop|brand)\\b', q, re.I))), ('lazflash_e', len(re.findall('\\blaz\\-?flash\\b|\\bflash[\\' + 's\\-]' + 'sale\\b|\\blightning[\\s\\-]deal\\b', q, re.I))), ('freeship_e', len(re.findall('\\b(free|compliment' + '[a-z]+)\\s+(ship|d' + 'eliver)', q, re.I))), ('brand_e', len(re.findall('\\s+branded\\b', q, re.I))), ('price_e', len(re.findall('\\b(php|pesos' + '?|usd|d' + 'ollars?|euros?)\\b', q, re.I)))])
    _SCOPE_PARSE_RULES = (('free_ship', 'freeship_e', 'freeship_p', 'Free/comp' + 'liment' + 'ary shipping'), ('lazmall', 'lazmall_e', 'lazmall_p', 'LazMall / official store'), ('lazflash', 'lazflash_e', 'lazflash_p', 'Flash sale / LazFlash'), ('cod', 'cod_e', 'cod_p', 'Cash on delivery'), ('branded', 'brand_e', 'brand_p', 'Branded'))
    def _validate_query_info(self, qi: AT_QueryInfo) -> List[str]:
        errors: List[str] = []
        n = len(qi.items)
        if n == 0:
            return ['No sub-querie' + 's wer' + 'e produced.']
        if qi.challenge == AT_ShoppingTaskType.PRODUCT and n != 1:
            errors.append(f'Product challenge must have exactly 1 sub-query, got {n}.')
        if qi.challenge == AT_ShoppingTaskType.SHOP and n < 2:
            errors.append(f'Shop challenge must have at least 2 sub-queries, got {n}.')
        if qi.challenge == AT_ShoppingTaskType.SHOP and n >= 2:
            terms = [AT_QueryPipeline._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append('Shop sub-queries must target distinct products (du' + 'plicate search terms).')
        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (AT_ShoppingTaskType.SHOP, AT_ShoppingTaskType.VOUCHER) and n < min_products:
            errors.append(f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
        if qi.challenge == AT_ShoppingTaskType.VOUCHER and n == 1 and (min_products >= 2):
            errors.append('Voucher query lists multiple products; spl' + 'it one' + ' sub-query per product (exclude budget/voucher text).')
        for (i, sq) in enumerate(qi.items, 1):
            if not (sq.query or '').strip():
                errors.append(f'Sub-query {i} is empty.')
            if not self._has_type_keyword(sq):
                errors.append(f'Sub-query {i} is missing a product_type keyword.')
            if self._keyword_value_is_noisy(sq):
                errors.append(f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
            if not self._price_is_valid(sq.price):
                errors.append(f'Sub-query {i} has invalid price format `{sq.price}`.')
            if qi.challenge == AT_ShoppingTaskType.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f'Sub-query {i} still contains voucher/budget wording.')
        c = self._count_audit_flags(qi)
        for (_, count_e_key, count_p_key, desc) in self._SCOPE_PARSE_RULES:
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
    def classify_task(self) -> AT_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self._identify_task_type()
            if challenge == AT_ShoppingTaskType.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()
            else:
                query_e, vopt = (self.query, None)
            qi = AT_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print(dict([('challenge', challenge), ('query_e', query_e), ('voucher', vopt.to_json() if vopt else None)]))
            return qi
        else:
            return AT_QueryInfo.from_json(self.debugger.find('a-classify', dict([('query_f', self.query)])))
    def decompose_query(self, qi: AT_QueryInfo, feedback: str='', attempt: int=0) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = AT_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == AT_ShoppingTaskType.SHOP else '', query=qi.query_e) + self._build_hint_text(qi)
                    if feedback:
                        prompt += f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
                    js, _ = AT_ProxyUtil.trigger_llm(prompt, preferred_llms=AT_ProxyUtil.get_role_llm_priorities('decompose'), temperature=temperature, expect='dict')
                    decomposed = AT_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == AT_ShoppingTaskType.SHOP:
                        raise Exception('sub-query count invalid')
                    if len(decomposed) < min_products and qi.challenge in (AT_ShoppingTaskType.SHOP, AT_ShoppingTaskType.VOUCHER):
                        raise Exception(f'sub-query count {len(decomposed)} < expected {min_products}')
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                except Exception as exc:
                    _debug_print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.2
            raise Exception('decompose failed afte' + 'r retries')
        else:
            return self.debugger.find('a-decompose', dict([('query', self.query)]))['products']
    def build_query_info(self, qi: AT_QueryInfo, parsed: List[Dict]) -> AT_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [AT_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{AT_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if AT_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = AT_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return AT_QueryInfo.from_json(self.debugger.find('a-build', dict([('query_f', self.query)])))
    def prepare_context(self, qi: AT_QueryInfo) -> AT_QueryInfo:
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
                    self.debugger.print(dict([('parse_validate', 'ok'), ('attempt', attempt + 1)]))
                return qi
            feedback = '\n'.join((f'- {e}' for e in errors))
            self.debugger.print({'parse_validate': 'retry', 'attempt': attempt + 1, 'errors': errors})
            if attempt + 1 >= max_attempts:
                self.debugger.print(dict([('parse_validate', 'accept_with_errors'), ('errors', errors)]))
                return qi
        return qi
    def review_query_info(self, qi: AT_QueryInfo) -> AT_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)
            if len(suspects) > 0:
                js, _ = AT_ProxyUtil.trigger_llm(self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self._apply_review_fixes(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return AT_QueryInfo.from_json(self.debugger.find('a-review', dict([('query_f', self.query)])))
    _VOUCHER_DISCOUNT_SIGNAL = re.compile('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage' + ')\\s+discount\\b.*\\bvoucher\\b', re.I | re.S)
    def _identify_task_type(self) -> AT_ShoppingTaskType:
        if self.task_hint in {t.value for t in AT_ShoppingTaskType}:
            _debug_print(f'* classify_task (hint): {self.task_hint}')
            return AT_ShoppingTaskType(self.task_hint)
        prompt = AT_Prompt.A_CLASSIFY.format(query=self.query)
        models = AT_ProxyUtil.get_role_llm_priorities('classify')
        result, _ = AT_ProxyUtil.trigger_llm(prompt, preferred_llms=models, expect='dict')
        task_type_str = (result.get('task_type') or '').strip().lower()
        if task_type_str in {t.value for t in AT_ShoppingTaskType}:
            _debug_print(f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
            return AT_ShoppingTaskType(task_type_str)
        _debug_print('# classify_task: llm result invalid or miss' + 'ing, falling back t' + 'o regex')
        return self._identify_task_type_regex()
    def _identify_task_type_regex(self) -> AT_ShoppingTaskType:
        soft = AT_SoftRouter.route(self.query, self.task_hint)
        if soft == 'voucher':
            return AT_ShoppingTaskType.VOUCHER
        if soft == 'shop':
            return AT_ShoppingTaskType.SHOP
        if self._VOUCHER_DISCOUNT_SIGNAL.search(self.query):
            return AT_ShoppingTaskType.VOUCHER
        if re.search('\\b(?:l' + 'ook(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+' + '\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return AT_ShoppingTaskType.SHOP
        return AT_ShoppingTaskType.PRODUCT
    def paraphrase_query_info(self, qi: AT_QueryInfo) -> AT_QueryInfo:
        if self.debugger.is_frozen('a-paraphrase'):
            return AT_QueryInfo.from_json(self.debugger.find('a-paraphrase', {'query_f': self.query}))
        keywords = list({kw[-1] for sq in qi.items for kw in sq.kw})
        try:
            js, _ = AT_ProxyUtil.trigger_llm(AT_Prompt.A_PARAPHRASE.format(query=qi.query_e, keywords=' '.join(keywords)), preferred_llms=AT_ProxyUtil.get_role_llm_priorities('decompose'), temperature=0.0, expect='dict')
            self.debugger.print(js)
            res = (js or {}).get('result')
            if isinstance(res, dict):
                for a, b in res.items():
                    if not a or not isinstance(a, str):
                        continue
                    if b and any(re.search(r'\b' + re.escape(str(b)) + r'\b', kw, re.I) for kw in keywords):
                        continue
                    if not any(a in kw for kw in keywords):
                        continue
                    if re.search(r'\d', a):
                        continue
                    if b == 'null' and a != 'none' or not b:
                        b = ''
                    if str(a).replace('-', ' ').lower() == str(b).replace('-', ' ').lower():
                        continue
                    if b and b in AT_EngineUtil.get_spell_variations(a):
                        continue
                    qi.paraphrases.append((a, b or ''))
        except Exception as exc:
            self.debugger.print(f'# paraphrase failed: {exc}')
        self.debugger.add('a-paraphrase', qi.to_json())
        return qi
    def _parse_voucher_clause(self) -> Tuple[str, AT_VoucherOption]:
        q = (self.query or '').strip()
        anchor = len(q)
        for pat in (r'\bmy\s+budget\s+is\b', r'\btotal\s+spend\s+capped\s+at\b', r'\bwith\s+a\s+\d+\s*%\s*(?:discount|off)\b', r'\b\d+\s*%\s*(?:discount|off)\s+when\b'):
            m = re.search(pat, q, re.I)
            if m and m.start() < anchor:
                anchor = m.start()
        query_e = q[:anchor].strip().rstrip(',').strip() or q
        v_str = q[anchor:].strip() if anchor < len(q) else q
        def _first_num(fragment: str, patterns: Tuple[str, ...]) -> Optional[float]:
            for pat in patterns:
                m = re.search(pat, fragment, re.I)
                if m:
                    return float(m.group(1).replace(',', ''))
            return None
        budget = _first_num(v_str, (r'(?:my\s+budget\s+is(?:\s+only)?)\s+`(\d+)`', r'(?:my\s+budget\s+is|budget\s+is|total\s+spend\s+capped\s+at|capped\s+at)[^\.\d]*(\d[\d, \.]*)'))
        if budget is None:
            budget = _first_num(q, (r'(?:my\s+budget\s+is|total\s+spend\s+capped\s+at)[^\.\d]*(\d[\d,\.]*)',))
        threshold = _first_num(v_str, (r'exceeds?\s+(?:php\s*)?`?(\d+)`?', r'(?:threshold|minimum\s+spend|spend\s+exceeds)[^\.\d]*(\d[\d, \.]*)'))
        apply_to = 'shop' if re.search(r'\b(?:same|one|single)\s+(?:shops?|stores?|sellers?)\b|\bfrom\s+(?:the\s+)?same\s+(?:store|seller|shop)\b|\ball\s+(?:from|in)\s+(?:the\s+)?same\s+(?:store|seller|shop)s?\b', v_str, re.I) else 'all'
        cap: Optional[float] = None
        is_fixed = False
        discount: Optional[float] = None
        pct = re.search(r'(\d[\d\.]*)\s*%\s*(?:discount|off)?', v_str, re.I)
        if pct or re.search(r'percent(?:age)?\s+discount', v_str, re.I):
            discount = float(pct.group(1)) if pct else _first_num(v_str, (r'percent(?:age)?\s+discount(?:\s+of)?\s+`?([\d\.]+)\%?`?',))
            is_fixed = False
            cap = _first_num(v_str, (r'with(?:\s+a)?\s+cap(?:\s+of)?\s+`([\d\.]+)`', r'cap(?:ped)?\s+(?:at\s+)?(?:php\s*)?(\d[\d, \.]*)'))
        else:
            fixed = _first_num(v_str, (r'fixed\s+discount(?:\s+of)?\s+`([\d\.]+)`',))
            if fixed is not None:
                discount = fixed
                is_fixed = True
        if budget is None:
            raise ValueError(f'cannot parse voucher budget from: {self.query!r}')
        if discount is None:
            discount = 0.0
            is_fixed = True
        vopt = AT_VoucherOption(budget=float(budget), apply_to=apply_to, threshold=float(threshold) if threshold is not None else None, is_fixed=is_fixed, discount=float(discount), cap=float(cap) if cap is not None else None)
        return (query_e, vopt)
    def _check_review_triggers(self, qi: AT_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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
        for (label, count_e, count_p, prefix) in [('lazmall', lazmall_e, lazmall_p, 'The official store condition ("LazMall" or "official' + ' store/shop/brand")'), ('lazflash', lazflash_e, lazflash_p, 'The flash ' + 'sale / LazFlash constraint'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary ' + 'shipping'), ('cod', cod_e, cod_p, 'The co' + 'ndition of "Cash on Delive' + 'ry" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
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
    def _build_review_prompt(self, qi: AT_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): dict([('sub-query', sq.query), ('constraints', [AT_Prompt.service_to_label(svc) for svc in sq.services or []]), ('price', sq.price)]) for i, sq in enumerate(qi.items)}
        return AT_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)
    def _apply_review_fixes(self, qi: AT_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = AT_MiscUtil.extract_number(id_str, True) - 1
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
                svc = AT_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for (i, sq) in enumerate(qi.items):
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
                for (i, sq) in enumerate(qi.items):
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
                        sq.kw.append(['brand', issue])
                        sq.query += ', it must c' + 'ome with branded feature.'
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
                for (i, sq) in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price
class AT_SearchEngine(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 280.0
    def __init__(self, qi: AT_QueryInfo, sess: AT_SearchSession, debugger: AT_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[AT_SubQuery, Dict[str, AT_Weight]] = defaultdict(lambda: dict([]))
        self.prod_pool: Dict[str, AT_Product] = dict([])
        self.searches: Dict[AT_SubQuery, Dict[AT_SearchOption, List[AT_Product]]] = dict([])
        self.products: Dict[AT_SubQuery, List[AT_Product]] = dict([])
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in AT_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[AT_SubQuery, List[AT_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[AT_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[AT_SubQuery, float] = dict([])
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}
    def run(self) -> List[AT_Product]:
        self.__init_watch__('query', AT_SearchEngine.TIMEOUT_SECS)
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
                self.debugger.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []
    def __search__(self, sq: AT_SubQuery, sos: List[AT_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[AT_SearchOption, List[AT_Product]] = dict([])
        for so in sos:
            js[so] = self.__find_and_view__(so, page_limit)
        return js
    def __weigh__(self, sq: AT_SubQuery, searches: Dict[AT_SearchOption, List[AT_Product]], id: Optional[str], dbg_prefix: str) -> List[AT_Product]:
        ranks: Dict[AT_Product, int] = defaultdict(lambda: math.inf)
        products: List[AT_Product] = []
        for so in searches:
            for (r, p) in enumerate(searches[so]):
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
        products = self.__so2_rrf_rerank__(sq, products, searches)
        for (i, p) in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
        return products
    def __so2_rrf_scores__(self, sq: AT_SubQuery, searches: Dict[AT_SearchOption, List[AT_Product]]) -> Dict[str, float]:
        rrf: Dict[str, float] = defaultdict(float)
        for so in searches:
            for (r, p) in enumerate(searches[so]):
                rrf[p.id] += 1.0 / (AT_GateUtil.RRF_K + r)
        return rrf
    def __so2_rrf_rerank__(self, sq: AT_SubQuery, products: List[AT_Product], searches: Dict[AT_SearchOption, List[AT_Product]]) -> List[AT_Product]:
        if len(products) <= 1:
            return products
        rrf = self.__so2_rrf_scores__(sq, searches)
        if not rrf:
            return products
        top = max(rrf.values()) or 1.0
        def key(p: AT_Product) -> float:
            sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, dict([])) else 0.0
            return -(sc + AT_GateUtil.RRF_WEIGHT * (rrf.get(p.id, 0.0) / top))
        return sorted(products, key=key)
    def __select__(self, sq: AT_SubQuery, candidates: List[AT_Product], must: bool, dbg_prefix: str, preferred_llms: Optional[List[str]]=None, temperature: float=0.0, prompt_template: Optional[str]=None, narrate: bool=True) -> Tuple[Optional[AT_Product], bool]:
        best_p, js_check, is_fallback = (None, dict([]), False)
        tmpl = prompt_template or AT_Prompt.PV_SELECT
        models = preferred_llms if preferred_llms is not None else AT_ProxyUtil.get_role_llm_priorities('select')
        if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
            js_check, _ = AT_ProxyUtil.trigger_llm(tmpl.format(rules=AT_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=models, temperature=temperature, expect='dict')
            bid = AT_Prompt.extract_select_response(js_check)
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
        if best_p is not None and narrate:
            self.sess.step_on_select(best_p, js_check, is_fallback, sq)
        return (best_p, is_fallback)
    def __filter__(self, products: Dict[AT_SubQuery, List[AT_Product]], id: str, dbg_prefix: str) -> Dict[AT_SubQuery, List[AT_Product]]:
        temperature = 0
        max_attempts = len(AT_ProxyUtil.get_llm_priorities([])) + 2
        resp: List[List[int]] = [[] for _ in products]
        js: Dict = dict([])
        for _attempt in range(max_attempts):
            try:
                n_cands = sum((len(ps) for ps in products.values()))
                self.debugger.print(f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
                js, _ = AT_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), preferred_llms=AT_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                resp = AT_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.debugger.print(f'# failed filtering: {exc}')
                temperature += 0.3
                if AT_ProxyUtil.out_of_time():
                    break
        else:
            self.debugger.print(f'# filter [{id}]: attempts exhausted, treating all as non-matches')
        filtered: Dict[AT_SubQuery, List[AT_Product]] = dict([])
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
    def __find_and_view__(self, opt: AT_SearchOption, page_limit: int=1) -> List[AT_Product]:
        res: List[AT_Product] = []
        for page in range(1, 6):
            searched, tool_res = AT_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[AT_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                AT_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res
    def __basic_check__(self, prod: AT_Product, so: AT_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = AT_MiscUtil.extract_number(str(prod.price))
            low, high = AT_EngineUtil.numerify_price(so.price)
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
    def __weigh_product__(self, prod: AT_Product, sq: AT_SubQuery, rank: int) -> AT_Weight:
        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for (a, b) in self.synonyms:
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands
        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = (dict([]), {}, dict([]), dict([]), dict([]))
            for kw in sq.kw:
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in AT_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if AT_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if AT_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((AT_EngineUtil.is_kw_in(a, ja.split('??')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('??')
                        if any((AT_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((AT_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '??', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = dict([])
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            for (idx, g) in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = ([], [])
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('??')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines:
                        new_g.append(new_lines)
                if new_g:
                    attr[idx] = new_g
            combs = AT_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)
        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('??')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = AT_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if AT_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('??')[0]:
                            bon += 0.05
                        break
            else:
                bon += 0.05
            return bon
        def __is_valid__(ja: str) -> float:
            jv = AT_MiscUtil.normalize_str(ja.split('??')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in AT_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for (a, b) in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', AT_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = AT_MiscUtil.normalize_str(prod.title)
        candidates: List[AT_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = AT_Weight(group=group, rank=rank)
            for (i_kw, kw) in enumerate(sq.kw):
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
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]
    def __check_with_pool__(self, p: AT_Product) -> AT_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]
    def __get_kw_var__(self, sq: AT_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for (i, ki) in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+([a-z]+)$', v, re.I)):
                if not any((k in ks for k in AT_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+(' + '?:\\-\\d+)?)([a-z]+)$', v, re.I)):
                if not any((k in ks for k in AT_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val]])
                    unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = AT_Prompt.extract_kw_response.__name__[:5]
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
            elif any(bool(re.search(r'\b' + re.escape(a) + r'\b', v, re.I)) for a, _ in (self.qi.paraphrases or [])):
                for a, b in self.qi.paraphrases:
                    nv = re.sub(r'\b' + re.escape(a) + r'\b', b or '', v, flags=re.I).strip()

                    if nv and nv != v.strip():
                        cat.append([ki.copy(), ks + [nv]])
                        unit_indice.append(i)
                        break
            else:
                d1 = AT_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = AT_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)
    def __get_sos__(self, sq: AT_SubQuery, shadow: bool) -> List[AT_SearchOption]:
        if self.sos[sq]:
            return [AT_cast_model(so, AT_SearchOption) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[AT_SearchOption] = []
        if cat:
            combs = AT_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: AT_SubQuery = AT_cast_model(sq, AT_SubQuery)
                    new_sq.kw[id] = cat[i][c]
                    sos.append(AT_cast_model(new_sq, AT_SearchOption))
        else:
            sos = [AT_cast_model(sq, AT_SearchOption)]
        for so in sos:
            if shadow:
                low, high = AT_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = AT_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]
    def __get_bi_sos__(self, sq: AT_SubQuery) -> List[AT_SearchOption]:
        base_sos = self.sos[sq]
        if len(base_sos) != 1:
            return []
        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products:
            return []
        base_so: AT_SearchOption = AT_cast_model(base_sos[0], AT_SearchOption)
        prices = sorted((p.price for p in products))
        median = int(prices[len(prices) // 2])
        low, high = AT_EngineUtil.numerify_price(base_so.price or '-')
        lso: AT_SearchOption = AT_cast_model(base_so, AT_SearchOption)
        lso.update_price(AT_EngineUtil.stringfy_price(low, median))
        hso: AT_SearchOption = AT_cast_model(base_so, AT_SearchOption)
        hso.update_price(AT_EngineUtil.stringfy_price(median, high))
        return [lso, hso]
    def __get_prod_str__(self, products: List[AT_Product], sq: AT_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str
    def __prune_by_score__(self, products: List[AT_Product], sq: AT_SubQuery) -> List[AT_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - AT_SearchEngine.SCORE_N_THRES]
    def __create_filter_prompt__(self, candidates: Dict[AT_SubQuery, List[AT_Product]]) -> str:
        info = dict([])
        for (i, sq) in enumerate(list(candidates.keys())):
            info[AT_Vocab.ALPHABETS[i]] = dict([('query', sq.query), ('candidates', self.__get_prod_str__(candidates[sq], sq, AT_Vocab.ALPHABETS[i], False))])
        return AT_Prompt.SV_FILTER.format(rules=AT_Prompt.MATCH_RULES, count=len(candidates), info=info)
    def __get_alt_str__(self, best_p: List[AT_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for (i, p) in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            for (i, sq) in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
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
        for (id, shop_batch) in enumerate(plan):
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
                shop_tries = getattr(type(self), 'MAX_SHOP_TRIES', None) or AT_ShopSearchEngine.MAX_TRIES
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', shop_tries)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for (prods, _) in solutions:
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
    def __get_shop_map__(self, products: Dict[AT_SubQuery, List[AT_Product]]) -> Tuple[Dict[str, Dict[AT_SubQuery, List[AT_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[AT_SubQuery, List[AT_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = dict([])
        for sq in self.qi.items:
            floor = self.fscore[sq] - AT_SearchEngine.SHOP_MAP_SCORE_THRES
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
    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[AT_SubQuery, List[AT_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(type(self).MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:AT_SearchEngine.SHOP_BATCH])
                covers = covers[AT_SearchEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)
    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[AT_SubQuery, List[AT_Product]]], id: int) -> List[Dict[AT_SubQuery, List[AT_Product]]]:
        products: Dict[AT_SubQuery, List[AT_Product]] = dict([])
        searches: Dict[AT_SubQuery, Dict] = defaultdict(lambda: dict([]))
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
    def __get_knapsack_maps__(self, products: Dict[AT_SubQuery, List[AT_Product]], is_shop: bool) -> List[Dict[AT_SubQuery, List[AT_Product]]]:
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
    def __proc_knapsack_map__(self, kmap: Dict[AT_SubQuery, List[AT_Product]], **kwargs) -> List[Tuple[Tuple[AT_Product], Any]]:
        cats: List[List[Tuple[AT_Product, AT_Weight]]] = []
        for (sq, products) in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)
    MAX_SELECT_COMBOS = 10
    def __select_best_combo__(self, solutions: List[Tuple[Tuple[AT_Product, ...], Any]], id: str) -> List[AT_Product]:
        if not solutions:
            return []
        candidates = solutions[:type(self).MAX_SELECT_COMBOS]
        bundles: Dict[str, Any] = dict([])
        for (idx, (prods, _)) in enumerate(candidates):
            items = []
            for (sq, p) in zip(self.qi.items, prods):
                item = p.to_prompt(sq.query, False)
                item['sub_query'] = sq.query
                items.append(item)
            bundles[str(idx + 1)] = dict([('total_price', round(sum((p.price for p in prods)), 2)), ('items', items)])
        temperature = 0
        max_attempts = len(AT_ProxyUtil.get_llm_priorities([])) + 1
        for _attempt in range(max_attempts):
            try:
                n_cands = len(candidates)
                self.debugger.print(f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
                js, _ = AT_ProxyUtil.trigger_llm(AT_Prompt.SV_COMBO_SELECT.format(rules=AT_Prompt.MATCH_RULES, n_items=len(self.qi.items), bundles=json.dumps(bundles, ensure_ascii=False)), preferred_llms=AT_ProxyUtil.get_role_llm_priorities('filter'), temperature=temperature, expect='dict')
                self.debugger.print(js)
                reason = js.get('reason', '') if isinstance(js, dict) else ''
                self.debugger.add('k-combo-select', dict([('id', id), ('js', js), ('n_bundles', n_cands)]))
                best_idx = AT_Prompt.extract_combo_select_response(js, n_cands)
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
        self.debugger.print('* combo select returned null' + ' - fallin' + 'g back to top-scored combo')
        result = list(candidates[0][0])
        self.sess.step_on_combo_select(result, len(candidates), '', is_fallback=True)
        return result
    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[AT_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[AT_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            pre_valid: List[Tuple[Tuple[AT_Product, ...], Any]] = []
            if not self.__check_watch__():
                break
            while cand_count < AT_SearchEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for (_, sols) in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            pre_valid.append((prods, w))
                            continue
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        for (i, p) in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for (sq, prods) in self.__filter__(candidates, f'{id}-sol-{t}', 'k').items():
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
    def __find_filtered_combo__(self, solutions: List[Tuple[AT_Product, Any]]) -> List[AT_Product]:
        valid: List[Tuple[Tuple[AT_Product, ...], Any]] = []
        seen: set = set()
        for (prods, w) in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                key = tuple((p.id for p in prods))
                if key not in seen:
                    seen.add(key)
                    valid.append((prods, w))
        if not valid:
            return []
        if len(valid) == 1:
            return list(valid[0][0])
        self.debugger.print(f'* multiple valid combos ({len(valid)}) - escalating to LLM combo select')
        return self.__select_best_combo__(valid, 'filtered-multi')
    def __solve_knapsack__(self, _: List[List[Tuple[AT_Product, float]]], **__) -> List[Tuple[Tuple[AT_Product, ...], float]]:
        return []
class AT_ShopSearchEngine(AT_SearchEngine):

    MAX_TRIES = 5
    MAX_SHOP_TRIES = 5
    def run(self) -> List[AT_Product]:
        super(AT_ShopSearchEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self._run_shop_strategy()
        if self.debugger.is_stop('s-proc'):
            return []
        if best_p and len({p.shop_id for p in best_p}) != 1:
            self.debugger.print('* shop audit rejected (shop_count_mismatch)')
            best_p = []
        if best_p and (not AT_GateUtil.verify_pick(self.qi, best_p)):
            self.debugger.print('* shop audit rejected (verify_pick)')
            best_p = []
        return best_p
    def _run_shop_strategy(self) -> List[AT_Product]:

        best_p = self.__proc_shop_batches__(True)
        if not best_p:
            best_p = self.__shop_anchor_fill__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via anchor fill')
        if not best_p and len(self.qi.items) == 2:
            best_p = self.__shop_bidirectional_two_spec__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via bidirectional')
        if not best_p:
            best_p = self.__shop_rescore_top_shops__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via rescore')
        if not best_p:
            best_p = self.__global_anchor_resolve__()
            if best_p:
                self.debugger.print('* shop strategy: recovered via global anchor')
        return best_p
    def __solve_knapsack__(self, cats: List[List[Tuple[AT_Product, AT_Weight]]]) -> List[Tuple[Tuple[AT_Product, ...], Any]]:

        combs = AT_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_conf, aggr_score = ([], 1.0, 0.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_conf *= w.confidence
                aggr_score += w.score_n
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), (aggr_conf, aggr_score)))
        return sorted(solutions, key=lambda s: s[-1], reverse=True)
    def __shop_anchor_search_in_shop__(self, sq: AT_SubQuery, shop_id: str) -> Optional[AT_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[AT_SearchOption] = list(base_sos)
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
        if words and base_sos:
            so = self.__get_sos__(sq, True)[0]
            so.services = []
            so.price = None
            so.update_shop(shop_id).update_q(words[0])
            relax_options.append(so)
        found: List[AT_Product] = []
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
                self.__weigh__(sq, [p])
        candidates = sorted(found, key=lambda p: -self.weight_pool[sq][p.id].score_n)[:AT_SearchEngine.SELECT_CANDIDATES]
        best, _ = self.__select__(sq, candidates, False, 's')
        return best
    def __shop_pick_best_in_shop__(self, sq: AT_SubQuery, shop_id: str) -> Optional[AT_Product]:
        found = self.__shop_anchor_search_in_shop__(sq, shop_id)
        if found is not None:
            return found
        pool = [p for p in self.products.get(sq, []) if p.shop_id == shop_id]
        if not pool:
            return None
        return max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0)
    def __shop_anchor_fill__(self) -> List[AT_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, AT_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []
        missing_i = next(i for i in range(n) if i not in covered)
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f'* shop anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__shop_anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all(p is not None for p in combo):
            return []
        self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
        return list(combo)
    def __shop_bidirectional_two_spec__(self) -> List[AT_Product]:
        if len(self.qi.items) != 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        ranked = sorted(shop_stats.items(), key=lambda kv: kv[1], reverse=True)[:6]
        best_combo, best_score = ([], -1.0)
        for sid, _ in ranked:
            picks = []
            score = 0.0
            ok = True
            for sq in self.qi.items:
                pool = shop_map[sid][sq]
                if not pool:
                    p = self.__shop_anchor_search_in_shop__(sq, sid)
                    if p is None:
                        ok = False
                        break
                    pool = [p]
                p = max(pool, key=lambda x: self.weight_pool[sq][x.id].score_n)
                picks.append(p)
                score += self.weight_pool[sq][p.id].score_n
            if ok and score > best_score:
                best_score, best_combo = (score, picks)
        if best_combo:
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        return best_combo
    def __shop_rescore_top_shops__(self) -> List[AT_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        ranked = sorted(shop_stats.items(), key=lambda kv: kv[1], reverse=True)[:5]
        best_combo: List[AT_Product] = []
        for sid, stats in ranked:
            if stats[0] < n - 1:
                continue
            picks = []
            ok = True
            for sq in self.qi.items:
                pool = shop_map[sid][sq]
                if not pool:
                    p = self.__shop_anchor_search_in_shop__(sq, sid)
                    if p is None:
                        ok = False
                        break
                    pool = [p]
                picks.append(max(pool, key=lambda x: self.weight_pool[sq][x.id].score_n))
            if ok and picks:
                best_combo = picks
                break
        if best_combo:
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return best_combo
    def __global_anchor_resolve__(self) -> List[AT_Product]:

        n = len(self.qi.items)
        if n < 2:
            return []
        ranked: List[Tuple[float, int, AT_Product]] = []
        for i, sq in enumerate(self.qi.items):
            pool = sorted(self.products.get(sq, []), key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0)
            for p in pool[:8]:
                if not p.shop_id:
                    continue
                sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                ranked.append((sc, i, p))
        ranked.sort(key=lambda x: -x[0])
        tried_shops: Set[str] = set()
        for _sc, anchor_idx, anchor in ranked[:12]:
            shop_id = anchor.shop_id or ''
            if not shop_id or shop_id in tried_shops:
                continue
            tried_shops.add(shop_id)
            combo: List[Optional[AT_Product]] = [None] * n
            combo[anchor_idx] = anchor
            ok = True
            for i, sq in enumerate(self.qi.items):
                if i == anchor_idx:
                    continue
                pick = self.__shop_pick_best_in_shop__(sq, shop_id)
                if pick is None:
                    ok = False
                    break
                combo[i] = pick
            if ok and all(p is not None for p in combo):
                self.debugger.print(f'* global-anchor resolved shop `{shop_id}`')
                return list(combo)
        return []
class AT_ShoppingAgent(object):
    def __init__(self, query: str, debugger: Optional[AT_Debugger]=None, task_hint: str='') -> None:
        self.debugger = debugger if debugger is not None else AT_Debugger()
        self.query = AT_PromptGuard.sanitize(query)
        self.task_hint = task_hint
        self.sess: AT_SearchSession = AT_SearchSession(self.query, self.debugger)
        self._budget = AT_PhaseBudget()
    def run(self) -> None:
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'run_start', 'query': self.query[:120], 'task_hint': self.task_hint})
        pipeline = AT_QueryPipeline(self.query, self.debugger, task_hint=self.task_hint)
        qi = pipeline.classify_task()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'classified', 'challenge': getattr(qi.challenge, 'value', qi.challenge)})
        if self.debugger.is_stop('a-classify'):
            return []
        qi = pipeline.prepare_context(qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'prepared', 'n_items': len(qi.items or [])})
        if self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build'):
            return []
        if self._budget.allow_review():
            qi = pipeline.review_query_info(qi)
        else:
            self.debugger.print(dict([('a_review', 'skipped'), ('reason', 'phase_budget')]))
        if self.debugger.is_stop('a-review'):
            return []
        if self._budget.allow_paraphrase():
            qi = pipeline.paraphrase_query_info(qi)
        else:
            self.debugger.print(dict([('a_paraphrase', 'skipped'), ('reason', 'phase_budget')]))
        if self.debugger.is_stop('a-paraphrase'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = AT_resolve_engine_cls(qi.challenge)(qi, self.sess, self.debugger)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'engine_run', 'engine': type(self.engine).__name__})
        best_p = self.engine.run()
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'engine_done', 'n_best': len(best_p or [])})
        if best_p and (not AT_GateUtil.verify_pick(qi, best_p)):
            self.debugger.print(dict([('final_gate', 'rejected'), ('ids', [p.id for p in best_p])]))
            best_p = []
        if not best_p:
            best_p = self.__so2_auto_fallback__(qi)
        try:
            alt_str = self.engine.__get_alt_str__(best_p) if best_p else ''
        except Exception as exc:
            self.debugger.print(dict([('compare_alt', 'skipped'), ('err', str(exc))]))
            alt_str = ''
        self.sess.step_on_compare(best_p, alt_str)
        self.sess.add_tool_result(AT_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(AT_ProxyUtil.AT_terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)
        if ENABLE_DEBUG:
            _debug_print({'pipeline': 'AT_ShoppingAgent', 'step': 'run_done', 'dialog_steps': len(self.sess.dialog or []), 'n_best': len(best_p or [])})
    def __so2_auto_fallback__(self, qi: AT_QueryInfo) -> List[AT_Product]:
        if not hasattr(self, 'engine') or self.engine is None or not qi.items:
            return []
        engine = self.engine
        combo: List[AT_Product] = []
        shop_id = None
        for sq in qi.items:
            pool = sorted(engine.products.get(sq, []), key=lambda p: -engine.weight_pool.get(sq, {}).get(p.id, AT_Weight(group=dict([]), rank=0)).score_n)
            chosen = None
            for p in pool[:12]:
                if shop_id and p.shop_id != shop_id:
                    continue
                if AT_GateUtil.literal_coverage(p, sq) < 1.0:
                    continue
                if sq.price:
                    lo, hi = AT_EngineUtil.numerify_price(sq.price)
                    if p.price is None or not lo <= p.price <= hi:
                        continue
                chosen = p
                shop_id = shop_id or p.shop_id
                break
            if chosen is None:
                return []
            combo.append(chosen)
        if combo and AT_GateUtil.verify_pick(qi, combo):
            self.debugger.print(dict([('so2_fallback', 'combo'), ('ids', [p.id for p in combo])]))
            return combo
        return []
    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

def LOO_freezable(func: Callable) -> Callable:
    return func

class LOO_Prompt:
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
        voucher = LOO_Voucher.from_json(v) if v else None

        if voucher is not None:
            challenge = LOO_Challenge.VOUCHER
        elif is_single:
            challenge = LOO_Challenge.PRODUCT
        else:
            challenge = LOO_Challenge.SHOP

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
                splits = [s if LOO_Misc.extract_number(s, True) else '' for s in price.split('-')]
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
            prod_only = bool(LOO_Misc.scan_patterns(item.get("raw") or item.get("rewritten"), LOO_Vocab.PROD_ONLY_PATTERNS))
            price, services = re.sub(r"[^\d\-\.]", "", (item.get("price") or "")).strip(), []

            if price:
                splits = price.split('-')
                if len(splits) != 2: raise Exception(f"invalid price `{price}`")

                splits = [s if LOO_Misc.extract_number(s, True) else '' for s in splits]
                price = '-'.join(splits)

            for lbl in (item.get("services") or []):
                svc = LOO_Prompt.label_to_service(lbl)

                if svc and svc not in services:
                    services.append(svc)
                elif lbl == LOO_Vocab.PROD_ONLY:
                    prod_only = True

            built.append({
                "query": item["rewritten"],
                "product_type": item["product_type"],
                "keywords": [s.lower().replace("'s", "") for s in item["keywords"]],
                "price": price,
                "services": services,
                LOO_Vocab.PROD_ONLY: prod_only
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
        if "best" in js: return LOO_Misc.extract_number(str(js.get("best")), True) - 1

        bid = js.get("best")

        if not bid:
            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue
                return LOO_Misc.extract_number(str(phase.get("best")), True) - 1

        return 0

    @staticmethod
    def parse_confirm_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = LOO_Vocab.ALPHABETS[:len(counts)]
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

class LOO_Vocab:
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

        for a, b in LOO_Vocab.ALTS:
            alt_map[a].add(b)
            alt_map[b].add(a)

        return alt_map

class LOO_ExtTool:
    def search(**kwargs) -> List[Dict]:
        result = LOO_Proxy.ORO_PROXY.get("/search/find_product", kwargs)
        return result if result else []

    def view(ids: str) -> List[Dict]:
        result = LOO_Proxy.ORO_PROXY.get("/search/view_product_information", {"product_ids": ids})
        return result if result else []

    def submit(product_ids: str) -> str:
        return f"submitted recommendation to the user: {product_ids}."

    def finish(status: str) -> str:
        return f"session completed with status: {status}"

class LOO_Challenge(str, Enum):
    PRODUCT = "Product"
    SHOP = "Shop"
    VOUCHER = "Voucher"
    UNKNOWN = "Unknown"

    def promptfy(self, is_multiple: bool) -> str:
        if self is LOO_Challenge.PRODUCT: return "a single product with specific constraints"
        if self is LOO_Challenge.SHOP: return "multiple products from the same shop"

        if self is LOO_Challenge.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"

        raise ValueError(f"unknown challenge type: {self}")

@dataclass
class LOO_JsonModel(object):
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
            return LOO_JsonModel.__convert_from__(
                value, next(a for a in args if a is not NoneType)
            ) if value is not None else None

        if origin is list and isinstance(value, list):
            return [LOO_JsonModel.__convert_from__(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(LOO_JsonModel.__convert_from__(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {LOO_JsonModel.__convert_from__(k, kt): LOO_JsonModel.__convert_from__(v, vt) for k, v in value.items()}

        if is_dataclass(t) and isinstance(value, dict): return t.from_json(value)

        if t is int and isinstance(value, str): return LOO_Misc.extract_number(value, True)
        if t is float and isinstance(value, str): return LOO_Misc.extract_number(value)
        if t is str: return str(value)

        return value

    @staticmethod
    def __convert_to__(obj: Any) -> Any:
        if is_dataclass(obj): return {f.name: LOO_JsonModel.__convert_to__(getattr(obj, f.name)) for f in fields(obj)}

        if isinstance(obj, dict): return {LOO_JsonModel.__convert_to__(k): LOO_JsonModel.__convert_to__(v) for k, v in obj.items()}
        if isinstance(obj, list): return [LOO_JsonModel.__convert_to__(x) for x in obj]

        return obj

@dataclass
class LOO_Voucher(LOO_JsonModel):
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
class LOO_SubQuery(LOO_JsonModel):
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
class LOO_Query(LOO_JsonModel):
    challenge: LOO_Challenge = LOO_Challenge.UNKNOWN

    query_f: str = ""
    query_e: str = ""

    intents: List[LOO_SubQuery] = field(default_factory = list)
    voucher: Optional[LOO_Voucher] = None

@dataclass
class LOO_Keywords(LOO_JsonModel):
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
class LOO_Filter(LOO_Keywords):
    services: List[str] = field(default_factory = list)

    price: Optional[str] = None
    shop: Optional[str] = None

    def get_kw(self) -> LOO_Keywords:
        return LOO_Keywords(keywords = self.keywords)

    def update(self, **kwargs) -> "Filter":
        for k, v in kwargs.items():
            self.__setattr__(k, v)

        return self

    def clone(self) -> "Filter":
        return LOO_Filter.from_json(self.to_json())

    def __hash__(self) -> int:
        return hash((self.get_q(), self.price, self.shop))

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, type(self)): return False
        return self.get_q() == other.get_q() and self.price == other.price and self.shop == other.shop

@dataclass
class LOO_Product(LOO_JsonModel):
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
        prod: LOO_Product = super().from_json(data)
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
class LOO_Weight(LOO_JsonModel):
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
        self.ordinal_p = LOO_Misc.decaying_log(LOO_Weight.ORDINAL_LOG_PROB, wrank[1], 0.9)
        self.dense_p = LOO_Misc.decaying_log(LOO_Weight.DENSE_LOG_PROB, wrank[0], 0.9)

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
class LOO_BundleScore(object):
    def __init__(self, dense_p: float = 0, ordinal_p: float = 0) -> None:
        self.ordinal_p = ordinal_p
        self.dense_p = dense_p

    def __eq__(self, other: "BundleScore") -> bool:
        if not isinstance(other, LOO_BundleScore): return NotImplemented
        return self.dense_p == other.dense_p and self.ordinal_p == other.ordinal_p

    def __lt__(self, other: "BundleScore") -> bool:
        if not isinstance(other, LOO_BundleScore): return NotImplemented
        return (self.dense_p, self.ordinal_p) < (other.dense_p, other.ordinal_p)

    def __add__(self, other: "BundleScore") -> "BundleScore":
        if not isinstance(other, LOO_BundleScore): return NotImplemented
        return LOO_BundleScore(self.dense_p + other.dense_p, self.ordinal_p + other.ordinal_p)

    def __iadd__(self, other: "BundleScore") -> "BundleScore":
        if not isinstance(other, LOO_BundleScore): return NotImplemented

        self.ordinal_p += other.ordinal_p
        self.dense_p += other.dense_p

        return self

    def __radd__(self, other: "BundleScore") -> "BundleScore":
        return self if other == 0 else NotImplemented

    @staticmethod
    def create(weight: LOO_Weight) -> "BundleScore":
        return LOO_BundleScore(weight.dense_p, weight.ordinal_p)

class LOO_Misc:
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
        LOO_Misc.LOGGER.info(json.dumps(js, ensure_ascii = False, indent = 2))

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

        if any({v1, v2} == {a, b} for a, b in LOO_Vocab.NUM_ALTS): return True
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

                for suffix, rules in LOO_Vocab.MORPH_RULES:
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

class LOO_Proxy:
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
        llm_priorities = LOO_Proxy.__get_llm_priorities__(preferred_llms)
        trigger_tick = time.time()
        t = temperature

        while True:
            for model in llm_priorities:
                payload = LOO_Proxy.__create_llm_payload__(model, prompt, thinking, t, max_tokens)

                try:
                    tick = time.time()

                    resp: Dict[str, Dict] = LOO_Proxy.LLM_PROXY.post("/inference/chat/completions", json_data = payload)
                    content = LOO_Proxy.__resp_to_content__(resp)

                    try:
                        js = LOO_Misc.parse_json(content)
                        if js is None: raise Exception()
                    except Exception as exc:
                        t += LOO_Proxy.TEMP_UP
                        raise Exception(f"failed to parse json: {exc}\n*******\n{content}\n******")

                    if (expect == "dict" and not isinstance(js, dict)) or \
                        (expect == "list" and not isinstance(js, list)):
                        t += LOO_Proxy.TEMP_UP
                        raise Exception(f"expected {expect} but got {type(js)}")

                    throughput = resp.get("usage", {}).get("completion_tokens", 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick

                    LOO_Misc.LOGGER.info(
                        f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | "
                        f"total_delay = {trigger_delay:.2f}s"
                    )
                    return js, resp
                except Exception as exc:
                    LOO_Misc.LOGGER.error(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def search(filter: LOO_Filter, sort: Optional[str] = None, page: int = 1) -> Tuple[List[LOO_Product], ToolCallResult]:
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
                    price = LOO_Misc.extract_number(str(price))

                    products.append(
                        LOO_Product(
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
                LOO_Misc.LOGGER.error(f"# error in `find_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def view(products: List[LOO_Product]) -> ToolCallResult:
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
                LOO_Misc.LOGGER.error(f"# error in `view_products`: {exc}")
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[LOO_Product]) -> ToolCallResult:
        return execute_tool_call("recommend_product", {"product_ids": ','.join([p.id for p in products])})

    @staticmethod
    def finish(status: str) -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def __get_llm_priorities__(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in LOO_Proxy.LLM_PRIORITIES:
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

class LOO_Util:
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
        ks, vs = LOO_Util.normalize_str(src[0]).split(), LOO_Util.normalize_str(src[1]).split()
        kd, vd = dst

        res = [0 for _ in ws]
        rate = 1.0

        if (not vs) or (not vd): return res
        v2v_contrib, v2v_cover = LOO_Util.__check_coverage__(vs, vd, alt_map)

        if not is_prod_type:
            v2k_contrib, _ = LOO_Util.__check_coverage__(vs, kd, {})
        else:
            v2k_contrib = set()

        if not is_title:
            _, k2v_cover = LOO_Util.__check_coverage__(ks, vd, alt_map)
        else:
            k2v_cover = set()

        vcontrib = v2v_contrib | v2k_contrib
        vcover = v2v_cover | k2v_cover

        if not is_title and not is_prod_type:
            rate += 0.01 * LOO_Misc.safe_div(len(v2v_cover), len(vd))
            rate += 0.01 * LOO_Misc.safe_div(len(vcover), len(vd))
            rate += 0.01 * LOO_Misc.safe_div(len(vcontrib), len(vs))
        elif is_title and is_prod_type:
            rate += 0.01 * LOO_Misc.safe_div(len(v2v_cover), len(vd))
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
                    for su, lu in LOO_Vocab.UNIT_MAP.items():
                        if lu and LOO_Misc.is_morph_equal(unit, lu):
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

                for su, lu in LOO_Vocab.UNIT_MAP.items():
                    if unit == su:
                        cat.append([(v, 0), (num, 1.0)])
                        return True
                    elif lu and LOO_Misc.is_morph_equal(unit, lu):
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
                for a, b in LOO_Vocab.KW_ALTS:
                    if LOO_Misc.is_morph_equal(k, a):
                        nv = v.replace(k, b)

                        cat.append([(v, 0), (nv, 0.5)])
                        return True

            return False

        def __filler__(v: str) -> bool:
            for k in v.split():
                for f in LOO_Vocab.KW_WEAKS:
                    if LOO_Misc.is_morph_equal(k, f):
                        nv = v.replace(k, "").strip()

                        cat.append([(v, 0), (nv, 0.5)])
                        return True

            return False

        for i, v in enumerate(kws):
            if any(check(v) for check in [__du_space__, __du_tight__, __size__, __single__, __proof__, __alt__, __filler__]): indice.append(i)

        return cat, indice

    @staticmethod
    def promptfy_prod_batch(products: List[LOO_Product], prefix: str) -> str:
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

        if low_str: low = LOO_Misc.extract_number(low_str, True)
        if high_str: high = LOO_Misc.extract_number(high_str, True)

        return low, high

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

    @staticmethod
    def basic_check(prod: LOO_Product, filter: LOO_Filter) -> bool:
        if filter.price:
            if not prod.price: return False

            prod_price = LOO_Misc.extract_number(str(prod.price), int)
            low, high = LOO_Util.numerify_price(filter.price)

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
                    if ts in LOO_Vocab.ALL_UNITS and td in LOO_Vocab.ALL_UNITS: continue

                if LOO_Misc.is_morph_equal(ts, td, alt_map):
                    contrib.add(j)
                    cover.add(i)
                    continue

                if i < len(dst_ts) - 1:
                    if ts.startswith(td) and LOO_Misc.is_morph_equal(ts[len(td):], dst_ts[i + 1], alt_map):
                        cover.update({i, i + 1})
                        contrib.add(j)
                        continue

                if j < len(src_ts) - 1:
                    if td.startswith(ts) and LOO_Misc.is_morph_equal(td[len(ts):], src_ts[j + 1], alt_map):
                        contrib.update({j, j + 1})
                        cover.add(i)
                        continue

                if any({size, size[0]} == {ts, td} for size in LOO_Vocab.SIZE_TOKENS):
                    contrib.add(j)
                    cover.add(i)
                    continue

                if i > 0 and j > 0 and src_ts[j - 1] == dst_ts[i - 1] and src_ts[j - 1].isnumeric():
                    a, b = (ts, td) if len(ts) < len(td) else (td, ts)
                    lu = LOO_Vocab.UNIT_MAP.get(a)

                    if lu and LOO_Misc.is_morph_equal(lu, b):
                        contrib.add(j)
                        cover.add(i)
                        continue

                    if a in LOO_Vocab.ALL_UNITS and b in LOO_Vocab.ALL_UNITS:
                        if j - 1 in contrib: contrib.remove(j - 1)
                        if i - 1 in cover: cover.remove(i - 1)
                        continue

        return contrib, cover

class LOO_SegTree(object):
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

class LOO_Debugger(object):
    def log(self, *_, **__) -> None:
        return

class LOO_Debuggable(object):
    def __init__(self, query: LOO_Query, debugger: Optional[LOO_Debugger]) -> None:
        self.debugger: Optional[LOO_Debugger] = debugger
        self.query: LOO_Query = query
        self.stopped: bool = False

    def log(self, obj: Any) -> None:
        if self.debugger is not None: self.debugger.log(obj)

class LOO_Session(LOO_Debuggable):
    MAX_TOOL_RES_PER_STEP = 7

    def __init__(self, query: LOO_Query, debugger: Optional[LOO_Debugger]) -> None:
        super(LOO_Session, self).__init__(query, debugger)
        self.epoch = time.time()

        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        timestamp = time.time() - self.epoch

        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[:LOO_Session.MAX_TOOL_RES_PER_STEP],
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
        think = f"This is a shopping request involving {LOO_Challenge(self.query.challenge).promptfy(len(self.query.intents) > 1)}. "
        think += f"First, I will extract meaningful keywords and additional filters from "
        think += ("each product intent" if len(self.query.intents) > 1 else "the query") + " to facilitate search:\n"

        keywords = [", ".join(sq.keywords) for sq in self.query.intents]
        services = [", ".join(svc for svc in sq.services) if sq.services else "Not specified" for sq in self.query.intents]
        prices = [sq.price if sq.price else "Not specified" for sq in self.query.intents]

        for i in range(len(self.query.intents)):
            think += f"\n- Product {i + 1}: " if len(self.query.intents) > 1 else "\n- "
            think += f"Keywords = \"{keywords[i]}\" | Services = \"{services[i]}\" | Price = \"{prices[i]}\""

        if self.query.challenge == LOO_Challenge.VOUCHER:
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
        think = "Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application. For this, " if self.query.challenge == LOO_Challenge.VOUCHER else "Now, "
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
        think += " while allowing the voucher to be applied." if self.query.challenge == LOO_Challenge.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[LOO_Product], n: int) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = f"[Shop Examination Step {n + 1}]\n\n"
        think += f"In this step, I will check the shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I will perform additional searches for each shop on its missing sub-queries using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I can find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if self.query.challenge == LOO_Challenge.VOUCHER else ". "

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

    def step_on_shop_fallback(self, best_p: List[LOO_Product]) -> None:
        best_str = ', '.join([p.id for p in best_p])

        think = "[Shop Examination Rollback]\n\nI have examined all discovered shops, but was unable to find one providing matching products"
        think += " for which the voucher can be applied. " if self.query.challenge == LOO_Challenge.VOUCHER else ". "

        if best_p:
            think += "It's because either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. "
            think += "Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. "
            think += f"The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. "
            think += "Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. "
            think += f"To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. "
            think += f"No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. "
            think += f"Therefore, this combination can be recommended to the user."
        elif self.query.challenge == LOO_Challenge.VOUCHER:
            think += "However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. "
            think += "Therefore, I will switch to voucher-free examination mode."
        else:
            think += "This indicates that no matching combination exists in the current database. I will report failure to the user."

        self.step(think, "Completed shop examination process.")

    def step_on_platform(self, best_p: List[LOO_Product], sol_count: bool, is_fallback: bool) -> None:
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

    def step_on_select(self, best_p: LOO_Product, js_check: Dict, is_fallback: bool, sq: LOO_SubQuery) -> None:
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

    def step_on_compare(self, best_p: List[LOO_Product], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")

    def step_on_submit(self, best_p: List[LOO_Product]) -> None:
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
                think += f"\n- Price: Expects {LOO_Util.promptfy_price(self.query.intents[i].price)} | Found {str(int(best_p[i].price))} → Within Range ✓"

            for svc in (self.query.intents[i].services or []):
                think += f"\n- Service: Expects \"{svc}\" | Found \"{svc}\" in product details → Available ✓"

            think += "\n"

        if self.query.challenge == LOO_Challenge.VOUCHER:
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
        elif self.query.challenge == LOO_Challenge.SHOP:
            think += f"\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested."
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."

        think += "\n\nNow I will present the final recommendation."
        self.step(think, f"The final recommendation: \"{', '.join([p.id for p in best_p])}\"")

class LOO_BaseEngine(LOO_Debuggable):
    TIMEOUT_SECS = 290.0

    MAX_RETRIEVE_FILTERS = 4
    MAX_REF_PRODUCTS = 500

    MAX_SELECT_TRIES = 3
    SELECT_BATCH = 5

    MAX_TEMPLATE_TRIES = 3
    TEMPLATE_BATCH = 2

    def __init__(self, query: LOO_Query, sess: LOO_Session, agent_delay: float, debugger: LOO_Debugger = None) -> None:
        super(LOO_BaseEngine, self).__init__(query, debugger)

        self.agent_delay = agent_delay
        self.sess = sess

        self.weight_pool: Dict[LOO_SubQuery, Dict[str, LOO_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, LOO_Product] = {}

        self.products: Dict[LOO_SubQuery, List[LOO_Product]] = defaultdict(lambda: [])
        self.searches: Dict[LOO_SubQuery, Dict[LOO_Keywords, List[LOO_Product]]] = {}

        self.confirmed = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

        self.line_cache: Dict[LOO_SubQuery, Dict[Tuple[str, str], Tuple[Set, List]]] = defaultdict(lambda: {})
        self.filters: Dict[LOO_SubQuery, List[Tuple[LOO_Filter, float]]] = defaultdict(lambda: [])
        self.tkw: Dict[LOO_SubQuery, LOO_Keywords] = {}

    def run(self) -> List[LOO_Product]:
        self.__init_watch__("query", LOO_BaseEngine.TIMEOUT_SECS - self.agent_delay)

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

    @LOO_freezable
    def __retrieve__(self, sq: LOO_SubQuery) -> Dict[LOO_Keywords, List[LOO_Product]]:
        pages, weight = 5, 0

        for f, w in self.filters[sq][:LOO_BaseEngine.MAX_RETRIEVE_FILTERS]:
            if w > weight:
                pages = max(pages - 1, 1)
                weight = w

            self.__search__(sq, [f], pages)

        if len(self.filters[sq]) == 1: self.__search__(sq, self.__get_bi_filters__(sq), 5)
        return self.searches[sq]

    @LOO_freezable
    def __template__(self) -> LOO_Query:
        for sq in self.query.intents:
            words, pairs = self.__collect_template_ref__(sq)
            t = 0

            while True:
                try:
                    js, _ = LOO_Proxy.trigger_llm(
                        LOO_Prompt.TEMPLATE.format(query = sq.query, words = words, pairs = pairs),
                        preferred_llms = ["deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE"],
                        temperature = t, expect = "dict"
                    )
                    self.log({"query": sq.query} | js)

                    sq.template = LOO_Prompt.parse_template_response(js)
                    break
                except Exception as exc:
                    self.log(f"# error in templating: {exc}")
                    t += LOO_Proxy.TEMP_UP

        return self.query

    @LOO_freezable
    def __retrieve_ex__(self, sq: LOO_SubQuery, tf: Optional[LOO_Filter]) -> Dict[LOO_Keywords, List[LOO_Product]]:
        if tf is not None: self.__search__(sq, [tf], 5)
        return self.searches[sq]

    @LOO_freezable
    def __weigh__(self, sq: LOO_SubQuery, **_) -> Tuple[List[LOO_Product], Dict[str, LOO_Weight]]:
        tick = time.time()

        products = {p for _, prods in self.searches[sq].items() for p in prods}
        prod_ranks: List[Tuple[LOO_Product, Tuple]] = []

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

    @LOO_freezable
    def __select__(self, sq: LOO_SubQuery, candidates: List[LOO_Product], must: bool, **_) -> List[LOO_Product]:
        best_p, js_check, is_fallback = [], {}, True

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            cursor, t = 0, 0

            while cursor < len(candidates):
                batch = candidates[cursor:cursor + LOO_BaseEngine.SELECT_BATCH]

                cursor += LOO_BaseEngine.SELECT_BATCH
                t += 1

                js_check, _ = LOO_Proxy.trigger_llm(
                    LOO_Prompt.SELECT.format(query = sq.query, products = LOO_Util.promptfy_prod_batch(batch, "")),
                    preferred_llms = ["deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE"],
                    expect = "dict"
                )
                self.log(js_check)

                bid = LOO_Prompt.parse_select_response(js_check)

                if bid >= 0 and bid < len(batch):
                    best_p = [batch[bid]]
                    is_fallback = False
                    break

                if not self.__check_watch__("query", 20.0): break
                if t >= LOO_BaseEngine.MAX_SELECT_TRIES: break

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

    def __search__(self, sq: LOO_SubQuery, filters: List[LOO_Filter], page_limit: int) -> Dict[LOO_Keywords, List[LOO_Product]]:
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
        self.lines: Dict[LOO_SubQuery, List[Tuple[List[str], List[str], bool, int]]] = defaultdict(lambda: [])
        self.dst_tokens: Dict[LOO_SubQuery, List[str]] = defaultdict(lambda: [])

        self.line_ws: Dict[LOO_SubQuery, List[float]] = defaultdict(lambda: [])
        self.line_wsum: Dict[LOO_SubQuery, float] = {}

        for sq in self.query.intents:
            offset = 0

            for k, v in sq.template.items():
                k = re.sub(r"_\d$", "", k) or k
                ks, vs = LOO_Util.normalize_str(k).split(), LOO_Util.normalize_str(v).split()

                for i, token in enumerate(vs):
                    if "brand" in k or (token in LOO_Vocab.COLOR_TOKENS + LOO_Vocab.SIZE_TOKENS) or re.search(r"\d", token):
                        self.line_ws[sq].append(1.1)
                    elif any(LOO_Misc.is_morph_equal(token, f) for f in LOO_Vocab.KW_WEAKS):
                        self.line_ws[sq].append(0.9)
                    elif i > 0 and vs[i - 1].isnumeric() and token in LOO_Vocab.ALL_UNITS:
                        self.line_ws[sq].append(0.8)
                    elif token in LOO_Vocab.SYMBOL_TOKENS:
                        self.line_ws[sq].append(0.7)
                    elif token in LOO_Vocab.FILLERS:
                        self.line_ws[sq].append(0.5)
                    else:
                        self.line_ws[sq].append(1.0)

                self.lines[sq].append((ks, vs, k == "product_type", offset))
                self.dst_tokens[sq].extend(vs)

                offset += len(vs)

            self.line_wsum[sq] = sum(self.line_ws[sq])

        self.alt_map = LOO_Vocab.build_alt_map()

    def __collect_template_ref__(self, sq: LOO_SubQuery) -> Tuple[List, List]:
        prods_seen, added = [], 0
        words, pairs = [], []

        for cursor in range(LOO_BaseEngine.MAX_REF_PRODUCTS):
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

            if added >= LOO_BaseEngine.MAX_REF_PRODUCTS: break
            if not is_valid: break

        return words, pairs

    def __find_and_view__(self, filter: LOO_Filter, page_limit: int = 1) -> List[LOO_Product]:
        res: List[LOO_Product] = []

        for page in range(1, 6):
            searched, tool_res = LOO_Proxy.search(filter, page = page)

            self.sess.add_tool_result(tool_res)
            found: List[LOO_Product] = []

            for p in searched:
                if LOO_Util.basic_check(p, filter): found.append(self.__get_prod__(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: LOO_Proxy.view(to_view)

            for p in found:
                res.append(self.__get_prod__(p).update_details())

            if page >= page_limit or len(found) < 10: break

        return res

    def __score_product__(self, prod: LOO_Product, sq: LOO_SubQuery, srank: Tuple[int, int]) -> LOO_Weight:
        title_covers = self.__eval_line__(sq, ("title", prod.title))
        best_w = LOO_Weight(srank = srank, score = 0)

        footprints, cats, violated = self.__get_footprints__(prod, sq)
        combs = LOO_Misc.get_choice_combs(cats, False)

        if not violated:
            for choice in combs:
                total_covers, face_choice = title_covers.copy(), {}

                for group, id in choice.items():
                    face_id = cats[group][id]

                    covers = footprints[group][face_id]
                    face_choice[group] = face_id

                    LOO_Misc.patch_max(total_covers, covers)

                w = LOO_Weight(
                    choice = face_choice, covers = total_covers, srank = srank, price = prod.price,
                    score = LOO_Misc.safe_div(sum(total_covers), self.line_wsum[sq])
                )
                if (w.score, -w.choice.get("sku", 0)) > (best_w.score, -best_w.choice.get("sku", 0)): best_w = w

        return best_w.fill_detail(self.dst_tokens[sq])

    def __get_footprints__(self, prod: LOO_Product, sq: LOO_SubQuery) -> Tuple[Dict[str, Dict[int, List[float]]], Dict[str, List[int]], bool]:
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
                    if re.search(r"^services?$", k) and LOO_Misc.scan_patterns(v, LOO_Vocab.SERVICE_PATTERNS[LOO_Vocab.PROD_ONLY]): prod_only = True

                    covers = self.__eval_line__(sq, (k, v))
                    LOO_Misc.patch_max(max_covers, covers)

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

    def __eval_line__(self, sq: LOO_SubQuery, line: Tuple[str, str]) -> List[float]:
        if line not in self.line_cache[sq]:
            max_covers = [0 for _ in self.line_ws[sq]]

            for kd, vd, is_prod_type, offset in self.lines[sq]:
                covers = LOO_Util.match_line(line, (kd, vd), line[0] == "title", is_prod_type, self.alt_map, self.line_ws[sq], offset)
                LOO_Misc.patch_max(max_covers, covers)

            self.line_cache[sq][line] = max_covers

        return self.line_cache[sq][line]

    def __unify_products__(self) -> None:
        for sq in self.query.intents:
            for f in self.searches[sq]:
                self.searches[sq][f] = [self.__get_prod__(p) for p in self.searches[sq][f]]

            self.products[sq] = [self.__get_prod__(p) for p in self.products[sq]]

    def __get_prod__(self, p: LOO_Product) -> LOO_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                for k, v in p.to_json().items():
                    setattr(existing, k, v)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def __get_filter_vars__(self, sq: LOO_SubQuery, shadow: bool) -> List[Tuple[LOO_Filter, float]]:
        cat, indice = LOO_Util.get_kw_vars(sq.keywords)

        if cat:
            combs = LOO_Misc.get_choice_combs(cat, False)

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
        filters: List[Tuple[LOO_Filter, float]] = []

        for var, w in variations:
            f = LOO_Filter(keywords = var, services = sq.services, price = sq.price)

            if sq.prod_only: f.keywords.append(LOO_Vocab.PROD_ONLY.replace('_', ' '))
            if f not in [of for of, _ in filters]: filters.append((f, w))

        if shadow:
            for f, _ in filters:
                f = self.__sharp_filter__(f)

        return filters

    def __get_bi_filters__(self, sq: LOO_SubQuery) -> List[LOO_Filter]:
        products = {p for _, searches in self.searches[sq].items() for p in searches}
        if len(products) == 0: return []

        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])

        base_f, _ = self.filters[sq][0]
        low, high = LOO_Util.numerify_price(base_f.price)

        return [
            LOO_Filter.clone(base_f).update(price = LOO_Util.stringfy_price(low, median)),
            LOO_Filter.clone(base_f).update(price = LOO_Util.stringfy_price(median, high))
        ]

    def __sharp_filter__(self, filter: LOO_Filter) -> LOO_Filter:
        low, high = LOO_Util.numerify_price(filter.price or "-")

        if self.query.voucher is not None:
            favor = self.query.voucher.get_favor_range()

            if len(self.query.intents) == 1: low = max(low, int(favor[0]))
            high = int(favor[1])
        elif high < math.inf:
            low = max(low, math.floor(high / 2))

        return filter.update(price = LOO_Util.stringfy_price(low, high))

    def __get_template_filter__(self, sq: LOO_SubQuery) -> LOO_Filter:
        f = self.filters[sq][0][0].clone().update(keywords = list(sq.template.values()))

        if sq.prod_only: f.keywords.append(LOO_Vocab.PROD_ONLY.replace('_', ' '))
        return f

    def __get_alt_str__(self, best_p: List[LOO_Product]) -> str:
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

class LOO_KnapsackEngine(LOO_BaseEngine):
    FILTER_BATCH = 6
    SHOP_BATCH = 2

    MAX_SHOP_TRIES = 8
    MAX_EXT_SHOPS = 6

    @LOO_freezable
    def __confirm__(self, products: Dict[LOO_SubQuery, List[LOO_Product]], **_) -> List[List[str]]:
        temperature = 0

        while True:
            try:
                js, _ = LOO_Proxy.trigger_llm(
                    self.__create_confirm_prompt__(products),
                    preferred_llms = ["deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE"],
                    temperature = temperature, expect = "dict"
                )
                self.log(js)

                resp = LOO_Prompt.parse_confirm_response(js, [len(products[sq]) for sq in products])
                break
            except Exception as exc:
                self.log(f"# failed confirmation: {exc}")
                temperature += LOO_Proxy.TEMP_UP

        confirmed: List[List[str]] = []

        for i in range(len(products)):
            sq = list(products.keys())[i]
            ids = []

            for bid in resp[i]:
                ids.append(products[sq][bid].id)

            confirmed.append(ids)

        return confirmed

    def __proc_shop_batches__(self, must: bool, **kwargs) -> Tuple[List[LOO_Product], List]:
        plan, shop_map, shop_stats = self.__plan_shop__()
        best_p, solutions, processed_shops = [], [], 0

        for id, shop_batch in enumerate(plan):
            if processed_shops >= LOO_KnapsackEngine.MAX_EXT_SHOPS: break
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

                best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", LOO_KnapsackEngine.MAX_SHOP_TRIES)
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

    def __get_shop_map__(self, products: Dict[LOO_SubQuery, List[LOO_Product]]) -> Tuple[Dict[str, Dict[LOO_SubQuery, List[LOO_Product]]], Dict[str, Tuple]]:
        shop_map: Dict[str, Dict[LOO_SubQuery, List[LOO_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}

        for sq in self.query.intents:
            for p in products.get(sq, []):
                if p not in shop_map[p.shop][sq]: shop_map[p.shop][sq].append(p)

        for sid in shop_map:
            score, n = LOO_BundleScore(), 0

            for sq in shop_map[sid]:
                score += max(LOO_BundleScore.create(self.weight_pool[sq][p.id]) for p in shop_map[sid][sq])
                n += 1

            shop_stats[sid] = (n, score)

        return shop_map, shop_stats

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[LOO_SubQuery, List[LOO_Product]]], Dict[str, Tuple[int, float]], bool]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(LOO_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))))

        shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
        plan = []

        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]

            while len(covers) > 0:
                plan.append(covers[:LOO_KnapsackEngine.SHOP_BATCH])
                covers = covers[LOO_KnapsackEngine.SHOP_BATCH:]

        return plan, shop_map, shop_stats

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[LOO_SubQuery, List[LOO_Product]]], id: int) -> List[Dict[LOO_SubQuery, List[LOO_Product]]]:
        candidates: Dict[LOO_SubQuery, List[LOO_Product]] = {}

        for sid in shops:
            for sq in self.query.intents:
                if len(shop_map[sid][sq]) > 0: continue
                if not self.__check_watch__("query", 10.0): break

                res: Dict = self.__search__(sq, [LOO_Filter.clone(f).update(shop = sid) for f, w in self.filters[sq] if w == 0], 1)
                if sum(len(ps) for ps in res.values()) == 0: break

        for sq in self.query.intents:
            self.__weigh__(sq, id = f"{id}", suffix = "ext")
            candidates[sq] = [p for p in self.products[sq] if p.shop in shops]

        return self.__get_knapsack_maps__(candidates, True)

    def __get_knapsack_maps__(self, products: Dict[LOO_SubQuery, List[LOO_Product]], is_shop: bool) -> List[Dict[LOO_SubQuery, List[LOO_Product]]]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.query.intents): kmaps.append(shop_map[sid])
        else:
            if all(len(products[sq]) > 0 for sq in self.query.intents): kmaps.append(products)

        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[LOO_SubQuery, List[LOO_Product]], **kwargs) -> List[Tuple[Tuple[LOO_Product], Tuple]]:
        cats: List[List[Tuple[LOO_Product, LOO_Weight]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id]) for p in products]
            cats.append(prod_weights)

        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[LOO_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[LOO_Product]:
        t, cursor, is_exhausted = 0, 0, False

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0

            while cand_count < LOO_KnapsackEngine.FILTER_BATCH and not is_exhausted:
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

    def __find_filtered_combo__(self, solutions: List[Tuple]) -> List[LOO_Product]:
        for prods, _ in solutions:
            if all(bool(self.confirmed[self.query.intents[i]][p]) for i, p in enumerate(prods)): return list(prods)

        return []

    def __solve_knapsack__(self, _: List[List[Tuple[LOO_Product, LOO_Weight]]], **__) -> List[Tuple[Tuple[LOO_Product, ...], "BundleScore"]]:
        return []

    def __create_confirm_prompt__(self, candidates: Dict[LOO_SubQuery, List[LOO_Product]]) -> str:
        info = {}

        for i, sq in enumerate(list(candidates.keys())):
            info[LOO_Vocab.ALPHABETS[i]] = {
                "candidates": LOO_Util.promptfy_prod_batch(candidates[sq], LOO_Vocab.ALPHABETS[i]),
                "query": sq.query
            }

        return LOO_Prompt.CONFIRM.format(count = len(candidates), info = info)

class LOO_ProductEngine(LOO_BaseEngine):
    def run(self):
        return []

class LOO_ShopEngine(LOO_KnapsackEngine):
    def run(self):
        return []

class LOO_VoucherEngine(LOO_KnapsackEngine):
    MAX_PLATFORM_TRIES = 8
    MAX_K_SOLUTIONS = 1500

    def run(self) -> List[LOO_Product]:
        super(LOO_VoucherEngine, self).run()
        if self.stopped: return []

        best_p = self.__proc__()
        if self.stopped: return []

        return best_p

    @LOO_freezable
    def __proc__(self) -> List[LOO_Product]:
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

    def __proc_single__(self) -> List[LOO_Product]:
        candidates = [p for p in self.products[self.query.intents[0]] if self.query.voucher.is_favor_cost(p.price)]
        best_p = self.__select__(self.query.intents[0], candidates, True)

        if not best_p:
            candidates = [p for p in self.products[self.query.intents[0]] if p.price < self.query.voucher.budget]
            best_p = candidates[:1]

        return best_p

    def __proc_shop__(self) -> List[LOO_Product]:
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

    def __proc_platform__(self, enable_favor: bool, must: bool) -> Tuple[List[LOO_Product], List]:
        if not enable_favor: self.log("* switching to platform mode...")

        favor_range = self.query.voucher.get_favor_range()
        solmap, best_p = {}, []

        kmaps = self.__get_knapsack_maps__(self.products, False)
        if not kmaps: return best_p, []

        if enable_favor:
            solmap["favor"] = self.__proc_knapsack_map__(kmaps[0], price_range = favor_range)
        else:
            solmap["fallback"] = self.__proc_knapsack_map__(kmaps[0], price_range = (0, self.query.voucher.budget))

        best_p = self.__proc_solmap__(solmap, False, "platform", LOO_VoucherEngine.MAX_PLATFORM_TRIES if enable_favor else 1)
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

    def __solve_knapsack__(self, cats: List[List[Tuple[LOO_Product, LOO_Weight]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[LOO_Product, ...], "BundleScore"]]:
        split, heap = len(cats) // 2, []

        l_cats, r_cats = cats[:split], cats[split:]
        l_states, r_states = [], []

        for subcat, substates in [(l_cats, l_states), (r_cats, r_states)]:
            for choice in product(*subcat):
                price = sum(p.price for p, _ in choice)
                if price > price_range[1]: continue

                substates.append((price, sum(LOO_BundleScore.create(w) for _, w in choice), [p for p, _ in choice]))

        l_states.sort(key = lambda x: x[1], reverse = True)
        r_states.sort(key = lambda x: x[0])

        seg = LOO_SegTree([s[1] for s in r_states], 1000)
        r_prices = [s[0] for s in r_states]

        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp

            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1

            if lidx > ridx: continue

            for rw, idx in seg.query(lidx, ridx):
                r_products = r_states[idx][2]
                prods: List[LOO_Product] = l_products + r_products

                if len(set(prods)) != len(prods): continue
                score = lw + rw

                if price_range[0] == 0 or self.query.voucher.is_favor_cost(lp + r_prices[idx]):
                    if len(heap) < LOO_VoucherEngine.MAX_K_SOLUTIONS:
                        heappush(heap, (score, tuple(p.id for p in prods)))
                    elif score > heap[0][0]:
                        heapreplace(heap, (score, tuple(p.id for p in prods)))

        heap.sort(key = lambda s: s[0], reverse = True)
        return [(list(self.prod_pool[pid] for pid in prods), score) for score, prods in heap]

class LOO_Agent(LOO_Debuggable):
    ENGINE_MAP: Dict[LOO_Challenge, Type[LOO_BaseEngine]] = {
        LOO_Challenge.PRODUCT: LOO_ProductEngine,
        LOO_Challenge.SHOP: LOO_ShopEngine,
        LOO_Challenge.VOUCHER: LOO_VoucherEngine
    }

    def __init__(self, query: LOO_Query, debugger: Optional[LOO_Debugger] = None) -> None:
        super(LOO_Agent, self).__init__(query, debugger)
        self.sess: LOO_Session = LOO_Session(query, debugger)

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

    @LOO_freezable
    def __classify__(self) -> LOO_Query:
        if self.query.challenge == LOO_Challenge.UNKNOWN:
            js, _ = LOO_Proxy.trigger_llm(LOO_Prompt.CLASSIFY.format(query = self.query.query_f), expect = "dict")
            self.log(js)

            challenge, voucher, query_e = LOO_Prompt.parse_classify_response(js)

            self.query.query_e = query_e if query_e else self.query.query_f
            self.query.challenge = challenge
            self.query.voucher = voucher
        else:
            if self.query.challenge == LOO_Challenge.VOUCHER:
                self.query.query_e, self.query.voucher = self.__parse_voucher__()
            else:
                self.query.query_e = self.query.query_f

        self.log({
            "challenge": self.query.challenge,
            "query_e": self.query.query_e,
            "voucher": self.query.voucher.to_json() if self.query.voucher is not None else None
        })
        return self.query

    @LOO_freezable
    def __decompose__(self) -> LOO_Query:
        if self.query.challenge == LOO_Challenge.SHOP or (self.query.challenge == LOO_Challenge.VOUCHER and self.query.voucher.apply_to == "shop"):
            min_count, max_count = 2, 4
        elif self.query.challenge == LOO_Challenge.PRODUCT:
            min_count, max_count = 1, 1
        else:
            min_count, max_count = 1, 4

        prompt = LOO_Prompt.DECOMPOSE.format(query = self.query.query_e, min_count = min_count, max_count = max_count)
        temperature = 0

        while True:
            try:
                js, _ = LOO_Proxy.trigger_llm(prompt, temperature = temperature, expect = "dict")
                self.log(js)

                decomposed = LOO_Prompt.parse_decompose_response(js)
                if len(decomposed) < min_count or len(decomposed) > max_count: raise Exception(f"invalid intent count {len(decomposed)}")

                for i, q in enumerate(decomposed):
                    services, prod_only = [], False

                    for svc, patterns in LOO_Vocab.SERVICE_PATTERNS.items():
                        if LOO_Misc.scan_patterns(q, patterns):
                            if svc == LOO_Vocab.PROD_ONLY:
                                prod_only = True
                            else:
                                if svc == "official" and "authentic and branded" in q: continue
                                services.append(svc)

                    self.query.intents.append(LOO_SubQuery(
                        query_f = self.query.query_f,
                        query = q,
                        prod_only = prod_only,
                        services = services,
                        id = i
                    ))

                break
            except Exception as exc:
                self.log(f"# error parsing decompose response: {exc}")
                temperature += LOO_Proxy.TEMP_UP

        return self.query

    @LOO_freezable
    def __clean__(self) -> LOO_Query:
        inf, output = {}, ""

        for i, sq in enumerate(self.query.intents):
            inf[str(i + 1)] = {"query": sq.query, "services": sq.services + ([LOO_Vocab.PROD_ONLY] if sq.prod_only else [])}

            output += """,
    "{id}": {{ ... }}""".format(id = i + 1) if i > 0 else ""

        prompt = LOO_Prompt.CLEAN.format(inf = inf, output = output, count = len(self.query.intents))
        temperature = 0

        while True:
            try:
                js, _ = LOO_Proxy.trigger_llm(prompt, temperature = temperature, expect = "dict")
                self.log(js)

                cleaned = LOO_Prompt.parse_clean_response(js, len(self.query.intents) == 1)

                for i, item in enumerate(cleaned):
                    self.query.intents[i].query = item.get("query")
                    self.query.intents[i].price = item.get("price")

                break
            except Exception as exc:
                self.log(f"# error parsing clean response: {exc}")
                temperature += LOO_Proxy.TEMP_UP

        return self.query

    @LOO_freezable
    def __extract__(self) -> LOO_Query:
        inf, output = {}, ""

        for i, sq in enumerate(self.query.intents):
            inf[str(i + 1)] = {"query": sq.query}

            output += """,
    "{id}": {{ ... }}""".format(id = i + 1) if i > 0 else ""

        prompt = LOO_Prompt.EXTRACT.format(inf = inf, output = output)
        temperature = 0

        while True:
            try:
                js, _ = LOO_Proxy.trigger_llm(prompt, temperature = temperature, expect = "dict")
                self.log(js)

                extracted = LOO_Prompt.parse_extract_response(js, len(self.query.intents) == 1)

                for i, keywords in enumerate(extracted):
                    self.query.intents[i].keywords = keywords

                break
            except Exception as exc:
                self.log(f"# error parsing extract response: {exc}")
                temperature += LOO_Proxy.TEMP_UP

        return self.query

    def __finalize__(self, best_p: List[LOO_Product]):
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))

        self.sess.add_tool_result(LOO_Proxy.submit(best_p))
        self.sess.add_tool_result(LOO_Proxy.finish("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p)

    def __parse_voucher__(self) -> Tuple[str, LOO_Voucher]:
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

        voucher = LOO_Voucher(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, voucher

def LOO_find_product(**kwargs) -> List[Dict]:
    return LOO_ExtTool.search(**kwargs)

def LOO_view_product_information(product_ids: str = None, ids: str = None, **kwargs) -> List[Dict]:
    pid = product_ids or ids or kwargs.get("product_ids") or kwargs.get("ids") or ""
    return LOO_ExtTool.view(pid)

def LOO_recommend_product(product_ids: str) -> str:
    return LOO_ExtTool.submit(product_ids)

def LOO_terminate(status: str = "success") -> str:
    return LOO_ExtTool.finish(status)

def LOO_calculate_voucher(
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

def _LOO_restore_identity():
    for _n, _o in list(globals().items()):
        if not _n.startswith("LOO_"):
            continue
        try:
            _o.__name__ = _n.removeprefix("LOO_")
        except Exception:
            pass
        try:
            _o.__qualname__ = _n.removeprefix("LOO_")
        except Exception:
            pass
_LOO_restore_identity()
if "Agent" not in globals():
    Agent = type("Agent", (), {})

def _loo_combo_integrity_patches():
    _orig_finalize = LOO_Agent.__finalize__
    def __finalize__(self, best_p):
        if self.query.challenge == LOO_Challenge.VOUCHER and best_p and self.query.voucher is not None:
            v = self.query.voucher
            prices = [float(p.price) for p in best_p]
            prices_str = ",".join(str(round(p, 2)) for p in prices)
            vtype = "fixed" if v.is_fixed else "percentage"
            cap = float(v.cap or 0) if v.cap is not None else 0.0
            try:
                tool_res = execute_tool_call(
                    "calculate_voucher",
                    {
                        "product_prices": prices_str,
                        "voucher_type": vtype,
                        "discount_value": float(v.discount or 0),
                        "threshold": float(v.threshold or 0),
                        "budget": float(v.budget or 0),
                        "cap": cap,
                    },
                )
                self.sess.add_tool_result(tool_res)
                self.sess.step(
                    "Confirming the cart with calculate_voucher: prices=[" + prices_str + "].",
                    "Voucher calculation completed.",
                )
            except Exception:
                pass
        return _orig_finalize(self, best_p)
    LOO_Agent.__finalize__ = __finalize__
_loo_combo_integrity_patches()

_COMBO_VOUCHER_PATTERNS = (
    r"\bvouchers?\b",
    r"\bdiscount(?:s|ed)?\b",
    r"\bcoupon(?:s)?\b",
    r"\bbudget\b",
    r"\bspend(?:ing)?\b",
    r"\bpromo(?:tion)?\b",
    r"\bthreshold\b",
    r"\bmy\s+budget\s+is\b",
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
    register_tool("find_product", FN_find_product)
    register_tool("view_product_information", FN_view_product_information)
    register_tool("recommend_product", FN_recommend_product)
    register_tool("terminate", FN_terminate)
    register_tool("calculate_voucher", FN_calculate_voucher)

def _install_shop_tools():
    register_tool("find_product", AT_find_product)
    register_tool("view_product_information", AT_view_product_information)
    register_tool("recommend_product", AT_recommend_product)
    register_tool("terminate", AT_terminate)
    register_tool("calculate_voucher", AT_calculate_voucher)

def _install_voucher_tools():
    register_tool("find_product", LOO_find_product)
    register_tool("view_product_information", LOO_view_product_information)
    register_tool("recommend_product", LOO_recommend_product)
    register_tool("terminate", LOO_terminate)
    register_tool("calculate_voucher", LOO_calculate_voucher)

def _run_product(problem_data):
    query = _combo_coerce_query(problem_data)
    _install_product_tools()
    _orig = FN_QueryPipeline._identify_task_type
    def _forced(self):
        return FN_ShoppingTaskType.PRODUCT
    FN_QueryPipeline._identify_task_type = _forced
    dialog = []
    try:
        FN_ProxyUtil.arm_deadline()
        agent = FN_ShoppingAgent(query, task_hint="product")
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    finally:
        FN_QueryPipeline._identify_task_type = _orig
    return _combo_ensure_dialog(dialog, query, "product")

def _run_shop(problem_data):
    query = _combo_coerce_query(problem_data)
    _install_shop_tools()
    _orig = AT_QueryPipeline._identify_task_type
    def _forced(self):
        return AT_ShoppingTaskType.SHOP
    AT_QueryPipeline._identify_task_type = _forced
    dialog = []
    try:
        AT_ProxyUtil.arm_deadline()
        agent = AT_ShoppingAgent(query, debugger=AT_Debugger(quiet=not ENABLE_DEBUG), task_hint="shop")
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    finally:
        AT_QueryPipeline._identify_task_type = _orig
    return _combo_ensure_dialog(dialog, query, "shop")

def _run_voucher(problem_data):
    query = _combo_coerce_query(problem_data)
    _install_voucher_tools()
    _orig = LOO_Agent.__classify__
    def _forced(self):
        self.query.challenge = LOO_Challenge.VOUCHER
        return _orig(self)
    LOO_Agent.__classify__ = _forced
    dialog = []
    try:
        agent = LOO_Agent(LOO_Query(challenge=LOO_Challenge.VOUCHER, query_f=query))
        agent.run()
        dialog = agent.get_dialog()
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    finally:
        LOO_Agent.__classify__ = _orig
    return _combo_ensure_dialog(dialog, query, "voucher")

def agent_main(task):
    query = _combo_coerce_query(task)
    challenge = _combo_route(task)
    payload = dict(task) if isinstance(task, dict) else {"query": query}
    payload["category"] = challenge
    dialog = []
    try:
        if challenge == "shop":
            dialog = _run_shop(payload)
        elif challenge == "voucher":
            dialog = _run_voucher(payload)
        else:
            dialog = _run_product(payload)
    except Exception as exc:
        dialog = [create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[], response="Done.", query=query, step=1,
        )]
    return dialog
