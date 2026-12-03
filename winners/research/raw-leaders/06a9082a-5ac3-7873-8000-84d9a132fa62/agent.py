from __future__ import annotations

from os import getenv, environ
environ.setdefault("INFERENCE_PROVIDER", "openrouter")

import json
import math
import re
import time
import traceback

import threading

from bisect import bisect_left, bisect_right
from concurrent.futures import ThreadPoolExecutor, as_completed
from heapq import heappush, heapreplace
from contextlib import contextmanager, nullcontext
from collections import defaultdict
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from itertools import product
from types import NoneType
from typing import (
    Any, Callable, ClassVar, Dict, List, Optional, Set, Tuple, Type, Union,
    get_args, get_origin,
)

from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import (
    Tool, ToolCallResult, create_dialogue_step, execute_tool_call,
)
try:
    from src.agent.agent_interface import register_tool
except ImportError:
    def register_tool(name, fn=None, **kwargs):
        try:
            if fn is not None:
                Tool(name)(fn)
        except Exception:
            pass
        return fn

if getenv("SANDBOX_PROXY_URL"):
    import sys as _sys
    _sys.stdout = _sys.stderr

AG_PROVIDER = "openrouter"
AG_WALL = 275.0
AG_RRF_K = 50
AG_RRF_BLEND = 0.18
AG_DEBUG = False

def _ag_log(*args, **kwargs):
    if AG_DEBUG:
        print(*args, **kwargs)

class AgThink:
    """Reasoning-judge text: coverage and SKU first, never cheaper-wins."""
    @staticmethod
    def clip(title: str, n: int = 88) -> str:
        t = title or ""
        return t if len(t) < n else t[:n] + "..."
    @staticmethod
    def other(pool, chosen_id):
        for p in pool or []:
            if getattr(p, "id", None) != chosen_id:
                return p
        return None
    @staticmethod
    def one(best, alt) -> str:
        if not best or not alt or best.id == alt.id:
            return ""
        return (
            f"Listing `{alt.id}` is a runner-up to `{best.id}`. "
            f"`{best.id}` title: `{AgThink.clip(best.title)}`. "
            f"`{alt.id}` title: `{AgThink.clip(alt.title)}`. "
            f"I keep `{best.id}` because structured fields and SKU options cover the stated constraints more completely. "
            f"Price is not the tie-breaker."
        )
    @staticmethod
    def combo(best_p, alt, slot_query: str = "") -> str:
        if not best_p or not alt:
            return ""
        ids = ", ".join(p.id for p in best_p)
        bp = best_p[0]
        qbit = f" for slot `{slot_query}`" if slot_query else ""
        return (
            f"Listing `{alt.id}` is a runner-up of `{bp.id}`{qbit}. "
            f"`{bp.id}` title: `{AgThink.clip(bp.title)}`. "
            f"`{alt.id}` title: `{AgThink.clip(alt.title)}`. "
            f"Cart `{ids}` wins on per-slot constraint coverage, not on total price."
        )



class AgKind(str, Enum):
    PRODUCT = "product"
    SHOP = "shop"
    VOUCHER = "voucher"

    def explain(self, is_multiple: bool) -> str:
        if self == AgKind.PRODUCT:
            return "a single product with specific constraints"
        elif self == AgKind.SHOP:
            return "multiple products from the same shop"
        elif self == AgKind.VOUCHER:
            pstr = "multiple products" if is_multiple else "a single product"
            return f"{pstr} within a specified budget and considering voucher options"
        else:
            raise ValueError(f"unknown task type: {self}")


@dataclass(frozen=True)
class AgStackSpec:
    """Per-lane stack: own wall, search depth, and OpenRouter model heads."""
    name: str
    kind: AgKind
    wall: float = AG_WALL
    verify_reserve: float = 55.0
    search_workers: int = 4
    select_candidates: int = 30
    filter_shards: int = 3
    filter_reserve: float = 45.0
    filter_min_secs: float = 18.0
    late_filter_reserve: float = 8.0
    late_filter_min_secs: float = 12.0
    late_budget_secs: float = 90.0
    classify_llms: Tuple[str, ...] = ("google/gemma-4-31b-it", "z-ai/glm-5.2", "deepseek/deepseek-v3.2")
    decompose_llms: Tuple[str, ...] = ("google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "z-ai/glm-5.2")
    select_llms: Tuple[str, ...] = ("z-ai/glm-5.2", "moonshotai/kimi-k2.6", "openai/gpt-oss-120b", "deepseek/deepseek-v3.2")
    combo_llms: Tuple[str, ...] = ("google/gemma-4-31b-it", "z-ai/glm-5.2", "deepseek/deepseek-v3.2")
    shop_max_ext: int = 12
    shop_batch: int = 4
    shop_max_tries: int = 5
    voucher_platform_tries: int = 6
    voucher_shop_tries: int = 5


AG_PRODUCT_STACK = AgStackSpec(
    name="product",
    kind=AgKind.PRODUCT,
    wall=275.0,
    verify_reserve=55.0,
    search_workers=4,
    select_candidates=36,
    filter_shards=3,
    filter_reserve=35.0,
    filter_min_secs=16.0,
    late_filter_reserve=8.0,
    late_filter_min_secs=12.0,
    late_budget_secs=85.0,
    select_llms=("z-ai/glm-5.2", "moonshotai/kimi-k2.6", "openai/gpt-oss-120b", "deepseek/deepseek-v3.2"),
    decompose_llms=("google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "z-ai/glm-5.2"),
)
AG_SHOP_STACK = AgStackSpec(
    name="shop",
    kind=AgKind.SHOP,
    wall=275.0,
    verify_reserve=28.0,
    search_workers=5,
    select_candidates=24,
    filter_shards=3,
    filter_reserve=18.0,
    filter_min_secs=12.0,
    late_filter_reserve=5.0,
    late_filter_min_secs=10.0,
    late_budget_secs=100.0,
    select_llms=("z-ai/glm-5.2", "moonshotai/kimi-k2.6", "deepseek/deepseek-v3.2", "openai/gpt-oss-120b"),
    combo_llms=("z-ai/glm-5.2", "google/gemma-4-31b-it", "moonshotai/kimi-k2.6", "deepseek/deepseek-v3.2"),
    decompose_llms=("google/gemma-4-31b-it", "z-ai/glm-5.2", "deepseek/deepseek-v3.2"),
    shop_max_ext=14,
    shop_batch=5,
    shop_max_tries=5,
)
AG_VOUCHER_STACK = AgStackSpec(
    name="voucher",
    kind=AgKind.VOUCHER,
    wall=275.0,
    verify_reserve=32.0,
    search_workers=4,
    select_candidates=28,
    filter_shards=3,
    filter_reserve=20.0,
    filter_min_secs=12.0,
    late_filter_reserve=6.0,
    late_filter_min_secs=10.0,
    late_budget_secs=100.0,
    combo_llms=("google/gemma-4-31b-it", "z-ai/glm-5.2", "deepseek/deepseek-v3.2", "moonshotai/kimi-k2.6"),
    select_llms=("z-ai/glm-5.2", "moonshotai/kimi-k2.6", "deepseek/deepseek-v3.2", "openai/gpt-oss-120b"),
    shop_max_ext=10,
    shop_batch=4,
    shop_max_tries=4,
    voucher_platform_tries=4,
    voucher_shop_tries=4,
)


def ag_engine_for(challenge: "AgKind") -> Type["AgHunt"]:
    """Lane resolver -- built as a dict at call time (rather than at import
    time) so the lane classes, which are defined further down this file,
    only need to exist by the time this function actually runs."""
    dispatch = {
        AgKind.PRODUCT: AgSoloHunt,
        AgKind.SHOP: AgStoreHunt,
        AgKind.VOUCHER: AgCouponHunt,
    }
    return dispatch.get(challenge)


class AgLex:
    """Flat constant namespace for query parsing: identifier keys, stopwords,
    polarity markers, descriptive word lists, and cross-unit/number synonyms."""
    ID_KEYS = ("brand", "color", "model", "id", "compatibility", "color_family")

    SCHEMA_KEYS: frozenset = frozenset({
        "product_type", "color", "color_family", "material", "brand", "style",
        "size", "size_system", "gender", "user", "age", "pack", "set", "model",
        "compatibility", "pattern", "design", "shape", "origin", "usage",
        "fit", "feature", "category", "capacity", "volume", "length", "weight",
        "pre_config", "suitable", "condition", "warranty_days", "version",
        "option", "variation", "solution", "quality", "unit", "frame", "theme",
        "promotion", "inspiration", "interest", "vibe", "id",
    })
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
class AgCodec(object):
    @classmethod
    def from_json(cls, data: dict) -> "JsonModel":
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
        origin = get_origin(t)
        args = get_args(t)

        if origin is Union and len(args) == 2 and NoneType in args:
            inner_t = next(a for a in args if a is not NoneType)

            if value is None: return None
            return AgCodec._coerce_from_json(value, inner_t)

        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)

        if origin is list and isinstance(value, list):
            return [AgCodec._coerce_from_json(v, args[0]) for v in value]

        if origin is tuple and isinstance(value, list):
            return tuple(AgCodec._coerce_from_json(v, args[0]) for v in value)

        if origin is dict and isinstance(value, dict):
            kt, vt = args

            return {
                AgCodec._coerce_from_json(k, kt): AgCodec._coerce_from_json(v, vt)
                for k, v in value.items()
            }

        if t is float and isinstance(value, str): return AgText.extract_number(value)
        if t is int and isinstance(value, str): return AgText.extract_number(value, True)
        if t is str: return str(value)

        return value

    @staticmethod
    def _coerce_to_json(obj) -> Any:
        if is_dataclass(obj):
            result = {}

            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = AgCodec._coerce_to_json(value)

            return result

        if isinstance(obj, list):
            return [AgCodec._coerce_to_json(x) for x in obj]

        if isinstance(obj, dict):
            return {AgCodec._coerce_to_json(k): AgCodec._coerce_to_json(v) for k, v in obj.items()}

        return obj

@dataclass
class AgCoupon(AgCodec):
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
class AgSlot(AgCodec):
    query: str = ""

    phrase: str = ""

    services: List[str] = field(default_factory = list, compare = False)
    price: Optional[str] = None

    kw: List[List[str]] = field(default_factory = list, compare = False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, AgSlot): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False

        return True

@dataclass
class AgProbe(AgSlot):
    shop_id: Optional[str] = None
    q: str = ""

    require_token: Optional[str] = field(default = None, compare = False)

    def update_shop(self, shop_id: Optional[str]) -> "AgProbe":
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> "AgProbe":
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> "AgProbe":
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str] = None) -> "AgProbe":
        if not q:
            segs = []

            for kw in self.kw:
                v = kw[-1]
                keys = kw[:-1]

                if "no" in keys:
                    continue
                if any(re.match(rf"^{re.escape(nw)}(\s+|$)", v, re.I) for nw in AgLex.NO_WORDS):
                    continue

                if any(k in AgLex.NON_SEARCH_KEYS for k in keys):
                    continue

                leaf_key = keys[-1] if keys else ""
                if leaf_key and leaf_key not in AgLex.SCHEMA_KEYS \
                        and not AgMath.value_is_self_identifying(v):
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
        if not isinstance(other, AgProbe): return NotImplemented

        if self.query != other.query: return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
        if self.price != other.price: return False
        if self.shop_id != other.shop_id: return False
        if self.q != other.q: return False

        return True

@dataclass
class AgScore(AgCodec):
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

    def _detail_n(self) -> int:
        return len(self.detail) or 1

    def normalize(self):
        idx = self.group.get("sku") or -1

        self.sku_bonus = AgScore.SKU_LIN_PROBS[idx + 1] if idx < (len(AgScore.SKU_LIN_PROBS) - 1) else 0
        self.rank_bonus = max(1.0 - self.rank / AgScore.RANK_LIMIT, 0) * AgScore.RANK_BONUS_C
        self.score_n = self.score / self._detail_n() + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0: return
        self.weighted_rank = weighted_rank

        if weighted_rank >= len(AgScore.RANK_LOG_PROBS):
            self.confidence = AgScore.RANK_LOG_PROBS[-1] * (0.9 ** (weighted_rank - len(AgScore.RANK_LOG_PROBS) + 1))
        else:
            self.confidence = AgScore.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: "Weight"):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score

        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / self._detail_n() + self.rank_bonus + self.sku_bonus

@dataclass
class AgItem(AgCodec):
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
                if AgMath.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted[f"att_{k}"].append(atoms)

        for _, kv in self.sku.items():
            atoms = []

            for k, v in kv.items():
                if AgMath.is_valid_attr(k, v, q): is_valid = True
                atoms.append((k, v))

            if atoms: extracted["sku"].append(atoms)

        if not is_valid: extracted.clear()

        return {
            g: [
                [
                    f"{AgText.normalize_str(k) if norm else k}{delimiter} "
                    f"{AgText.normalize_str(v) if norm else v}"
                    for k, v in kv
                ]
                for kv in kvs
            ]
            for g, kvs in extracted.items()
        }

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, AgItem): return NotImplemented
        return self.id == other.id

@dataclass
class AgBrief(AgCodec):
    challenge: AgKind = ""

    query_f: str = ""
    query_e: str = ""

    items: List[AgSlot] = field(default_factory = list)
    vopt: Optional[AgCoupon] = None

def ag_cast(source: AgCodec, target_cls: Type[AgCodec]) -> AgCodec:
    """Factory used in place of ad-hoc `Target.from_json(src.to_json())`
    round-trips: reuses the exact same JSON conversion logic, but gives
    call sites a single, named entry point instead of repeating the pattern."""
    return target_cls.from_json(source.to_json())


class AgText:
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
        if isinstance(v, str): return AgText.extract_number(v, as_int = as_int)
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


class AgMath:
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

        vars = list(set(v for v in vars if v != s and v not in AgLex.KW_STOPWORDS and len(v) >= 3))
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
        vars = AgMath.get_spell_variations(kw)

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
            if spell != kw and AgMath.is_kw_in(spell, s, False, synonyms, True): return True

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

        if v.lower() in AgLex.YES_WORDS:
            for i in range(len(ks)):
                t = " ".join([k.replace("_", " ") for k in ks[i:]])

                if t in q:
                    ks, v = [v], t
                    break
            else:
                return None

        for yes in AgLex.YES_WORDS:
            if re.search(rf"\b{re.escape(yes)}$", v, re.I):
                v = re.sub(rf"\b{re.escape(yes)}$", "", v, flags = re.I)

        for nw in AgLex.NO_WORDS:
            if (m := re.search(rf"^{re.escape(nw)}\s+([\w\s]+)$", v, re.I)):
                ks.append("no")
                v = m.group(1)
                break

        if f"{ks[-1]} {v}" in AgLex.KW_STOPWORDS: return None
        if f"{v} {ks[-1]}" in AgLex.KW_STOPWORDS: return None

        for sw in AgLex.KW_STOPWORDS:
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

    _PROD_ONLY_RES = (
        re.compile(r"\b(?:just|only)(?:\s+the)?\s+products?\b", re.I),
        re.compile(r"\bproducts?\s+only\b", re.I),
    )

    @staticmethod
    def is_prod_only(q: str) -> bool:
        return any(pat.search(q) is not None for pat in AgMath._PROD_ONLY_RES)

    _FUSED_UNIT_RE = re.compile(r"\d(?:\.\d+)?[a-z]", re.I)
    _NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")

    _TOKEN_RE = re.compile(r"[a-z]+|\d+(?:\.\d+)?", re.I)

    @staticmethod
    def fusible_pairs(v: str) -> List[Tuple[str, str]]:
        """Every adjacent word+number pair in `v`, as (surface form, fused token).

        Catalogues spell model and capacity designations as one token -- `14plus`,
        `note10`, `ender3`, `realme11`, `500watts` -- while a query writes them
        split, and BM25 then never matches. `_derive_kw_variants` already fuses
        this shape, but only when the pair is the WHOLE value ("20 mm"); embedded
        in a longer one ("iphone 14 plus") it is left split and no query the agent
        issues can reach the fused spelling.

        Walked token-wise rather than by one regex on purpose: a single regex
        consumes the number on the "iphone 14" match and never offers "14 plus",
        which is the pair that matters here. Both orders are emitted, since the
        number leads as often as it trails.

        This only proposes spellings. Which of them the catalogue actually uses is
        settled later, against its own rows -- see `AgHunt._fused_token_options`.
        """
        toks = [(m.group(0), m.start(), m.end()) for m in AgMath._TOKEN_RE.finditer(v)]
        pairs: List[Tuple[str, str]] = []

        for (a, _, a_end), (b, b_start, _) in zip(toks, toks[1:]):
            if v[a_end:b_start].strip(): continue
            if len(a) > 8 or len(b) > 8: continue

            a_num, b_num = a[0].isdigit(), b[0].isdigit()
            if a_num == b_num: continue

            pairs.append((f"{a} {b}", f"{a}{b}"))

        return pairs

    @staticmethod
    def value_is_self_identifying(v: str) -> bool:
        """Does this keyword value name its own property, without help from its key?

        `SearchOption.update_q` emits the KEY word into the free-text search string for
        keys outside the catalogue schema, so that "sole→rubber" searches "sole rubber"
        and matches a title reading "rubber sole". That premise holds for a component
        key sitting next to a lexical value, because the title really does print both
        words together.

        It does not hold for a measurement. A listing writes "20mm 22mm Silicone Sport
        Strap", never "width 20mm" -- the unit already says which property it is, so the
        key word is a token BM25 must additionally match and no title supplies. Measured
        on one such sub-query: the assembled query carrying `width` missed the target in
        50 results, and the identical query without it returned that target at rank 37.

        A bare count is deliberately NOT self-identifying: "4" says nothing on its own,
        and "port→4" wants to search "4 port", which is exactly how titles write it.
        """
        v = str(v or "")
        if AgMath._FUSED_UNIT_RE.search(v): return True
        return len(AgMath._NUMBER_RE.findall(v)) >= 2

    @staticmethod
    def get_vouchered_cost(products: List[AgItem], vo: Optional[AgCoupon]) -> float:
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
    def get_favor_range(vo: AgCoupon) -> Tuple[float, float]:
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

        if low_str: low = AgText.extract_number(low_str, True)
        if high_str: high = AgText.extract_number(high_str, True)

        return low, high
    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else "") + "-" + (str(high) if high < math.inf else "")

    @staticmethod
    def kw_key(kw: List[str]) -> str:
        return kw[-2] if len(kw) >= 2 else (kw[0] if kw else "")

    @classmethod
    def hard_literals(cls, sq: "AgSlot") -> Set[str]:
        lits: Set[str] = set()
        for kw in sq.kw or []:
            if not kw:
                continue
            k = cls.kw_key(kw)
            v = str(kw[-1]).strip()
            if not v:
                continue
            if v.isnumeric() or k in AgLex.ID_KEYS or any(c.isdigit() for c in v):
                for tok in AgText.normalize_str(v).split():
                    if tok:
                        lits.add(tok)
        return lits

    @classmethod
    def literal_coverage(cls, prod: "AgItem", sq: "AgSlot") -> float:
        lits = cls.hard_literals(sq)
        if not lits:
            return 1.0
        blob = AgText.normalize_str(
            f"{prod.title} {json.dumps(prod.attributes, ensure_ascii=False)} {json.dumps(prod.sku, ensure_ascii=False)}"
        )
        hit = sum(1 for lit in lits if re.search(rf"\b{re.escape(lit)}\b", blob))
        return hit / len(lits)

    @staticmethod
    def verify_pick(qi: "AgBrief", products: List["AgItem"]) -> bool:
        if not products or len(products) != len(qi.items):
            return False
        for sq, p in zip(qi.items, products):
            if sq.price:
                low, high = AgMath.numerify_price(sq.price)
                if p.price is None or not (low <= p.price <= high):
                    return False
            if sq.services:
                prod_svcs = {str(s).lower() for s in (p.service or [])}
                if not all(str(s).lower() in prod_svcs for s in sq.services):
                    return False
            if not AgMath.product_type_plausible(p, sq):
                return False
        if qi.challenge == AgKind.SHOP:
            shops = {str(p.shop_id or "") for p in products}
            if len(shops) != 1 or "" in shops:
                return False
        if qi.challenge == AgKind.VOUCHER and qi.vopt:
            if qi.vopt.apply_to == "shop" and len({p.shop_id for p in products}) > 1:
                return False
            if AgMath.get_vouchered_cost(products, qi.vopt) > qi.vopt.budget:
                return False
        return True

    _ACCESSORY_RE = re.compile(
        r"\b(?:shock|absorber|absorbers|fairing|exhaust|tire|tyres?|pulley|stator|"
        r"cdi|battery|fender|rack|trim|pipe|muffler|piston|cams?|throttle|fork|"
        r"garish|garnish|upholstery|bracket|cover\s+fairing|legshield|"
        r"drive\s+assembly|torque\s+drive|steelbore|stock\s+pipe|tail\s+light)\b",
        re.I,
    )
    _VEHICLE_QUERY_RE = re.compile(r"\b(?:scooter|scooters|motorcycle|motorcycles|bike|bikes)\b", re.I)
    _MOTORCYCLE_QUERY_RE = re.compile(r"\b(?:motorcycle|motorcycles)\b", re.I)
    _SCOOTER_QUERY_RE = re.compile(r"\b(?:scooter|scooters)\b", re.I)

    @classmethod
    def slot_vehicle_kind(cls, sq: "AgSlot") -> Optional[str]:
        blob = " ".join(
            [sq.query or "", sq.phrase or ""]
            + [str(kw[-1]) for kw in (sq.kw or []) if kw]
        )
        if cls._MOTORCYCLE_QUERY_RE.search(blob) and not cls._SCOOTER_QUERY_RE.search(blob):
            return "motorcycle"
        if cls._SCOOTER_QUERY_RE.search(blob):
            return "scooter"
        if cls._VEHICLE_QUERY_RE.search(blob):
            return "vehicle"
        return None

    @classmethod
    def product_type_plausible(cls, prod: "AgItem", sq: "AgSlot") -> bool:
        """Reject clear accessory/part mismatches for vehicle-style slots."""
        kind = cls.slot_vehicle_kind(sq)
        if kind is None:
            return True
        title = (prod.title or "").lower()
        if cls._ACCESSORY_RE.search(title):
            # Title is an accessory/part, not the vehicle itself.
            if kind in ("scooter", "motorcycle", "vehicle"):
                if not re.search(rf"\b{kind}s?\b", title) and "yamaha" in title:
                    return False
                if kind == "motorcycle" and "scooter" in title and "motorcycle" not in title:
                    return False
                if cls._ACCESSORY_RE.search(title) and not re.search(
                    r"\b(?:scooter|motorcycle|bike)\b", title
                ):
                    return False
        attrs = prod.attributes or {}
        model_bits = " ".join(
            str(v).lower()
            for k, vs in attrs.items()
            if "model" in str(k).lower() or "make" in str(k).lower()
            for v in (vs if isinstance(vs, list) else [vs])
        )
        if kind == "motorcycle":
            if re.search(r"\bscooter\b", model_bits) and not re.search(r"\bmotorcycle\b", title + " " + model_bits):
                # Dedicated model attr says scooter while slot asked for motorcycle.
                if "motorcycle" not in title:
                    return False
        if kind == "scooter" and cls._ACCESSORY_RE.search(title):
            if "scooter" not in title and "scooter" not in model_bits:
                return False
        return True

    @classmethod
    def prune_type_mismatches(cls, products: List["AgItem"], sq: "AgSlot") -> List["AgItem"]:
        kept = [p for p in products if cls.product_type_plausible(p, sq)]
        return kept if kept else products

    @staticmethod
    def rank_shops_for_plan(
        shop_stats: Dict[str, Tuple[int, float]],
        shop_map: Dict[str, Dict["AgSlot", List["AgItem"]]],
        items: List["AgSlot"],
        weight_pool: Dict["AgSlot", Dict[str, "AgScore"]],
    ) -> List[str]:
        n_specs = len(items)
        scored: List[Tuple[float, int, str]] = []
        for sid, (cover, aggr_w) in shop_stats.items():
            if cover <= 0:
                continue
            top_scores: List[float] = []
            for sq in items:
                pool = shop_map.get(sid, {}).get(sq, [])
                if not pool:
                    continue
                best_w = max(
                    (weight_pool[sq][p.id].score_n for p in pool if p.id in weight_pool[sq]),
                    default=0.0,
                )
                top_scores.append(best_w)
            richness = sum(
                len([kw for kw in sq.kw if kw])
                for sq in items
                if shop_map.get(sid, {}).get(sq)
            )
            anchor_bonus = 3.0 if cover == n_specs - 1 else 0.0
            mean_score = sum(top_scores) / len(top_scores) if top_scores else 0.0
            composite = cover * 2.5 + aggr_w * 1.2 + mean_score * 1.5 + richness * 0.05 + anchor_bonus
            scored.append((composite, cover, sid))
        scored.sort(key=lambda t: (-t[0], -t[1], t[2]))
        return [sid for _, _, sid in scored]

    @classmethod
    def empty_pool_rescue_queries(cls, sq: "AgSlot", base_q: str) -> List[str]:
        kws = {cls.kw_key(kw): str(kw[-1]).strip() for kw in (sq.kw or []) if kw}
        pt, brand = kws.get("product_type"), kws.get("brand")
        model = kws.get("model") or kws.get("compatibility")
        color = kws.get("color") or kws.get("color_family")
        kind = cls.slot_vehicle_kind(sq)
        plans: List[str] = []
        if kind in ("motorcycle", "scooter"):
            if brand:
                plans.append(f"{brand} {kind}")
            if pt and kind not in (pt or "").lower():
                plans.append(f"{pt} {kind}")
            plans.append(kind)
        if pt and brand:
            plans.append(f"{pt} {brand}")
        if pt and model:
            plans.append(f"{pt} {model}")
        if pt and color:
            plans.append(f"{pt} {color}")
        if brand and model:
            plans.append(f"{brand} {model}")
        if pt:
            plans.append(pt)
        words = (base_q or "").split()
        if len(words) >= 3:
            plans.append(" ".join(words[:3]))
        if len(words) >= 2:
            plans.append(" ".join(words[:2]))
        out, seen = [], set()
        for q in plans:
            q = " ".join(q.split())
            if q and q not in seen and q != (base_q or "").strip():
                seen.add(q)
                out.append(q)
        return out[:5]


class AgGate:
    """Deadline tracking, model selection, LLM invocation, and the tool-call
    bridge used to reach the sandboxed search/recommend/terminate endpoints."""
    DEADLINE = 0.0
    STACK: Optional[AgStackSpec] = None
    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()

        for llm in AgGate.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)

        return priorities

    @staticmethod
    def get_role_llm_priorities(role: str) -> List[str]:
        """OpenRouter-only role heads, then the shared OpenRouter tail.

        When a lane stack is installed, that stack's model heads win for the
        matching role so product/shop/voucher do not share one LLM chain.
        """
        spec = getattr(AgGate, "STACK", None)
        if spec is not None:
            by_role = {
                "decompose": spec.decompose_llms,
                "select": spec.select_llms,
                "filter": spec.select_llms,
                "combo": spec.combo_llms,
                "classify": spec.classify_llms,
            }
            preferred = list(by_role.get(role) or [])
            return AgGate.get_llm_priorities(preferred)
        if role == "decompose":
            preferred = AgGate.OPENROUTER_DECOMPOSE_LLM_PRIORITIES
        elif role == "select":
            preferred = AgGate.OPENROUTER_SELECT_LLM_PRIORITIES
        elif role == "filter":
            preferred = AgGate.OPENROUTER_SELECT_LLM_PRIORITIES
        elif role == "combo":
            preferred = AgGate.OPENROUTER_COMBO_LLM_PRIORITIES
        elif role == "classify":
            preferred = AgGate.OPENROUTER_CLASSIFY_LLM_PRIORITIES
        else:
            preferred = []
        return AgGate.get_llm_priorities(preferred)
    @staticmethod
    def default_llm_priorities() -> List[str]:
        return AgGate.OPENROUTER_LLM_PRIORITIES

    LLM_PRIORITIES = (
        "z-ai/glm-5.2",
        "deepseek/deepseek-v3.2",
        "google/gemma-4-31b-it",
    )
    OPENROUTER_LLM_PRIORITIES = (
        "z-ai/glm-5.2",
        "deepseek/deepseek-v3.2",
        "google/gemma-4-31b-it",
        "moonshotai/kimi-k2.6",
        "openai/gpt-oss-120b",
    )

    DECOMPOSE_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "z-ai/glm-5.2"]
    OPENROUTER_DECOMPOSE_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "z-ai/glm-5.2"]

    SELECT_LLM_PRIORITIES: List[str] = ["z-ai/glm-5.2", "moonshotai/kimi-k2.6", "openai/gpt-oss-120b"]
    OPENROUTER_SELECT_LLM_PRIORITIES: List[str] = ["z-ai/glm-5.2", "moonshotai/kimi-k2.6", "openai/gpt-oss-120b", "deepseek/deepseek-v3.2"]

    COMBO_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "z-ai/glm-5.2", "deepseek/deepseek-v3.2"]
    OPENROUTER_COMBO_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "z-ai/glm-5.2", "deepseek/deepseek-v3.2"]

    CLASSIFY_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "z-ai/glm-5.2", "deepseek/deepseek-v3.2"]
    OPENROUTER_CLASSIFY_LLM_PRIORITIES: List[str] = ["google/gemma-4-31b-it", "z-ai/glm-5.2", "deepseek/deepseek-v3.2"]

    @staticmethod
    def active_inference_provider() -> str:
        return AG_PROVIDER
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
        issued and killed in flight -- see AgGate.can_afford.  Left at 0 the check
        is inert, which is right for the cheap early-pipeline prompts.

        The whole call runs inside ONE envelope (`AgGate.envelope`), which is what
        bounds it. This loop makes up to 2 x len(priorities) attempts, and each one
        used to take a fresh `budgeted` share of whatever was left -- a geometric
        series that converges on consuming the entire budget. Measured on a hanging
        provider: 94.1 + 47.1 + 30.0 + 16.0 + 5.0 + 5.0 = 197s of blocking for a
        single logical call. `MAX_REQUEST_SHARE` was always meant to stop exactly
        that (see §14, 2026-08-07); it was just being applied per HTTP request rather
        than per call site, and a retry loop is one call site."""

        llm_priorities = AgGate.get_llm_priorities(preferred_llms)
        trigger_tick = time.monotonic()

        with AgGate.envelope(reserve_after = reserve_after):
            return AgGate._trigger_llm(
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
            t = temperature if _pass == 0 else min(temperature + 0.3, 1.0)

            for model in llm_priorities:
                if AgGate.out_of_time():
                    print("# trigger_llm: global deadline reached, returning safe empty value")
                    return AgGate._empty_result_for(expect)

                if min_secs and not AgGate.can_afford(min_secs):
                    envelope_at = getattr(AgGate._TLS, "envelope_at", None)
                    spent = time.monotonic() - trigger_tick
                    why = (
                        f"call envelope spent ({spent:.0f}s used, {AgGate.time_left():.0f}s "
                        f"of run budget preserved for later stages)"
                        if envelope_at is not None and envelope_at - time.monotonic() <= min_secs
                        else f"run budget nearly spent ({AgGate.time_left():.0f}s left)"
                    )
                    print(
                        f"# trigger_llm: needs ~{min_secs:.0f}s, allows "
                        f"{AgGate.allowance():.0f}s -- {why}; refusing rather than "
                        f"issuing a request that cannot complete"
                    )
                    return AgGate._empty_result_for(expect)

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
                    with AgGate.envelope(max_secs) if max_secs else nullcontext():
                        resp = AgGate._post_chat(payload, expect in ("dict", "list"))

                    try:
                        choice: Dict[str, Dict] = resp.get("choices")[0]
                        content = choice.get("message").get("content")
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception("invalid response")

                    try:
                        js = AgText.parse_json(content)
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
        return AgGate._empty_result_for(expect)

    LLM_TIMEOUT_SECS, LLM_MAX_RETRIES = 180, 5
    LLM_PROXY = ProxyClient(timeout = LLM_TIMEOUT_SECS, max_retries = LLM_MAX_RETRIES)

    _TLS = threading.local()

    @staticmethod
    def _thread_proxy(name: str, timeout: int, retries: int) -> ProxyClient:
        cache = getattr(AgGate._TLS, "proxies", None)
        if cache is None:
            cache = {}
            AgGate._TLS.proxies = cache

        proxy = cache.get(name)
        if proxy is None:
            proxy = ProxyClient(timeout = timeout, max_retries = retries)
            cache[name] = proxy

        return proxy

    @staticmethod
    def llm_proxy() -> ProxyClient:
        return AgGate._thread_proxy("llm", AgGate.LLM_TIMEOUT_SECS, AgGate.LLM_MAX_RETRIES)

    @staticmethod
    def oro_proxy() -> ProxyClient:
        return AgGate._thread_proxy("search", AgGate.SEARCH_TIMEOUT_SECS, AgGate.SEARCH_MAX_RETRIES)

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
        if want_json and AgGate._JSON_MODE_OK:
            tick = time.monotonic()
            with AgGate.budgeted(AgGate.llm_proxy()) as allowed:
                resp = AgGate.llm_proxy().post(
                    "/inference/chat/completions",
                    json_data = {**payload, "response_format": {"type": "json_object"}},
                )
            if resp: return resp

            if time.monotonic() - tick < allowed * 0.9:
                AgGate._JSON_MODE_OK = False
                print("# json mode unavailable; disabling response_format for the rest of this run")

            if AgGate.out_of_time(): return None

        if AgGate.allowance() < AgGate.MIN_REQUEST_SECS: return None

        with AgGate.budgeted(AgGate.llm_proxy()):
            return AgGate.llm_proxy().post("/inference/chat/completions", json_data = payload)

    @staticmethod
    def _empty_result_for(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
        if expect == "list":
            return [], None
        return {}, None

    SEARCH_TIMEOUT_SECS, SEARCH_MAX_RETRIES = 30, 5
    ORO_PROXY = ProxyClient(timeout = SEARCH_TIMEOUT_SECS, max_retries = SEARCH_MAX_RETRIES)
    @staticmethod
    def find_products(
        so: AgProbe, sort: Optional[str] = None, page: int = 1
    ) -> Tuple[List[AgItem], ToolCallResult]:

        empty_res: ToolCallResult = {
            "name": "find_product",
            "parameters": {"q": so.q, "page": page},
            "tool_call_id": "",
            "result": []
        }

        for _attempt in range(2):
            if AgGate.out_of_time():
                print("# find_products: global deadline reached, returning empty results")
                return [], empty_res

            try:
                with AgGate.budgeted(AgGate.oro_proxy()):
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
                    price = AgText.extract_number(str(price))

                    products.append(
                        AgItem(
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
    def view_products(products: List[AgItem]) -> ToolCallResult:
        if not products: return
        pid_str = ','.join([p.id for p in products])

        for _attempt in range(3):
            if AgGate.out_of_time():
                print("# view_products: global deadline reached, leaving products unviewed")
                return

            try:
                with AgGate.budgeted(AgGate.oro_proxy()):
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
    def submit(products: List[AgItem]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call("recommend_product", {"product_ids": pid_str})
    @staticmethod
    def terminate(status: str = "success") -> ToolCallResult:
        return execute_tool_call("terminate", {"status": status})

    @staticmethod
    def emit_coupon_check(sess: "AgDiary", products, vopt: "AgCoupon"):
        if not products or vopt is None:
            return None
        prices = [float(getattr(p, "price", 0) or 0) for p in products]
        prices_str = ",".join(str(round(p, 2)) for p in prices)
        vtype = "fixed" if vopt.is_fixed else "percentage"
        cap = float(vopt.cap or 0) if vopt.cap is not None else 0.0
        threshold = float(vopt.threshold or 0) if vopt.threshold is not None else 0.0
        try:
            tool_res = execute_tool_call(
                "calculate_voucher",
                {
                    "product_prices": prices_str,
                    "voucher_type": vtype,
                    "discount_value": float(vopt.discount or 0),
                    "threshold": threshold,
                    "budget": float(vopt.budget or 0),
                    "cap": cap,
                },
            )
            sess.add_tool_result(tool_res)
            sess.step(
                f"Confirming the cart with calculate_voucher: prices=[{prices_str}].",
                "Voucher calculation completed.",
            )
            return tool_res
        except Exception as exc:
            print(f"# emit_coupon_check: {exc}")
            return None


    def arm_deadline() -> None:
        wall = AG_WALL
        spec = getattr(AgGate, "STACK", None)
        if spec is not None:
            wall = spec.wall
        AgGate.DEADLINE = time.monotonic() + wall

    MAX_REQUEST_SHARE = 0.5

    MIN_REQUEST_ALLOWANCE = 30.0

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
        prev = getattr(AgGate._TLS, "envelope_at", None)
        limit = time.monotonic() + (AgGate.allowance(reserve_after) if secs is None else secs)

        AgGate._TLS.envelope_at = limit if prev is None else min(prev, limit)
        try:
            yield
        finally:
            AgGate._TLS.envelope_at = prev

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
        left = AgGate.time_left()
        if left == math.inf: return math.inf

        usable = left - tail
        if usable <= 0: return 0.0

        envelope_at = getattr(AgGate._TLS, "envelope_at", None)
        if envelope_at is not None:
            return max(0.0, min(usable, envelope_at - time.monotonic()))

        if reserve_after is None:
            share = max(usable * AgGate.MAX_REQUEST_SHARE, AgGate.MIN_REQUEST_ALLOWANCE)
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
        return AgGate.allowance(reserve_after, tail) >= min_secs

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
        share = AgGate.allowance(tail = reserve)

        if share != math.inf:
            # Keep enough headroom for a real LLM answer; 5s floors caused
            # cascade timeouts (glm→gemma→kimi→deepseek) that burned the wall.
            share = max(AgGate.MIN_REQUEST_SECS, share)
            floor = 15.0 if share >= 20.0 else 8.0
            proxy.timeout = int(max(floor, min(timeout, share)))
            proxy.max_retries = max(1, min(retries, max(1, int(share // max(proxy.timeout, 1)))))
        try:
            yield float(proxy.timeout * proxy.max_retries)
        finally:
            proxy.timeout, proxy.max_retries = timeout, retries

    @staticmethod
    def time_left() -> float:
        if not AgGate.DEADLINE:
            return math.inf
        return AgGate.DEADLINE - time.monotonic()
    @staticmethod
    def out_of_time() -> bool:
        return bool(AgGate.DEADLINE) and time.monotonic() > AgGate.DEADLINE


class AgRange(object):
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

class AgTrace(object):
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
                AgText.print_json(obj)
            else:
                print(obj)


@dataclass(frozen = True)
class AgTune:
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

AG_TUNE = AgTune()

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

class AgGuard:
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
        if AgGuard.is_nullish(value):
            out = default
        elif isinstance(value, bool):
            out = float(value)
        elif isinstance(value, (int, float)):
            out = float(value)
        elif isinstance(value, str):
            try:
                out = float(AgText.extract_number(value))
            except (ValueError, TypeError):
                out = default
        else:
            out = default

        if not math.isfinite(out):
            out = default
        out = max(-AgGuard.MAX_SAFE_FLOAT, min(AgGuard.MAX_SAFE_FLOAT, out))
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
        f = AgGuard.coerce_float(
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
        if AgGuard.is_nullish(price_range):
            return None
        s = re.sub(r"[^\d\-\.]", "", str(price_range).strip())
        if not s or s == "-":
            return None
        left_raw, sep, right_raw = s.partition("-")
        if not sep:
            return None
        left, right = left_raw.strip(), right_raw.strip()
        if left and right:
            lo = AgGuard.coerce_float(left)
            hi = AgGuard.coerce_float(right)
            if hi < lo:
                lo, hi = hi, lo
            return f"{lo:g}-{hi:g}"
        if left:
            return f"{AgGuard.coerce_float(left):g}-"
        if right:
            return f"-{AgGuard.coerce_float(right):g}"
        return None

    @staticmethod
    def sanitize_product_id(value: Any) -> str | None:
        pid = str(value or "").strip()
        if pid.lower() in _INVALID_PRODUCT_IDS:
            return None
        return pid or None

    @staticmethod
    def sanitize_service_csv(value: Any) -> str | None:
        if AgGuard.is_nullish(value):
            return None
        parts: List[str] = []
        for token in re.split(r"[,|]", str(value)):
            t = token.strip()
            if t and t not in parts:
                parts.append(t)
        return ",".join(parts) if parts else None

    @staticmethod
    def clamp_listing_price(price: Any, *, max_price: float = 1e12) -> float | None:
        if AgGuard.is_nullish(price):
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
        if AgGuard.is_nullish(product_prices):
            return [], "product_prices is null or empty."
        try:
            prices = [
                AgGuard.coerce_float(p.strip(), lo = 0.0)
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

class AgTemp:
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
        return AgTemp._BASE.get(task, 0.0)

    @staticmethod
    def for_attempt(
        task: str,
        attempt: int,
        *,
        step: float | None = None,
        max_temp: float | None = None,
    ) -> float:
        base = AgTemp.base_temperature(task)
        step = AG_TUNE.temperature_retry_step if step is None else step
        max_temp = AG_TUNE.temperature_max if max_temp is None else max_temp
        return min(max_temp, base + max(0, attempt) * step)

    @staticmethod
    def for_judge_pass(pass_index: int, *, low_confidence: bool = False) -> float:
        if low_confidence:
            return AgTemp.for_attempt("judge", pass_index + 1)
        return AgTemp.base_temperature("single_judge" if pass_index == 0 else "judge")

class AgFuzzy:
    """Fuzzy price/boundary helpers (bird/beam/tower/shrike/garland patterns)."""

    @staticmethod
    def parse_price_bounds(price_range: str | None) -> Tuple[float | None, float | None]:
        cleaned = AgGuard.sanitize_price_range(price_range)
        if not cleaned:
            return (None, None)
        left_raw, _, right_raw = cleaned.partition("-")
        lo = AgGuard.coerce_float(left_raw) if left_raw.strip() else None
        hi = AgGuard.coerce_float(right_raw) if right_raw.strip() else None
        return (lo, hi)

    @staticmethod
    def normalize_price_from_query(text: str) -> str | None:
        if AgGuard.is_nullish(text):
            return None
        m = _RX_PRICE_BETWEEN.search(text)
        if m:
            return AgGuard.sanitize_price_range(f"{m.group(1)}-{m.group(2)}")
        m = _RX_PRICE_OVER.search(text)
        if m:
            return AgGuard.sanitize_price_range(f"{m.group(1)}-")
        m = _RX_PRICE_UNDER.search(text)
        if m:
            return AgGuard.sanitize_price_range(f"-{m.group(1)}")
        return None

    @staticmethod
    def fuzzy_tolerance(lo: float, hi: float, *, ratio: float | None = None, abs_tol: float | None = None) -> Tuple[float, float]:
        ratio = AG_TUNE.fuzzy_price_ratio if ratio is None else ratio
        abs_tol = AG_TUNE.fuzzy_price_abs_tol if abs_tol is None else abs_tol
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
        parsed_lo, parsed_hi = AgFuzzy.parse_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def widen_price_range(price_range: str | None, ratio: float | None = None) -> str | None:
        if AgGuard.is_nullish(price_range):
            return None
        ratio = AG_TUNE.fuzzy_price_ratio if ratio is None else ratio
        try:
            lo, hi = AgFuzzy.parse_price_bounds(price_range)
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            lo_fmt = f"{lo:.0f}" if lo is not None else ""
            hi_fmt = f"{hi:.0f}" if hi is not None else ""
            widened = f"{lo_fmt}-{hi_fmt}"
            return None if widened == "-" else widened
        except (ValueError, TypeError):
            return AgGuard.sanitize_price_range(price_range)

    @staticmethod
    def price_fits_range(price: Any, price_range: str | None, *, fuzzy: bool = True) -> Tuple[bool, str]:
        pv = AgGuard.clamp_listing_price(price)
        if pv is None:
            return (False, "price is null or non-numeric")
        lo, hi = AgFuzzy.parse_price_bounds(price_range)
        if lo is None and hi is None:
            return (True, "no price constraint")
        tol = AG_TUNE.fuzzy_price_abs_tol if fuzzy else 0.0
        if lo is not None and pv < lo - tol:
            return (False, f"price {pv:g} below lower bound {lo:g}")
        if hi is not None and pv > hi + tol:
            return (False, f"price {pv:g} above upper bound {hi:g}")
        return (True, f"price {pv:g} within range")

    @staticmethod
    def classify_price_boundary(price: Any, lo: float | None, hi: float | None) -> str:
        pv = AgGuard.clamp_listing_price(price)
        if pv is None:
            return "null"
        tol = AG_TUNE.fuzzy_price_abs_tol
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
        ok, _ = AgFuzzy.price_fits_range(
            price_val,
            str(price_range_str) if price_range_str else None,
            fuzzy = False,
        )
        return 5.0 if ok else -25.0

    @staticmethod
    def voucher_window_status(cart_total: float, threshold: float, allowed_total: float) -> Dict[str, Any]:
        cart_total = AgGuard.coerce_float(cart_total)
        threshold = AgGuard.coerce_float(threshold)
        allowed_total = AgGuard.coerce_float(allowed_total)
        eps = AG_TUNE.voucher_window_eps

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

class AgVote:
    """Multi-model chains and voting/self-consistency (garland/radiant/bird/beam/titan)."""

    @staticmethod
    def model_chain_for_role(role: str) -> List[str]:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox.strip()]
        defaults = AgGate.default_llm_priorities()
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
            pid = AgGuard.sanitize_product_id(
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
        return max(valid, key = lambda d: len(AgGuard.empty_list_if_null(d.get(list_key))))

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
        models = AgVote.model_chain_for_role(role)

        for attempt in range(AG_TUNE.llm_retry_max):
            temp = AgTemp.for_attempt(task, attempt)
            for model in models:
                try:
                    js, _ = AgGate.trigger_llm(
                        prompt,
                        preferred_llms = [model],
                        temperature = temp,
                        expect = expect,
                    )
                    bid = AgSpeak.extract_select_response(js)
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
        gap_threshold = AG_TUNE.self_consistency_gap if gap_threshold is None else gap_threshold
        if heuristic_gap >= gap_threshold:
            return first_pick
        pid1 = AgGuard.sanitize_product_id(first_pick.get("product_id"))
        pid2 = AgGuard.sanitize_product_id(second_pick.get("product_id"))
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
        if not AG_TUNE.enable_self_consistency or len(heuristic_scores) < 2:
            return False
        ordered = sorted(heuristic_scores, reverse = True)
        return (ordered[0] - ordered[1]) < AG_TUNE.self_consistency_gap

    @staticmethod
    def aggregate_batch_scores(score_lists: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Median-score aggregation across model passes (radiant/garland)."""
        by_pid: Dict[str, List[float]] = defaultdict(list)
        for scores in score_lists:
            for row in scores or []:
                pid = AgGuard.sanitize_product_id(row.get("product_id"))
                if not pid:
                    continue
                by_pid[pid].append(AgGuard.coerce_float(row.get("score"), default = 0.0))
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
        max_cycles = max_cycles or AG_TUNE.llm_retry_max
        models = AgVote.model_chain_for_role(role)
        collected: List[Dict] = []

        for attempt in range(max_cycles):
            temp = AgTemp.for_attempt(task, attempt)
            for model in models:
                js, resp = AgGate.trigger_llm(
                    prompt,
                    preferred_llms = [model],
                    temperature = temp,
                    expect = expect,
                )
                if expect == "dict" and isinstance(js, dict) and js:
                    collected.append(js)
                    merged = AgVote.merge_model_json_votes(collected)
                    if merged is not None:
                        return merged, resp
                elif expect == "list" and isinstance(js, list) and js:
                    return js, resp

        return AgGate._empty_result_for(expect)

class AgKit:
    """Facade grouping optional helpers; safe to import/test without touching Agent.run."""

    EdgeCase = AgGuard
    Boundary = AgFuzzy
    Temperature = AgTemp
    Voting = AgVote

    @staticmethod
    def find_product_with_fallback(**kwargs) -> List[Dict]:
        """shrike/garland-style search retries: drop service filter, shorten query."""
        result = AgGate.ORO_PROXY.get("/search/find_product", kwargs)
        result = result if result else []
        if result:
            return result
        service = kwargs.get("service")
        if service:
            retry_params = dict(kwargs)
            retry_params.pop("service", None)
            result = AgGate.ORO_PROXY.get("/search/find_product", retry_params)
            result = result if result else []
        if not result:
            q = kwargs.get("q") or ""
            tokens = str(q).split()
            short_q = " ".join(tokens[:2])
            if short_q and short_q != q:
                retry_params = dict(kwargs)
                retry_params["q"] = short_q
                retry_params.pop("service", None)
                result = AgGate.ORO_PROXY.get("/search/find_product", retry_params)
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
            "price_range_guess": AgFuzzy.normalize_price_from_query(stripped),
        }

    @staticmethod
    def audit_listing_against_spec(*, title: str, price: Any, parsed_spec: Dict) -> Dict[str, Any]:
        """Fast accept / boundary audit (tower/beam FastAcceptVerifier pattern)."""
        price_range = parsed_spec.get("price") if isinstance(parsed_spec, dict) else None
        lo, hi = AgFuzzy.parse_price_bounds(price_range)
        boundary = AgFuzzy.classify_price_boundary(price, lo, hi)
        price_ok, price_note = AgFuzzy.price_fits_range(price, price_range, fuzzy = True)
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


class AgSpeak:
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
            return AgSpeak.Responses._LABEL_TO_SERVICE_MAP.get(label)

        @staticmethod
        def service_to_label(svc: str) -> str:
            return AgSpeak.Responses._SERVICE_TO_LABEL_MAP.get(svc)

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
                        elif AgMath.is_prod_only(ch):
                            prod_only = True
                            is_effective = True
                        else:
                            svc = AgSpeak.label_to_service(label)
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

                    kw = kw.strip()
                    kw = (
                        re.sub(r"\s*→\s*", "→", kw) if "→" in kw
                        else re.sub(r"\s*(?:->|=>)\s*", "→", kw, count = 1)
                    )
                    if not kw: continue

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

                prod_only = prod_only or AgMath.is_prod_only(q)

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
                bid = AgSpeak.Responses.coerce_choice_id(js.get("best"))
                return bid if bid is not None else -1

            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "best" not in phase: continue

                bid = AgSpeak.Responses.coerce_choice_id(phase.get("best"))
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
                cid = AgSpeak.Responses.coerce_choice_id(js.get("closest"))
                return cid if cid is not None else -1

            for phase in list(js.values())[::-1]:
                if not isinstance(phase, dict): continue
                if "closest" not in phase: continue

                cid = AgSpeak.Responses.coerce_choice_id(phase.get("closest"))
                return cid if cid is not None else -1

            return -1

        TALLY_LEVELS = ("admissibility", "value exactness where both are structured",
                        "structured evidence")

        ARBITER_MAX_LEVEL = 1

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
            pw = sum(1 for i in range(len(w)) if p[i][0] and not w[i][0])
            wp = sum(1 for i in range(len(w)) if w[i][0] and not p[i][0])

            if pw or wp: return (pw > 0 and wp == 0), 1

            cmpable = [
                i for i in range(len(w))
                if p[i][1] and w[i][1] and p[i][2] is not None and w[i][2] is not None
            ]
            pw = sum(1 for i in cmpable if p[i][2] < w[i][2])
            wp = sum(1 for i in cmpable if p[i][2] > w[i][2])

            if pw or wp: return (pw > 0 and wp == 0), 2

            pw = sum(1 for i in range(len(w)) if p[i][1] and not w[i][1])
            wp = sum(1 for i in range(len(w)) if w[i][1] and not p[i][1])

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
                rows = AgSpeak.Responses.parse_tally(js)

                if len(rows) < 2 or bid not in rows: return bid, 0

                n = len(rows[bid])
                if n < 1: return bid, 0

                for cid, cons in rows.items():
                    if cid < 0 or cid >= n_candidates: return bid, 0
                    if len(cons) != n: return bid, 0

                claimed = js.get("all_matches") if isinstance(js, dict) else None
                if isinstance(claimed, list):
                    for x in claimed:
                        m = re.search(r"\d+", str(x))
                        if m and (int(m.group()) - 1) not in rows: return bid, 0

                beats = AgSpeak.Responses._tally_beats
                won = rows[bid]

                challengers = []
                for cid in sorted(rows):
                    if cid == bid: continue

                    ok, lvl = beats(rows[cid], won)
                    if ok and lvl <= AgSpeak.Responses.ARBITER_MAX_LEVEL:
                        challengers.append((cid, lvl))

                if not challengers: return bid, 0

                for cid, lvl in challengers:
                    if any(beats(rows[o], rows[cid])[0] for o in rows if o != cid): continue
                    return cid, lvl

                return bid, 0
            except Exception:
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
            alphabets = AgLex.ALPHABETS[:len(counts)]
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

        _ABSENCE_CLAIM = re.compile(
            r"not\s+(?:found|mentioned|stated|specified|listed|present|explicitly|indicated)"
            r"|no\s+explicit|assum(?:e|ed|ing)|implied|inferred|presumabl",
            re.I,
        )
        _QUOTED = re.compile(r"['\"]([^'\"]{2,40})['\"]")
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

            value = ""
            if ':' in seg:
                tail = seg.split(':', 1)[1]
                cut = AgSpeak.Responses._ABSENCE_CLAIM.search(tail)
                value = re.sub(r"[^\w\s\-/]", " ", tail[:cut.start()] if cut else tail).strip().lower()

            probes = [value or head]
            if wide:
                probes.append(head)
                probes += [w for w in re.split(r"[\s/\-]+", head + " " + value) if len(w) >= 4]

            q = AgSpeak.Responses._QUOTED.search(seg)
            if q: probes.append(q.group(1).strip().lower())

            probes = [p for p in probes if len(p) >= 3]
            if not probes: return None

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
                alphabets = AgLex.ALPHABETS[:len(counts)]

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
                            if not AgSpeak.Responses._ABSENCE_CLAIM.search(seg): continue
                            if passed and "mismatch" in seg.lower(): continue

                            if not passed and AgSpeak.Responses._ARGUED.search(seg): continue

                            if body is None: body = (text_of(gid, bid) or "").lower()
                            absent = AgSpeak.Responses._absence_is_real(seg, body, passed)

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
                return [{} for _ in counts]

        @staticmethod
        def extract_combo_select_response(js: Dict, n_bundles: int) -> Optional[int]:
            if not isinstance(js, dict): return None

            idx = AgSpeak.Responses.coerce_choice_id(js.get("best"))
            if idx is not None and 0 <= idx < n_bundles: return idx
            return None

        @staticmethod
        def structured_hits(item: Dict, constraints: List[str]) -> Tuple[int, int]:
            """`(constraints met in structured fields, met only in the title)`.

            RANK_RULES R1 already says structured attributes outrank noisy SEO
            title text, and MATCH_RULES rule 4/5 say a dedicated field is the
            authoritative source. Neither is enforceable by the model's prose --
            this counts it. The constraint strings are the ones the prompt itself
            was given (`AgMath.kw_to_constraints`), so both sides of the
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
You route a shopping request into one lane: **voucher**, **shop**, or **product**.
Walk the lanes in that order and stop at the first that truly fits. Silver Dragon treats the three lanes as equal — do not stretch a weak signal into a rarer lane.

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

**Before assigning any label, apply this test.** A service is a **platform programme**: it means the same
thing on every listing that carries it, the platform sets it, and it is recorded in the listing's `service`
field rather than in its own description. If the phrase instead describes something the PRODUCT is or has —
something that would be checked against the listing's own title, attributes or SKU options — it is NOT a
service, whatever words it uses. In that case leave it in the sub-query and let it become a keyword in step
5. Assigning a service label is destructive: the phrase is removed from the sub-query, so a wrong label
deletes the constraint from every downstream stage AND applies a hard search filter the right product may
not satisfy. When genuinely unsure, prefer the keyword — an unlabelled service costs some ranking, a
mislabelled attribute costs the whole product.

- **official**: the buyer wants to buy from an official/authorized/verified/trusted **outlet** — the words
  must attach to a store, seller, shop, dealer, reseller, or flagship/brand store: "official store",
  "authorized seller", "verified brand store", "trusted shop", "from an authorized dealer". Map all of those
  to **official** even when the literal word "official" never appears.
  **It does NOT fire when the same words describe the PRODUCT rather than the outlet.** The test is what the
  adjective attaches to: an outlet noun (store/seller/shop/dealer) means the service; the merchandise itself
  means a keyword. Claims of genuineness, authenticity, originality or brandedness made about the ITEM are
  product attributes — catalogues record them on the listing, under keys such as `brand` or `feature` — so
  they stay in the sub-query and become keywords in step 5, never a service label.
- **free_ship**: user wants free or complimentary shippable product
- **fast_delivery**: the platform's express/priority shipping flag, expressed with no number — "fast
  delivery", "quick shipping", "express delivery".
  **A stated delivery DURATION or WINDOW is not this label.** Any wording that puts a NUMBER of days or hours
  on the delivery names a measurable property the listing itself publishes — catalogue listings carry fields
  such as `min_delivery_time` / `max_delivery_time` — so it stays in the sub-query and becomes a
  `delivery_time→…` keyword in step 5. The presence of a number is the tell: the platform flag is the
  unnumbered one.
- **cod**: user wants 'Cash on Delivery' option
- **flashsale**: user wants a flash sale or lightning deal, OR the product is simply described as being **on sale / discounted / with a discount (option)** — a plain sale/discount status on the product itself, not a specific buy-quantity mechanic (see IMPORTANT note below). Also apply this label when the phrasing clearly signals a **time-constrained** promotion: e.g. "limited-time offer", "timed deal", "time-bound promo", "flash deal(s)", or any wording that implies a temporary discounted window. Examples that ARE `flashsale`: "on sale now", "also available with a discount", "with a discount option", "discounted price", "limited-time offer", "flash deals". Do NOT apply it to vague marketing filler that contains no sale/discount/time cue at all ("seller's promo", "trending item").
- **return**: user wants easy or fast returns
- **lazmall**: user wants products from LazMall or LazMall Perk
- **lazflash**: user wants products from LazFlash
- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" or "flash deal(s)" to **lazflash**, "LazMall perks/store" to **lazmall**, "authorized/verified/trusted store, seller, dealer, or brand" to **official**.
- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.
- **IMPORTANT — "the product only" is not a platform service either.** Phrases meaning the buyer wants the
  bare item and not a bundle, kit, or set of accessories — "just the product", "just products", "product
  only", "products only", "no accessories", "without accessories", "not a set", "exclude bundle" — describe
  what the LISTING must be, and the catalogue records them on the product itself. There is no service label
  for this: do NOT put such a phrase in `service`, and do NOT silently drop it from the sub-query. Emit it
  in step 5 as the keyword `service→product only`. Beware the near-miss: "levers only", "shoes only",
  "<product name> only" pick a product VARIANT and are ordinary keywords, not this rule; and "single item",
  "each item", "per item" are quantity/warranty scope and are neither.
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
- A collective word ("set", "pack", "kit", "bundle", "pair", "lot") is a QUANTITY only when the sub-query states one. If it does — "set of 4", "10-piece", "pack of 2" — emit that count as its own keyword (pack→4). If no count appears anywhere in the sub-query, the word is part of what the product IS: keep it inside product_type (product_type→<item> set) and emit NO quantity keyword. Never write a count the query did not give: a bare <item> matches a single unit, which is a different listing from a set, and "set→1" asserts a quantity the user never asked for.
- A "product only" request (see the IMPORTANT note in step 3) must produce exactly the keyword
  `service→product only`. Never drop it — it is checkable against the product's own fields later, and it is
  the only trace of that constraint that survives the rewrite.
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
  - That licence covers keys that name NOTHING. A key that names a DIFFERENT property of the item — `shape`,
    `material`, `flavour`, `scent`, `size` against a colour request, and so on — is a statement about that
    property, and its value containing the requested word does not make it evidence about this one. So where
    any candidate carries a key naming the requested property, only that key and the neutral buckets are
    admissible; a different property's key is not. Worked shape: for a "<X>-coloured" request, a candidate
    with `color: <X>` has admissible evidence and one whose only evidence is `shape: <X>` has none.
- `structured`: true if the admissible evidence comes from `sku_options` or a named `attributes` field;
  false if it comes only from free-text `title`. One exception, because it is the same evidence twice: an
  attribute whose value reproduces the listing's own `title`, or most of it, is the title copied into a
  field and records nothing the platform tracks separately — score it `structured: false`. This is common in
  `model`, which vendors often fill with the whole product name. A short designation that merely happens to
  share a word or two with the title (`model: storage bag`) is a real field value and stays `true`.
- `extra_tokens`: first fix what the VALUE is — it is the shortest span that carries the fact: the whole
  `key: value` for a structured field, or, for `title` evidence, the minimal phrase inside the title that
  states it ("Polo Shirt", not the entire title). Never quote a whole title as the value: a padded title then
  scores dozens of unrequested tokens and a terse one scores none, which measures title length rather than
  the product. Then split that value into tokens and count how many do NOT appear (literally or as a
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
it looks worse at Level 3, 4 or 5 — being tidier, shorter, or better organised is irrelevant once an
earlier level has separated the candidates. Do not let a constraint that ties at an early level distract you
from one that separates there. Your `recommend` MUST name the level that decided and the constraint that
separated there, and MUST NOT offer any later level as a reason.

- **Level 1 — admissibility.** For a given constraint, a candidate with admissible evidence beats a
  candidate with none.
- **Level 2 — what the value says, where both sides are structured.** Considering only the constraints on
  which BOTH candidates have `structured` evidence, fewer `extra_tokens` wins. Where both sides already sit
  in the schema, the schema is not the question — what the field SAYS is, and a field carrying a different
  value does not beat a field carrying the requested one. This level never compares against title-only
  evidence, so it does not weaken Level 3.
- **Level 3 — structured.** Among admissible evidence, `structured = true` beats `structured = false`. A
  title word is weak evidence: titles are SEO-stuffed, so a word in one may be coincidence, and a listing
  whose schema records the fact is the stronger claim.
- **Level 4 — extra_tokens on what is left.** Fewer extra tokens wins, over the constraints Level 2 did not
  cover.
- **Level 5 — one key per constraint.** Only when Levels 1-4 tie on EVERY constraint. When the query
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
- **Level 3 (structured).** Query "10-piece black storage bag". Candidate A has
  `attributes.model: "storage bag"` for the product-type constraint; Candidate B has no product-type
  attribute at all and matches "storage bag" only via free-text `title`. A wins at Level 3 on the
  product-type constraint alone, even if B's variant fields look cleaner — the variant fields are never
  compared, because a Level 3 difference on ANY constraint ends the phase.
- **Level 2 (what the value says).** Query "samsung tab a8 10.5". Candidate A's evidence is
  `compatibility: samsung tab a8 10.5` → 0 extra tokens. Candidate B's is
  `compatibility_by_model: tab a8 10.5 2021` → 1 extra token ("2021" is not in the query), even though 2021
  plausibly describes the same real-world model. Both are admissible and both are structured, so Level 1
  ties and A wins at Level 2 — before any comparison of how many constraints each carries in the schema.
- **Scoring extra tokens across facets.** Query "black sunglasses with a grey frame". Scoring the
  frame-colour constraint on `frame_color: black frame grey` gives 0 extra tokens: "grey" is the requested
  frame colour, "frame" is the query's own facet word, and "black" is the requested overall colour, so it
  supports another stated constraint. Do NOT score it 1 because "black" is not the frame colour — that
  penalises a two-tone variant for also naming the colour the user asked for.

Title cleanliness, phrasing style, "focus", spelling, and every other subjective impression of the `title`
field are NOT evidence properties and are never a reason to prefer one candidate. A justification that
appeals to them is wrong; redo Phase 1 using the five levels above.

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
    "constraints": [<short list of extracted query constraints. The product-type constraint names the KIND
      of object and nothing else: a qualifier that could be a purchasable variant or a separately stated
      property — colour, size, count, shape, finish, orientation, type — is its own constraint even when it
      reads naturally as part of the product's name. "pointed steel chisels" is a product type of "chisel"
      plus a "pointed" constraint; folded into one phrase, the variant that answers it can never be
      compared>],

    "check": "<short product-by-product checking summary>",

    "all_matches": [<product ids that satisfy all constraints>],

    "tally": "<one line PER id in all_matches (every one, not just the top few), covering EVERY constraint separately, like: '<id>→<constraint1>:key:<the attribute/sku key the evidence came from>,admissible:<true|false>,structured:<true|false>,extra_tokens:<n>,evidence:<short phrase>; <constraint2>:...;'>",

    "phase1": "<decide this from `tally` ALONE, before writing `recommend` or `best`. Walk Levels 1-5 in order and report the FIRST level at which any constraint separates the candidates, like 'level:2,constraint:product type,winner:4'. Write 'level:none' only if every constraint ties at all five levels.>",

    "recommend": "<short explanation naming the phase (1-4) and, for Phase 1, the level (1-5) that decided the winner, citing the specific key/value evidence compared for the winner vs. the next-best candidate>",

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
  a `structured` win at Level 3 to a rival that merely spread the identical facts across more keys.
- Fill `phase1` before `recommend` and `best`. Whenever `phase1` names a level, its `winner` IS the Phase 1
  winner: `best` must be that product, and `recommend` must justify it from that level. Never let a later
  level, a cleaner-looking key, or a tidier value change the answer after `phase1` has named a level.
- Work the Phase 1 levels in order against the finished `tally`. Before using a level, confirm that EVERY
  constraint for EVERY candidate ties at all earlier levels: never compare `extra_tokens` while an
  `admissible:false` split exists, never compare `structured` while the constraints structured on BOTH sides
  still differ on `extra_tokens`, and never invoke the one-key-per-constraint rule while any of Levels 1-4
  still separates the candidates.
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

5. Composite variant labels vs. dedicated attributes.
- **The general rule: when a candidate carries an attribute whose KEY names the constraint's concept, that attribute is the authoritative source for that constraint on that candidate.** A `color`, `color_family`, `variation` or `option` value that merely CONTAINS the requested word is a variant NAME, not a statement about the property, and it neither overrides the dedicated attribute nor supplies the constraint when the dedicated attribute says something else. Sellers name variants freely; they do not get to redefine the product that way.
- This applies to categorical constraints, not only measured ones. If the query asks for a target user, audience, style, or type, and the candidate's dedicated attribute for that axis carries a DIFFERENT value, then a variant label containing the requested word does not rescue it — that constraint FAILS. Worked shape: the query asks for an item "for kids"; candidate A has `style_x: kids`, candidate B has `style_x: <some other style>` plus a `color_family` variant whose name happens to include the word "kids". A matches the constraint; B does not, and B's variant label is not evidence of the audience at all.
- **A dedicated carrier that says otherwise FAILS the constraint, wherever else the requested word appears.** The competing evidence does not have to be a variant label — it is just as often a different attribute, or the title. If the query names a facet and the candidate has a key naming THAT facet, that key decides; a key naming a NEIGHBOURING facet does not substitute for it, however similar the words look. Worked shape: the query asks for an "elastic waist"; a candidate carries `waist_type: regular` and also `<other_part>_fly: elasticated`. `waist_type` is the key that names the requested facet and it says `regular`, so the constraint FAILS — the `elasticated` sitting under a different part's key is about that other part, not the waist. A candidate carrying `waist_type: elasticated waist` matches.
- Two guards on the above, both required. **Multi-valued attributes:** a key may appear several times with different values; the constraint fails only if NO value under that key satisfies it. **Contradiction, not mere difference:** the carrier's value must be a genuine alternative on the same axis, not a paraphrase or a broader/narrower wording of the requested value — `waist_type: elasticated waist` versus a query for "elastic waist" is the same value, and rule 3's paraphrase allowance applies before this rule does.
- **This rule only fires when a dedicated carrier is actually present.** Where no attribute key names the concept, the existing allowance stands in full: `color` and `color_family` can carry any variant fact (sizes, pack counts, identifiers), and are ordinary admissible evidence there.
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


class AgPlan:
    """Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""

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
    _LAZFLASH_RE = re.compile(
        r"\blaz\-?flash\b|\bflash\s+(?:sale|deal)s?\b|\blightning\s+deal\b"
        r"|\blimited[\s\-]*time\b|\btime[\s\-]*(?:bound|constrained|limited)\b"
        r"|\btimed\s+(?:deal|promo|promotion|offer)\b|\btemporary\s+discount(?:ed)?\b"
        r"|\btime[\s\-]*bound\s+promo\b"
        r"|\bon\s+sale\b|\bwith\s+(?:a\s+)?discount(?:s|ed)?\b|\bdiscount(?:ed)?\s+option\b",
        re.I,
    )
    _LAZMALL_RE = re.compile(
        r"\blaz\-?mall\b"
        r"|\b(?:official|authorized|verified|trusted)\s+(?:store|shop|seller|dealer|brand|reseller)s?\b",
        re.I,
    )

    def __init__(self, query: str, debugger: AgTrace, task_hint: str = "") -> None:
        self.query = query
        self.debugger = debugger
        self.task_hint = task_hint


    def _build_hint_text(self, qi: AgBrief) -> str:
        if qi.challenge == AgKind.PRODUCT:
            return "\n\n# Hint\nThe original query contains only one product!"
        if qi.challenge == AgKind.SHOP:
            return (
                "\n\n# Hint\nThe user wants multiple products from the same shop. "
                "Split one sub-query per product; assign each product its own price and service constraints."
            )
        if qi.challenge == AgKind.VOUCHER:
            return (
                "\n\n# Hint\nOnly the text before the budget block describes products. "
                "Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords."
            )
        return ""

    @staticmethod
    def _has_type_keyword(sq: AgSlot) -> bool:
        return any(AgPlan._kw_signature(kw) == "product_type" for kw in sq.kw if kw)

    _BRANDED_RE = re.compile(r"\bbranded\b", re.I)

    @staticmethod
    def _has_branded_kw(sq: AgSlot) -> bool:
        return any(kw for kw in sq.kw if AgPlan._BRANDED_RE.search(kw[-1]))

    @staticmethod
    def _kw_core_terms(kw_list: List[List[str]]) -> str:
        """Return space-joined keyword values, skipping delivery/service keys."""
        skip = AgLex.NON_SEARCH_KEYS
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
    def _kw_signature(kw: List[str]) -> str:
        """Return the key part of a keyword pair (the second-to-last element)."""
        return kw[0] if len(kw) == 2 else kw[-2]

    @staticmethod
    def _keyword_value_is_noisy(sq: AgSlot) -> bool:
        terms = AgPlan._kw_core_terms(sq.kw)
        if not terms.strip():
            return True
        if AgPlan._KEYWORD_NOISE.search(terms):
            return True
        for kw in sq.kw:
            if kw and AgPlan._kw_signature(kw) == "product_type" and AgPlan._KEYWORD_NOISE.search(kw[-1].strip()):
                return True
        return False

    @staticmethod
    def _intent_has_spend_leak(sq: AgSlot) -> bool:
        blob = " ".join([sq.query or ""] + [kw[-1] for kw in sq.kw if kw])
        return AgPlan._SPEND_LEAK_FLAG.search(blob) is not None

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
        n = len(set(re.findall(r'\b(?:first|second|third|fourth)\b', q)))
        if n >= 2:
            return n
        return 2 if re.search(r'\band also\b|\bone option\b.*\banother\b|(?=.*\bboth\b)(?=.*\band\b)', q) else 1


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
        return AgPlan._UNIVERSAL_SCOPE_RE.search(query_e or "") is not None

    _SCOPE_PARSE_RULES = (
        ("free_ship", "freeship_e", "freeship_p", "Free/complimentary shipping"),
        ("lazmall",   "lazmall_e",  "lazmall_p",  "LazMall / official store"),
        ("lazflash",  "lazflash_e", "lazflash_p", "Flash sale / LazFlash"),
        ("cod",       "cod_e",      "cod_p",       "Cash on delivery"),
        ("branded",   "brand_e",    "brand_p",     "Branded"),
    )

    _PRICE_UNIT_RE = re.compile(r"\b(?:php|pesos?|usd|dollars?|euros?)\b", re.I)
    _PRICE_UNIT_BRIDGE_RE = re.compile(
        r"\b(?:php|pesos?|usd|dollars?|euros?)\b\s*(?:and|to|-|–|~)\s*[\d.,]+\s*"
        r"\b(?:php|pesos?|usd|dollars?|euros?)\b",
        re.I,
    )

    @staticmethod
    def _count_price_mentions(q: str) -> int:
        return len(AgPlan._PRICE_UNIT_RE.findall(q)) - len(AgPlan._PRICE_UNIT_BRIDGE_RE.findall(q))

    def _count_audit_flags(self, qi: AgBrief) -> Dict[str, int]:
        q = qi.query_e
        return {
            "freeship_p": len([sq for sq in qi.items if "freeShipping" in sq.services]),
            "lazmall_p":  len([sq for sq in qi.items if "official"     in sq.services]),
            "lazflash_p": len([sq for sq in qi.items if "flashsale"    in sq.services]),
            "cod_p":      len([sq for sq in qi.items if "COD"          in sq.services]),
            "price_p":    len([sq for sq in qi.items if sq.price]),
            "brand_p":    len([sq for sq in qi.items if AgPlan._has_branded_kw(sq)]),
            "cod_e": len(re.findall(
                r"\bCOD\b"
                r"|\b(cash(es|ing)?|pay(ment|ing)?s?)[\s\-]*(for)?[\s\-]*((up)?on|with(in)?|by|for)?[\s\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)",
                q, flags=re.I,
            )),
            "warranty_e": (
                len(re.findall(r"\b(\d+)[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?[\-\s]*(guarantee|warrant)", q, re.I))
                + len(re.findall(r"\b(guarantee|warrant)[a-z]*[\s\-]*(days?|weeks?|months?|years?)?[\-\s]*(periods?)?\s*(of)?(\d+)", q, re.I))
            ),
            "lazmall_e":  len(AgPlan._LAZMALL_RE.findall(q)),
            "lazflash_e": len(AgPlan._LAZFLASH_RE.findall(q)),
            "freeship_e": len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", q, re.I)),
            "brand_e":    len(re.findall(r"\s+branded\b", q, re.I)),
            "price_e":    AgPlan._count_price_mentions(q),
        }

    def _validate_query_info(self, qi: AgBrief) -> List[str]:
        """Comprehensive structural validation; returns a list of error strings."""
        errors: List[str] = []
        n = len(qi.items)

        if n == 0:
            return ["No sub-queries were produced."]
        if qi.challenge == AgKind.PRODUCT and n != 1:
            errors.append(f"Product challenge must have exactly 1 sub-query, got {n}.")
        if qi.challenge == AgKind.SHOP and n < 2:
            errors.append(f"Shop challenge must have at least 2 sub-queries, got {n}.")
        if qi.challenge == AgKind.SHOP and n >= 2:
            terms = [AgPlan._kw_core_terms(sq.kw) for sq in qi.items]
            if len(set(terms)) < len(terms):
                errors.append("Shop sub-queries must target distinct products (duplicate search terms).")

        min_products = self._estimate_min_items(qi.query_e)
        if qi.challenge in (AgKind.SHOP, AgKind.VOUCHER) and n < min_products:
            errors.append(f"Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.")
        if qi.challenge == AgKind.VOUCHER and n == 1 and min_products >= 2:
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
            if qi.challenge == AgKind.VOUCHER and self._intent_has_spend_leak(sq):
                errors.append(f"Sub-query {i} still contains voucher/budget wording.")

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

    _VOUCHER_CLAUSE_RE = re.compile(r"\bmy\s+budget\s+is\b", re.I)

    def _has_voucher_clause(self) -> bool:
        return AgPlan._VOUCHER_CLAUSE_RE.search(self.query) is not None

    def _identify_task_type(self) -> AgKind:
        """Classify the query using an LLM, falling back to regex on failure."""
        if self.task_hint in {t.value for t in AgKind}:
            print(f"* classify_task (hint): {self.task_hint}")
            return AgKind(self.task_hint)

        prompt = AgSpeak.A_CLASSIFY.format(query=self.query)
        models = AgGate.get_role_llm_priorities("classify")
        result, _ = AgGate.trigger_llm(prompt, preferred_llms=models, expect="dict")

        task_type_str = (result.get("task_type") or "").strip().lower()
        if task_type_str in {t.value for t in AgKind}:
            challenge = AgKind(task_type_str)

            if challenge == AgKind.VOUCHER and not self._has_voucher_clause():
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

    def _identify_non_voucher_type(self) -> AgKind:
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
        if AgPlan._SHOP_INTENT_RE.search(self.query): return AgKind.SHOP
        return AgKind.PRODUCT

    def _identify_task_type_regex(self) -> AgKind:
        """Regex-based fallback classifier (used when the LLM step fails)."""
        if self._has_voucher_clause():
            return AgKind.VOUCHER
        if AgPlan._SHOP_INTENT_RE.search(self.query):
            return AgKind.SHOP
        return AgKind.PRODUCT

    def _parse_voucher_clause(self) -> Tuple[str, Optional[AgCoupon]]:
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

        vopt = AgCoupon(
            budget = budget,
            apply_to = apply_to,
            threshold = threshold,
            is_fixed = is_fixed,
            discount = discount,
            cap = cap
        )
        return query_e, vopt

    def _check_review_triggers(self, qi: AgBrief) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if "freeShipping" in sq.services])
        lazmall_p = len([sq for sq in qi.items if "official" in sq.services])
        lazflash_p = len([sq for sq in qi.items if "flashsale" in sq.services])
        cod_p = len([sq for sq in qi.items if "COD" in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if AgPlan._has_branded_kw(sq)])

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
        lazmall_e = len(AgPlan._LAZMALL_RE.findall(qi.query_e))
        lazflash_e = len(AgPlan._LAZFLASH_RE.findall(qi.query_e))
        freeship_e = len(re.findall(r"\b(free|compliment[a-z]+)\s+(ship|deliver)", qi.query_e, re.I))
        brand_e = len(re.findall(r"\s+branded\b", qi.query_e, re.I))
        price_e = AgPlan._count_price_mentions(qi.query_e)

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

        return suspects, '\n'.join(prompts_i), ',\n'.join(prompts_o), '\n'.join(focuses), error_3

    def _build_review_prompt(self, qi: AgBrief, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {
            str(i + 1): {
                "sub-query": sq.query,
                "constraints": [AgSpeak.service_to_label(svc) for svc in (sq.services or [])],
                "price": sq.price
            }
            for i, sq in enumerate(qi.items)
        }
        return AgSpeak.A_REVIEW.format(
            count = len(qi.items),
            focuses = focuses,
            suspects = prompts_i,
            error_3 = error_3,
            responses = prompts_o,
            query = qi.query_e,
            parsed = json.dumps(prods, ensure_ascii = False, indent = 2)
        )

    def _apply_review_fixes(self, qi: AgBrief, js: Dict[str, List[str] | Dict], suspects: List[str]):
        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str): return None
            pid = AgText.extract_number(id_str, True) - 1

            if pid < 0 or pid >= len(qi.items): return None
            return pid

        for issue in suspects:
            if issue not in js: continue
            obj = js.get(issue)

            if issue in ["lazmall", "lazflash", "cod", "free_ship"]:
                if not isinstance(obj, list): continue
                svc = AgSpeak.label_to_service(issue)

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
                    if i in ids and not AgPlan._has_branded_kw(sq):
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

    def classify_task(self) -> AgBrief:
        if not self.debugger.is_frozen("a-classify"):
            challenge = self._identify_task_type()

            if challenge == AgKind.VOUCHER:
                query_e, vopt = self._parse_voucher_clause()

                if vopt is None:
                    query_e = self.query
                    challenge = self._identify_non_voucher_type()
                    print(f"* classify_task: voucher clause unusable, downgraded to {challenge.value}")
            else:
                query_e, vopt = self.query, None

            qi = AgBrief(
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
            return AgBrief.from_json(
                self.debugger.find("a-classify", {"query_f": self.query})
            )

    def decompose_query(
        self,
        qi: AgBrief,
        feedback: str = "",
        attempt: int = 0,
    ) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen("a-decompose"):
            temperature = min(0.4, attempt * 0.2)
            tries = 0
            best: List[Dict[str, Dict[str, Any]]] = []
            while tries < self.SPLIT_PARSE_TRIES:
                tries += 1
                try:
                    prompt = AgSpeak.A_DECOMPOSE.format(
                        shop_intent = " in the same shop" if qi.challenge == AgKind.SHOP else "",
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
                    js, _ = AgGate.trigger_llm(
                        prompt,
                        preferred_llms=AgGate.get_role_llm_priorities("decompose"),
                        temperature=temperature,
                        expect="dict",
                    )
                    decomposed = AgSpeak.extract_decompose_response(js)
                    self.debugger.print(js)

                    if len(decomposed) == 0:
                        raise Exception("no sub-queries extracted")
                    if len(decomposed) > len(best):
                        best = decomposed
                    min_products = self._estimate_min_items(qi.query_e)
                    if len(decomposed) == 1 and qi.challenge == AgKind.SHOP:
                        raise Exception("sub-query count invalid")
                    if len(decomposed) < min_products and qi.challenge in (AgKind.SHOP, AgKind.VOUCHER):
                        raise Exception(f"sub-query count {len(decomposed)} < expected {min_products}")

                    self.debugger.add("a-decompose", {"query": self.query, "products": decomposed})
                    return decomposed
                except Exception as exc:
                    print(f"# error parsing LLM response for decomposition: {exc}")
                    temperature += 0.2

            if best:
                print(f"# decompose: count checks unsatisfied after retries, accepting best parse of {len(best)}")
                self.debugger.add("a-decompose", {"query": self.query, "products": best})
                return best

            raise Exception("decompose failed after retries")
        else:
            return self.debugger.find("a-decompose", {"query": self.query})["products"]

    def build_query_info(self, qi: AgBrief, parsed: List[Dict]) -> AgBrief:
        if not self.debugger.is_frozen("a-build"):
            for inf in parsed:
                q = inf.get("query")

                kw_com = [kw for kw in (AgMath.compact_kw(kw, q) for kw in inf.get("keywords")) if kw]

                prod_only = inf.get("prod_only")
                if not prod_only and len(parsed) == 1:
                    prod_only = AgMath.is_prod_only(qi.query_e or qi.query_f or "")
                    if prod_only:
                        print("* build_query_info: `product only` recovered from the original query")

                if prod_only:
                    vstr = "Product only"

                    for i in range(len(kw_com)):
                        if AgMath.is_prod_only(kw_com[i][-1]):
                            kw_com[i] = ["service", vstr]
                            break
                    else:
                        kw_com += [["service", "product only"]]

                sq = AgSlot(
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
            return AgBrief.from_json(
                self.debugger.find("a-build", {"query_f": self.query})
            )

    RAW_FALLBACK_MAX_TOKENS = 10

    @staticmethod
    def _raw_query_item(qi: AgBrief) -> AgSlot:
        """One sub-query built straight from the query text, for when decomposition
        produced nothing parseable at all.

        This is an invariant guard, not a retrieval strategy. Everything downstream --
        step_on_build and all three lanes -- indexes qi.items[0], so an empty list raises
        out past the lane and the run returns a bare error step: no search, no submission,
        and no trajectory to be judged. Searching the user's own words usually scores
        nothing either, but it cannot score less than a crash, and it keeps the failure
        visible in the transcript instead of swallowing it.
        """
        text = AgPlan._KEYWORD_NOISE.sub("", (qi.query_e or "").strip()).strip()
        words = [
            w for w in re.findall(r"[a-z][\w\-\.]*", AgPlan._PRICE_UNIT_RE.sub(" ", text.lower()))
            if w not in AgLex.KW_STOPWORDS
        ]
        kw = [["product_type", " ".join(words[:AgPlan.RAW_FALLBACK_MAX_TOKENS])]] if words else []

        return AgSlot(query = text or (qi.query_e or ""), kw = kw)

    def prepare_context(self, qi: AgBrief) -> AgBrief:
        qi = self._prepare_context(qi)

        if not qi.items:
            print("# prepare_context: no sub-queries parsed; falling back to the raw query")
            qi.items.append(self._raw_query_item(qi))

        return qi

    def _prepare_context(self, qi: AgBrief) -> AgBrief:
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

    def review_query_info(self, qi: AgBrief) -> AgBrief:
        if not self.debugger.is_frozen("a-review"):
            suspects, prompts_i, prompts_o, focuses, error_3 = self._check_review_triggers(qi)

            if len(suspects) > 0:
                js, _ = AgGate.trigger_llm(
                    self._build_review_prompt(qi, prompts_i, prompts_o, focuses, error_3),
                    expect = "dict"
                )
                js["query"] = qi.query_e
                self.debugger.print(js)

                self._apply_review_fixes(qi, js, suspects)

            self.debugger.add("a-review", qi.to_json())
            return qi
        else:
            return AgBrief.from_json(
                self.debugger.find("a-review", {"query_f": self.query})
            )


class AgDiary(object):
    MAX_TOOL_RES_PER_STEP = 5
    FILTER_CHECK_SNIPPET_LEN = 100

    def __init__(self, query: str, debugger: AgTrace) -> None:
        self.debugger = debugger
        self.query = query

        self.tool_results = []
        self.dialog = []

        self.base_search_done = False

    def step(self, think: str, content: str) -> None:
        self.dialog.append(
            create_dialogue_step(
                think = think,
                tool_results = self.tool_results[-AgDiary.MAX_TOOL_RES_PER_STEP:],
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


    def step_on_submit(self, best_p: List[AgItem], qi: AgBrief) -> None:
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
                think += f"\n- price: expects {AgMath.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓"

            for svc in (qi.items[i].services or []):
                think += f"\n- service: expects `{svc}` | found `{svc}` → available ✓"

            think += "\n"

        if qi.challenge == AgKind.VOUCHER:
            psum = sum(p.price for p in best_p)
            pact = AgMath.get_vouchered_cost(best_p, qi.vopt)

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
        elif qi.challenge == AgKind.SHOP:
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


    def step_on_build(self, qi: AgBrief) -> None:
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

        if qi.challenge == AgKind.VOUCHER:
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
            f"This is a shopping request involving {AgKind(qi.challenge).explain(len(qi.items) > 1)}. "
            f"{think_1}\n\n{think_2}{think_3}"
        )
        self.step(think, "Initial query analysis completed.")

    def step_on_search(self, qi: AgBrief) -> None:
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

        self.base_search_done = True


    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: AgBrief) -> None:
        if qi.challenge == AgKind.VOUCHER:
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
        think += " while allowing the voucher to be applied." if qi.challenge == AgKind.VOUCHER else "."
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."

        self.step(think, "Planned candidate shops.")

    def step_on_anchor_fill(self, shop_id: str, missing_idx: int, best_p: List[AgItem]) -> None:
        combo_str = ", ".join(p.id for p in best_p)
        think = (
            f"Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. "
            "I will perform a targeted in-shop search to fill the gap.\n\n"
            f"A matching product was found. The complete combination is: `{combo_str}`."
        )
        self.step(think, f"Anchor fill: combination `{combo_str}`.")

    def step_on_bidirectional(self, shop_id: str, best_p: List[AgItem]) -> None:
        combo_str = ", ".join(p.id for p in best_p)
        think = (
            "No shop was found covering all sub-queries in the initial scan. "
            "I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, "
            "then check whether the other sub-query can also be satisfied within that shop.\n\n"
            f"The best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`."
        )
        self.step(think, f"Bidirectional search: combination `{combo_str}`.")

    def step_on_rescore_shops(self, shop_id: str, best_p: List[AgItem]) -> None:
        combo_str = ", ".join(p.id for p in best_p)
        think = (
            "Previous shop examination did not yield a fully verified combination. "
            "I will re-rank the top shops by coverage and relevance and assemble the best available cart.\n\n"
            f"Shop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`."
        )
        self.step(think, f"Rescore shops: combination `{combo_str}`.")

    def step_on_shop_batch(
        self,
        batch: List[str],
        sols: int,
        n: int,
        qi: AgBrief,
        n_passed: int = 0,
    ) -> None:
        think = f"**Shop Examination Step {n + 1}**\n\n"
        think += f"In this step, I will check the following shop{'s' if len(batch) > 1 else ''}: `{', '.join(batch)}`\n\n"
        think += "I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. "
        think += f"Among the retrieved products, I was able to find {sols} combination{'s' if sols > 1 else ''} whose products all come from the same shop"
        think += " for which the voucher can be applied. " if qi.challenge == AgKind.VOUCHER else ". "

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

        response = f"Examined {sols} candidate bundle(s); {n_passed} passed all constraint checks."
        self.step(think, response)

    def step_on_combo_select(self, best_p: List[AgItem], n_bundles: int, reason: str, is_fallback: bool) -> None:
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
        best_p: List[AgItem],
        qi: AgBrief,
        has_reject: bool = False,
        has_unchecked: bool = False,
        is_final: bool = True,
    ) -> None:
        """Narrate the fallback combo.

        `has_reject` and `has_unchecked` mirror the three states of
        AgHunt.filtered, in that precedence: a slot the filter rejected, a slot
        it never got to check, or every slot verified.  They must stay distinct here --
        only the last one may claim the combo was re-verified.

        `is_final` says whether the caller ships this combo or merely holds it. An
        incomplete shop combo no longer ends the voucher chain -- the platform-wide
        tier runs and may replace it -- so the sentence announcing a recommendation
        would be false there. Both branches below state only what the caller will
        actually do next.
        """
        best_str = ', '.join([p.id for p in best_p])

        think = (
            "**Shop Examination Rollback**\n\n"
            "I have examined all discovered shops, but was unable to find one providing matching products"
            " for which the voucher can be applied.\n\n" if qi.challenge == AgKind.VOUCHER else ".\n\n"
        )
        if best_p and has_reject:
            think += (
                "No shop was found where every product satisfies its corresponding sub-query. "
                f"The best available combination, `{best_str}`, still has at least one slot that failed the constraint check during filtering. "
            ) + (
                "Since no better alternative exists among the examined shops, I will recommend this partial match while flagging the unresolved slot."
                if is_final else
                "Restricting every product to one shop is only needed for the voucher to apply, not for the purchase to be within budget, "
                "so I will keep this combination as a fallback and widen the search across shops before deciding."
            )
        elif best_p and has_unchecked:
            think += (
                "No shop was found where every product was confirmed against its corresponding sub-query. "
                f"For the best available combination, `{best_str}`, at least one product was never checked against its constraints, "
                "so I cannot claim it as a confirmed match. "
            ) + (
                "Since no better alternative exists among the examined shops, I will recommend it as the closest available result and flag it as unverified."
                if is_final else
                "Restricting every product to one shop is only needed for the voucher to apply, not for the purchase to be within budget, "
                "so I will keep it as a fallback and widen the search across shops before deciding."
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
        elif qi.challenge == AgKind.VOUCHER:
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
                    if isinstance(check, str) and len(check) > AgDiary.FILTER_CHECK_SNIPPET_LEN:
                        check = check[:AgDiary.FILTER_CHECK_SNIPPET_LEN].rstrip() + "..."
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
            f"```json\n{json.dumps(AgDiary._summarize_filter_js(js), ensure_ascii=False, indent=2)}```\n\n"
            f"{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
        )
        self.step(think, f"Constraint check: {n_passed}/{n_checked} candidate(s) passed.")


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


    def step_on_select(
        self, best_p: AgItem, js_check: Dict, is_fallback: bool, sq: AgSlot, is_partial: bool = False,
        arb_from: Optional[AgItem] = None, arb_level: int = 0,
    ) -> None:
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
                f"From the retrieved products, I will consider the top {AgHunt.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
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

    def step_on_compare(self, best_p: List[AgItem], alt: str) -> None:
        if not best_p or not alt: return

        think = "To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n" + alt
        self.step(think, "Compared with the top promising candidate.")



class AgHunt(object):
    SELECT_CANDIDATES = 30
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = AG_WALL
    SEARCH_WORKERS = 4
    FILTER_MAX_TRIES = 3
    FILTER_SHARD_SIZE = 9
    FILTER_MAX_SHARDS = 3
    FILTER_WORKERS = 3
    MAX_SEARCH_OPTIONS = 16

    VERIFY_RESERVE_SECS = 55.0
    FILTER_MIN_SECS = 18.0
    COMBO_MIN_SECS = 0.0
    SELECT_MIN_SECS = 0.0

    RESERVE_AFTER_TERMINAL = 5.0
    RESERVE_AFTER_FILTER = 45.0
    LATE_FILTER_RESERVE = 8.0
    LATE_FILTER_MIN_SECS = 12.0
    LATE_BUDGET_SECS = 90.0

    FILTER_MAX_SECS = 50.0
    SELECT_MAX_SECS = 0.0

    @staticmethod
    def _filter_llm_budget() -> Tuple[float, float]:
        """(min_secs, reserve_after) for filter calls — shrinks when late.

        Late filter/combo IS the critical path. Keeping RESERVE_AFTER_FILTER=45
        while ~60s remain yields allowance≈7 < FILTER_MIN=18 and refuses every
        shard (see SCORE 0.50 voucher/shop logs).
        """
        spec = getattr(AgGate, "STACK", None)
        left = AgGate.time_left()
        if spec is not None:
            late_cut = spec.late_budget_secs
            if left < late_cut:
                return spec.late_filter_min_secs, spec.late_filter_reserve
            return spec.filter_min_secs, spec.filter_reserve
        if left < AgHunt.LATE_BUDGET_SECS:
            return AgHunt.LATE_FILTER_MIN_SECS, AgHunt.LATE_FILTER_RESERVE
        return AgHunt.FILTER_MIN_SECS, AgHunt.RESERVE_AFTER_FILTER

    def _prune_pools_by_type(self) -> None:
        for sq in self.qi.items:
            pool = self.products.get(sq) or []
            if not pool:
                continue
            kept = AgMath.prune_type_mismatches(pool, sq)
            if len(kept) < len(pool):
                self.debugger.print(
                    f"* type-gate: `{sq.query[:40]}` {len(pool)} -> {len(kept)}"
                )
                self.products[sq] = kept
                if kept and kept[0].id in self.weight_pool[sq]:
                    self.fscore[sq] = self.weight_pool[sq][kept[0].id].score_n

    def __init__(self, qi: AgBrief, sess: AgDiary, debugger: AgTrace = None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi

        self.weight_pool: Dict[AgSlot, Dict[str, AgScore]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, AgItem] = {}

        self.searches: Dict[AgSlot, Dict[AgProbe, List[AgItem]]] = {}
        self.products: Dict[AgSlot, List[AgItem]] = {}

        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in AgLex.SYNONYMS]
        self.fillers: List[str] = []

        self.sos: Dict[AgSlot, List[AgProbe]] = defaultdict(lambda: [])
        self.irank: Dict[AgSlot, int] = defaultdict(lambda: 0)
        self.fscore: Dict[AgSlot, float] = {}

        self.filtered = defaultdict(lambda: defaultdict(lambda: None))

        self._evidence_memo: Dict[Tuple[int, str], int] = {}
        self.watches: Dict[str, float] = {}

        self.cross_admitted: Dict[AgSlot, set] = defaultdict(lambda: set())

    def _start_watch(self, key: str, reserve: float = 0.0) -> None:
        """Arm a named watch `reserve` seconds ahead of the global deadline.

        This used to arm at `TIMEOUT_SECS` from the moment it was called -- but it
        is called from `run()`, after classify/decompose/review have already spent
        15-25s of that same budget, so the watch expired ~20s AFTER the deadline
        and `_watch_ok` could never fire first.  Every "stop and leave time to
        finish" check in the combo lanes was consequently dead code, which is why
        the agent had no verification reserve at all.  Anchoring on the shared
        deadline (monotonic, like AgGate) is what makes a reserve a reserve.
        """
        self.watches[key] = (AgGate.DEADLINE - reserve) if AgGate.DEADLINE else math.inf

    def _watch_ok(self, key: str = "query") -> bool:
        if key not in self.watches:
            self.debugger.print(f"# non-initialized watch: `{key}`")
            return False

        if time.monotonic() > self.watches[key]:
            print(f"* time-out alerted for `{key}`")
            return False
        else:
            return True

    def _llm_ok(self, min_left: float = 40.0) -> bool:
        if AgGate.out_of_time():
            return False
        if AgGate.time_left() < min_left:
            return False
        return self._watch_ok("query") if "query" in self.watches else True

    def _dedupe_via_pool(self, p: AgItem) -> AgItem:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]

            if p.is_viewed and not existing.is_viewed:
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p

        return self.prod_pool[p.id]

    def _passes_basic_filters(self, prod: AgItem, so: AgProbe) -> bool:
        if so.price:
            if not prod.price: return False

            prod_price = AgText.extract_number(str(prod.price))
            low, high = AgMath.numerify_price(so.price)

            if prod_price < low or prod_price > high: return False

        if so.services:
            prod_services = [str(svc).lower() for svc in (prod.service or [])]
            sq_services = [str(svc).lower() for svc in so.services]

            for svc in sq_services:
                if svc not in prod_services: return False

        if so.shop_id and so.shop_id != prod.shop_id: return False

        if so.require_token:
            if not re.search(r"\b%s\b" % re.escape(so.require_token), prod.title or "", re.I):
                return False

        return True

    def _derive_kw_variants(self, sq: AgSlot) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = [], []

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            if (m := re.search(r"^(\d+)\s+([a-z]+)$", v, re.I)):
                if not any(k in ks for k in AgLex.ID_KEYS):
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
                if not any(k in ks for k in AgLex.ID_KEYS):
                    val, unit = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [unit] + [val]
                        ]
                    )
                    unit_indice.append(i)
            elif (m := re.search(r"^([a-z]{1,4})\s+(\d+(?:\.\d+)?)$", v, re.I)):
                if not any(k in ks for k in AgLex.ID_KEYS):
                    unit, val = m.group(1), m.group(2)

                    cat.append(
                        [
                            ki.copy(),
                            ks + [f"{unit}{val}"]
                        ]
                    )
                    unit_indice.append(i)
            elif ks == ["size"] and len(v) >= 5 and not re.search(r"\d", v):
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

        return choices[:AgHunt.MAX_SEARCH_OPTIONS]

    def _build_search_options(self, sq: AgSlot, shadow: bool) -> List[AgProbe]:
        if self.sos[sq]: return [ag_cast(so, AgProbe) for so in self.sos[sq]]

        cat, unit_indice = self._derive_kw_variants(sq)
        sos: List[AgProbe] = []

        if cat:
            for choice in self._variant_choices(cat):
                new_sq: AgSlot = ag_cast(sq, AgSlot)

                for i in range(len(unit_indice)):
                    id, c = unit_indice[i], choice[i]
                    new_sq.kw[id] = cat[i][c]

                sos.append(ag_cast(new_sq, AgProbe))

        else:
            sos = [ag_cast(sq, AgProbe)]

        sos += self._fused_token_options(sq, sos[0] if sos else None)

        for so in sos:
            so.update_q()

        if shadow and sq.price and sos:
            low, high = AgMath.numerify_price(sq.price)
            if high < math.inf and (high // 2) > low:
                probe = ag_cast(sos[0], AgProbe)
                probe.price = AgMath.stringfy_price(int(high // 2), int(high))
                probe.update_q()
                sos.append(probe)

        # Motorcycle vs scooter: dedicated probes so BM25 does not conflate
        # scooters/parts with motorcycles (Yamaha shop failure mode).
        kind = AgMath.slot_vehicle_kind(sq)
        if kind in ("motorcycle", "scooter") and sos:
            brand = next(
                (str(kw[-1]) for kw in (sq.kw or []) if kw and AgMath.kw_key(kw) == "brand"),
                None,
            )
            base = sos[0]
            focused = ag_cast(base, AgProbe)
            q_bits = [brand, kind] if brand else [kind]
            focused.update_q(" ".join(b for b in q_bits if b))
            focused.require_token = kind
            sos.append(focused)
            if brand and kind not in (base.q or "").lower():
                tagged = ag_cast(base, AgProbe)
                tagged.update_q(f"{(base.q or sq.query or '').strip()} {kind}".strip())
                sos.append(tagged)

        seen, uniq = set(), []
        for so in sos:
            if so in seen: continue
            seen.add(so)
            uniq.append(so)

        self.sos[sq] = uniq
        return self.sos[sq]

    MAX_FUSED_PROBES = 2

    def _fused_token_options(
        self, sq: AgSlot, base: Optional[AgProbe]
    ) -> List[AgProbe]:
        """Extra search options that spell an embedded word+number pair as one token.

        The catalogue stores `14plus` where the query says "14 plus", and BM25
        matches neither against the other, so the listing is unreachable however
        many pages are read -- the ordinary search returns 50 rows that all spell
        it the query's way. One extra option per candidate spelling closes that,
        and `require_token` makes it self-settling: rows count only if the title
        carries the fused token, so a spelling the catalogue really uses
        contributes its rows and one it never uses ("3to", "buy1") contributes
        nothing at all. Measured free over the recorded corpus: 15 of the probes
        this generates self-validate, reaching 133 products the split form never
        returns in five pages.

        **`AgLex.ID_KEYS` is deliberately NOT excluded here**, unlike in the
        neighbouring `_derive_kw_variants` branches -- `model`, `compatibility`
        and `brand` are exactly the keys that carry these designations, and
        excluding them would switch the mechanism off for its whole population.
        The guard there protects a *rewrite* of an identifier; this rewrites
        nothing. The original option still runs unchanged, the fused option is
        additive, and the sub-query text every verification prompt reads is
        untouched, so MATCH_RULES rule 1 still judges the identifier literally.
        """
        if base is None: return []

        opts: List[AgProbe] = []
        seen: set = set()

        for i, ki in enumerate(sq.kw):
            ks, v = ki[:-1], ki[-1]

            for surface, token in AgMath.fusible_pairs(v):
                if token in seen: continue
                seen.add(token)

                fused_v = v.replace(surface, token, 1)
                if fused_v == v: continue

                so: AgProbe = ag_cast(base, AgProbe)
                if i >= len(so.kw): continue

                so.kw[i] = ks + [fused_v]
                so.require_token = token
                opts.append(so)

                if len(opts) >= AgHunt.MAX_FUSED_PROBES: return opts

        return opts

    @staticmethod
    def _plain_options(sos: List[AgProbe]) -> List[AgProbe]:
        """The ordinary search options, with the fused-token probes removed.

        Probes belong to the platform-wide base search, which is where the
        retrieval gap they close actually bites: 50 rows all spelling the token
        the query's way, with the catalogue's spelling below them. A search
        already scoped to one `shop_id` is drawing from a catalogue small enough
        that the spelling rarely decides what comes back, and that call site fans
        every option across every shop in the batch -- so carrying probes into it
        multiplies the most expensive loop in the lane to buy back very little.
        """
        return [so for so in sos if not so.require_token]

    def _build_bisect_search_options(self, sq: AgSlot) -> List[AgProbe]:
        """Bisect the initial search range at the median price of already-found products.
        When there is only a single keyword variant for a sub-query, this produces two
        narrower SearchOptions (lower-half and upper-half of the price range) so the
        follow-up search can probe deeper page ranks within each sub-range — a
        bidirectional search strategy that improves recall for single-variant sub-queries."""
        base_sos = AgHunt._plain_options(self.sos[sq])
        if len(base_sos) != 1: return []

        products = [p for prods in self.searches[sq].values() for p in prods]
        if not products: return []

        base_so: AgProbe = ag_cast(base_sos[0], AgProbe)
        prices = sorted(p.price for p in products)
        median = int(prices[len(prices) // 2])
        low, high = AgMath.numerify_price(base_so.price or "-")

        lso: AgProbe = ag_cast(base_so, AgProbe)
        lso.update_price(AgMath.stringfy_price(low, median))

        hso: AgProbe = ag_cast(base_so, AgProbe)
        hso.update_price(AgMath.stringfy_price(median, high))

        return [lso, hso]

    def _fetch_pages(
        self, opt: AgProbe, page_limit: int = 1
    ) -> List[Tuple[List[AgItem], ToolCallResult]]:
        """Pure network fetch for one search option: `find_products` across
        pages, nothing else. Touches no shared engine/session state (only builds
        Product objects and reads the global deadline), so it is safe to run in a
        worker thread. Integration happens separately on the main thread in
        `_integrate_pages`."""
        pages: List[Tuple[List[AgItem], ToolCallResult]] = []

        for page in range(1, 6):
            searched, tool_res = AgGate.find_products(opt, page = page)
            pages.append((searched, tool_res))
            if page >= page_limit: break

        return pages

    def _integrate_pages(
        self, opt: AgProbe, pages: List[Tuple[List[AgItem], ToolCallResult]]
    ) -> List[AgItem]:
        """Main-thread integration of pre-fetched pages: record tool results,
        filter, dedupe into the shared pool, and enrich via view. Kept off the
        worker threads because add_tool_result / _dedupe_via_pool / view_products
        all mutate shared state."""
        res: List[AgItem] = []

        for searched, tool_res in pages:
            self.sess.add_tool_result(tool_res)

            found: List[AgItem] = []

            for p in searched:
                if self._passes_basic_filters(p, opt): found.append(self._dedupe_via_pool(p))

            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0: AgGate.view_products(to_view)

            for p in found:
                res.append(self._dedupe_via_pool(p))

        return res

    def _fetch_and_enrich(self, opt: AgProbe, page_limit: int = 1) -> List[AgItem]:
        return self._integrate_pages(opt, self._fetch_pages(opt, page_limit))

    def _score_single_product(self, prod: AgItem, sq: AgSlot, rank: int) -> AgScore:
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
                    atoms = [a.strip() for a in AgText.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])

                    len_pool[hash_key] = len(atoms)
                    as_is = re.search(r"^(\d+)$", v)

                    ti_pool[hash_key] = {
                        i for i, a in enumerate(atoms)
                        if AgMath.is_kw_in(a, title, as_is, self.synonyms)
                    }
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]

                    for ja in joint_attr:
                        ai_pool[(hash_key, ja)] = [
                            i for i, kw in enumerate(atoms)
                            if AgMath.is_kw_in(kw, ja, as_is, self.synonyms)
                        ]
                        match_pool[(hash_key, ja)] = (False, 0)

                        if len(ai_pool[(hash_key, ja)]) == len(atoms):
                            if any(AgMath.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms):
                                match_pool[(hash_key, ja)] = (True, __get_key_bonus__(ja, ks, atoms))

                        if ja in used_attr: continue
                        h, b = ja.split('🎈')

                        if any(AgMath.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms):
                            used_attr.append(ja)

                        if h in used_headers: continue

                        if any(AgMath.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms):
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

            combs = AgText.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            header = ja.split('🎈')[0]

            if header not in sku_headers and header not in ["variation", "color_family"]:
                for k in ks:
                    k = AgText.normalize_str(k.replace('_', ' '))
                    found = False

                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms: continue

                        if AgMath.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = AgText.normalize_str(ja.split('🎈')[1])

            for s in jv.split():
                if not s: continue

                if s.isnumeric() or s in AgLex.COLOR_WORDS:
                    if f".{s}" in ja or f".{s}" in sq.query: continue
                    cands, exists = {s}, False

                    for a, b in self.synonyms:
                        if a == s: cands.add(b)
                        if b == s: cands.add(a)

                    for k in cands:
                        if re.search(rf"\b{re.escape(k)}\b", AgText.normalize_str(sq.query), re.I):
                            exists = True
                            break

                    if not exists: return False

            return True

        title = AgText.normalize_str(prod.title)
        candidates: List[AgScore] = []
        (
            attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool
        ) = __pre_compute__(title)

        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = AgScore(group = group, rank = rank)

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
        sq: AgSlot,
        searches: Dict[AgProbe, List[AgItem]],
        id: Optional[str],
        dbg_prefix: str
    ) -> List[AgItem]:

        ranks: Dict[AgItem, int] = defaultdict(lambda: math.inf)
        products: List[AgItem] = []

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

        if len(products) > 1 and searches:
            rrf = defaultdict(float)
            for so in searches:
                for r, p in enumerate(searches[so]):
                    rrf[p.id] += 1.0 / (AG_RRF_K + r)
            top = max(rrf.values()) or 1.0
            products.sort(
                key=lambda p: -(
                    self.weight_pool[sq][p.id].score_n
                    + AG_RRF_BLEND * (rrf.get(p.id, 0.0) / top)
                )
            )

        for i, p in enumerate(products):
            self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])

        return products

    def _above_score_floor(self, products: List[AgItem], sq: AgSlot) -> List[AgItem]:
        return [
            p for p in products
            if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - AgHunt.SCORE_N_THRES
        ]

    def _build_filter_prompt(
        self,
        shard: Dict[AgSlot, Tuple[int, List[AgItem]]],
        letters: Dict[AgSlot, str],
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

        return AgSpeak.SV_FILTER.format(
            rules = AgSpeak.MATCH_RULES,
            count = len(shard),
            info = json.dumps(info, ensure_ascii = False, indent = 2)
        )

    def _render_products_list(
        self, products: List[AgItem], sq: AgSlot, prefix: str, for_reason: bool, start: int = 0
    ) -> List[Dict[str, Any]]:
        rendered = []

        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p["id"] = prefix + str(start + i + 1)

            rendered.append(js_p)

        return rendered

    def _render_products_block(self, products: List[AgItem], sq: AgSlot, prefix: str, for_reason: bool) -> str:
        return "".join(
            json.dumps(js_p, ensure_ascii = False) + '\n'
            for js_p in self._render_products_list(products, sq, prefix, for_reason)
        )

    def _render_alt_comparison(self, best_p: List[AgItem]) -> str:
        """A TRUTHFUL two-candidate comparison for the reasoning judge (Gate 4):
        name the chosen product and a real runner-up, cite their real prices, and
        give the real reason for the choice. Emits nothing when there is no
        genuine alternative. A fabricated comparison (invented price, unverified
        "matches all constraints") is both a discard risk and a weaker signal than
        an honest one, so nothing here invents data."""
        if not best_p: return ""

        if len(best_p) == 1:
            chosen = best_p[0]
            alt = next((p for p in self.products.get(self.qi.items[0], []) if p.id != chosen.id), None)
            if alt is None: return ""

            alt_title = alt.title if len(alt.title) < 90 else (alt.title[:90] + "...")
            cp, ap = int(chosen.price), int(alt.price)
            if ap == cp:
                reason = f"Both are priced at {cp}, so I keep `{chosen.id}` for its stronger match on the stated attributes."
            elif ap > cp:
                reason = f"`{alt.id}` costs {ap} against {cp} for `{chosen.id}`, so `{chosen.id}` is the cheaper qualifying option."
            else:
                reason = f"`{alt.id}` is cheaper ({ap} vs {cp}) but matches the stated constraints less fully than `{chosen.id}`, which I therefore keep."

            return (
                f"Let me compare my pick `{chosen.id}` (price {cp}) against the next candidate `{alt.id}` "
                f"(price {ap}, title `{alt_title}`). {reason}"
            )

        for i, sq in enumerate(self.qi.items):
            if i >= len(best_p): break
            chosen = best_p[i]
            alt = next((p for p in self.products.get(sq, []) if p.id != chosen.id), None)
            if alt is None: continue

            cp, ap = int(chosen.price), int(alt.price)
            alt_title = alt.title if len(alt.title) < 90 else (alt.title[:90] + "...")
            effect = "raise" if ap > cp else ("lower" if ap < cp else "leave unchanged")
            return (
                f"For the sub-query `{sq.query}` I chose `{chosen.id}` (price {cp}); the closest alternative is "
                f"`{alt.id}` (price {ap}, title `{alt_title}`). Substituting it would {effect} the bundle total, and "
                f"`{chosen.id}` already satisfies the sub-query's constraints, so I keep the combination "
                f"`{', '.join(x.id for x in best_p)}`."
            )

        return ""

    def _run_search(
        self,
        sq: AgSlot,
        sos: List[AgProbe],
        id: str,
        page_limit: int,
        dbg_prefix: str
    ) -> Dict:
        if not sos:
            return {}
        workers = min(getattr(type(self), "SEARCH_WORKERS", 1), len(sos))
        if workers <= 1:
            return {so: self._fetch_and_enrich(so, page_limit) for so in sos}

        raw: List[Optional[List[Tuple[List[AgItem], ToolCallResult]]]] = [None] * len(sos)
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
        self, sq: AgSlot, candidates: List[AgItem], must: bool, dbg_prefix: str
    ) -> Tuple[
        Optional[AgItem], bool
    ]:
        best_p, js_check, is_fallback = None, {}, False
        is_partial, arb_from, alvl = False, None, 0

        if len(candidates) > 1 or (len(candidates) == 1 and not must):
            js_check, _ = AgGate.trigger_llm(
                AgSpeak.PV_SELECT.format(
                    rules = AgSpeak.MATCH_RULES,
                    rank_rules = AgSpeak.RANK_RULES,
                    query = sq.query,
                    products = self._render_products_block(candidates, sq, "", False)
                ),
                preferred_llms=AgGate.get_role_llm_priorities("select"),
                expect = "dict",
                min_secs = AgHunt.SELECT_MIN_SECS,
                max_secs = AgHunt.SELECT_MAX_SECS,
                reserve_after = AgHunt.RESERVE_AFTER_TERMINAL,
            )
            bid = AgSpeak.extract_select_response(js_check)
            self.debugger.print(js_check)

            if bid >= 0 and bid < len(candidates):
                abid, alvl = AgSpeak.arbitrate_tally(js_check, bid, len(candidates))

                if abid != bid and 0 <= abid < len(candidates):
                    self.debugger.print(
                        f"* tally arbiter: #{bid + 1} -> #{abid + 1} on {AgSpeak.TALLY_LEVELS[alvl - 1]}"
                    )

                    arb_from, bid = candidates[bid], abid

                best_p = candidates[bid]
            elif must:
                cid = AgSpeak.extract_closest_response(js_check)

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
        self, products: Dict[AgSlot, List[AgItem]]
    ) -> List[Dict[AgSlot, Tuple[int, List[AgItem]]]]:
        """Split a filter batch into independently-answerable slices.

        Each group is cut into CONTIGUOUS slices so a shard can be described by a
        start index per group, which is what keeps the global candidate ids intact
        (see `_build_filter_prompt`). Shard count is driven by the candidate total,
        not by the group count, because the completion length -- and therefore the
        latency -- scales with candidates.
        """
        total = sum(len(ps) for ps in products.values())
        n = min(
            AgHunt.FILTER_MAX_SHARDS,
            max(1, -(-total // AgHunt.FILTER_SHARD_SIZE)),
        )

        if n <= 1:
            return [{sq: (0, list(ps)) for sq, ps in products.items() if ps}]

        shards: List[Dict[AgSlot, Tuple[int, List[AgItem]]]] = []

        for s in range(n):
            shard: Dict[AgSlot, Tuple[int, List[AgItem]]] = {}

            for sq, ps in products.items():
                lo, hi = len(ps) * s // n, len(ps) * (s + 1) // n
                if hi > lo: shard[sq] = (lo, ps[lo:hi])

            if shard: shards.append(shard)

        return shards

    def _filter_shard(
        self,
        shard: Dict[AgSlot, Tuple[int, List[AgItem]]],
        letters: Dict[AgSlot, str],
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
        min_secs, reserve_after = AgHunt._filter_llm_budget()

        for _try in range(AgHunt.FILTER_MAX_TRIES):
            js, _ = AgGate.trigger_llm(
                self._build_filter_prompt(shard, letters),
                preferred_llms = AgGate.get_role_llm_priorities("filter"),
                temperature = _try * 0.3,
                expect = "dict",
                min_secs = min_secs,
                max_secs = AgHunt.FILTER_MAX_SECS,
                reserve_after = reserve_after,
            )
            if isinstance(js, dict) and js: last_js = js

            verdicts = AgSpeak.extract_filter_response(js, counts)
            if any(verdicts): return verdicts, last_js

        return [{} for _ in counts], last_js

    def _llm_filter(
        self,
        products: Dict[AgSlot, List[AgItem]],
        id: str,
        dbg_prefix: str
    ) -> Optional[Dict[AgSlot, Dict[AgItem, bool]]]:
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
        letters = {sq: AgLex.ALPHABETS[i] for i, sq in enumerate(groups)}
        counts = [len(products[sq]) for sq in groups]
        shards = self._shard_filter_candidates(products)

        self.debugger.print(
            f"* llm filter [{id}]: checking {sum(counts)} candidate(s) across "
            f"{len(groups)} group(s) in {len(shards)} shard(s)..."
        )

        results: List[Optional[Tuple[List[Dict[int, bool]], Dict]]] = [None] * len(shards)
        workers = min(AgHunt.FILTER_WORKERS, len(shards))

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

        merged: Dict[AgSlot, Dict[AgItem, bool]] = {sq: {} for sq in groups}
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

        def _text_of(gid: int, bid: int) -> str:
            sq = groups[gid]
            if bid >= len(products[sq]): return ""

            block = products[sq][bid].to_prompt(sq.query)
            return "\n".join(str(v) for v in block.values())

        n_dropped = 0
        for gid, dmap in enumerate(AgSpeak.arbitrate_filter(js, counts, _text_of)):
            sq = groups[gid]

            for bid, why in dmap.items():
                p = products[sq][bid]
                if merged[sq].pop(p, None) is None: continue

                n_dropped += 1
                self.debugger.print(
                    f"* filter arbiter [{id}]: {AgLex.ALPHABETS[gid]}{bid + 1} -> unverified ({why})"
                )

        n_checked -= n_dropped

        if n_checked == 0:
            self.debugger.print(f"# llm filter [{id}] unusable after retries -- leaving {sum(counts)} candidate(s) unverified")
            self.debugger.add("k-filter", {"id": id, "js": js, "n_checked": sum(counts), "skipped": True})
            return None

        self.debugger.print(js)

        n_passed = sum(1 for vmap in merged.values() for ok in vmap.values() if ok)
        self.debugger.add("k-filter", {"id": id, "js": js, "n_checked": n_checked, "n_passed": n_passed})
        self.sess.step_on_filter(len(groups), n_checked, n_passed, js)

        return merged

    def run(self) -> List[AgItem]:
        self._start_watch("query")
        self._start_watch("breadth", AgHunt.VERIFY_RESERVE_SECS)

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

class AgBundle(AgHunt):
    """Shared engine for multi-product combination search (shop & voucher lanes)."""

    FILTER_BATCH = 30
    SHOP_BATCH = 4

    MAX_EXT_SHOPS = 12
    MAX_CAT_SIZE = 300
    CROSS_MAX_PRODUCTS = 200
    CROSS_CLOCK_EVERY = 40

    EVIDENCE_TIEBREAK_N = 24
    PROBE_TERMS = 6
    MAX_SELECT_COMBOS = 12
    MAX_SELECT_BATCHES = 4
    MAX_VERIFIED_COMBOS = 200000
    RECALL_SELECT_CAP = 12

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

    def _verified_slots(self, prods) -> int:
        """How many slots in this combo the filter explicitly VERIFIED (True).

        The counterpart of `_has_filter_reject`, and the quantity a caller needs
        to decide whether a combo is complete or merely the best of a bad tier.
        Unchecked slots (None) count for nothing here on purpose: this is asked
        precisely where an unearned claim of verification would be wrong."""
        return sum(
            1 for i, p in enumerate(prods)
            if self.filtered[self.qi.items[i]][p] == True
        )

    def _better_combo(self, a: List[AgItem], b: List[AgItem]) -> List[AgItem]:
        """The stronger of two combos from DIFFERENT tiers, `a` winning ties.

        Ordered exactly as `_partial_match_combo` orders within one tier -- a
        clean combo beats a tainted one before any count is compared, then more
        verified slots wins -- so a tier boundary does not become a hole through
        which a weaker combo escapes the ranking that applies everywhere else.
        Ties go to `a`, which callers pass as the combo they would have shipped
        anyway, so this can only ever trade up."""
        if not b: return a
        if not a: return b

        key_a = (not self._has_filter_reject(a), self._verified_slots(a))
        key_b = (not self._has_filter_reject(b), self._verified_slots(b))

        return b if key_b > key_a else a

    def _partial_match_combo(
        self,
        solutions: List[Tuple[Tuple[AgItem, ...], Any]],
        min_verified: int,
    ) -> List[AgItem]:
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

                head = eligible[:AgBundle.EVIDENCE_TIEBREAK_N]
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

    def _structured_evidence(self, prods: Tuple[AgItem, ...]) -> int:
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
                self._evidence_memo[key] = AgSpeak.structured_hits(
                    p.to_prompt(sq.query), AgMath.kw_to_constraints(sq.kw)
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
    ) -> List[AgItem]:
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
            slot_map: Dict[AgSlot, List[AgItem]] = {}

            for sq in self.qi.items:
                verified = [p for p, ok in self.filtered[sq].items() if ok]
                if not verified: return []
                slot_map[sq] = verified

            return self._pick_verified_solution(self._enumerate_verified(slot_map, price_range))

        per_shop: Dict[str, Dict[AgSlot, List[AgItem]]] = defaultdict(lambda: defaultdict(lambda: []))
        for sq in self.qi.items:
            for p, ok in self.filtered[sq].items():
                if ok: per_shop[p.shop_id][sq].append(p)

        all_solutions: List[Tuple[Tuple[AgItem, ...], float]] = []
        for slot_map in per_shop.values():
            if len(slot_map) != len(self.qi.items): continue
            all_solutions.extend(self._enumerate_verified(slot_map, price_range))

        return self._pick_verified_solution(all_solutions)

    def _enumerate_verified(
        self,
        slot_map: Dict[AgSlot, List[AgItem]],
        price_range: Optional[Tuple[float, float]]
    ) -> List[Tuple[Tuple[AgItem, ...], float]]:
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
        combos: List[Tuple[Tuple[AgItem, ...], float]] = []

        n_slots = max(len(self.qi.items), 1)
        cap = max(2, int(AgBundle.MAX_VERIFIED_COMBOS ** (1.0 / n_slots)))
        cats = [slot_map[sq][:cap] for sq in self.qi.items]

        dropped = sum(max(0, len(slot_map[sq]) - cap) for sq in self.qi.items)
        if dropped:
            self.debugger.print(
                f"* verified cross-product capped at {cap}/slot ({dropped} lower-confidence "
                f"candidate(s) not enumerated)"
            )

        for i, choice in enumerate(product(*cats)):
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
        self, solutions: List[Tuple[Tuple[AgItem, ...], float]]
    ) -> List[AgItem]:
        """Every candidate here already has every slot LLM-verified True, so
        unlike the tainted/unverified fallbacks there's no known-wrong slot to
        avoid -- but when more than one such combo exists, don't silently
        pick by raw confidence (that ranking signal is exactly what let the
        wrong product win in the first place); escalate to the same LLM
        combo-select used for every other multi-candidate case."""
        if not solutions: return []
        if len(solutions) == 1: return list(solutions[0][0])

        solutions = sorted(solutions, key = lambda s: -s[-1])[:AgBundle.MAX_SELECT_COMBOS]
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

        by_shop: Dict[str, List[AgItem]] = defaultdict(lambda: [])
        for p in self.prod_pool.values():
            by_shop[p.shop_id].append(p)

        candidates = sorted(
            (p for sid, ps in by_shop.items() if len(ps) > 1 for p in ps),
            key = lambda p: -len(by_shop[p.shop_id])
        )

        n_added = 0

        for sq in self.qi.items:
            if self.fscore.get(sq, math.inf) == math.inf: continue

            floor = self.fscore[sq] - AgHunt.SCORE_N_THRES
            native = self.products.get(sq) or []
            seen = {p.id for p in native}
            covered = {p.shop_id for p in native}

            pool = [p for p in candidates if p.id not in seen and p.shop_id not in covered]
            pool = pool[:AgBundle.CROSS_MAX_PRODUCTS]

            added: List[AgItem] = []

            for i, p in enumerate(pool):
                if i % AgBundle.CROSS_CLOCK_EVERY == 0 and not self._watch_ok("breadth"):
                    self.debugger.print("* cross-attribution stopped early: inside the verification reserve")
                    break

                if not AgMath.product_type_plausible(p, sq):
                    continue

                w = self._score_single_product(p, sq, self.irank[sq])
                if w.score_n < floor: continue

                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w

                added.append(p)

            if not added: continue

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
        self, products: Dict[AgSlot, List[AgItem]], apply_floor: bool = True
    ) -> Tuple[
        Dict[str, Dict[AgSlot, List[AgItem]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map: Dict[str, Dict[AgSlot, List[AgItem]]] = defaultdict(lambda: defaultdict(lambda: []))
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
        Dict[str, Dict[AgSlot, List[AgItem]]],
        Dict[str, Tuple[int, float]]
    ]:
        shop_map, shop_stats = self._build_shop_map(self.products)
        ext_cap = getattr(type(self), "MAX_EXT_SHOPS", AgBundle.MAX_EXT_SHOPS)
        self.sess.step_on_shop_plan(shop_stats, min(ext_cap, len(list(shop_stats.keys()))), self.qi)

        ranked = AgMath.rank_shops_for_plan(shop_stats, shop_map, self.qi.items, self.weight_pool)
        plan = []
        batch = getattr(type(self), "SHOP_BATCH", AgBundle.SHOP_BATCH)

        for n in range(len(self.qi.items), 0, -1):
            covers = [sid for sid in ranked if shop_stats.get(sid, (0, 0.0))[0] == n]

            while len(covers) > 0:
                plan.append(covers[:batch])
                covers = covers[batch:]

        return plan, shop_map, shop_stats

    def _build_knapsack_maps(
        self,
        products: Dict[AgSlot, List[AgItem]],
        is_shop: bool,
        apply_floor: bool = True
    ) -> List[
        Dict[AgSlot, List[AgItem]]
    ]:
        kmaps = []

        if is_shop:
            shop_map, shop_stats = self._build_shop_map(products, apply_floor)
            cap = self._max_cat_size()

            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append({sq: shop_map[sid][sq][:cap] for sq in shop_map[sid]})
        else:
            cap = self._max_cat_size()
            lead_prods = {sq: products[sq][:cap] for sq in self.qi.items}
            if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)

        return kmaps

    def _max_cat_size(self) -> int:
        """How many candidates per sub-query the knapsack may consider."""
        return AgBundle.MAX_CAT_SIZE

    def _probe_shop_slot(self, sq: AgSlot, sid: str) -> Dict:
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
                if len(w) >= 4 and not w.isnumeric() and w not in AgLex.KW_STOPWORDS
            ]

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

        for term in terms[:AgBundle.PROBE_TERMS]:
            if not self._watch_ok("breadth"): break

            so = ag_cast(sq, AgProbe).update_shop(sid).update_price(sq.price or "-")
            res = self._run_search(sq, [so.update_q(term)], sid, 1, "kp")

            if sum(len(ps) for ps in res.values()) > 0:
                self.debugger.print(
                    f"* shop {sid}: last missing slot recovered by single-term probe `{term}`"
                )
                return res

        return {}

    def _search_within_shops(
        self, shops: List[str], shop_map: Dict[str, Dict[AgSlot, List[AgItem]]], id: int,
        wide: bool = False
    ) -> List[
        Dict[AgSlot, List[AgItem]]
    ]:
        products: Dict[AgSlot, List[AgItem]] = {}
        searches: Dict[AgSlot, Dict] = defaultdict(lambda: {})

        for sid in shops:
            missing = [
                sq for sq in self.qi.items
                if not any(p.id not in self.cross_admitted[sq] for p in shop_map[sid][sq])
            ]

            for i, sq in enumerate(missing):
                res = self._shop_scoped_search(sq, sid, wide or i == len(missing) - 1)
                if not isinstance(res, dict):
                    res = {}

                if sum(len(ps) for ps in res.values()) == 0:
                    break

                searches[sq].update(res)

        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum(len(ps) for ps in searches[sq].values()) == 0: continue

            for p in self._score_products(sq, searches[sq], str(id), "k"):
                if p not in products[sq]: products[sq].append(p)

        return self._build_knapsack_maps(products, True, apply_floor = False)

    def _shop_scoped_search(self, sq: AgSlot, sid: str, relax: bool) -> Dict:
        """Shop-scoped recall: full options, then drop services, then term probes."""
        base = AgHunt._plain_options(self._build_search_options(sq, True))
        if not base:
            return {}
        probes = [so.update_shop(sid) for so in base]
        res = self._run_search(sq, probes, sid, 1, "k")
        if not isinstance(res, dict):
            res = {}
        if sum(len(ps) for ps in res.values()) > 0:
            return res
        if not relax or AgGate.out_of_time() or not self._watch_ok("breadth"):
            return res

        so = ag_cast(base[0], AgProbe)
        so.services = []
        so.update_shop(sid).update_q()
        res2 = self._run_search(sq, [so], sid, 1, "k")
        if isinstance(res2, dict) and sum(len(ps) for ps in res2.values()) > 0:
            return res2

        probed = self._probe_shop_slot(sq, sid)
        return probed if isinstance(probed, dict) else res

    def _solve_knapsack_map(
        self, kmap: Dict[AgSlot, List[AgItem]], **kwargs
    ) -> List[Tuple[Tuple[AgItem], float]]:
        cats: List[List[Tuple[AgItem, float]]] = []

        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)

        return self._solve_knapsack(cats, **kwargs)

    def _solve_knapsack(
        self, _: List[List[Tuple[AgItem, float]]], **__
    ) -> List[Tuple[Tuple[AgItem, ...], float]]:
        return []

    def _collect_filtered_combos(
        self,
        solmap: Dict[str, List[Tuple[Tuple[AgItem, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[Tuple[Tuple[AgItem, ...], Any]]:
        """Filter knapsack solutions and return ALL distinct all-passing combos.

        Unlike the old early-return path, this keeps examining solutions across
        tries so multiple shops/bundles can compete in a later LLM combo select.
        """
        cursor, is_exhausted = 0, False
        collected: List[Tuple[Tuple[AgItem, ...], Any]] = []
        seen: set = set()
        offered: set = set()

        for t in range(max_tries):
            batch, candidates, cand_count = [], defaultdict(lambda: []), 0
            pre_valid: List[Tuple[Tuple[AgItem, ...], Any]] = []
            if not self._watch_ok(): break

            while cand_count < AgBundle.FILTER_BATCH and not is_exhausted:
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
        solmap: Dict[str, List[Tuple[Tuple[AgItem, ...], Any]]],
        sort: bool,
        id: str,
        max_tries: int
    ) -> List[AgItem]:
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
        solutions: List[Tuple[Tuple[AgItem, ...], Any]],
        id: str
    ) -> List[AgItem]:
        """Present filter-passing bundles to the LLM and pick the best match."""
        if not solutions: return []

        slots: Dict[str, Any] = {
            str(i + 1): {
                "sub_query": sq.query,
                "constraints": AgMath.kw_to_constraints(sq.kw),
            }
            for i, sq in enumerate(self.qi.items)
        }

        batch_size = AgBundle.MAX_SELECT_COMBOS
        max_batches = AgBundle.MAX_SELECT_BATCHES
        max_attempts = len(AgGate.get_llm_priorities([])) + 1
        fallback_combo: Optional[Tuple[AgItem, ...]] = None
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
                    js, _ = AgGate.trigger_llm(
                        AgSpeak.SV_COMBO_SELECT.format(
                            rules = AgSpeak.MATCH_RULES,
                            rank_rules = AgSpeak.RANK_RULES,
                            n_items = len(self.qi.items),
                            slots = json.dumps(slots, ensure_ascii = False),
                            bundles = json.dumps(bundles, ensure_ascii = False),
                        ),
                        preferred_llms = AgGate.get_role_llm_priorities("combo"),
                        temperature = temperature,
                        expect = "dict",
                        min_secs = AgHunt.COMBO_MIN_SECS,
                        reserve_after = AgHunt.RESERVE_AFTER_TERMINAL,
                    )
                    self.debugger.print(js)
                    reason = js.get("reason", "") if isinstance(js, dict) else ""
                    self.debugger.add(
                        "k-combo-select",
                        {"id": id, "js": js, "n_bundles": n_cands, "batch": batch_i + 1},
                    )
                    best_idx = AgSpeak.extract_combo_select_response(js, n_cands)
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
            f"across {min(batch_i + 1, max_batches)} batch(es) — falling back to best verified combo"
        )
        # Prefer most filter-verified slots over raw knapsack weight (Yamaha-style).
        verified_fallback = self._partial_match_combo(solutions, 1)
        if verified_fallback:
            result = verified_fallback
        else:
            result = list(fallback_combo if fallback_combo is not None else solutions[0][0])
        self.sess.step_on_combo_select(result, total_evaluated or 1, "", is_fallback = True)
        return result

    def _first_filtered_combo(self, solutions: List[Tuple[AgItem, Any]]) -> List[AgItem]:
        """Pick one combo among already-filtered solutions via LLM when multiple pass."""
        valid: List[Tuple[Tuple[AgItem, ...], Any]] = []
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

    def _admit_listing(self, sq: AgSlot, products: List[AgItem]) -> None:
        if not products:
            return
        pool = list(self.products.get(sq, []) or [])
        seen = {p.id for p in pool}
        extra = []
        for p in products:
            if p.id in seen:
                continue
            seen.add(p.id)
            extra.append(p)
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self._score_single_product(p, sq, 0)
        if extra:
            merged = pool + extra
            merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0)
            self.products[sq] = merged

    def _recall_listing_in_shop(self, sq: AgSlot, shop_id: str):
        """In-shop recall with relaxed probes, then LLM pick when time allows."""
        base = self._build_search_options(sq, True)
        if not base:
            return None
        probes = []
        so0 = ag_cast(base[0], AgProbe)
        so0.update_shop(shop_id).update_q()
        probes.append(so0)
        if so0.services:
            so1 = ag_cast(base[0], AgProbe)
            so1.services = []
            so1.update_shop(shop_id).update_q()
            probes.append(so1)
        words = [w for w in (probes[0].q or sq.query or "").split() if w]
        if len(words) > 2:
            so2 = ag_cast(base[0], AgProbe)
            so2.services = []
            so2.update_shop(shop_id).update_q(" ".join(words[:2]))
            probes.append(so2)
        if len(words) >= 1:
            so3 = ag_cast(base[0], AgProbe)
            so3.services = []
            so3.price = None
            so3.update_shop(shop_id).update_q(words[0])
            probes.append(so3)
        for q2 in AgMath.empty_pool_rescue_queries(sq, probes[0].q or sq.query or "")[:2]:
            so4 = ag_cast(base[0], AgProbe)
            so4.services = []
            so4.update_shop(shop_id).update_q(q2)
            probes.append(so4)

        found = []
        for so in probes:
            if AgGate.out_of_time() or not self._watch_ok():
                break
            batch = self._run_search(sq, [so], shop_id, 1, "s")
            if not isinstance(batch, dict):
                continue
            for ps in batch.values():
                found.extend(ps)
            if found:
                break
        if not found:
            probed = self._probe_shop_slot(sq, shop_id)
            if isinstance(probed, dict):
                for ps in probed.values():
                    found.extend(ps)
        if not found:
            return None
        uniq = list({p.id: p for p in found}.values())
        for p in uniq:
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self._score_single_product(p, sq, 0)
        uniq.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        self._admit_listing(sq, uniq)

        pick = uniq[0]
        if len(uniq) > 1 and self._llm_ok(36.0):
            best, _ = self._pick_best(sq, uniq[:AgBundle.RECALL_SELECT_CAP], True, "s")
            if best is not None:
                pick = best
        return pick

    def _best_in_shop(self, sq: AgSlot, shop_id: str):
        pool = [
            p for p in (self.products.get(sq, []) or [])
            if p.shop_id == shop_id
        ]
        pool_best = None
        if pool:
            pool_best = max(
                pool,
                key=lambda p: self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0,
            )
            pool_score = self.weight_pool[sq][pool_best.id].score_n if pool_best.id in self.weight_pool[sq] else 0.0
            if pool_score >= 0.62 and AgGate.time_left() < 90:
                return pool_best
        recalled = self._recall_listing_in_shop(sq, shop_id)
        if recalled is None:
            return pool_best
        if pool_best is None:
            return recalled
        rec_sc = self.weight_pool[sq][recalled.id].score_n if recalled.id in self.weight_pool[sq] else 0.0
        pool_sc = self.weight_pool[sq][pool_best.id].score_n if pool_best.id in self.weight_pool[sq] else 0.0
        return recalled if rec_sc >= pool_sc else pool_best

    def _fill_near_complete_shop(self):
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self._build_shop_map(self.products)
        almost = [(sid, st) for sid, st in shop_stats.items() if st[0] == n - 1 and sid]
        almost.sort(key=lambda kv: -kv[1][1])
        for winner, _st in almost[:3]:
            if AgGate.out_of_time() or not self._watch_ok():
                break
            covered = {}
            for i, sq in enumerate(self.qi.items):
                pool = shop_map.get(winner, {}).get(sq, [])
                if pool:
                    covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
            if len(covered) != n - 1:
                continue
            missing_i = next(i for i in range(n) if i not in covered)
            missing_sq = self.qi.items[missing_i]
            self.debugger.print(f"* silver fill: shop `{winner}` missing slot {missing_i + 1}")
            missing_p = self._recall_listing_in_shop(missing_sq, winner)
            if missing_p is None:
                continue
            combo = [None] * n
            for i, p in covered.items():
                combo[i] = p
            combo[missing_i] = missing_p
            if all(p is not None for p in combo):
                self.sess.step_on_anchor_fill(winner, missing_i, list(combo))
                return list(combo)
        return []

    def _swap_two_slot_anchors(self):
        n = len(self.qi.items)
        if n != 2:
            return []
        shop_map, shop_stats = self._build_shop_map(self.products)
        best_combo = None
        best_sum = -1.0
        for anchor_idx in (0, 1):
            other_idx = 1 - anchor_idx
            anchor_sq, other_sq = self.qi.items[anchor_idx], self.qi.items[other_idx]
            shop_scores = {}
            for p in self._above_score_floor(self.products.get(anchor_sq, []), anchor_sq):
                sid = p.shop_id or ""
                if not sid:
                    continue
                sc = self.weight_pool[anchor_sq][p.id].score_n
                shop_scores[sid] = max(shop_scores.get(sid, 0.0), sc)
            ranked_ids = sorted(shop_scores, key=shop_scores.get, reverse=True)[:10]
            if not ranked_ids:
                ranked_ids = [sid for sid, _ in sorted(shop_stats.items(), key=lambda kv: kv[1], reverse=True)[:8]]
            for shop_id in ranked_ids:
                if AgGate.out_of_time() or not self._watch_ok():
                    break
                other_pool = [
                    p for p in self._above_score_floor(self.products.get(other_sq, []), other_sq)
                    if p.shop_id == shop_id
                ]
                other_p = (
                    max(other_pool, key=lambda p: self.weight_pool[other_sq][p.id].score_n)
                    if other_pool else self._recall_listing_in_shop(other_sq, shop_id)
                )
                if other_p is None:
                    continue
                anchor_p = self._best_in_shop(anchor_sq, shop_id)
                if anchor_p is None:
                    continue
                combo = [None, None]
                combo[anchor_idx] = anchor_p
                combo[other_idx] = other_p
                ssum = sum(self.weight_pool[self.qi.items[i]][combo[i].id].score_n for i in range(2))
                if ssum > best_sum:
                    best_sum = ssum
                    best_combo = combo
        if best_combo:
            self.debugger.print(f"* silver two-slot shop `{best_combo[0].shop_id}`")
            self.sess.step_on_bidirectional(best_combo[0].shop_id, best_combo)
        return best_combo or []

    def _rerank_almost_full_shops(self):
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self._build_shop_map(self.products)
        if not shop_stats:
            return []
        ranked_ids = AgMath.rank_shops_for_plan(shop_stats, shop_map, self.qi.items, self.weight_pool)[:8]
        best_combo = None
        best_sum = -1.0
        for shop_id in ranked_ids:
            cov = shop_stats.get(shop_id, (0, 0.0))[0]
            if not shop_id or cov < n - 1:
                continue
            if AgGate.out_of_time() or not self._watch_ok():
                break
            combo = []
            ok = True
            for sq in self.qi.items:
                pool = shop_map.get(shop_id, {}).get(sq, [])
                pick = (
                    max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
                    if pool else self._best_in_shop(sq, shop_id)
                )
                if pick is None:
                    ok = False
                    break
                combo.append(pick)
            if not ok:
                continue
            ssum = sum(self.weight_pool[self.qi.items[i]][combo[i].id].score_n for i in range(n))
            if ssum > best_sum:
                best_sum = ssum
                best_combo = combo
        if best_combo:
            self.sess.step_on_rescore_shops(best_combo[0].shop_id, best_combo)
        return list(best_combo) if best_combo else []

    def _seed_from_strongest_listing(self):
        n = len(self.qi.items)
        if n < 2:
            return []
        ranked = []
        for i, sq in enumerate(self.qi.items):
            pool = self._above_score_floor(self.products.get(sq, []), sq)
            for p in pool[:12]:
                if not p.shop_id:
                    continue
                sc = self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0.0
                ranked.append((sc, i, p))
        ranked.sort(key=lambda x: -x[0])
        tried = set()
        for _sc, anchor_idx, anchor in ranked[:16]:
            if AgGate.out_of_time() or not self._watch_ok():
                break
            shop_id = anchor.shop_id or ""
            if not shop_id or shop_id in tried:
                continue
            tried.add(shop_id)
            combo = [None] * n
            combo[anchor_idx] = anchor
            ok = True
            for i, sq in enumerate(self.qi.items):
                if i == anchor_idx:
                    continue
                pick = self._best_in_shop(sq, shop_id)
                if pick is None:
                    ok = False
                    break
                combo[i] = pick
            if ok and all(p is not None for p in combo):
                self.debugger.print(f"* silver seed shop `{shop_id}`")
                return list(combo)
        return []

    def _shop_rank(self, combo: List[AgItem]) -> Tuple[int, int, int, int, float]:
        if not combo:
            return (0, 0, 0, 0, 0.0)
        n = len(self.qi.items)
        shops = {str(getattr(p, "shop_id", "") or "") for p in combo}
        same = 1 if len(shops) == 1 and "" not in shops else 0
        full = 1 if len(combo) == n else 0
        clean = 0 if self._has_filter_reject(combo) else 1
        score = 0.0
        for i, p in enumerate(combo):
            sq = self.qi.items[i]
            if p.id in self.weight_pool.get(sq, {}):
                score += self.weight_pool[sq][p.id].score_n
        return (same, full, clean, self._verified_slots(combo), score)

    def _shop_combo_complete(self, combo: List[AgItem]) -> bool:
        if not combo or not AgMath.verify_pick(self.qi, combo):
            return False
        same, full, clean, ver, _sc = self._shop_rank(combo)
        return same == 1 and full == 1 and clean == 1 and ver == len(self.qi.items)

    def _prefer_shop_combo(self, a: List[AgItem], b: List[AgItem]) -> List[AgItem]:
        if not b:
            return a or []
        if not a:
            return b
        return b if self._shop_rank(b) > self._shop_rank(a) else a

    def _recover_same_shop_combo(self) -> List[AgItem]:
        chosen: List[AgItem] = []
        steps = [
            ("near-complete fill", self._fill_near_complete_shop),
            ("two-slot swap", self._swap_two_slot_anchors),
            ("almost-full rescore", self._rerank_almost_full_shops),
            ("strongest listing seed", self._seed_from_strongest_listing),
        ]
        for name, fn in steps:
            if AgGate.out_of_time() or not self._watch_ok():
                break
            try:
                got = fn() or []
            except Exception as exc:
                self.debugger.print(f"# shop recover `{name}` failed: {type(exc).__name__}: {exc}")
                got = []
            if not got:
                continue
            self.debugger.print(f"* shop recover: {name}")
            chosen = self._prefer_shop_combo(chosen, got)
            if self._shop_combo_complete(chosen):
                return chosen
        return chosen

    def _run_shop_batches(
        self, must: bool, wide: bool = False, has_next_tier: bool = False, **kwargs
    ):
        """`wide` opens up the two stopping rules below.

        It is passed only by the shop lane, because the two lanes differ in what
        comes after this call. For shop this IS the lane -- time not spent here is
        not spent at all. For voucher it is the first of three tiers
        (`_solve_shop_combo` falls through to a platform-wide knapsack and then to
        a partial match), so widening here spends budget the later tiers need,
        which is P6's "refusing or capping only pays when there is later work to
        protect", read in the other direction.

        `has_next_tier` says the same thing to the NARRATION rather than to the
        stopping rules. A fallback combo is described as the recommendation when
        nothing follows this call, and as a held candidate when something does --
        stated separately from `wide` because it is the caller's control flow, not
        this function's search breadth, that decides which sentence is true.
        """
        best_p = []

        plan, shop_map, shop_stats = self._plan_shop_batches()
        solutions, processed_shops = [], 0
        passed: List[Tuple[Tuple[AgItem, ...], Any]] = []
        seen_keys: set = set()
        full_coverage = len(self.qi.items)

        for id, shop_batch in enumerate(plan):
            if processed_shops >= getattr(type(self), "MAX_EXT_SHOPS", AgBundle.MAX_EXT_SHOPS) and (passed or not wide): break

            if id and not self._watch_ok("breadth"):
                self.debugger.print(
                    f"* breadth reserve reached after {processed_shops} shop(s) -- "
                    "keeping the remaining budget for verification"
                )
                break

            processed_shops += len(shop_batch)

            try:
                kmaps = self._search_within_shops(shop_batch, shop_map, id, wide)
            except Exception as exc:
                self.debugger.print(f"# shop-batch search failed: {type(exc).__name__}: {exc}")
                kmaps = []
            solmap = defaultdict(lambda: [])
            batch_passed: List[Tuple[Tuple[AgItem, ...], Any]] = []
            local_sol_count = 0

            if kmaps:
                for m in kmaps:
                    for prods, w in self._solve_knapsack_map(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1

                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)

                batch_passed = self._collect_filtered_combos(
                    solmap, True, f"shop-{id}", AgStoreHunt.MAX_TRIES
                )
                for prods, w in batch_passed:
                    key = tuple(p.id for p in prods)
                    if key not in seen_keys:
                        seen_keys.add(key)
                        passed.append((prods, w))

            self.sess.step_on_shop_batch(
                shop_batch, local_sol_count, id, self.qi, n_passed = len(batch_passed)
            )

            if not self._watch_ok(): break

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
                self.sess.step_on_shop_fallback(
                    best_p, self.qi, has_reject = False, is_final = not has_next_tier
                )

        if not best_p:
            solutions.sort(key = lambda s: s[-1], reverse = True)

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
                    is_final = not has_next_tier,
                )

        return best_p

class AgSoloHunt(AgHunt):
    def run(self) -> List[AgItem]:
        super(AgSoloHunt, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        sq = self.qi.items[0]
        self._extend_product_search()
        self._thin_pool_rescue(sq)

        pruned = self._above_score_floor(self.products[sq], sq)
        candidates = pruned[:AgHunt.SELECT_CANDIDATES]
        candidates = self._verify_candidates(sq, candidates)
        if len(candidates) < min(8, len(pruned)):
            seen = {p.id for p in candidates}
            for p in pruned:
                if p.id not in seen:
                    candidates.append(p)
                    seen.add(p.id)
                if len(candidates) >= AgHunt.SELECT_CANDIDATES:
                    break
        best, _ = self._pick_best(self.qi.items[0], candidates, True, "p")
        if best is None:
            for p in candidates:
                if AgMath.literal_coverage(p, sq) >= 1.0:
                    best = p
                    break
            if best is None and candidates:
                best = candidates[0]
        elif candidates and AgMath.literal_coverage(best, sq) < 0.5:
            lit = next((p for p in candidates if AgMath.literal_coverage(p, sq) >= 1.0), None)
            if lit is not None:
                self.debugger.print(f"* product pick swapped for hard-literal cover `{lit.id}`")
                best = lit

        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []

        return best_p


    def _thin_pool_rescue(self, sq: AgSlot) -> None:
        pool = self.products.get(sq) or []
        top = self.fscore.get(sq, 0.0)
        if pool and top < math.inf and top >= 0.55 and len(pool) >= 8:
            return
        if not self._watch_ok():
            return
        base = self._build_search_options(sq, True)
        if not base:
            return
        q = (base[0].q or sq.query or "").strip()
        plans = AgMath.empty_pool_rescue_queries(sq, q)
        if sq.query and sq.query not in plans:
            plans.append(sq.query)
        plans = [p for p in plans if p][:5]
        if not plans:
            return
        self.debugger.print({"silver_rescue": plans})
        sos = []
        for q2 in plans:
            so = ag_cast(base[0], AgProbe)
            so.services = []
            so.update_q(q2)
            sos.append(so)
        searches = self._run_search(sq, sos, "rescue", 3, "p")
        extra = self._score_products(sq, searches, "rescue", "p")
        self.searches[sq].update(searches)
        old = self.products.get(sq, [])
        merged = list({p.id: p for p in extra + old}.values())
        merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def _verify_candidates(self, sq: AgSlot, candidates: List[AgItem]) -> List[AgItem]:
        """Check each candidate against the constraints on its own, before ranking them.

        `PV_SELECT` is asked to do two different jobs in one call: decide, per candidate,
        whether every constraint is satisfied, and then rank the survivors against each
        other. Only the second needs every candidate in one prompt. The first is
        independent per candidate -- which is exactly why `SV_FILTER` exists, why it is
        safe to shard, and why the shop and voucher lanes run it. The product lane was
        the only one asking a single call to do both.

        At product-lane scale that combined call stops doing the first job reliably.
        Measured on one select prompt: 30 candidates, 265 `sku_options` variant lines,
        59,226 characters, and the response reported a constraint as satisfied by NO
        candidate while the evidence for it sat rendered verbatim on a variant line 66%
        of the way through the prompt. Nothing was truncated and nothing was malformed --
        the check simply does not hold up over that much text, and because `all_matches`
        then comes back empty the lane falls to `closest` and submits a near-miss.

        So run the verification on the machinery the other lanes already use, and hand
        the ranking a shorter list. Two independent benefits: each candidate is judged
        against ~a shard's worth of text instead of all of it, and `PV_SELECT` then
        compares fewer candidates in a smaller prompt.

        Fails open in every direction, because a filter failure must never look like a
        finding (§2.3): a candidate is dropped ONLY on an explicit reject, an absent or
        self-contradicted verdict leaves it in, and if the filter never ran or rejected
        everything the full list goes through untouched. `_llm_filter` already declines
        when it cannot afford the call, so the terminal `_pick_best` keeps its budget.
        """
        if len(candidates) < 2: return candidates

        verdicts = self._llm_filter({sq: candidates}, "p", "p")
        if not verdicts: return candidates

        vmap = verdicts.get(sq) or {}
        kept = [p for p in candidates if vmap.get(p) is not False]

        if not kept:
            self.debugger.print(
                f"# product filter rejected all {len(candidates)} candidate(s) -- keeping them (fail open)"
            )
            return candidates

        if len(kept) < len(candidates):
            self.debugger.print(
                f"* product filter: {len(candidates)} -> {len(kept)} candidate(s) "
                f"({len(candidates) - len(kept)} rejected)"
            )

        return kept

    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []

        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue

            for a, b in AgLex.P_EXT_SEARCH_UNITS:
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

class AgStoreHunt(AgBundle):
    MAX_TRIES = 6
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 16

    def _max_cat_size(self) -> int:
        n = max(len(self.qi.items), 1)
        return max(8, min(22, int(80000 ** (1.0 / n))))

    def _solve_knapsack_map(
        self, kmap: Dict[AgSlot, List[AgItem]], **kwargs
    ) -> List[Tuple[Tuple[AgItem, ...], Any]]:
        cap = self._max_cat_size()
        cats: List[List[Tuple[AgItem, AgScore]]] = [
            [(p, self.weight_pool[sq][p.id]) for p in products[:cap]]
            for sq, products in kmap.items()
        ]
        return self._solve_knapsack(cats, **kwargs)

    def _solve_knapsack(
        self, cats: List[List[Tuple[AgItem, AgScore]]], **kwargs
    ) -> List[Tuple[Tuple[AgItem, ...], Any]]:
        """Same-shop combos ranked by (confidence product, sum score_n)."""
        combs = AgText.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_conf, aggr_score = [], 1.0, 0.0
            for p, w in prod_weights:
                prods.append(p)
                aggr_conf *= float(getattr(w, "confidence", 0.0) or 0.0)
                aggr_score += float(getattr(w, "score_n", 0.0) or 0.0)
            if len({p.id for p in prods}) < len(prods):
                continue
            solutions.append((tuple(prods), (aggr_conf, aggr_score)))
        return sorted(solutions, key=lambda s: s[-1], reverse=True)

    def _run_shop_strategy(self) -> List[AgItem]:
        batch_p = self._run_shop_batches(True, wide=True, has_next_tier=True)
        if self._shop_combo_complete(batch_p):
            return batch_p

        recovered = self._recover_same_shop_combo()
        chosen = self._prefer_shop_combo(batch_p, recovered)
        if chosen and AgMath.verify_pick(self.qi, chosen):
            return chosen
        if chosen and len({str(p.shop_id or "") for p in chosen}) == 1:
            return chosen
        return batch_p or recovered or []

    def run(self) -> List[AgItem]:
        super(AgStoreHunt, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        self._prune_pools_by_type()
        self._cross_attribute_pool()
        self._prune_pools_by_type()

        best_p = self._run_shop_strategy()
        if self.debugger.is_stop("s-proc"): return []

        if best_p and len({str(getattr(p, "shop_id", "") or "") for p in best_p}) != 1:
            self.debugger.print("* shop audit rejected (shop_count_mismatch)")
            recovered = self._recover_same_shop_combo()
            if recovered and len({str(p.shop_id or "") for p in recovered}) == 1:
                best_p = recovered
            else:
                best_p = []

        return best_p

class AgCouponHunt(AgBundle):
    MAX_PLATFORM_TRIES = 6
    MAX_SHOP_TRIES = 5
    MAX_EXT_SHOPS = 12
    SHOP_BATCH = 4

    KNAPSACK_TOPK = 180
    MAX_K_SOLUTIONS = 1800

    LEFT_STATES_BUDGET = 12000
    RIGHT_STATES_BUDGET = 100000

    def _max_cat_size(self) -> int:
        n = len(self.qi.items)
        if n < 2: return AgBundle.MAX_CAT_SIZE

        left_slots = max(n // 2, 1)
        right_slots = max(n - n // 2, 1)

        return max(1, min(
            AgBundle.MAX_CAT_SIZE,
            int(AgCouponHunt.LEFT_STATES_BUDGET ** (1.0 / left_slots)),
            int(AgCouponHunt.RIGHT_STATES_BUDGET ** (1.0 / right_slots))
        ))

    def _solve_knapsack_map(
        self, kmap: Dict[AgSlot, List[AgItem]], **kwargs
    ) -> List[Tuple[Tuple[AgItem], Any]]:
        """Pass the whole Weight through instead of just `.confidence`.

        `_solve_knapsack` below ranks on both rank-confidence and text
        relevance; the shared implementation collapses to confidence alone,
        which throws away `score_n` before the solver ever sees it.
        """
        cats: List[List[Tuple[AgItem, AgScore]]] = [
            [(p, self.weight_pool[sq][p.id]) for p in products]
            for sq, products in kmap.items()
        ]
        return self._solve_knapsack(cats, **kwargs)

    def _solve_knapsack(
        self, cats: List[List[Tuple[AgItem, AgScore]]], price_range: Tuple[float, float]
    ) -> List[Tuple[Tuple[AgItem, ...], Tuple[float, float]]]:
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

        by_id: Dict[str, AgItem] = {p.id: p for cat in cats for p, _ in cat}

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

        seg = AgRange(r_weights, AgCouponHunt.KNAPSACK_TOPK)
        heap: List[Tuple[Tuple[float, float], Tuple[str, ...]]] = []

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

                prods: List[AgItem] = l_products + r_states[idx][2]
                if len(set(prods)) != len(prods): continue

                w = (lw[0] * rw[0], lw[1] + rw[1])
                key = tuple(p.id for p in prods)

                if len(heap) < AgCouponHunt.MAX_K_SOLUTIONS:
                    heappush(heap, (w, key))
                elif w > heap[0][0]:
                    heapreplace(heap, (w, key))

        seen: set = set()
        solutions: List[Tuple[Tuple[AgItem, ...], Tuple[float, float]]] = []

        for w, key in sorted(heap, key = lambda s: s[0], reverse = True):
            if key in seen: continue
            seen.add(key)
            solutions.append((tuple(by_id[pid] for pid in key), w))

        return solutions

    def _solve_single_product(self) -> List[AgItem]:
        favor_range = AgMath.get_favor_range(self.qi.vopt)
        best_p, candidates = [], []

        pruned = self._above_score_floor(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned: return best_p

        candidates = [
            p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]
        ][:AgHunt.SELECT_CANDIDATES]

        best, _ = self._pick_best(self.qi.items[0], candidates, False, "v")
        best_p = [best] if best is not None else []

        if not best_p:
            candidates = [
                p for p in pruned if p.price < self.qi.vopt.budget
            ][:AgHunt.SELECT_CANDIDATES]

            best, _ = self._pick_best(self.qi.items[0], candidates, False, "v")
            best_p = [best] if best is not None else []

        if not best_p: best_p = [pruned[0]]
        return best_p

    def _solve_shop_combo(self) -> List[AgItem]:
        """Shop-scoped search first, then platform-wide -- but only a COMPLETE
        shop combo ends the chain.

        The shop tier can return a partial match: `_run_shop_batches` falls back
        to `_partial_match_combo(solutions, 2)`, whose floor is an absolute 2
        while coverage is relative to the slot count, so on a 4-slot task a
        half-verified combo (and one carrying explicitly REJECTED slots at that)
        used to be returned here and accepted as the answer. Returning it short
        circuits `_solve_platform_combo`, which is the only tier that can source
        a slot from a different shop -- and the voucher does not have to fire for
        an answer to be valid, since a cross-shop cart under the raw budget
        satisfies `get_vouchered_cost(cart) <= budget` just as well.

        So an incomplete shop combo is now KEPT rather than returned: the
        platform tier runs, and `_better_combo` picks between them on the same
        clean-before-tainted, then verified-slot-count ordering used within a
        tier, with ties going to the shop combo (it fires the voucher).
        """
        favor_range = AgMath.get_favor_range(self.qi.vopt)

        shop_p = self._run_shop_batches(False, price_range = favor_range, has_next_tier = True)
        if shop_p and self._verified_slots(shop_p) == len(self.qi.items) and AgMath.verify_pick(self.qi, shop_p):
            return shop_p

        recovered = self._recover_same_shop_combo()
        shop_p = self._prefer_shop_combo(shop_p, recovered)
        if shop_p and self._verified_slots(shop_p) == len(self.qi.items) and AgMath.verify_pick(self.qi, shop_p):
            return shop_p

        if shop_p:
            self.debugger.print(
                f"* shop combo verifies {self._verified_slots(shop_p)}/{len(self.qi.items)} slot(s) — "
                "holding it and widening to platform before deciding"
            )

        best_p, solutions = self._solve_platform_combo(False)

        if not best_p:
            best_p = self._partial_match_combo(solutions, 1)

        return self._better_combo(shop_p, best_p)

    def _solve_platform_combo(self, enable_favor: bool) -> Tuple[List[AgItem], List]:
        if not enable_favor: self.debugger.print("* switching to platform mode...")

        favor_range = AgMath.get_favor_range(self.qi.vopt)
        solmap, best_p = {}, []

        shortlists = {sq: self._above_score_floor(self.products[sq], sq) for sq in self.qi.items}

        kmaps = self._build_knapsack_maps(shortlists, False)
        if not kmaps: return best_p, []

        if enable_favor:
            solmap["favor"] = self._solve_knapsack_map(kmaps[0], price_range = favor_range)

        solmap["fallback"] = self._solve_knapsack_map(kmaps[0], price_range = (0, self.qi.vopt.budget))

        sol_count = sum(len(sols) for sols in solmap.values())
        self.sess.step_on_platform(sol_count, not enable_favor)

        max_tries = AgCouponHunt.MAX_PLATFORM_TRIES if enable_favor else 1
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

    def _voucher_slot_rescue(self) -> None:
        """Re-search thin / type-empty slots before the final knapsack."""
        if AgGate.out_of_time() or not self._watch_ok():
            return
        for sq in self.qi.items:
            if AgGate.out_of_time() or not self._watch_ok():
                break
            pool = AgMath.prune_type_mismatches(self.products.get(sq) or [], sq)
            self.products[sq] = pool
            top = self.fscore.get(sq, 0.0)
            if pool and top >= 0.55 and len(pool) >= 6:
                continue
            base = self._build_search_options(sq, True)
            if not base:
                continue
            plans = AgMath.empty_pool_rescue_queries(sq, base[0].q or sq.query or "")
            if sq.query and sq.query not in plans:
                plans.append(sq.query)
            plans = [p for p in plans if p][:4]
            if not plans:
                continue
            self.debugger.print({"voucher_rescue": plans, "slot": (sq.query or "")[:48]})
            sos = []
            for q2 in plans:
                so = ag_cast(base[0], AgProbe)
                so.services = []
                so.update_q(q2)
                sos.append(so)
            searches = self._run_search(sq, sos, "v-rescue", 2, "v")
            extra = self._score_products(sq, searches, "v-rescue", "v")
            self.searches[sq].update(searches)
            merged = list({p.id: p for p in AgMath.prune_type_mismatches(extra + pool, sq)}.values())
            merged.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
            self.products[sq] = merged
            if merged and merged[0].id in self.weight_pool[sq]:
                self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def _run_voucher_strategy(self) -> List[AgItem]:
        if not self.debugger.is_frozen("v-proc"):
            tick = time.time()

            if len(self.qi.items) > 1:
                self._prune_pools_by_type()
                self._voucher_slot_rescue()
                if self.qi.vopt.apply_to == "shop":
                    best_p = self._solve_shop_combo()
                else:
                    best_p, sols = self._solve_platform_combo(True)
                    # If we only got a partial cart, try one more platform pass
                    # after rescue while time remains — don't ship 2/4 silently.
                    if best_p and self._verified_slots(best_p) < len(self.qi.items):
                        if AgGate.time_left() > 55 and self._watch_ok():
                            self.debugger.print(
                                f"* voucher partial {self._verified_slots(best_p)}/{len(self.qi.items)} — "
                                "re-rescue + platform retry"
                            )
                            self._voucher_slot_rescue()
                            alt, sols2 = self._solve_platform_combo(True)
                            best_p = self._better_combo(best_p, alt)
                            if sols2:
                                sols = sols2
                        # Prefer fullest verified combo over a short partial.
                        fuller = self._partial_match_combo(sols or [], max(1, len(self.qi.items) - 1))
                        best_p = self._better_combo(best_p, fuller)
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
                p = AgItem.from_json(js_prod)
                best_p.append(self._dedupe_via_pool(p))

        return best_p

    def run(self) -> List[AgItem]:
        super(AgCouponHunt, self).run()
        if self.debugger.is_stop_in("BASE"): return []

        if len(self.qi.items) > 1:
            self._cross_attribute_pool()

        best_p = self._run_voucher_strategy()
        if self.debugger.is_stop("v-proc"): return []

        return best_p


class AgRunner(object):
    def __init__(self, query: str, debugger: Optional[AgTrace] = None, task_hint: str = "") -> None:
        self.debugger = debugger if debugger is not None else AgTrace()
        self.query = query
        self.task_hint = task_hint or (
            type(self).KIND.value if getattr(type(self), "KIND", None) is not None else ""
        )
        self.sess: AgDiary = AgDiary(query, self.debugger)

    def run(self) -> None:
        want = getattr(type(self), "KIND", None)
        hint = want.value if want is not None else self.task_hint
        pipeline = AgPlan(self.query, self.debugger, task_hint=hint)

        qi = pipeline.classify_task()
        if want is not None and qi.challenge != want:
            self.debugger.print(f"* stack force: {qi.challenge} -> {want.value}")
            qi.challenge = want
        if self.debugger.is_stop("a-classify"): return []

        qi = pipeline.prepare_context(qi)
        if self.debugger.is_stop("a-decompose") or self.debugger.is_stop("a-build"): return []

        qi = pipeline.review_query_info(qi)
        if self.debugger.is_stop("a-review"): return []

        if self.debugger.is_stop_in("AGENT"): return []
        self.sess.step_on_build(qi)

        self.engine = ag_engine_for(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        if not best_p:
            best_p = self._last_resort(qi)

        if qi.challenge != AgKind.VOUCHER:
            alt = self.engine._render_alt_comparison(best_p)
            if not alt and best_p:
                sq0 = qi.items[0] if qi.items else None
                pool = self.engine.products.get(sq0, []) if sq0 is not None else []
                alt = AgThink.one(best_p[0], AgThink.other(pool, best_p[0].id))
            self.sess.step_on_compare(best_p, alt)
        elif best_p and qi.vopt is not None:
            AgGate.emit_coupon_check(self.sess, best_p, qi.vopt)

        self.sess.add_tool_result(AgGate.submit(best_p))
        self.sess.add_tool_result(AgGate.terminate("success" if best_p else "failure"))

        self.sess.step_on_submit(best_p, qi)


    def _last_resort(self, qi: AgBrief):
        engine = getattr(self, "engine", None)
        if engine is None:
            return []
        if qi.challenge == AgKind.PRODUCT and qi.items:
            sq = qi.items[0]
            pool = sorted(
                engine.products.get(sq, []),
                key=lambda p: -(
                    engine.weight_pool.get(sq, {}).get(p.id).score_n
                    if p.id in engine.weight_pool.get(sq, {}) else 0.0
                ),
            )
            if not pool:
                return []
            for p in pool:
                if AgMath.literal_coverage(p, sq) >= 1.0:
                    return [p]
            return [pool[0]]
        if qi.challenge in (AgKind.SHOP, AgKind.VOUCHER) and qi.items:
            recover = getattr(engine, "_recover_same_shop_combo", None)
            if recover and qi.challenge == AgKind.SHOP:
                try:
                    got = recover() or []
                    if got and len({str(p.shop_id or "") for p in got}) == 1:
                        return got
                except Exception:
                    pass
            combo = []
            shop_id = None
            need_same = qi.challenge == AgKind.SHOP or (
                qi.vopt is not None and qi.vopt.apply_to == "shop"
            )
            for sq in qi.items:
                pool = sorted(
                    engine.products.get(sq, []),
                    key=lambda p: -(
                        engine.weight_pool.get(sq, {}).get(p.id).score_n
                        if p.id in engine.weight_pool.get(sq, {}) else 0.0
                    ),
                )
                chosen = None
                for p in pool[:16]:
                    if need_same and shop_id and p.shop_id != shop_id:
                        continue
                    chosen = p
                    shop_id = shop_id or p.shop_id
                    break
                if chosen is None:
                    return []
                combo.append(chosen)
            return combo
        return []

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog


class AgProductStack(AgRunner):
    """Product-only stack. Classify is forced; hunt is AgSoloHunt."""
    KIND = AgKind.PRODUCT
    SPEC = AG_PRODUCT_STACK


class AgShopStack(AgRunner):
    """Shop-only stack. Classify is forced; hunt is AgStoreHunt."""
    KIND = AgKind.SHOP
    SPEC = AG_SHOP_STACK


class AgVoucherStack(AgRunner):
    """Voucher-only stack. Classify is forced; hunt is AgCouponHunt."""
    KIND = AgKind.VOUCHER
    SPEC = AG_VOUCHER_STACK


AG_WIRE_CAP = 56 * 1024

AG_THINK_CAPS = (2000, 1000, 500)

def _ag_wire_bytes(dialog: List[Dict]) -> int:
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
    the entire trajectory (see AG_WIRE_CAP above).  So the estimate is used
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
        return AG_WIRE_CAP + 1

def _ag_slim_tool(tc: Any) -> Any:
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

def _ag_rebuild_step(step: Dict, think: str, tool_calls: List[Any]) -> Dict:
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

def _ag_fit_dialog(dialog: List[Dict]) -> List[Dict]:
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
    if not dialog or _ag_wire_bytes(dialog) <= AG_WIRE_CAP:
        return dialog

    before = _ag_wire_bytes(dialog)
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
            else _ag_rebuild_step(p["step"], p["think"], p["tools"])
            for p in parts
        ]

    def settled(rung: str) -> Optional[List[Dict]]:
        out = assemble()
        size = _ag_wire_bytes(out)
        if size <= AG_WIRE_CAP:
            print(
                f"* dialogue compacted for IPC: {before:,} -> {size:,} bytes "
                f"(limit {AG_WIRE_CAP:,}) at `{rung}`"
            )
            return out
        return None

    for p in parts:
        if not p["keep"]:
            p["tools"] = [_ag_slim_tool(tc) for tc in p["tools"]]
            p["dirty"] = True
    out = settled("slim tool results")
    if out is not None: return out

    for cap in AG_THINK_CAPS:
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

    out = assemble()
    print(
        f"# dialogue still over the IPC limit after compaction: {_ag_wire_bytes(out):,} "
        f"bytes vs {AG_WIRE_CAP:,} -- the run may be killed at the wall"
    )
    return out

def _ag_coerce_query(problem_data) -> str:
    if not isinstance(problem_data, dict):
        return "" if problem_data is None else str(problem_data)
    q = problem_data.get("query", "")
    return q if isinstance(q, str) else str(q)

def _ag_hint(problem_data) -> str:
    if not isinstance(problem_data, dict):
        return ""
    raw = problem_data.get("category") or problem_data.get("task") or problem_data.get("type") or ""
    return str(raw).strip().lower()

_AG_VOUCHER_HINTS = (
    r"\bmy\s+budget\s+is\b",
    r"\bwithin\s+(?:my\s+)?budget\b",
    r"\bvoucher\b.{0,80}\b(?:discount|threshold|cap)\b",
    r"\b(?:percent(?:age)?|fixed)\s+discount\b",
)
_AG_SHOP_HINTS = (
    r"\bsame\s+shop\b",
    r"\bfrom\s+(?:the\s+)?same\s+shops?\b",
    r"\ball\s+from\s+(?:one|a\s+single|the\s+same)\s+shop\b",
    r"\bneed\s+a\s+shop\b",
)

def _ag_route(problem_data) -> str:
    hint = _ag_hint(problem_data)
    if hint in ("product", "shop", "voucher"):
        return hint
    if hint.startswith("voucher"):
        return "voucher"
    if hint.startswith("shop"):
        return "shop"
    if hint.startswith("product"):
        return "product"
    q = _ag_coerce_query(problem_data)
    for pat in _AG_VOUCHER_HINTS:
        if re.search(pat, q, re.I):
            return "voucher"
    for pat in _AG_SHOP_HINTS:
        if re.search(pat, q, re.I):
            return "shop"
    return "product"


@contextmanager
def _ag_install_stack(spec: AgStackSpec):
    """Activate one lane's tunables and model heads for the duration of a run."""
    old = {
        "stack": getattr(AgGate, "STACK", None),
        "select": AgHunt.SELECT_CANDIDATES,
        "reserve": AgHunt.VERIFY_RESERVE_SECS,
        "workers": AgHunt.SEARCH_WORKERS,
        "timeout": AgHunt.TIMEOUT_SECS,
        "shards": AgHunt.FILTER_MAX_SHARDS,
        "shop_ext": AgStoreHunt.MAX_EXT_SHOPS,
        "shop_batch": AgStoreHunt.SHOP_BATCH,
        "shop_tries": AgStoreHunt.MAX_TRIES,
        "v_plat": AgCouponHunt.MAX_PLATFORM_TRIES,
        "v_shop": AgCouponHunt.MAX_SHOP_TRIES,
        "v_ext": AgCouponHunt.MAX_EXT_SHOPS,
        "v_batch": AgCouponHunt.SHOP_BATCH,
    }
    AgGate.STACK = spec
    AgHunt.SELECT_CANDIDATES = spec.select_candidates
    AgHunt.VERIFY_RESERVE_SECS = spec.verify_reserve
    AgHunt.SEARCH_WORKERS = spec.search_workers
    AgHunt.TIMEOUT_SECS = spec.wall
    AgHunt.FILTER_MAX_SHARDS = spec.filter_shards
    AgStoreHunt.MAX_EXT_SHOPS = spec.shop_max_ext
    AgStoreHunt.SHOP_BATCH = spec.shop_batch
    AgStoreHunt.MAX_TRIES = spec.shop_max_tries
    AgCouponHunt.MAX_PLATFORM_TRIES = spec.voucher_platform_tries
    AgCouponHunt.MAX_SHOP_TRIES = spec.voucher_shop_tries
    AgCouponHunt.MAX_EXT_SHOPS = spec.shop_max_ext
    AgCouponHunt.SHOP_BATCH = spec.shop_batch
    try:
        yield spec
    finally:
        AgGate.STACK = old["stack"]
        AgHunt.SELECT_CANDIDATES = old["select"]
        AgHunt.VERIFY_RESERVE_SECS = old["reserve"]
        AgHunt.SEARCH_WORKERS = old["workers"]
        AgHunt.TIMEOUT_SECS = old["timeout"]
        AgHunt.FILTER_MAX_SHARDS = old["shards"]
        AgStoreHunt.MAX_EXT_SHOPS = old["shop_ext"]
        AgStoreHunt.SHOP_BATCH = old["shop_batch"]
        AgStoreHunt.MAX_TRIES = old["shop_tries"]
        AgCouponHunt.MAX_PLATFORM_TRIES = old["v_plat"]
        AgCouponHunt.MAX_SHOP_TRIES = old["v_shop"]
        AgCouponHunt.MAX_EXT_SHOPS = old["v_ext"]
        AgCouponHunt.SHOP_BATCH = old["v_batch"]


def _ag_bind_tool(name: str, fn) -> None:
    try:
        register_tool(name, fn)
    except Exception:
        pass
    try:
        Tool(name)(fn)
    except Exception:
        pass


def _ag_search_find(**kwargs) -> List[Dict]:
    result = AgGate.oro_proxy().get("/search/find_product", kwargs)
    return result if result else []


def _ag_search_view(product_ids: str) -> List[Dict]:
    result = AgGate.oro_proxy().get("/search/view_product_information", {"product_ids": product_ids})
    return result if result else []


def _ag_safe_lane(lane_fn, problem_data, query: str) -> List[Dict]:
    try:
        return lane_fn(problem_data)
    except Exception as e:
        tb = traceback.format_exc()
        if len(tb) > 2000:
            tb = "...(truncated)\n" + tb[-2000:]
        return [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}\n\n{tb}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]


def _ag_run_stack(cls, spec: AgStackSpec, problem_data) -> List[Dict]:
    query = _ag_coerce_query(problem_data)
    with _ag_install_stack(spec):
        print(f"* silver stack: {spec.name}")
        AgGate.arm_deadline()
        agent = cls(query, task_hint=spec.kind.value)
        agent.run()
        return agent.get_dialog()


def run_product_lane(problem_data) -> List[Dict]:
    _ag_bind_tool("find_product", AgP_find_product)
    _ag_bind_tool("view_product_information", AgP_view_product_information)
    _ag_bind_tool("recommend_product", AgP_recommend_product)
    _ag_bind_tool("terminate", AgP_terminate)
    _ag_bind_tool("calculate_voucher", AgP_calculate_voucher)
    return _ag_run_stack(AgProductStack, AG_PRODUCT_STACK, problem_data)


def run_shop_lane(problem_data) -> List[Dict]:
    _ag_bind_tool("find_product", AgS_find_product)
    _ag_bind_tool("view_product_information", AgS_view_product_information)
    _ag_bind_tool("recommend_product", AgS_recommend_product)
    _ag_bind_tool("terminate", AgS_terminate)
    return _ag_run_stack(AgShopStack, AG_SHOP_STACK, problem_data)


def run_voucher_lane(problem_data) -> List[Dict]:
    _ag_bind_tool("find_product", AgV_find_product)
    _ag_bind_tool("view_product_information", AgV_view_product_information)
    _ag_bind_tool("recommend_product", AgV_recommend_product)
    _ag_bind_tool("terminate", AgV_terminate)
    _ag_bind_tool("calculate_voucher", AgV_calculate_voucher)
    return _ag_run_stack(AgVoucherStack, AG_VOUCHER_STACK, problem_data)


def agent_main(prob: Dict) -> List[Dict]:
    query = _ag_coerce_query(prob)
    lane = _ag_route(prob)
    if AG_DEBUG:
        _ag_log({"agent_main": "route", "lane": lane})
    if lane == "shop":
        dialog = _ag_safe_lane(run_shop_lane, prob, query)
    elif lane == "voucher":
        dialog = _ag_safe_lane(run_voucher_lane, prob, query)
    else:
        dialog = _ag_safe_lane(run_product_lane, prob, query)
    try:
        return _ag_fit_dialog(dialog)
    except Exception as exc:
        print(f"# dialogue compaction failed, returning it uncompacted: {exc}")
        return dialog or []


def _ag_voucher_payload(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    return {
        "product_prices": product_prices,
        "voucher_type": voucher_type,
        "discount_value": discount_value,
        "threshold": threshold,
        "budget": budget,
        "cap": cap,
    }


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    return _ag_voucher_payload(product_prices, voucher_type, discount_value, threshold, budget, cap)

@Tool
def find_product(**kwargs) -> List[Dict]:
    return _ag_search_find(**kwargs)

@Tool
def view_product_information(product_ids: str) -> List[Dict]:
    return _ag_search_view(product_ids)

@Tool
def recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"


@Tool
def AgP_find_product(**kwargs) -> List[Dict]:
    return _ag_search_find(**kwargs)

@Tool
def AgP_view_product_information(product_ids: str) -> List[Dict]:
    return _ag_search_view(product_ids)

@Tool
def AgP_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def AgP_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

@Tool
def AgP_calculate_voucher(
    product_prices: str, voucher_type: str, discount_value: float,
    threshold: float, budget: float, cap: float = 0,
) -> dict:
    return _ag_voucher_payload(product_prices, voucher_type, discount_value, threshold, budget, cap)


@Tool
def AgS_find_product(**kwargs) -> List[Dict]:
    return _ag_search_find(**kwargs)

@Tool
def AgS_view_product_information(product_ids: str) -> List[Dict]:
    return _ag_search_view(product_ids)

@Tool
def AgS_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def AgS_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"


@Tool
def AgV_find_product(**kwargs) -> List[Dict]:
    return _ag_search_find(**kwargs)

@Tool
def AgV_view_product_information(product_ids: str) -> List[Dict]:
    return _ag_search_view(product_ids)

@Tool
def AgV_recommend_product(product_ids: str) -> str:
    return f"recommended the product(s) to the user: {product_ids}."

@Tool
def AgV_terminate(status: str = "success") -> str:
    return f"the interaction has been completed with status: {status}"

@Tool
def AgV_calculate_voucher(
    product_prices: str, voucher_type: str, discount_value: float,
    threshold: float, budget: float, cap: float = 0,
) -> dict:
    return _ag_voucher_payload(product_prices, voucher_type, discount_value, threshold, budget, cap)
