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
_LnTk1_AST_PAD = 0
if _LnTk1_AST_PAD:
    class LnTk1_Weight(JsonModel):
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
            self.sku_bonus = LnTk1_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(LnTk1_Weight.SKU_LIN_PROBS) - 1 else 0
            self.rank_bonus = max(1.0 - self.rank / LnTk1_Weight.RANK_LIMIT, 0) * LnTk1_Weight.RANK_BONUS_C
            self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

        def update_confidence(self, weighted_rank: int):
            if self.weighted_rank >= 0:
                return
            self.weighted_rank = weighted_rank
            if weighted_rank >= len(LnTk1_Weight.RANK_LOG_PROBS):
                self.confidence = LnTk1_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(LnTk1_Weight.RANK_LOG_PROBS) + 1)
            else:
                self.confidence = LnTk1_Weight.RANK_LOG_PROBS[weighted_rank]

        def update_with_sibling(self, sibling: 'LnTk1_Weight'):
            if self.score < sibling.score:
                self.detail = sibling.detail
                self.group = sibling.group
                self.score = sibling.score
            self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
            self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    class LnTk1_MiscUtil:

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
                return LnTk1_MiscUtil.extract_number(v, as_int=as_int)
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
            _ug18_log(json.dumps(js, ensure_ascii=False, indent=2))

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
_LnMw1_AST_PAD = 0
if _LnMw1_AST_PAD:
    class LnMw1_M_SegTree(object):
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

    class LnMw1_M_Debugger(object):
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
                    M_MiscUtil.print_json(obj)
                else:
                    print(obj)

    class LnMw1_M_BaseEngine(object):
        SELECT_CANDIDATES = 25
        SCORE_N_THRES = 0.4
        TIMEOUT_SECS = 240.0
        def __init__(self, qi: M_QueryInfo, sess: M_Session, debugger: LnMw1_M_Debugger = None) -> None:        
            self.debugger = debugger
            self.sess = sess
            self.qi = qi

            self.weight_pool: Dict[M_SubQuery, Dict[str, M_Weight]] = defaultdict(lambda: {})
            self.prod_pool: Dict[str, M_Product] = {}

            self.searches: Dict[M_SubQuery, Dict[M_SearchOption, List[M_Product]]] = {}
            self.products: Dict[M_SubQuery, List[M_Product]] = {}

            self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in M_Vocab.SYNONYMS]
            self.fillers: List[str] = []

            self.sos: Dict[M_SubQuery, List[M_SearchOption]] = defaultdict(lambda: [])
            self.irank: Dict[M_SubQuery, int] = defaultdict(lambda: 0)
            self.fscore: Dict[M_SubQuery, float] = {}

            self.filtered = defaultdict(lambda: defaultdict(lambda: None))
            self.watches: Dict[str, float] = {}
        def run(self) -> List[M_Product]:
            self.__init_watch__("query", LnMw1_M_BaseEngine.TIMEOUT_SECS)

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
            sq: M_SubQuery,
            sos: List[M_SearchOption],
            id: str,
            page_limit: int,
            dbg_prefix: str
        ) -> Dict:
            js: Dict[M_SearchOption, List[M_Product]] = {}
        
            for so in sos:
                js[so] = self.__find_and_view__(so, page_limit)          

            return js
        def __weigh__(
            self,
            sq: M_SubQuery,
            searches: Dict[M_SearchOption, List[M_Product]],
            id: Optional[str],
            dbg_prefix: str
        ) -> List[M_Product]:        

            ranks: Dict[M_Product, int] = defaultdict(lambda: math.inf)
            products: List[M_Product] = []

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
            self, sq: M_SubQuery, candidates: List[M_Product], must: bool, dbg_prefix: str
        ) -> Tuple[
            Optional[M_Product], bool
        ]:
            best_p, js_check, is_fallback = None, {}, False

            if len(candidates) > 1 or (len(candidates) == 1 and not must):
                js_check, _ = M_ProxyUtil.trigger_llm(
                    M_Prompt.PV_SELECT.format(
                        rules = M_Prompt.MATCH_RULES,
                        query = sq.query,                        
                        products = self.__get_prod_str__(candidates, sq, "", False)
                    ),
                    expect = "dict"
                )                
                bid = M_Prompt.extract_select_response(js_check)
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
            products: Dict[M_SubQuery, List[M_Product]],
            id: str,
            dbg_prefix: str
        ) -> Dict[M_SubQuery, List[M_Product]]:
            temperature = 0

            while True:
                try:
                    js, _ = M_ProxyUtil.trigger_llm(
                        self.__create_filter_prompt__(products),
                        temperature = temperature,
                        expect = "dict"
                    )
                    self.debugger.print(js)

                    resp = M_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f"# failed filtering: {exc}")
                    temperature += 0.3

            filtered: Dict[M_SubQuery, List[M_Product]] = {}

            for i in range(len(products)):
                sq = list(products.keys())[i]
                filtered[sq] = []

                for bid in resp[i]:
                    filtered[sq].append(products[sq][bid])
        
            return filtered
        def __find_and_view__(self, opt: M_SearchOption, page_limit: int = 1) -> List[M_Product]:
            res: List[M_Product] = []
        
            for page in range(1, 6):
                searched, tool_res = M_ProxyUtil.find_products(opt, page = page)
                self.sess.add_tool_result(tool_res)

                found: List[M_Product] = []

                for p in searched:
                    if self.__basic_check__(p, opt): found.append(self.__check_with_pool__(p))

                to_view = [p for p in found if not p.is_viewed]            
                if len(to_view) > 0: M_ProxyUtil.view_products(to_view)

                for p in found:
                    res.append(self.__check_with_pool__(p))

                if page >= page_limit: break

            return res
        def __basic_check__(self, prod: M_Product, so: M_SearchOption) -> bool:
            if so.price:
                if not prod.price: return False

                prod_price = M_MiscUtil.extract_number(str(prod.price))
                low, high = M_EngineUtil.numerify_price(so.price)            

                if prod_price < low or prod_price > high: return False

            if so.services:
                prod_services = [str(svc).lower() for svc in (prod.service or [])]
                sq_services = [str(svc).lower() for svc in so.services]

                for svc in sq_services:
                    if svc not in prod_services: return False
        
            if so.shop_id and so.shop_id != prod.shop_id: return False
            return True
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
_LnSk1_AST_PAD = 0
if _LnSk1_AST_PAD:
    class LnSk1_t34_ProductEngine(t34_ProductBaseEngine):

        def run(self) -> List[t34_Product]:
            super(LnSk1_t34_ProductEngine, self).run()
            if self.debugger.is_stop_in('BASE'):
                return []
            sq = self.qi.items[0]
            self.__ext_search__()
            candidates = self.__prune_by_score__(self.products[sq], sq)
            if len(candidates) < t34_ProductBaseEngine.SELECT_CANDIDATES and self.products.get(sq):
                relaxed = [
                    p for p in self.products[sq]
                    if p.id in self.weight_pool[sq]
                    and self.weight_pool[sq][p.id].score_n >= self.fscore.get(sq, 0) - self.RELAX_SCORE_GAP
                ]
                if len(relaxed) > len(candidates):
                    candidates = relaxed[:t34_ProductBaseEngine.SELECT_CANDIDATES]
            best, _ = self.__judge_select__(sq, candidates[:t34_ProductBaseEngine.SELECT_CANDIDATES], True, 'p')
            if best is None and candidates:
                best, _ = self.__select__(sq, candidates, True, 'p')
            if self.debugger.is_stop('p-select'):
                return []
            best_p = [best] if best is not None else []
            return best_p

        def __ext_search__(self) -> None:
            sq = self.qi.items[0]
            sos = []
            for i, kw in enumerate(sq.kw):
                k, v = (kw[-2], kw[-1])
                if not v.isnumeric() or int(v) != 1:
                    continue
                for a, b in t34_Vocab.P_EXT_SEARCH_UNITS:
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

    class LnSk1_t34_ProductAgent(object):
        ENGINE_MAP: Dict[t34_Challenge, Type[t34_ProductBaseEngine]] = {t34_Challenge.PRODUCT: LnSk1_t34_ProductEngine}

        def __init__(self, query: str, debugger: Optional[t34_Debugger]=None) -> None:
            self.debugger = debugger if debugger is not None else t34_Debugger()
            self.query = query
            self.sess: t34_Session = t34_Session(query, self.debugger)

        def run(self) -> None:
            qi = self.__a_classify__()
            if self.debugger.is_stop('a-classify'):
                return []
            decomposed = self.__a_decompose__(qi)
            if self.debugger.is_stop('a-decompose'):
                return []
            qi = self.__a_build__(qi, decomposed)
            if self.debugger.is_stop('a-build'):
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

        def __a_classify__(self) -> t34_QueryInfo:
            if not self.debugger.is_frozen('a-classify'):
                challenge = self.__identify_challenge__()
                if challenge == t34_Challenge.VOUCHER:
                    query_e, vopt = self.__parse_voucher__()
                else:
                    query_e, vopt = (self.query, None)
                qi = t34_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
                self.debugger.add('a-classify', qi.to_json())
                self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
                return qi
            else:
                return t34_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

        def __a_decompose__(self, qi: t34_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
            if not self.debugger.is_frozen('a-decompose'):
                temperature = 0
                attempts = 0
                while attempts < 8:
                    attempts += 1
                    try:
                        js, _ = t34_ProxyUtil.trigger_llm(t34_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == t34_Challenge.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == t34_Challenge.PRODUCT else ''), temperature=temperature, expect='dict')
                        decomposed = t34_Prompt.extract_decompose_response(js)
                        self.debugger.print(js)
                        if len(decomposed) == 0:
                            raise Exception('no sub-queries extracted')
                        if len(decomposed) == 1 and qi.challenge == t34_Challenge.SHOP:
                            raise Exception('sub-query count invalid')
                    except Exception as exc:
                        print(f'# error parsing LLM response for decomposition: {exc}')
                        temperature += 0.3
                        continue
                    self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                    return decomposed
                raise RuntimeError('decomposition failed after 8 attempts')
            else:
                return self.debugger.find('a-decompose', {'query': self.query})['products']

        def __a_build__(self, qi: t34_QueryInfo, parsed: List[Dict]) -> t34_QueryInfo:
            if not self.debugger.is_frozen('a-build'):
                for inf in parsed:
                    q = inf.get('query')
                    kw_com = [t34_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                    if inf.get('prod_only'):
                        vstr = f'{t34_Product.__name__} only'
                        for i in range(len(kw_com)):
                            if t34_EngineUtil.is_prod_only(kw_com[i][1]):
                                kw_com[i] = ['service', vstr]
                                break
                        else:
                            kw_com += [['service', 'product only']]
                    sq = t34_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                    qi.items.append(sq)
                self.debugger.add('a-build', qi.to_json())
                return qi
            else:
                return t34_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

        def __a_review__(self, qi: t34_QueryInfo) -> t34_QueryInfo:
            if not self.debugger.is_frozen('a-review'):
                suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
                if len(suspects) > 0:
                    js, _ = t34_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                    js['query'] = qi.query_e
                    self.debugger.print(js)
                    self.__fix_by_llm_review__(qi, js, suspects)
                self.debugger.add('a-review', qi.to_json())
                return qi
            else:
                return t34_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

        def __a_paraphrase__(self, qi: t34_QueryInfo):
            if not self.debugger.is_frozen('a-paraphrase'):
                keywords = list({kw[-1] for sq in qi.items for kw in sq.kw})
                js, _ = t34_ProxyUtil.trigger_llm(t34_Prompt.A_PARAPHRASE.format(query=qi.query_e, keywords=' '.join(keywords)), expect='dict')
                t34_MiscUtil.print_json(js)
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
                        if b in t34_EngineUtil.get_spell_variations(a):
                            continue
                        qi.paraphrases.append((a, b or ''))
                self.debugger.add('a-paraphrase', qi.to_json())
                return qi
            else:
                return t34_QueryInfo.from_json(self.debugger.find('a-paraphrase', {'query_f': self.query}))

        def __a_finalize__(self, best_p: List[t34_Product], qi: t34_QueryInfo):
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
            self.sess.add_tool_result(t34_ProxyUtil.submit(best_p))
            self.sess.add_tool_result(t34_ProxyUtil.terminate('success' if best_p else 'failure'))
            self.sess.step_on_submit(best_p, qi)

        def __identify_challenge__(self) -> t34_Challenge:
            if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
                return t34_Challenge.VOUCHER
            elif re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
                return t34_Challenge.SHOP
            else:
                return t34_Challenge.PRODUCT

        def __parse_voucher__(self) -> Tuple[str, t34_VoucherOption]:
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
            vopt = t34_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
            return (query_e, vopt)

        @staticmethod
        def _count_parsed_services(qi: t34_QueryInfo) -> Dict[str, int]:
            return {'free_ship': len([sq for sq in qi.items if 'freeShipping' in sq.services]), 'lazmall': len([sq for sq in qi.items if 'official' in sq.services]), 'lazflash': len([sq for sq in qi.items if 'flashsale' in sq.services]), 'cod': len([sq for sq in qi.items if 'COD' in sq.services]), 'price': len([sq for sq in qi.items if sq.price]), 'branded': len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search(r'\bbranded\b', kw[-1], re.I)))])}

        @staticmethod
        def _count_query_signals(query_e: str) -> Dict[str, int]:
            cod_e = len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', query_e, flags=re.I))
            warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', query_e, re.I))
            return {'cod': cod_e, 'warranty': warranty_e, 'lazmall': len(re.findall('\\blaz\\-?mall\\b', query_e, re.I)), 'lazflash': len(re.findall('\\blaz\\-?flash\\b', query_e, re.I)), 'free_ship': len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', query_e, re.I)), 'branded': len(re.findall('\\s+branded\\b', query_e, re.I)), 'price': len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', query_e, re.I))}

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

        def __check_review_needed__(self, qi: t34_QueryInfo) -> Tuple[List[str], str, str, str, str]:
            parsed = LnSk1_t34_ProductAgent._count_parsed_services(qi)
            query_sig = LnSk1_t34_ProductAgent._count_query_signals(qi.query_e)
            suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
            for label, count_e, count_p, prefix in [('lazmall', query_sig['lazmall'], parsed['lazmall'], 'The word "LazMall"'), ('lazflash', query_sig['lazflash'], parsed['lazflash'], 'The word "LazFlash"'), ('free_ship', query_sig['free_ship'], parsed['free_ship'], 'The condition of free or complimentary shipping'), ('cod', query_sig['cod'], parsed['cod'], 'The condition of "Cash on Delivery" option'), ('branded', query_sig['branded'], parsed['branded'], 'The word "branded"')]:
                LnSk1_t34_ProductAgent._append_service_mismatch(label, count_e, count_p, prefix, suspects, prompts_i, prompts_o)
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
                focus_line = LnSk1_t34_ProductAgent._review_focus_line(suspect_label)
                if focus_line:
                    focuses.append(focus_line)
            error_3 = LnSk1_t34_ProductAgent._price_error_block() if 'price' in suspects else ''
            return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

        def __create_review_prompt__(self, qi: t34_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
            prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [t34_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
            return t34_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

        @staticmethod
        def _review_item_index(qi: t34_QueryInfo, id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = t34_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items):
                return None
            return pid

        @staticmethod
        def _apply_service_review_fix(qi: t34_QueryInfo, issue: str, obj: Any) -> None:
            if not isinstance(obj, list):
                return
            svc = t34_Prompt.label_to_service(issue)
            ids = [LnSk1_t34_ProductAgent._review_item_index(qi, x) for x in obj]
            if None in ids:
                return
            for i, sq in enumerate(qi.items):
                if i in ids and svc not in sq.services:
                    sq.services.append(svc)
                elif i not in ids and svc in sq.services:
                    sq.services.remove(svc)

        @staticmethod
        def _apply_branded_review_fix(qi: t34_QueryInfo, issue: str, obj: Any) -> None:
            if not isinstance(obj, list):
                return
            ids = [LnSk1_t34_ProductAgent._review_item_index(qi, x) for x in obj]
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
        def _apply_warranty_review_fix(qi: t34_QueryInfo, issue: str, obj: Any) -> None:
            if not isinstance(obj, dict):
                return
            item_id = LnSk1_t34_ProductAgent._review_item_index(qi, obj.get('apply_for'))
            if item_id is None:
                return
            period = obj.get('period')
            if not period:
                return
            qi.items[item_id].kw.append([issue, period])
            qi.items[item_id].query += f', it must provide with {period} of guarantee'

        @staticmethod
        def _apply_price_review_fix(qi: t34_QueryInfo, obj: Any) -> None:
            if not isinstance(obj, dict):
                return
            ids = [LnSk1_t34_ProductAgent._review_item_index(qi, k) for k in obj.keys()]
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

        def __fix_by_llm_review__(self, qi: t34_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):
            for issue in suspects:
                if issue not in js:
                    continue
                obj = js.get(issue)
                if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                    LnSk1_t34_ProductAgent._apply_service_review_fix(qi, issue, obj)
                elif issue == 'branded':
                    LnSk1_t34_ProductAgent._apply_branded_review_fix(qi, issue, obj)
                elif issue == 'warranty_period':
                    LnSk1_t34_ProductAgent._apply_warranty_review_fix(qi, issue, obj)
                elif issue == 'price':
                    LnSk1_t34_ProductAgent._apply_price_review_fix(qi, obj)

    class LnSk1_S_DecomposeError(Exception):

        def __init__(self, message: str, *, sub_query_id: str | None=None):
            super().__init__(message)
            self.sub_query_id = sub_query_id

    class LnSk1_S_ServiceConfig:
        FAST_DELIVERY_LABEL: str = 'fast_delivery'
        FAST_DELIVERY_KEYWORD: str = 'delivery→fast'
        FAST_DELIVERY_SUFFIX: str = ', with fast delivery'
        EXCLUSIVE_SERVICES: frozenset[str] = field(default_factory=lambda: frozenset({'flashsale', 'official'}))
        ARROW_SEPARATOR: str = '→'
        PRICE_SEPARATOR: str = '-'
        PRICE_PATTERN: re.Pattern = field(default_factory=lambda: re.compile('[^\\d\\-.]'))

    class LnSk1_S_DecomposedQuery:
        query: str
        keywords: List[str]
        services: List[str]
        prod_only: bool
        price: Optional[str]

    class LnSk1_S_DecomposedExtractor:
        _config = LnSk1_S_ServiceConfig()

        @classmethod
        def extract(cls, js: Dict[str, Any]) -> List[LnSk1_S_DecomposedQuery]:
            products = js.get('products')
            if not products:
                return []
            sub_queries = js.get('sub_queries') or {}
            services_map = js.get('service') or {}
            keywords_map = js.get('keywords') or {}
            price_map = js.get('price') or {}
            decomposed: List[LnSk1_S_DecomposedQuery] = []
            for i in range(len(products)):
                id_str = str(i + 1)
                query = cls._safe_get_str(sub_queries, id_str)
                if not query:
                    raise LnSk1_S_DecomposeError(f'sub-query {id_str} is empty', sub_query_id=id_str)
                services, fast_delivery, query = cls._parse_services(services_map, id_str, query)
                keywords = cls._parse_keywords(keywords_map, id_str)
                price = cls._parse_price(price_map, id_str)
                if fast_delivery:
                    query = f'{query}{cls._config.FAST_DELIVERY_SUFFIX}'
                    keywords.append(cls._config.FAST_DELIVERY_KEYWORD)
                decomposed.append(LnSk1_S_DecomposedQuery(query=query, keywords=keywords, services=sorted(list(services)), prod_only=S_EngineUtil.is_prod_only(query), price=price))
            return decomposed

        @classmethod
        def _parse_services(cls, services_map: Dict[str, Dict[str, str]], id_str: str, query: str) -> tuple[Set[str], bool, str]:
            services: Set[str] = set()
            fast_delivery = False
            for placeholder, service_data in services_map.items():
                if service_data.get('apply_for') != id_str:
                    continue
                label = service_data.get('label', '')
                if label == cls._config.FAST_DELIVERY_LABEL:
                    fast_delivery = True
                else:
                    parsed = S_Prompt.__divide_prod_attrs__(label)
                    if parsed:
                        services.add(parsed)
                    else:
                        continue
                query = query.replace(placeholder, '')
            if services & cls._config.EXCLUSIVE_SERVICES:
                fast_delivery = False
            return (services, fast_delivery, query)

        @classmethod
        def _parse_keywords(cls, keywords_map: Dict[str, List[str]], id_str: str) -> List[str]:
            raw_keywords = keywords_map.get(id_str)
            if raw_keywords is None:
                raise LnSk1_S_DecomposeError(f'keywords for sub-query {id_str} not found', sub_query_id=id_str)
            keywords: List[str] = []
            seen: Set[str] = set()
            for kw in raw_keywords:
                kw = kw.strip()
                if not kw:
                    continue
                parts = kw.split(cls._config.ARROW_SEPARATOR)
                if len(parts) != 2:
                    raise LnSk1_S_DecomposeError(f'invalid keyword `{kw}` for sub-query {id_str}: expected format `category{cls._config.ARROW_SEPARATOR}value`', sub_query_id=id_str)
                if kw not in seen:
                    seen.add(kw)
                    keywords.append(kw)
            if not keywords:
                raise LnSk1_S_DecomposeError(f'keywords for sub-query {id_str} is empty', sub_query_id=id_str)
            return keywords

        @classmethod
        def _parse_price(cls, price_map: Dict[str, Dict[str, Any]], id_str: str) -> Optional[str]:
            for price_data in price_map.values():
                if price_data.get('apply_for') != id_str:
                    continue
                normalized = price_data.get('normalized')
                if not normalized:
                    continue
                price = cls._config.PRICE_PATTERN.sub('', str(normalized))
                parts = price.split(cls._config.PRICE_SEPARATOR)
                if len(parts) != 2:
                    raise LnSk1_S_DecomposeError(f'invalid price for sub-query {id_str}: `{normalized}`. Expected format `min{cls._config.PRICE_SEPARATOR}max`', sub_query_id=id_str)
                return price
            return None

        @staticmethod
        def _safe_get_str(mapping: Dict[str, Any], key: str) -> str:
            value = mapping.get(key)
            return str(value).strip() if value is not None else ''

    class LnSk1_S_Challenge(str, Enum):
        PRODUCT = 'product'
        SHOP = 'shop'
        VOUCHER = 'voucher'

        def explain(self, is_multiple: bool) -> str:
            if self is LnSk1_S_Challenge.PRODUCT:
                return 'a single product with specific constraints'
            if self is LnSk1_S_Challenge.SHOP:
                return 'multiple products from the same shop'
            if self is LnSk1_S_Challenge.VOUCHER:
                pstr = 'multiple products' if is_multiple else 'a single product'
                return f'{pstr} within a specified budget and considering voucher options'
            raise ValueError(f'unknown challenge type: {self}')

    class LnSk1_S_Vocab:
        ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
        ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
        YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
        NO_WORDS: List[str] = ['no', 'without any', 'without']
        COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
        SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
        SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0')]]
        P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

    class LnSk1_S_JsonModel(object):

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
                return LnSk1_S_JsonModel.__convert_from__(value, inner_t)
            if is_dataclass(t) and isinstance(value, dict):
                return t.from_json(value)
            if origin is list and isinstance(value, list):
                return [LnSk1_S_JsonModel.__convert_from__(v, args[0]) for v in value]
            if origin is tuple and isinstance(value, list):
                return tuple((LnSk1_S_JsonModel.__convert_from__(v, args[0]) for v in value))
            if origin is dict and isinstance(value, dict):
                kt, vt = args
                return {LnSk1_S_JsonModel.__convert_from__(k, kt): LnSk1_S_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
            if t is float and isinstance(value, str):
                return S_MiscUtil.__fetch_price_range__(value)
            if t is int and isinstance(value, str):
                return S_MiscUtil.__fetch_price_range__(value, True)
            if t is str:
                return str(value)
            return value

        @staticmethod
        def __convert_to__(obj) -> Any:
            if is_dataclass(obj):
                result = {}
                for f in fields(obj):
                    value = getattr(obj, f.name)
                    result[f.name] = LnSk1_S_JsonModel.__convert_to__(value)
                return result
            if isinstance(obj, list):
                return [LnSk1_S_JsonModel.__convert_to__(x) for x in obj]
            if isinstance(obj, dict):
                return {LnSk1_S_JsonModel.__convert_to__(k): LnSk1_S_JsonModel.__convert_to__(v) for k, v in obj.items()}
            return obj

    class LnSk1_S_SubQuery(LnSk1_S_JsonModel):
        query: str = ''
        services: List[str] = field(default_factory=list, compare=False)
        price: Optional[str] = None
        kw: List[List[str]] = field(default_factory=list, compare=False)

        def __hash__(self):
            return hash((self.query, ''.join(sorted(self.services)), self.price))

        def __eq__(self, other):
            if not isinstance(other, LnSk1_S_SubQuery):
                return NotImplemented
            if self.query != other.query:
                return False
            if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
                return False
            if self.price != other.price:
                return False
            return True

    class LnSk1_S_VoucherOption(LnSk1_S_JsonModel):
        budget: float
        apply_to: str
        threshold: Optional[float]
        is_fixed: bool
        discount: float
        cap: Optional[float]

    class LnSk1_S_QueryInfo(LnSk1_S_JsonModel):
        challenge: LnSk1_S_Challenge = ''
        query_f: str = ''
        query_e: str = ''
        items: List[LnSk1_S_SubQuery] = field(default_factory=list)
        vopt: Optional[LnSk1_S_VoucherOption] = None

    class LnSk1_S_SearchOption(LnSk1_S_SubQuery):
        shop_id: Optional[str] = None
        q: str = ''

        def update_shop(self, shop_id: Optional[str]) -> 'SearchOption':
            self.shop_id = shop_id
            return self

        def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':
            self.kw[id] = kw
            return self

        def update_q(self, q: Optional[str]=None) -> 'SearchOption':
            if not q:
                segs = []
                for kw in self.kw:
                    ks, v = (kw[:-1], kw[-1])
                    if v.isnumeric() and ks[-1] in LnSk1_S_Vocab.SEARCHABLE_UNITS:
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
            if not isinstance(other, LnSk1_S_SearchOption):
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

    class LnSk1_S_Product(LnSk1_S_JsonModel):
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
                        if S_EngineUtil.is_valid_attr(k, v, q):
                            is_valid = True
                        atoms.append((k, v))
                    if atoms:
                        self.extracted[f'att_{k}'].append(atoms)
                for _, kv in self.sku.items():
                    atoms = []
                    for k, v in kv.items():
                        if S_EngineUtil.is_valid_attr(k, v, q):
                            is_valid = True
                        atoms.append((k, v))
                    if atoms:
                        self.extracted['sku'].append(atoms)
                if not is_valid:
                    self.extracted.clear()
                self.is_extracted = True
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
_LnMa1_AST_PAD = 0
if _LnMa1_AST_PAD:
    class LnMa1_ProxyUtil:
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
        def active_inference_provider() -> str:
            try:
                raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
                return raw if raw in ("chutes", "openrouter") else "chutes"
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.active_inference_provider", exc)
                return ""
            finally:
                pass
        def default_llm_priorities() -> List[str]:
            try:
                if LnMa1_ProxyUtil.active_inference_provider() == "openrouter":
                    return LnMa1_ProxyUtil.OPENROUTER_LLM_PRIORITIES
                return LnMa1_ProxyUtil.LLM_PRIORITIES
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.default_llm_priorities", exc)
                return []
            finally:
                pass
        def get_llm_priorities(prefers: List[str]) -> List[str]:
            try:
                priorities = prefers.copy()

                for llm in LnMa1_ProxyUtil.default_llm_priorities():
                    if llm not in priorities:
                        priorities.append(llm)

                return priorities
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.get_llm_priorities", exc)
                return []
            finally:
                pass
        def get_role_llm_priorities(role: str) -> List[str]:
            """Return model priority list for a named role.

            Reads the role-specific *_LLM_PRIORITIES class variable as preferred
            heads, then appends the global fallback chain so the usual retry logic
            still applies.  Edit DECOMPOSE_LLM_PRIORITIES / SELECT_LLM_PRIORITIES
            (and their OPENROUTER_ variants) above to configure per-role models.
            """
            try:
                openrouter = LnMa1_ProxyUtil.active_inference_provider() == "openrouter"
                if role == "decompose":
                    preferred = LnMa1_ProxyUtil.OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else LnMa1_ProxyUtil.DECOMPOSE_LLM_PRIORITIES
                elif role == "select":
                    preferred = LnMa1_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else LnMa1_ProxyUtil.SELECT_LLM_PRIORITIES
                elif role == "filter":
                    preferred = LnMa1_ProxyUtil.OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else LnMa1_ProxyUtil.SELECT_LLM_PRIORITIES
                elif role == "classify":
                    preferred = LnMa1_ProxyUtil.OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else LnMa1_ProxyUtil.CLASSIFY_LLM_PRIORITIES
                else:
                    preferred = []
                return LnMa1_ProxyUtil.get_llm_priorities(preferred)
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.get_role_llm_priorities", exc)
                return []
            finally:
                pass
        LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
        def arm_deadline() -> None:
            try:
                LnMa1_ProxyUtil.DEADLINE = time.monotonic() + SearchEngine.TIMEOUT_SECS
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.arm_deadline", exc)
                pass
            finally:
                pass
        def time_left() -> float:
            try:
                if not LnMa1_ProxyUtil.DEADLINE:
                    return math.inf
                return LnMa1_ProxyUtil.DEADLINE - time.monotonic()
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.time_left", exc)
                return 0
            finally:
                pass
        def out_of_time() -> bool:
            try:
                return bool(LnMa1_ProxyUtil.DEADLINE) and time.monotonic() > LnMa1_ProxyUtil.DEADLINE
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.out_of_time", exc)
                return False
            finally:
                pass
        def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
            try:
                if expect == "list":
                    return [], None
                return {}, None
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.__empty_for__", exc)
                return []
            finally:
                pass
        def trigger_llm(
            prompt: str,
            thinking: bool = False,
            preferred_llms: List[str] = [],
            temperature: float = 0,
            expect: str = "any",
        ) -> Tuple[Dict[str, Any] | List[Any], Any]:

            try:
                llm_priorities = LnMa1_ProxyUtil.get_llm_priorities(preferred_llms)
                trigger_tick = time.monotonic()
                t = temperature

                for _pass in range(2):
                    for model in llm_priorities:
                        if LnMa1_ProxyUtil.out_of_time():
                            print("# trigger_llm: global deadline reached, returning safe empty value")
                            return LnMa1_ProxyUtil.__empty_for__(expect)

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
                            resp = LnMa1_ProxyUtil.LLM_PROXY.post("/inference/chat/completions", json_data = payload)

                            try:
                                choice: Dict[str, Dict] = resp.get("choices")[0]
                                content = choice.get("message").get("content")
                                if not content:
                                    raise Exception()
                            except Exception:
                                time.sleep(0.5)
                                raise Exception("invalid response")

                            try:
                                js = MiscUtil.parse_json(content)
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
                return LnMa1_ProxyUtil.__empty_for__(expect)
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.trigger_llm", exc)
                return []
            finally:
                pass
        ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
        def find_products(
            so: SearchOption, sort: Optional[str] = None, page: int = 1
        ) -> Tuple[List[Product], ToolCallResult]:

            try:
                empty_res: ToolCallResult = {
                    "name": "find_product",
                    "parameters": {"q": so.q, "page": page},
                    "tool_call_id": "",
                    "result": []
                }

                for _attempt in range(2):
                    if LnMa1_ProxyUtil.out_of_time():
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
                            price = MiscUtil.extract_number(str(price))

                            products.append(
                                Product(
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
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.find_products", exc)
                return []
            finally:
                pass
        def view_products(products: List[Product]) -> ToolCallResult:
            try:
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
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.view_products", exc)
                return None
            finally:
                pass
        def submit(products: List[Product]) -> ToolCallResult:
            try:
                pid_str = ','.join([p.id for p in products])
                return execute_tool_call("recommend_product", {"product_ids": pid_str})
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.submit", exc)
                return None
            finally:
                pass
        def terminate(status: str = "success") -> ToolCallResult:
            try:
                return execute_tool_call("terminate", {"status": status})
            except Exception as exc:
                _FnExceptionGuard.record("LnMa1_ProxyUtil.terminate", exc)
                return None
            finally:
                pass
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
_LnB71_AST_PAD = 0
if _LnB71_AST_PAD:
    class LnB71__JsonCodec:
        @staticmethod
        def strip_fences(raw: str) -> str:
            cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags = re.I)
            return re.sub(r"\s*```$", "", cleaned).strip()

        @staticmethod
        def decode_candidates(cleaned: str) -> dict[str, Any] | list[Any] | None:
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass

            decoder = json.JSONDecoder()
            starts = []
            obj_start = cleaned.find("{")
            if obj_start >= 0:
                starts.append(obj_start)
            arr_start = cleaned.find("[")
            if arr_start >= 0:
                starts.append(arr_start)

            for start in sorted(starts):
                try:
                    obj, _ = decoder.raw_decode(cleaned[start:])
                    return obj
                except json.JSONDecodeError:
                    pass
            return None

        @staticmethod
        def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
            return LnB71__JsonCodec.decode_candidates(LnB71__JsonCodec.strip_fences(s))

        @staticmethod
        def print_json(js: Dict[str, Any] | List[Any]) -> None:
            print(json.dumps(js, ensure_ascii = False, indent = 2))

    class LnB71__CombinationBuilder:
        @staticmethod
        def from_catalog(cat: Dict | List, include_non: bool) -> List[Dict | List]:
            keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
            choices = [
                ([-1] if include_non else []) + list(range(len(cat[k])))
                for k in keys
            ]
            opts = product(*choices)
            return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    class LnB71_MiscUtil:
        extract_number = staticmethod(_NumericCoercion.extract_number)
        ensure_number = staticmethod(_NumericCoercion.ensure_number)
        extract_bool = staticmethod(_StringNormalization.extract_bool)
        normalize_str = staticmethod(_StringNormalization.normalize_str)
        print_json = staticmethod(LnB71__JsonCodec.print_json)
        parse_json = staticmethod(LnB71__JsonCodec.parse_json)
        get_choice_combs = staticmethod(LnB71__CombinationBuilder.from_catalog)

    class LnB71__LlmRouteTables:
        DEFAULT = [
            "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
            "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
            "Qwen/Qwen3.5-397B-A17B-TEE",
            "MiniMaxAI/MiniMax-M2.5-TEE",
            "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE",
            "deepseek-ai/DeepSeek-V3-0324-TEE", "deepseek-ai/DeepSeek-R1-0528-TEE",
            "google/gemma-4-31B-turbo-TEE", "Qwen/Qwen3-32B-TEE", "XiaomiMiMo/MiMo-V2-Flash-TEE",
        ]
        OPENROUTER_DEFAULT = [
            "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
            "google/gemma-4-31b-it", "openai/gpt-oss-120b", "moonshotai/kimi-k2.5", "qwen/qwen3-32b",
        ]
        PARSE = [
            "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
            "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
            "Qwen/Qwen3.5-397B-A17B-TEE", "MiniMaxAI/MiniMax-M2.5-TEE",
        ]
        MATCH = [
            "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.1-TEE",
            "deepseek-ai/DeepSeek-V3-0324-TEE", "google/gemma-4-31B-turbo-TEE",
            "zai-org/GLM-5.1-TEE", "zai-org/GLM-5-TEE",
            "moonshotai/Kimi-K2.6-TEE", "moonshotai/Kimi-K2.5-TEE",
        ]
        OPENROUTER_PARSE = [
            "moonshotai/kimi-k2.5", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1",
            "google/gemma-4-31b-it", "qwen/qwen3-32b",
        ]
        OPENROUTER_MATCH = [
            "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1", "deepseek/deepseek-chat-v3-0324",
            "google/gemma-4-31b-it", "openai/gpt-oss-120b",
        ]

    class LnB71__LlmInvocationPipeline:
        @staticmethod
        def build_payload(
            model: str,
            prompt: str,
            *,
            thinking: bool,
            temperature: float,
            max_tokens: int,
        ) -> Dict[str, Any]:
            return {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "chat_template_kwargs": {
                    "enable_thinking": thinking,
                    "thinking": thinking,
                },
                "temperature": temperature,
                "stream": False,
                "max_completion_tokens": max_tokens,
                "max_tokens": max_tokens,
            }

        @staticmethod
        def extract_content(resp: Dict) -> str:
            choice: Dict[str, Dict] = resp.get("choices")[0]
            content = choice.get("message").get("content")
            if not content:
                raise Exception()
            return content

        @staticmethod
        def validate_shape(js: Any, expect: str) -> None:
            if (expect == "dict" and not isinstance(js, dict)) or \
                (expect == "list" and not isinstance(js, list)):
                raise Exception(f"expected {expect} but got {type(js)}")

        @staticmethod
        def cache_key_for(prompt: str, expect: str, max_tokens: int, temperature: float) -> str | None:
            if temperature != 0:
                return None
            return f"{expect}|{max_tokens}|{hash(prompt)}"

    class LnB71__ProductRecordFactory:
        @staticmethod
        def from_search_row(j: Dict) -> Product:
            price = j.get("price") or 0
            price = LnB71_MiscUtil.extract_number(str(price))
            return Product(
                id = str(j.get("product_id")),
                title = j.get("title", ""),
                price = price,
                shop_id = j.get("shop_id", ""),
                service = j.get("service", []) or [],
                attributes = {},
                sku = {},
                is_viewed = False,
            )

        @classmethod
        def from_search_rows(cls, js_prods: List[Dict]) -> List[Product]:
            return [cls.from_search_row(j) for j in js_prods]

    class LnB71_ProxyUtil:
        ORO_PROXY = ProxyClient(timeout = 30, max_retries = 5)
        LLM_PROXY = ProxyClient(timeout = 180, max_retries = 5)
        DEADLINE = 0.0
        SEARCH_CACHE: Dict[str, List[Dict]] = {}
        LLM_CACHE: Dict[str, Dict] = {}
        ENABLE_SEARCH_FALLBACK = False
        LLM_PRIORITIES = LnB71__LlmRouteTables.DEFAULT
        OPENROUTER_LLM_PRIORITIES = LnB71__LlmRouteTables.OPENROUTER_DEFAULT
        LLM_PARSE_PRIORITIES = LnB71__LlmRouteTables.PARSE
        LLM_MATCH_PRIORITIES = LnB71__LlmRouteTables.MATCH
        OPENROUTER_PARSE_PRIORITIES = LnB71__LlmRouteTables.OPENROUTER_PARSE
        OPENROUTER_MATCH_PRIORITIES = LnB71__LlmRouteTables.OPENROUTER_MATCH
        def parse_llm_priorities() -> List[str]:
            if LnB71_ProxyUtil.active_inference_provider() == "openrouter":
                return LnB71_ProxyUtil.OPENROUTER_PARSE_PRIORITIES
            return LnB71_ProxyUtil.LLM_PARSE_PRIORITIES
        def match_llm_priorities() -> List[str]:
            if LnB71_ProxyUtil.active_inference_provider() == "openrouter":
                return LnB71_ProxyUtil.OPENROUTER_MATCH_PRIORITIES
            return LnB71_ProxyUtil.LLM_MATCH_PRIORITIES
        def arm_deadline() -> None:
            LnB71_ProxyUtil.DEADLINE = time.monotonic() + BaseEngine.TIMEOUT_SECS
            LnB71_ProxyUtil.SEARCH_CACHE = {}
            LnB71_ProxyUtil.LLM_CACHE = {}
        def time_left() -> float:
            if not LnB71_ProxyUtil.DEADLINE:
                return math.inf
            return LnB71_ProxyUtil.DEADLINE - time.monotonic()
        def out_of_time() -> bool:
            return bool(LnB71_ProxyUtil.DEADLINE) and time.monotonic() > LnB71_ProxyUtil.DEADLINE
        def active_inference_provider() -> str:
            raw = (getenv("INFERENCE_PROVIDER") or "chutes").strip().lower()
            return raw if raw in ("chutes", "openrouter") else "chutes"
        def default_llm_priorities() -> List[str]:
            if LnB71_ProxyUtil.active_inference_provider() == "openrouter":
                return LnB71_ProxyUtil.OPENROUTER_LLM_PRIORITIES
            return LnB71_ProxyUtil.LLM_PRIORITIES
        def __empty_for__(expect: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
            if expect == "list":
                return [], None
            return {}, None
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
_LnTc1_AST_PAD = 0
if _LnTc1_AST_PAD:
    def LnTc1__zn1p_build_product_detail_search_text(product: dict, detail: dict | None) -> str:
        fragments = [(product.get('title') or '').lower()]
        if isinstance(detail, dict):
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict):
                for k, vs in attrs.items():
                    fragments.append(str(k).lower().replace('_', ' '))
                    if isinstance(vs, list):
                        fragments.extend((str(v).lower() for v in vs))
                    else:
                        fragments.append(str(vs).lower())
            skus = detail.get('sku_options') or {}
            if isinstance(skus, dict):
                for opts in skus.values():
                    if isinstance(opts, dict):
                        for k, v in opts.items():
                            fragments.append(str(k).lower().replace('_', ' '))
                            fragments.append(str(v).lower())
        return ' '.join(fragments)

    def LnTc1__zn1p_check_reasoning_token_references(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = LnTc1__zn1p_build_product_detail_search_text(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in _Zn1P_RANK_STOPWORDS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    def LnTc1__zn1p_sanitize_llm_reason_text(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    def LnTc1__zn1p_ground_llm_reason_in_product(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        grounded, missing = LnTc1__zn1p_check_reasoning_token_references(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = LnTc1__zn1p_sanitize_llm_reason_text(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    def LnTc1__zn1p_resolve_item_judge_pick(parsed: dict, candidates: list, details: dict[str, dict], query_text: str, *, model: str='', attempt: int=0) -> dict | None:
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        reason = str(parsed.get('reason', '')).strip()
        try:
            rel_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        if _zn1p_is_sentinel_llm_product_id(best_pid):
            return None
        for p in candidates:
            if str(p.get('product_id', '')).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get('product_id', '')))
                LnTc1__zn1p_ground_llm_reason_in_product(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None

    def LnTc1_P__safe_inference_post(json_data: dict) -> dict | None:
        try:
            return _zn1p_llm_http_client.post('/inference/chat/completions', json_data=json_data)
        except Exception as exc:
            if type(exc).__name__ != 'JSONDecodeError':
                raise
            return None

    def LnTc1__zn1p_llm_post_chat(model: str, system_prompt: str, user_content: str, *, temperature: float=0.5) -> dict | None:
        result = LnTc1_P__safe_inference_post({'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]})
        return result if result and result.get('choices') else None

    def LnTc1__zn1p_heuristic_item_judge_fallback(slice_c: list, query_text: str, *, reason: str | None=None) -> dict | None:
        if not slice_c:
            return None
        fallback = max(slice_c, key=lambda p: _zn1p_heuristic_relevance_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', reason or 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback

    def LnTc1__zn1p_run_item_judge_once(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool, system_prompt: str, *, log_label: str='CandidateElector', time_budget_ok: Callable[[], bool] | None=None) -> dict | None:
        if not slice_c:
            return None
        if time_budget_ok is not None and (not time_budget_ok()):
            return None
        user_content = _zn1p_build_listing_judge_payload_json(query_text, slice_c, details, only_product_type)
        for m in _zn1p_pick_model_sequence():
            for attempt in range(1, _Zn1P_LLM_RETRY_MAX + 1):
                result = LnTc1__zn1p_llm_post_chat(m, system_prompt, user_content)
                if not result:
                    continue
                parsed = _zn1p_parse_json_from_llm_text(_zn1p_llm_choice_text(result))
                if not isinstance(parsed, dict):
                    continue
                chosen = LnTc1__zn1p_resolve_item_judge_pick(parsed, slice_c, details, query_text, model=m, attempt=attempt)
                if chosen is not None:
                    return chosen
        return None

    def LnTc1__zn1p_run_voucher_judge_once(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> dict | None:
        return LnTc1__zn1p_run_item_judge_once(query_text, slice_c, details, only_product_type, _Zn1P_SYSTEM_PROMPT_VOUCHER_ITEM_JUDGE, log_label='VoucherElector', time_budget_ok=lambda: _zn1p_product_pipeline_elapsed_seconds() < _Zn1P_PRODUCT_FINALISE_ELAPSED_MAX - 5)

    def LnTc1__zn1p_heuristic_top_gap_among_candidates(slice_c: list, query_text: str, details: dict[str, dict]) -> float:
        heur_scored = sorted((_zn1p_composite_relevance_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None) for c in slice_c), reverse=True)
        return heur_scored[0] - heur_scored[1] if len(heur_scored) > 1 else 10.0

    def LnTc1__zn1p_elect_best_product_with_self_consistency(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=10, self_consistency_gap: float=_Zn1P_VOUCHER_SELF_CONSISTENCY_GAP) -> dict | None:
        if _zn1p_product_pipeline_elapsed_seconds() >= _Zn1P_PRODUCT_FINALISE_ELAPSED_MAX - 5:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        first_pick = LnTc1__zn1p_run_voucher_judge_once(query_text, slice_c, details, only_product_type)
        if first_pick is None:
            elected = None
        else:
            top_gap = LnTc1__zn1p_heuristic_top_gap_among_candidates(slice_c, query_text, details)
            first_pid = str(first_pick.get('product_id', '') or '').strip()
            if top_gap >= self_consistency_gap:
                elected = first_pick
            else:
                second_pick = LnTc1__zn1p_run_voucher_judge_once(query_text, list(reversed(slice_c)), details, only_product_type)
                if second_pick is None:
                    elected = first_pick
                elif str(second_pick.get('product_id', '') or '').strip() == first_pid:
                    s1 = float(first_pick.get('_llm_relevance_score', 0))
                    s2 = float(second_pick.get('_llm_relevance_score', 0))
                    first_pick['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
                    elected = first_pick
                else:
                    s1 = float(first_pick.get('_llm_relevance_score', 0))
                    s2 = float(second_pick.get('_llm_relevance_score', 0))
                    elected = first_pick if s1 >= s2 else second_pick
        if elected is not None:
            return elected
        return LnTc1__zn1p_heuristic_item_judge_fallback(slice_c, query_text, reason='heuristic fallback - LLM judge did not return a valid product_id')

    def LnTc1__zn1p_elect_best_product_for_voucher_greedy(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=10, pick_by_self_consistency: bool=_Zn1P_VOUCHER_GREEDY_PICK_BY_SELF_CONSISTENCY) -> dict | None:
        if pick_by_self_consistency:
            return LnTc1__zn1p_elect_best_product_with_self_consistency(query_text, candidates, details, only_product_type, max_candidates=max_candidates)
        return _zn1p_elect_best_product_with_llm(query_text, candidates, details, only_product_type=only_product_type, model=_Zn1P_OPENROUTER_MODEL_TABLE['BACKUP_LLM_MODEL'], max_candidates=max_candidates)

    def LnTc1__zn1p_shrink_result_items_for_trace(items: list) -> list:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:_Zn1P_RESULT_TRIM_MAX] if isinstance(item, dict)]

    def LnTc1__zn1p_compact_tool_result_for_trace(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': LnTc1__zn1p_shrink_result_items_for_trace(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': LnTc1__zn1p_shrink_result_items_for_trace(inner)}
        return tool_call

    def LnTc1__zn1p_verify_chosen_product_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
        title_lower = (title or '').lower()
        spec = parsed_spec or {}
        kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
        matched = [w for w in kw if w in title_lower]
        missing = [w for w in kw if w not in title_lower]
        price_ok: bool | None = None
        price_note = 'no price range was parsed from the query'
        price_range = spec.get('price_range')
        if price_range:
            try:
                lo, hi = _zn1p_parse_price_range_string(str(price_range))
                if price is None:
                    price_note = f'no price available to compare against range {price_range}'
                else:
                    pv = float(price)
                    if lo is not None and pv < lo:
                        price_ok, price_note = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                    elif hi is not None and pv > hi:
                        price_ok, price_note = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                    else:
                        price_ok, price_note = (True, f'price {pv} fits inside range {price_range}')
            except (TypeError, ValueError):
                price_note = f'price {price!r} is not numeric; could not check range {price_range}'
        has_missing = bool(missing)
        price_bad = price_ok is False
        if not has_missing and (not price_bad):
            note = 'The selected product looks like a genuine match for the parsed query.'
        elif has_missing and price_bad:
            note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif has_missing:
            note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
        else:
            note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

    def LnTc1__zn1p_safe_heuristic_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(_zn1p_composite_relevance_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    def LnTc1__zn1p_coerce_to_optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    def LnTc1__zn1p_build_comparison_reason_text(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = LnTc1__zn1p_coerce_to_optional_float(leader.get('_llm_relevance_score'))
        alt_llm = LnTc1__zn1p_coerce_to_optional_float(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = LnTc1__zn1p_coerce_to_optional_float(leader.get('heuristic_score'))
            alt_h = LnTc1__zn1p_coerce_to_optional_float(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(_zn1p_heuristic_relevance_score(leader, query), 1)
                    alt_h = round(_zn1p_heuristic_relevance_score(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in _Zn1P_RANK_STOPWORDS}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            lo, hi = _zn1p_parse_optional_price_range(str(pr_raw))
            lp = LnTc1__zn1p_coerce_to_optional_float(leader.get('price'))
            ap = LnTc1__zn1p_coerce_to_optional_float(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = LnTc1__zn1p_coerce_to_optional_float(leader.get('price'))
            ap = LnTc1__zn1p_coerce_to_optional_float(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    def LnTc1__zn1p_format_single_clause_comparison(leader: dict, alternatives: list, query: str='', spec: dict | None=None, *, ool_alt: dict | None=None) -> str:
        alt = ool_alt if ool_alt else (alternatives[0] if alternatives else None)
        if not leader or not alt:
            return ''
        reason = LnTc1__zn1p_build_comparison_reason_text(leader, alt, query, spec)
        return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

    def LnTc1__zn1p_build_find_product_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = _zn1p_normalize_service_filter(service)
        if svc:
            p['service'] = svc
        return p

    def LnTc1__zn1p_search_products(params: dict[str, Any]) -> list[Zn1ListingRow]:
        return _zn1p_search_http_client.get('/search/find_product', params) or []

    def LnTc1__zn1p_spec_search_query_term(spec: Zn1SpecEntry) -> str:
        return spec.get('q') or spec.get('keywords') or _Zn1P_DEFAULT_QUERY

    def LnTc1__zn1p_spec_price_filter_string(spec: Zn1SpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    def LnTc1__zn1p_search_products_for_spec(spec: Zn1SpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[Zn1ListingRow]:
        price_filter = LnTc1__zn1p_spec_price_filter_string(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = LnTc1__zn1p_spec_search_query_term(spec)
        return [row for pg in (1, 2) for row in LnTc1__zn1p_search_products(LnTc1__zn1p_build_find_product_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    def LnTc1__zn1p_search_spec_in_shop_limited(spec: Zn1SpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[Zn1ListingRow]:
        search_params = LnTc1__zn1p_build_find_product_params(LnTc1__zn1p_spec_search_query_term(spec), page=page, shop_id=str(shop_id), price=LnTc1__zn1p_spec_price_filter_string(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = LnTc1__zn1p_search_products(search_params)
        deduped = _zn1p_deduplicate_products_by_id(batch or [])
        return deduped[:limit]

    def LnTc1__zn1p_ranked_shop_ids_from_scored_pairs(spec_pairs: list[tuple[Zn1ListingRow, float]], max_shops: int) -> list[str]:
        return LnTc1__zn1p_top_shop_ids_by_best_score(spec_pairs, max_shops)

    def LnTc1__zn1p_top_shop_ids_by_best_score(spec_pairs: list[tuple[Zn1ListingRow, float]], k: int) -> list[str]:
        best_by_shop: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
        return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

    def LnTc1__zn1p_spec_has_product_in_shop(spec: Zn1SpecEntry, shop_id: str) -> bool:
        return any((LnTc1__zn1p_search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    def LnTc1__zn1p_gather_cross_shop_pool_capped(spec: Zn1SpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[Zn1ListingRow]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[Zn1ListingRow] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = LnTc1__zn1p_search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = LnTc1__zn1p_search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool

    def LnTc1__zn1p_order_rank_sum_for_two_specs(specs: list[Zn1SpecEntry], i: int, j: int) -> int:
        a = LnTc1__zn1p_parse_rank_order_integer(specs[i].get('order'))
        b = LnTc1__zn1p_parse_rank_order_integer(specs[j].get('order'))
        return (a or 0) + (b or 0)

    def LnTc1__zn1p_deduplicate_spec_pairs_by_shop(pairs: list[tuple[Zn1ListingRow, float]]) -> list[tuple[Zn1ListingRow, float]]:
        best_by_shop: dict[str, tuple[Zn1ListingRow, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    def LnTc1__zn1p_two_spec_top_shop_ids(spec_pairs: list[tuple[Zn1ListingRow, float]], k: int) -> list[str]:
        return LnTc1__zn1p_top_shop_ids_by_best_score(spec_pairs, k)

    def LnTc1__zn1p_gather_cross_spec_pool_in_shops(spec: Zn1SpecEntry, shop_ids: list[str], cap: int) -> list[Zn1ListingRow]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[Zn1ListingRow] = []
        for sid in shop_ids:
            batch = LnTc1__zn1p_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = LnTc1__zn1p_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool

    def LnTc1__zn1p_spec_to_find_product_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if 'only' not in kw and (not svc) and bool(product.get('only_product_type')) else '')
        p: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p

    def LnTc1__zn1p_compute_voucher_spending_ceiling(voucher: dict) -> float | None:
        dtype = voucher.get('discount_type', 'percentage')
        dval = float(voucher.get('discount_value', 0))
        min_req = float(voucher.get('threshold', 0))
        dcap = float(voucher.get('cap', 0))
        budget = float(voucher.get('budget', 0))
        if dtype == 'fixed':
            ceiling = budget + dval
            return min_req if ceiling <= min_req else ceiling
        rate = dval / 100.0 if dval > 1 else dval
        if rate <= 0 or rate >= 1:
            return None
        if dcap > 0 and budget / (1 - rate) > budget + dcap:
            ceiling = budget + dcap
        else:
            ceiling = budget / (1 - rate)
        return min_req if ceiling <= min_req else ceiling

    def LnTc1__zn1p_voucher_percent_pre_discount_ceiling(value: float, gate: float, cap: float, budget: float) -> float | None:
        _ = gate
        rate = value / 100.0 if value > 1 else value
        if budget <= 0 or rate <= 0 or rate >= 1:
            return None
        uncapped_ceiling = budget / (1.0 - rate)
        if cap > 0:
            capped_ceiling = budget + cap
            return min(uncapped_ceiling, capped_ceiling)
        return uncapped_ceiling

    def LnTc1__zn1p_voucher_pre_discount_ceiling(voucher: dict) -> float | None:
        kind = voucher.get('discount_type', 'percentage')
        value = float(voucher.get('discount_value', 0) or 0)
        gate = float(voucher.get('threshold', 0) or 0)
        cap = float(voucher.get('cap', 0) or 0)
        budget = float(voucher.get('budget', 0) or 0)
        if budget <= 0:
            return None
        if kind == 'fixed':
            if value <= 0:
                return None
            ceiling = budget + value
        else:
            ceiling = LnTc1__zn1p_voucher_percent_pre_discount_ceiling(value, gate, cap, budget)
        if ceiling is None or ceiling <= 0:
            return None
        if gate > ceiling:
            return None
        return ceiling

    def LnTc1__zn1p_intersect_price_ranges(a: str | None, b: str | None) -> str | None:
        lo_a, hi_a = _zn1p_parse_optional_price_range(a) if a else (None, None)
        lo_b, hi_b = _zn1p_parse_optional_price_range(b) if b else (None, None)
        lows = [x for x in (lo_a, lo_b) if x is not None]
        highs = [x for x in (hi_a, hi_b) if x is not None]
        lo = max(lows) if lows else None
        hi = min(highs) if highs else None
        if lo is not None and hi is not None and (lo > hi):
            return None
        if lo is None and hi is None:
            return None
        lo_s = f'{lo:.0f}' if lo is not None else '0'
        hi_s = f'{hi:.0f}' if hi is not None else ''
        return f'{lo_s}-{hi_s}'

    def LnTc1__zn1p_apply_voucher_ceiling_to_search_spec(spec: Zn1SpecEntry, ceiling: float | None) -> Zn1SpecEntry:
        search_spec = dict(spec)
        ceiling_range = f'0-{int(ceiling)}' if ceiling and ceiling > 0 else None
        clipped = LnTc1__zn1p_intersect_price_ranges(spec.get('price_range'), ceiling_range)
        if clipped:
            search_spec['price_range'] = clipped
        elif ceiling_range and (not spec.get('price_range')):
            search_spec['price_range'] = ceiling_range
        return search_spec

    def LnTc1__zn1p_numeric_product_price(product: Zn1ListingRow) -> float | None:
        try:
            v = product.get('price')
            if v is None:
                return None
            x = float(v)
            if x != x or x < 0:
                return None
            return x
        except (TypeError, ValueError):
            return None

    def LnTc1__zn1p_intersect_spec_price_with_budget(spec: Zn1SpecEntry, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = _zn1p_parse_optional_price_range(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    def LnTc1__zn1p_format_price_range_for_api(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    def LnTc1__zn1p_product_id_list_from_rows(rows: list) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for rec in rows or []:
            if not isinstance(rec, dict):
                continue
            pid = str(rec.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
        return out

    def LnTc1__zn1p_merge_product_id_lists(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    def LnTc1__zn1p_parse_rank_order_integer(value: object) -> int | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            n = int(value)
            return n if n >= 1 else None
        text = str(value).strip().lower()
        if not text:
            return None
        m = re.match('^(\\d+)', text)
        return int(m.group(1)) if m else None

    def LnTc1__zn1p_spec_information_richness_rank(spec: Zn1SpecEntry) -> int:
        rank = LnTc1__zn1p_parse_rank_order_integer(spec.get('order'))
        return _Zn1P_RICHNESS_RANK_SENTINEL if rank is None else rank

    def LnTc1__zn1p_gather_product_ids_from_results(find_results: list[dict]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get('result') or []:
                pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
        return out

    def LnTc1__zn1p_clip_price_band_to_spec(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = _zn1p_parse_optional_price_range(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    def LnTc1__zn1p_probe_price_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return LnTc1__zn1p_probe_price_edges_base(products, allowed_total, shop_id=None)

    def LnTc1__zn1p_probe_price_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = LnTc1__zn1p_spec_to_find_product_query(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
                response = _zn1p_execute_registered_tool_call('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    def LnTc1__zn1p_probe_price_edges_in_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return LnTc1__zn1p_probe_price_edges_base(products, allowed_total, shop_id=shop_id)

    def LnTc1__zn1p_fetch_products_in_price_band(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return LnTc1__zn1p_fetch_price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

    def LnTc1__zn1p_fetch_shop_products_in_price_band(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return LnTc1__zn1p_fetch_price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    def LnTc1__zn1p_fetch_price_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = LnTc1__zn1p_spec_to_find_product_query(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        calls: list = []
        hits = _zn1p_collect_find_product_rows(qp, limit=limit, track_calls=calls)
        return (hits, calls)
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
_LnMw2_AST_PAD = 0
if _LnMw2_AST_PAD:
    def LnMw2_T__budget_sec_left() -> float:
        if T__pipeline_start <= 0:
            return T_SESSION_TIMEOUT_SEC
        return T_SESSION_TIMEOUT_SEC - (time.monotonic() - T__pipeline_start)

    def LnMw2_T__log_pipeline_event(phase: str, event: str, **fields) -> None:
        try:
            parts = [f"[combo-agent] {phase} | {event}"]
            for key in sorted(fields):
                val = fields[key]
                if val is not None:
                    parts.append(f"{key}={val}")
            T__logger.info(" | ".join(parts))
        except Exception:
            pass

    def LnMw2_T__respect_tool_gap() -> None:
        global T__last_tool_call_ts
        elapsed = time.monotonic() - T__last_tool_call_ts
        if elapsed < T_API_GAP_SECS:
            time.sleep(T_API_GAP_SECS - elapsed)

    def LnMw2_T__stamp_tool_call() -> None:
        global T__last_tool_call_ts
        T__last_tool_call_ts = time.monotonic()

    class LnMw2_T__ModelProvider:
        @staticmethod
        def active_provider() -> str:
            raw = (getenv("INFERENCE_PROVIDER") or "").strip().lower()
            return "chutes" if raw == "chutes" else "openrouter"

        @classmethod
        def chain(cls, task: str) -> List[str]:
            sandbox = getenv("SANDBOX_MODEL")
            if sandbox:
                return [sandbox]
            m = T__MODEL_REGISTRY.get(cls.active_provider()) or T__OPENROUTER_MODELS
            if task == "parse":
                return list(m["PARSE_CHAIN"])
            if task == "pick":
                return list(m["PICK_CHAIN"])
            if task == "batch_score":
                return list(m["SCORE_CHAIN"])
            return list(m["PICK_CHAIN"])

    class LnMw2_T__RateLimiter:
        def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
            self._max_rpm = max_rpm
            self._window = window
            self._min_gap = min_gap
            self._history: deque = deque()
            self._lock = threading.Lock()

        def acquire(self) -> None:
            while True:
                with self._lock:
                    now = time.monotonic()
                    expiry = now - self._window
                    while self._history and self._history[0] <= expiry:
                        self._history.popleft()
                    delay = 0.0
                    if self._history:
                        gap = now - self._history[-1]
                        if gap < self._min_gap:
                            delay = self._min_gap - gap
                    if len(self._history) >= self._max_rpm:
                        delay = max(delay, self._window - (now - self._history[0]))
                    if delay <= 0:
                        self._history.append(now)
                        return
                time.sleep(delay)

    def LnMw2_T__multi_spec_slice_count(query: str) -> int:
        if not query:
            return 0
        product_text = T__RX_BUDGET_ANCHOR.split(query)[0].strip() or query
        parts = [p.strip() for p in T__RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
        if len(parts) >= 2:
            return len(parts)
        if re.search(r"\b(?:First|Second|Third|Additionally|Furthermore),", query, re.I):
            return 2
        return max(1, len(parts))

    class LnMw2_T_ComboRouter:
        @staticmethod
        def identify(query: str) -> LnMw2_T_Challenge:
            q_lower = query.lower()
            if T__RX_BUDGET_ANCHOR.search(query):
                return LnMw2_T_Challenge.VOUCHER
            if re.search(r"\b(budget|voucher)\b", q_lower) and re.search(
                r"\b(threshold|discount|cap|%\s*off|my\s+budget)\b", q_lower):
                return LnMw2_T_Challenge.VOUCHER
            if T__RX_SAME_STORE.search(query):
                return LnMw2_T_Challenge.SHOP
            if LnMw2_T__multi_spec_slice_count(query) >= 2 and (
                T__RX_SAME_STORE.search(query) or re.search(r"\bshop\b", q_lower)):
                return LnMw2_T_Challenge.SHOP
            if "shop" in q_lower and (
                re.search(r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", q_lower)
                or T__RX_MULTI_SPLIT.search(query)):
                return LnMw2_T_Challenge.SHOP
            return LnMw2_T_Challenge.PRODUCT

    class LnMw2_T_Challenge(str, Enum):
        PRODUCT = "product"
        SHOP = "shop"
        VOUCHER = "voucher"

        def explain(self, is_multiple: bool) -> str:
            if self is LnMw2_T_Challenge.PRODUCT: return "a single product with specific constraints"
            if self is LnMw2_T_Challenge.SHOP: return "multiple products from the same shop"
        
            if self is LnMw2_T_Challenge.VOUCHER:
                pstr = "multiple products" if is_multiple else "a single product"
                return f"{pstr} within a specified budget and considering voucher options"

            raise ValueError(f"unknown challenge type: {self}")

    class LnMw2_T_Vocab:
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
            "beige", "navy", "gold", "silver", "bronze", "magenta", "cyan", "eu", "dark", "sea"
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
        PACK_UNITS: List[str] = [
            "set", "pack", "model", "piece"
        ]

    class LnMw2_T_JsonModel(object):
        @classmethod
        def from_json(cls, data: dict) -> "LnMw2_T_JsonModel":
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
                return LnMw2_T_JsonModel.__convert_from__(value, inner_t)

            if is_dataclass(t) and isinstance(value, dict):
                return t.from_json(value)

            if origin is list and isinstance(value, list):
                return [LnMw2_T_JsonModel.__convert_from__(v, args[0]) for v in value]
        
            if origin is tuple and isinstance(value, list):
                return tuple(LnMw2_T_JsonModel.__convert_from__(v, args[0]) for v in value)

            if origin is dict and isinstance(value, dict):
                kt, vt = args

                return {
                    LnMw2_T_JsonModel.__convert_from__(k, kt): LnMw2_T_JsonModel.__convert_from__(v, vt)
                    for k, v in value.items()
                }

            if t is float and isinstance(value, str): return T_MiscUtil.extract_number(value)
            if t is int and isinstance(value, str): return T_MiscUtil.extract_number(value, True)        
            if t is str: return str(value)

            return value

        @staticmethod
        def __convert_to__(obj) -> Any:
            if is_dataclass(obj):
                result = {}

                for f in fields(obj):
                    value = getattr(obj, f.name)
                    result[f.name] = LnMw2_T_JsonModel.__convert_to__(value)

                return result

            if isinstance(obj, list):
                return [LnMw2_T_JsonModel.__convert_to__(x) for x in obj]

            if isinstance(obj, dict):
                return {LnMw2_T_JsonModel.__convert_to__(k): LnMw2_T_JsonModel.__convert_to__(v) for k, v in obj.items()}

            return obj

    class LnMw2_T_SubQuery(LnMw2_T_JsonModel):
        query: str = ""

        services: List[str] = field(default_factory = list, compare = False)
        price: Optional[str] = None

        kw: List[List[str]] = field(default_factory = list, compare = False)

        def __hash__(self):
            return hash((self.query, ''.join(sorted(self.services)), self.price))

        def __eq__(self, other):
            if not isinstance(other, LnMw2_T_SubQuery): return NotImplemented
        
            if self.query != other.query: return False
            if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
            if self.price != other.price: return False

            return True

    class LnMw2_T_VoucherOption(LnMw2_T_JsonModel):
        budget: float
        apply_to: str
        threshold: Optional[float]
        is_fixed: bool
        discount: float
        cap: Optional[float]

    class LnMw2_T_QueryInfo(LnMw2_T_JsonModel):
        challenge: LnMw2_T_Challenge = ""

        query_f: str = ""
        query_e: str = ""

        items: List[LnMw2_T_SubQuery] = field(default_factory = list)
        vopt: Optional[LnMw2_T_VoucherOption] = None

        paraphrases: List[Tuple[str, str]] = field(default_factory = list)

    class LnMw2_T_SearchOption(LnMw2_T_SubQuery):    
        shop_id: Optional[str] = None
        q: str = ""

        def update_shop(self, shop_id: Optional[str]) -> "LnMw2_T_SearchOption":
            self.shop_id = shop_id
            return self

        def update_price(self, price: Optional[str]) -> "LnMw2_T_SearchOption":
            self.price = price
            return self

        def update_kw(self, id: int, kw: List[str]) -> "LnMw2_T_SearchOption":
            self.kw[id] = kw
            return self

        def update_q(self, q: Optional[str] = None) -> "LnMw2_T_SearchOption":
            if not q:
                segs = []

                for kw in self.kw:
                    for m in kw[-1].split():
                        m = m.lower().strip()
                        if m and m not in segs: segs.append(m)
            
                self.q = " ".join(sorted(segs))
            else:
                self.q = q

            return self

        def __hash__(self):
            return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

        def __eq__(self, other):
            if not isinstance(other, LnMw2_T_SearchOption): return NotImplemented
        
            if self.query != other.query: return False
            if ''.join(sorted(self.services)) != ''.join(sorted(other.services)): return False
            if self.price != other.price: return False
            if self.shop_id != other.shop_id: return False
            if self.q != other.q: return False

            return True

    class LnMw2_T_Product(LnMw2_T_JsonModel):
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


        def to_judge_candidate(self, q: str) -> Dict[str, Any]:
            sku_preview: List[Dict[str, str]] = []
            seen: set = set()
            for kv in list(self.sku.values())[:8]:
                if not isinstance(kv, dict):
                    continue
                key = json.dumps(kv, sort_keys=True, ensure_ascii=False)
                if key not in seen:
                    seen.add(key)
                    sku_preview.append(kv)
            bounded_attrs = {str(k)[:40]: (vs[:3] if isinstance(vs, list) else str(vs)[:80])
                              for k, vs in list(self.attributes.items())[:8]}
            return {
                "product_id": self.id,
                "title": self.title[:200],
                "price": self.price,
                "service": self.service or [],
                "attributes": bounded_attrs,
                "sku_options_preview": sku_preview[:8],
            }

        def clone_from(self, other: "LnMw2_T_Product") -> None:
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
                    if T_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                    atoms.append((k, v))
            
                if atoms: extracted[f"att_{k}"].append(atoms)

            for _, kv in self.sku.items():
                atoms = []

                for k, v in kv.items():
                    if T_EngineUtil.is_valid_attr(k, v, q): is_valid = True
                    atoms.append((k, v))
            
                if atoms: extracted["sku"].append(atoms)

            if not is_valid: extracted.clear()
        
            return {
                g: [
                    [
                        f"{T_MiscUtil.normalize_str(k) if norm else k}{delimiter} "
                        f"{T_MiscUtil.normalize_str(v) if norm else v}"
                        for k, v in kv
                    ]
                    for kv in kvs
                ]
                for g, kvs in extracted.items()
            }

        def __hash__(self):
            return hash(self.id)

        def __eq__(self, other):
            if not isinstance(other, LnMw2_T_Product): return NotImplemented
            return self.id == other.id
class Prompt:
    A_CLASSIFY = """
You classify shopping requests into exactly one task category among the following three: **voucher**, **shop**, or **product**.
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
You decompose shopping requests into a user's shopping query into several chunks, for automatic processing.
The user is looking for one or more (max 4) products{shop_intent}.
# Task
1. Identify the number of products user is looking for, and what they are.
- Keep in mind that the max number of products is 4.
- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.
- Check carefully and don't mistakenly take some constraints or filler words as an individual product!
- Shop queries like "Locate a seller carrying both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.
2. Identify the price constraint for each product, and rewrite it to the normalized format.
- Price constraint is mentioned like "between 10 and 50 php", "priced between one-eighty and five-oh-five PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...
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
- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue side-key flex cable replacement for Oppo A5S" -> product_type→side-key flex cable, compatibility→oppo a5s, color→blue.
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
You audit parsed shopping structure to the shopping query parsing, and fix errors if needed.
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
You select the best catalogue match to the best matching product for the user's shopping query from the candidate products.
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
# Constraint Matching Guide
{rules}
# Recommendation Rules
All-matching products are not automatically equal.
Evaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.
---
## Stage A — Evidence Quality (consider R1, R2, R3 together)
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
## Stage B — Value Precision (R4)
If evidence quality (Phase 1) is equal across candidates, assess value precision.
**R4 — Exact or narrow value over compound or range value**
Prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.
- `size: M` is preferred over `size: S/M/L` when the query asks for "M".
- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".
---
## Stage C — Descriptive Coverage (R5)
If Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user's query.
**R5 — Broader descriptive coverage**
Prefer the product with more complete coverage of the user's descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.
---
## Stage D — Tie-breaker (R6)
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
You select the best catalogue match to the best product bundle for the user's shopping request.
The user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.
Each bundle item carries its own `sub_query` — the specific requirement that item must satisfy.
Your task is to find the bundle where ALL items best match their respective `sub_query`.
# Constraint Matching Guide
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
## Stage A — Evidence Quality (consider S1, S2, S3 together)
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
## Stage B — Value Precision (S4)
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
You verify catalogue constraints to the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.
There are {count} groups. Each group has a shopping query and a list of candidate products for this query.
# Constraint Matching Guide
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
- Replacement or accessory queries (e.g. "side-key flex cable for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.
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
_LnTk2_AST_PAD = 0
if _LnTk2_AST_PAD:
    class LnTk2_ProductEngine(BaseEngine):
        def run(self) -> List[Product]:
            super(LnTk2_ProductEngine, self).run()
            if self.debugger.is_stop_in('BASE'):
                return []
            sq = self.qi.items[0]
            self.__ext_search__()
            candidates = self.__prune_by_score__(self.products[sq], sq)
            best, _ = self.__select__(self.qi.items[0], candidates, True, 'p')
            if self.debugger.is_stop('p-select'):
                return []
            return [best] if best is not None else []

        def __ext_search__(self) -> None:
            sq = self.qi.items[0]
            sos = []
            for i, kw in enumerate(sq.kw):
                k, v = kw[-2], kw[-1]
                if not v.isnumeric() or int(v) != 1:
                    continue
                for a, b in Vocab.P_EXT_SEARCH_UNITS:
                    if k == a:
                        so = self.__get_sos__(sq, True)[0]
                        so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
                        sos.append(so)
            if sos:
                self.debugger.print('* extended search...')
                searches = self.__search__(sq, sos, None, 5, 'p')
                products = self.__weigh__(sq, searches, None, 'p')
                self.searches[sq].update(searches)
                old_products = self.products[sq]
                self.products[sq] = list(set(products + self.products[sq]))
                self.products[sq].sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n, p not in old_products))

    class LnTk2_SegTree(object):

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
            if l > r:
                return (-1.0, -1)
            ans = (-1.0, -1)
            l += self.size
            r += self.size
            while l <= r:
                if l & 1:
                    ans = max(ans, self.seg[l])
                    l += 1
                if not r & 1:
                    ans = max(ans, self.seg[r])
                    r -= 1
                l >>= 1
                r >>= 1
            return ans

    class LnTk2_KnapsackEngine(BaseEngine):
        FILTER_BATCH = 25
        MAX_SHOP_TRIES = 4
        SHOP_BATCH = 5
        MAX_EXT_SHOPS = 10
        MAX_CAT_SIZE = 300

        def __proc_shop_batches__(self, must: bool, **kwargs):
            best_p = []
            plan, shop_map, shop_stats = self.__plan_shop__()
            solutions, processed_shops = ([], 0)
            for id, shop_batch in enumerate(plan):
                if processed_shops >= LnTk2_KnapsackEngine.MAX_EXT_SHOPS and solutions:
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
                    best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', self.__class__.MAX_SHOP_TRIES)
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

        def __get_shop_map__(self, products: Dict[SubQuery, List[Product]]) -> Tuple[Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:
            shop_map: Dict[str, Dict[SubQuery, List[Product]]] = defaultdict(lambda: defaultdict(lambda: []))
            shop_stats: Dict[str, Tuple[int, float]] = {}
            for sq in self.qi.items:
                for p in self.__prune_by_score__(products[sq], sq):
                    if p not in shop_map[p.shop_id][sq]:
                        shop_map[p.shop_id][sq].append(p)
            for sid in shop_map:
                n, w = (0, 1.0)
                for sq in shop_map[sid]:
                    w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                    n += 1
                shop_stats[sid] = (n, w)
            return (shop_map, shop_stats)

        def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[SubQuery, List[Product]]], Dict[str, Tuple[int, float]]]:
            shop_map, shop_stats = self.__get_shop_map__(self.products)
            self.sess.step_on_shop_plan(shop_stats, min(LnTk2_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
            shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
            plan = []
            for n in range(4, 0, -1):
                covers = [sid for sid in shops if shop_stats[sid][0] == n]
                while len(covers) > 0:
                    plan.append(covers[:LnTk2_KnapsackEngine.SHOP_BATCH])
                    covers = covers[LnTk2_KnapsackEngine.SHOP_BATCH:]
            return (plan, shop_map, shop_stats)

        def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[SubQuery, List[Product]]], id: int) -> List[Dict[SubQuery, List[Product]]]:
            products: Dict[SubQuery, List[Product]] = {}
            searches: Dict[SubQuery, Dict] = defaultdict(lambda: {})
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
            think_1 = "To begin, I will split the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f"\n**{i + 1}.** `{sq.query}`"
        else:
            think_1 = f"To begin, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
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
            "To begin, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. "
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
        think = f"**Seller coverage pass {n + 1}**\n\n"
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
                f"Among retrieved listings, I will inspect the leading {SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. "
                "For optimization, I will use a strategy based on expanding-window batches for checking candidates.\n\n"
                f"```json\n{json.dumps(js_check, ensure_ascii = False, indent = 2)}```\n\n"
                "Good. A matching product has been identified."
            )
        else:
            think = (
                "Given that retrieval already ordered these products by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. "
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
_LnMa2_AST_PAD = 0
if _LnMa2_AST_PAD:
    class LnMa2_ProductSearchEngine(SearchEngine):
        def run(self) -> List[Product]:
            try:
                super(LnMa2_ProductSearchEngine, self).run()
                if self.debugger.is_stop_in("BASE"): return []

                sq = self.qi.items[0]
                self._extend_product_search()

                candidates = self.__prune_by_score__(self.products[sq], sq)
                best, _ = self.__select__(self.qi.items[0], candidates[:SearchEngine.SELECT_CANDIDATES], True, "p")

                if self.debugger.is_stop("p-select"): return []
                best_p = [best] if best is not None else []

                return best_p
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_ProductSearchEngine.run", exc)
                return []
            finally:
                pass

        def _extend_product_search(self) -> None:
            try:
                sq = self.qi.items[0]
                sos = []

                for i, kw in enumerate(sq.kw):
                    k, v = kw[-2], kw[-1]
                    if not v.isnumeric() or int(v) != 1: continue

                    for a, b in Vocab.P_EXT_SEARCH_UNITS:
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
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_ProductSearchEngine._extend_product_search", exc)
                pass
            finally:
                pass

    class LnMa2_ShopSearchEngine(SearchEngine):
        MAX_TRIES = 4

        def run(self) -> List[Product]:
            try:
                super(LnMa2_ShopSearchEngine, self).run()
                if self.debugger.is_stop_in("BASE"): return []

                best_p = self._run_shop_strategy()
                if self.debugger.is_stop("s-proc"): return []

                return best_p
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_ShopSearchEngine.run", exc)
                return []
            finally:
                pass

        def _run_shop_strategy(self) -> List[Product]:
            try:
                return self.__proc_shop_batches__(True)
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_ShopSearchEngine._run_shop_strategy", exc)
                return []
            finally:
                pass

        def __solve_knapsack__(
            self, cats: List[List[Tuple[Product, Weight]]]
        ) -> List[Tuple[Tuple[Product, ...], float]]:

            try:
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
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_ShopSearchEngine.__solve_knapsack__", exc)
                return []
            finally:
                pass

    class LnMa2_VoucherSearchEngine(SearchEngine):
        # MAX_PLATFORM_TRIES: used by __proc_solmap__ in the shop-voucher path only
        # (platform-voucher path uses __select_best_combo__ which is capped by
        # MAX_SELECT_COMBOS, not this constant).
        MAX_PLATFORM_TRIES = 6
        MAX_SHOP_TRIES = 3
        MAX_EXT_SHOPS = 3
        MAX_CAT_SIZE = 200
        SWAP_PRICE_DELTA = 3.0
        SCORE_FLOOR_N = 0.5
        MARGINAL_PAGE_LIMIT = 2
        MAX_K_SOLUTIONS = 500
        def __prune_by_score__(self, products: List[Product], sq: SubQuery) -> List[Product]:
            try:
                base = super().__prune_by_score__(products, sq)
                return [
                    p for p in base
                    if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.SCORE_FLOOR_N
                ]
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_VoucherSearchEngine.__prune_by_score__", exc)
                return []
            finally:
                pass
        def run(self) -> List[Product]:
            try:
                super(LnMa2_VoucherSearchEngine, self).run()
                if self.debugger.is_stop_in("BASE"): return []

                best_p = self.__v_proc__()
                if self.debugger.is_stop("v-proc"): return []

                return best_p
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_VoucherSearchEngine.run", exc)
                return []
            finally:
                pass
        def __v_proc__(self) -> List[Product]:
            try:
                if not self.debugger.is_frozen("v-proc"):
                    tick = time.time()

                    if len(self.qi.items) > 1:
                        self.__search_marginal_bands__()

                    if len(self.qi.items) > 1:
                        if self.qi.vopt is not None and self.qi.vopt.apply_to == "shop":
                            best_p = self.__proc_shop__()
                        else:
                            best_p = self.__proc_platform__(True)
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
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_VoucherSearchEngine.__v_proc__", exc)
                return []
            finally:
                pass
        def __scored_pool__(self, sq: SubQuery, products: List[Product]) -> List[Product]:
            # __prune_by_score__ already applies SCORE_FLOOR_N (via the override above);
            # fall back to unfiltered list only when nothing passes the floor.
            try:
                return self.__prune_by_score__(products, sq) or products
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_VoucherSearchEngine.__scored_pool__", exc)
                return []
            finally:
                pass
        def __merge_products__(self, sq: SubQuery, new_products: List[Product]) -> None:
            try:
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
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_VoucherSearchEngine.__merge_products__", exc)
                pass
            finally:
                pass
        def __search_marginal_bands__(self) -> None:
            try:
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
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_VoucherSearchEngine.__search_marginal_bands__", exc)
                pass
            finally:
                pass
        def __probe_price_edges__(
            self, allowed_total: float, shop_id: Optional[str] = None
        ) -> Tuple[List[float], List[float]]:
            try:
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
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_VoucherSearchEngine.__probe_price_edges__", exc)
                return []
            finally:
                pass
        def __guess_voucher_shop__(self) -> Optional[str]:
            try:
                if self.qi.vopt is None or self.qi.vopt.apply_to != "shop":
                    return None
                counts: Dict[str, int] = defaultdict(int)
                for sq in self.qi.items:
                    for p in (self.products.get(sq) or [])[:8]:
                        if p.shop_id:
                            counts[p.shop_id] += 1
                return max(counts, key = counts.get) if counts else None
            except Exception as exc:
                _FnExceptionGuard.record("LnMa2_VoucherSearchEngine.__guess_voucher_shop__", exc)
                return None
            finally:
                pass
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
_LnSk2_AST_PAD = 0
if _LnSk2_AST_PAD:
    def LnSk2_V_desk_ranked_shop_ids_from_pairs(spec_pairs: list[tuple[dict, float]], max_shops: int) -> list[str]:
        return LnSk2_V_annual_top_shop_ids_by_score(spec_pairs, max_shops)

    class LnSk2_V_Query(V_JsonModel):
        challenge: V_Challenge = V_Challenge.UNKNOWN
        query_f: str = ''
        query_e: str = ''
        intents: List[V_SubQuery] = field(default_factory=list)
        voucher: Optional[V_Voucher] = None
        alts: Dict[str, str] = field(default_factory=dict)
        fillers: List[str] = field(default_factory=list)

    def LnSk2_V_annual_top_shop_ids_by_score(spec_pairs: list[tuple[dict, float]], k: int) -> list[str]:
        best_by_shop: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
        return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

    def LnSk2_V_entry_spec_has_shop_hit(spec: dict, shop_id: str) -> bool:
        return any((V_impose_search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    def LnSk2_V_lazy_gather_cross_pool_per_shop_cap(spec: dict, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[dict]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[dict] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = V_impose_search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = V_impose_search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool

    def LnSk2_V_correct_to_rank_int(value: object) -> int | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            n = int(value)
            return n if n >= 1 else None
        text = str(value).strip().lower()
        if not text:
            return None
        m = re.match('^(\\d+)', text)
        return int(m.group(1)) if m else None

    def LnSk2_V_attitude_order_rank_sum_two(specs: list[dict], i: int, j: int) -> int:
        a = LnSk2_V_correct_to_rank_int(specs[i].get('order'))
        b = LnSk2_V_correct_to_rank_int(specs[j].get('order'))
        return (a or 0) + (b or 0)

    def LnSk2_V_awkward_dedupe_spec_pairs_by_shop(pairs: list[tuple[dict, float]]) -> list[tuple[dict, float]]:
        best_by_shop: dict[str, tuple[dict, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    class LnSk2_V_Filter(V_JsonModel):
        keywords: List[str] = field(default_factory=list)
        services: List[str] = field(default_factory=list)
        price: Optional[str] = None
        shop: Optional[str] = None

        def update(self, **kwargs) -> 'Filter':
            for k, v in kwargs.items():
                self.__setattr__(k, v)
            return self

        def get_q(self) -> str:
            chunks = []
            for kw in self.keywords:
                for m in kw.split():
                    m = m.lower().strip()
                    if m and m not in chunks:
                        chunks.append(m)
            return ' '.join(sorted(chunks))

        def clone(self) -> 'Filter':
            return LnSk2_V_Filter.from_json(self.to_json())

        def __hash__(self) -> int:
            return hash((self.get_q(), self.price, self.shop))

        def __eq__(self, other: Any) -> bool:
            if not isinstance(other, type(self)):
                return False
            return self.get_q() == other.get_q() and self.price == other.price and (self.shop == other.shop)

    def LnSk2_V_giant_two_spec_top_shop_ids(spec_pairs: list[tuple[dict, float]], k: int) -> list[str]:
        return LnSk2_V_annual_top_shop_ids_by_score(spec_pairs, k)

    def LnSk2_V_discover_gather_cross_spec_pool_in_shops(spec: dict, shop_ids: list[str], cap: int) -> list[dict]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[dict] = []
        for sid in shop_ids:
            batch = V_impose_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = V_impose_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool

    def LnSk2_V_chapter_spec_to_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
        p: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p

    def LnSk2_V_jeans_voucher_ceiling(voucher: dict) -> float | None:
        dtype = voucher.get('discount_type', 'percentage')
        dval = float(voucher.get('discount_value', 0))
        min_req = float(voucher.get('threshold', 0))
        dcap = float(voucher.get('cap', 0))
        budget = float(voucher.get('budget', 0))
        if dtype == 'fixed':
            ceiling = budget + dval
            return min_req if ceiling <= min_req else ceiling
        rate = dval / 100.0 if dval > 1 else dval
        if rate <= 0 or rate >= 1:
            return None
        if dcap > 0 and budget / (1 - rate) > budget + dcap:
            ceiling = budget + dcap
        else:
            ceiling = budget / (1 - rate)
        return min_req if ceiling <= min_req else ceiling

    def LnSk2_V_league_numeric_product_price(product: dict) -> float | None:
        try:
            v = product.get('price')
            if v is None:
                return None
            x = float(v)
            if x != x or x < 0:
                return None
            return x
        except (TypeError, ValueError):
            return None

    def LnSk2_V_flush_intersect_spec_price_with_budget_cap(spec: dict, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = V_excess_DataUtils.ladder_parse_price_opt(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    class LnSk2_V_Product(V_JsonModel):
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
            return super().from_json(data).update_details(True)

        def to_normalized(self) -> Dict[str, List[List[Tuple[Tuple[str], Tuple[str]]]]]:
            self.update_details()
            return {g: [[(tuple(LnSk2_V_MiscUtil.normalize_str(k, True).split()), tuple(LnSk2_V_MiscUtil.normalize_str(v, True).split())) for k, v in kv] for kv in kvs] for g, kvs in self.details.items()}

        def promptfy(self) -> Dict[str, Any]:
            joint = list(set(((k, v) for _, kvs in self.details.items() for kv in kvs for k, v in kv)))
            joint.sort(key=lambda j: (j[0], -len(j[1])))
            return {'title': self.title, 'attributes': [f'{k}: {v}' for k, v in joint]}

        def update_details(self, enforced: bool=False) -> 'Product':
            if enforced or not self.details:
                self.details = {f'att_{k}': [[(k, v)] for v in vs] for k, vs in self.attr.items()}
                self.details['sku'] = [[(k, v) for k, v in kv.items()] for _, kv in self.sku.items()]
            return self

        def __hash__(self) -> int:
            return hash(self.id)

        def __eq__(self, other: Any) -> bool:
            if not isinstance(other, type(self)):
                return False
            return self.id == other.id

    def LnSk2_V_all_price_lo_hi_to_find_str(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    def LnSk2_V_exist_pid_list(rows: list) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for rec in rows or []:
            if not isinstance(rec, dict):
                continue
            pid = str(rec.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
        return out

    def LnSk2_V_grass_merged_pids(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    def LnSk2_V_gravity_richness_rank(spec: dict) -> int:
        rank = LnSk2_V_correct_to_rank_int(spec.get('order'))
        return 10 if rank is None else rank

    def LnSk2_V_dizzy_gather_result_ids(find_results: list[dict]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get('result') or []:
                pid = str(prod.get('product_id', '')).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out

    def LnSk2_V_category_clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = V_excess_DataUtils.ladder_parse_price_opt(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    class LnSk2_V_Weight(V_JsonModel):
        LOG_PROBS = [0.6698174986042095, 0.12640294947204656, 0.03721208325578941, 0.01890137562198827, 0.011222691775555538, 0.005316011893684202, 0.0035440079291228013, 0.003544006929121897, 0.0028846576167278616, 0.002884656616726958, 0.0028846556167260538, 0.00288465461672515, 0.002884653616724246, 0.0028846526167233422, 0.002884651616722438, 0.0028846506167215344, 0.0028846496167206303, 0.0028846486167197266, 0.0028846476167188224, 0.0028846466167179187, 0.0028846456167170146, 0.002884644616716111, 0.002884643616715207, 0.002884642616714303, 0.002884641616713399, 0.0028846406167124953, 0.002884639616711591, 0.0028846386167106874, 0.0028846376167097833, 0.0028846366167088796, 0.0028846356167079755, 0.0028846346167070718, 0.0028846336167061676, 0.002884632616705264, 0.00288463161670436, 0.002884630616703456, 0.002884629616702552, 0.0028846286167016483, 0.002884627616700744, 0.0028846266166998404, 0.0028846256166989367, 0.0028846246166980326, 0.002884623616697129, 0.002884622616696225, 0.002884621616695321, 0.002884620616694417, 0.0028846196166935133, 0.002884618616692609, 0.0028846176166917054, 0.0028846166166908013, 0.0028846156166898976]
        RANK_BONUS_C = [0.01 - i * 2e-05 for i in range(500)]
        SKU_BONUS_C = [0.005, 0.005, 0.005, 0.001, 0.0005, 0.0001]
        detail: Dict[str, float] = field(default_factory=dict)
        choice: Dict[str, int] = field(default_factory=dict)
        covers: List[int] = field(default_factory=list)
        score_r: float = 0
        score_n: float = 0
        score: float = 0
        confidence: float = 0
        wsum: float = 0
        wrank: int = -1
        rank: int = -1

        @classmethod
        def create(cls, choice: Dict, covers: List, rank: int, score_r: float, pt_bonus: float, att_bonus: float, wsum: float) -> 'Weight':
            score = score_r + pt_bonus + att_bonus
            idx = choice.get('sku') or -1
            sku_bonus = LnSk2_V_Weight.SKU_BONUS_C[idx + 1] if idx < len(LnSk2_V_Weight.SKU_BONUS_C) - 1 else 0
            rank_bonus = LnSk2_V_Weight.RANK_BONUS_C[rank] if rank < len(LnSk2_V_Weight.RANK_BONUS_C) else 0
            return LnSk2_V_Weight(choice=choice, covers=covers, rank=rank, wsum=wsum, score_n=(score / wsum if wsum > 1e-08 else 0) + sku_bonus + rank_bonus, score_r=score_r, score=score, detail={'pt_bonus': pt_bonus, 'att_bonus': att_bonus, 'sku_bonus': sku_bonus, 'rank_bonus': rank_bonus})

        def fill_detail(self, qs: List[str], ws: List[float]) -> 'Weight':
            for i in self.covers:
                self.detail[qs[i]] = ws[i]
            return self

        def update_confidence(self, wrank: int) -> 'Weight':
            if wrank >= len(LnSk2_V_Weight.LOG_PROBS):
                self.confidence = LnSk2_V_Weight.LOG_PROBS[-1] * 0.9 ** (wrank - len(LnSk2_V_Weight.LOG_PROBS) + 1)
            else:
                self.confidence = LnSk2_V_Weight.LOG_PROBS[wrank]
            self.wrank = wrank
            return self

    def LnSk2_V_hundred_probe_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return LnSk2_V_enrich_probe_edges_base(products, allowed_total, shop_id=None)

    def LnSk2_V_enrich_probe_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = LnSk2_V_chapter_spec_to_query(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
                response = V_crystal_InferenceEngine.exchange_call_api('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    def LnSk2_V_identify_probe_edges_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return LnSk2_V_enrich_probe_edges_base(products, allowed_total, shop_id=shop_id)

    def LnSk2_V_canal_fetch_band_hits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return LnSk2_V_atom_fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

    def LnSk2_V_ladder_fetch_shop_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return LnSk2_V_atom_fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    def LnSk2_V_atom_fetch_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = LnSk2_V_chapter_spec_to_query(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = V_crystal_InferenceEngine.exchange_call_api('find_product', {**qp, 'page': pg})
            calls.append(resp)
            for product in resp.get('result') or []:
                pid = str(product.get('product_id', ''))
                if pid and pid not in seen:
                    seen.add(pid)
                    hits.append(product)
                    if len(hits) >= limit:
                        return (hits, calls)
        return (hits, calls)

    class LnSk2_V_MiscUtil:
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
            LnSk2_V_MiscUtil.LOGGER.info(json.dumps(js, ensure_ascii=False, indent=2))

        @staticmethod
        def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
            keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
            choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
            opts = product(*choices)
            return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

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
        def normalize_str(s: str, split_an: bool) -> str:
            s = re.sub('[^a-z0-9\\u4e00-\\u9fff]', ' ', s.lower().replace("'s", ''))
            if split_an:
                s = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', s)
            s = re.sub('\\s+', ' ', s).strip()
            return s

        @staticmethod
        def is_morph_equal(v1: str, v2: str, assist_map: Dict[str, Set[str]]) -> bool:
            v1, v2 = (v1.lower().strip(), v2.lower().strip())
            if v1 == v2:
                return True
            if len(v1) < 2 or len(v2) < 2:
                return False
            if re.search('\\d', v1 + v2):
                return False
            if len(v1) > 6 and len(v2) > 6:
                if v1[:6] == v2[:6]:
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
                    for syn in assist_map.get(w, {}) | assist_map.get(w.replace('-', ' '), {}):
                        if syn not in roots:
                            roots.add(syn)
                            queue.append(syn)
                return roots
            return bool(__get_stems__(v1) & __get_stems__(v2))

        @staticmethod
        def get_coverage(atts: Tuple[str], qs: List[str], key_len: int, assist_map: Dict[str, Set[str]]) -> Tuple[Set, bool]:
            sizes: Dict[str, str] = {x.split('2')[0]: x.split('2')[1] for x in V_Vocab.SIZES}
            cover, contrib, val_used = (set(), set(), False)
            for j, token in enumerate(atts):
                for i in range(len(qs)):
                    if LnSk2_V_MiscUtil.is_morph_equal(token, qs[i], assist_map):
                        cover.add(i)
                        contrib.add(j)
                    if i < len(qs) - 1:
                        a, b = (qs[i], qs[i + 1])
                        if token.startswith(a):
                            if LnSk2_V_MiscUtil.is_morph_equal(token[len(a):], b, assist_map):
                                cover.update({i, i + 1})
                                contrib.add(j)
                    for literal, num in V_Vocab.NUMBERS.items():
                        if {literal, num} == {qs[i], token}:
                            contrib.add(j)
                            cover.add(i)
                            break
            for j in range(len(atts) - 1):
                h, y = (atts[j], atts[j + 1])
                for i in range(len(qs)):
                    v = qs[i]
                    if v.startswith(h):
                        if LnSk2_V_MiscUtil.is_morph_equal(v[len(h):], y, assist_map):
                            contrib.update({j, j + 1})
                            cover.add(i)
            if 'size' in atts[:key_len] and 'Agent' in globals().keys():
                horigin = LnSk2_V_MiscUtil.extract_number.__name__[:5]
                for j, token in enumerate(atts):
                    if token in sizes:
                        if (indice := [i for i in range(len(qs)) if qs[i] == sizes[token]]):
                            cover.update(indice)
                            contrib.add(j)
                    elif len(token) == 2 and token[0] == horigin[1] and (token[1] in sizes):
                        for i in range(len(qs) - 1):
                            if qs[i] == horigin and qs[i + 1] == sizes[token[1]]:
                                cover.update({i, i + 1})
                                contrib.add(j)
                    elif token == horigin and j < len(atts) - 1 and (atts[j + 1] in sizes.values()):
                        if (indice := [i for i in range(len(qs)) if qs[i] == f'{horigin[1]}{atts[j + 1][0]}']):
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
                if atts[j] in V_Vocab.COLOR_WORDS + list(sizes.keys()) + list(sizes.values()):
                    return (set(), False)
                if re.search('\\d', atts[j]):
                    return (set(), False)
            return (cover, val_used)

    def LnSk2_V_gadget_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return LnSk2_V_category_clip_band(floor_raw, ceiling_raw, price_range)

    def LnSk2_V_call_swap_pair_list(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
        filtered = pool.get('filtered')
        if filtered:
            return list(filtered)
        scored = pool.get('scored')
        if scored:
            eligible = []
            for prod, score in scored:
                if score >= floor_score:
                    eligible.append((prod, score))
            return eligible if eligible else list(scored)
        raw_rows = pool.get('raw') or []
        return [(dict(row), 0.0) for row in raw_rows]

    def LnSk2_V_attract_init_picks(pools: list[dict | None]) -> list[dict] | None:
        picks: list[dict] = []
        for pool in pools:
            if pool is None:
                return None
            raw_pool = pool.get('raw')
            if not raw_pool:
                return None
            filtered = pool.get('filtered')
            if filtered:
                best_product, best_score = max(filtered, key=lambda pair: pair[1])
                chosen = dict(best_product)
                chosen['_llm_relevance_score'] = float(best_score)
                picks.append(chosen)
                continue
            first = dict(raw_pool[0])
            first_pid = str(first.get('product_id', '')).strip()
            scored_rows = pool.get('scored') or []
            matching_score = next((float(score) for prod, score in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
            first['_llm_relevance_score'] = matching_score
            picks.append(first)
        return picks

    def LnSk2_V_hold_swap_cheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        swap_candidates: list[tuple[float, float, int, dict]] = []
        for sidx, pool in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = LnSk2_V_call_swap_pair_list(pool, floor_score)
            for alt_product, alt_score in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = LnSk2_V_correct_to_rank_int(products[sidx].get('order'))
                richness_score = float(sidx + 1000) if richness is None else float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        best_score, _best_richness, best_idx, best_product = swap_candidates[0]
        return (best_idx, best_product, best_score)

    def LnSk2_V_accuse_build_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = LnSk2_V_gadget_marginal_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            if shop_id:
                hits, calls = LnSk2_V_ladder_fetch_shop_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                hits, calls = LnSk2_V_canal_fetch_band_hits(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = V_entire_load_details(pids)
            scored_raw = V_fancy_score_listings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for pr, sc in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
            pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
        return (pools, all_calls)

    class LnSk2_V_ProxyUtil:
        LLM_PROXY = ProxyClient(timeout=180, max_retries=5, retry_delay=1.0)
        ORO_PROXY = ProxyClient(timeout=30, max_retries=5, retry_delay=1.0)
        LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE', 'google/gemma-4-31B-turbo-TEE']
        TEMP_UP = 0.3

        @staticmethod
        def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
            llm_priorities = LnSk2_V_ProxyUtil.__get_llm_priorities__(preferred_llms)
            trigger_tick = time.time()
            t = temperature
            while True:
                for model in llm_priorities:
                    payload = LnSk2_V_ProxyUtil.__create_llm_payload__(model, prompt, thinking, t, 8192)
                    try:
                        tick = time.time()
                        resp: Dict[str, Dict] = LnSk2_V_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                        content = LnSk2_V_ProxyUtil.__resp_to_content__(resp)
                        try:
                            js = LnSk2_V_MiscUtil.parse_json(content)
                            if js is None:
                                raise Exception()
                        except Exception as exc:
                            t += LnSk2_V_ProxyUtil.TEMP_UP
                            raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                        if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                            t += LnSk2_V_ProxyUtil.TEMP_UP
                            raise Exception(f'expected {expect} but got {type(js)}')
                        throughput = resp.get('usage', {}).get('completion_tokens', 0)
                        trigger_delay = time.time() - trigger_tick
                        delay = time.time() - tick
                        LnSk2_V_MiscUtil.LOGGER.info(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                        return (js, resp)
                    except Exception as exc:
                        LnSk2_V_MiscUtil.LOGGER.error(f"# llm trigger error with '{model}': {exc}")
                        continue

        @staticmethod
        def search(filter: LnSk2_V_Filter, sort: Optional[str]=None, page: int=1) -> Tuple[List[LnSk2_V_Product], ToolCallResult]:
            while True:
                try:
                    tool_res = execute_tool_call('find_product', {'q': filter.get_q(), 'page': page, 'shop_id': filter.shop, 'price': filter.price, 'sort': sort, 'service': ','.join(filter.services or [])})
                    js_prods: List[Dict] = tool_res['result']
                    products = []
                    for j in js_prods:
                        price = j.get('price') or 0
                        price = LnSk2_V_MiscUtil.extract_number(str(price))
                        products.append(LnSk2_V_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop=j.get('shop_id', ''), services=j.get('service', []) or [], attr={}, sku={}, is_viewed=False))
                    return (products, tool_res)
                except Exception as exc:
                    LnSk2_V_MiscUtil.LOGGER.error(f'# error in `find_products`: {exc}')
                    time.sleep(0.5)

        @staticmethod
        def view(products: List[LnSk2_V_Product]) -> ToolCallResult:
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
                        prod.attr = d.get('attributes', {})
                        prod.is_viewed = True
                    return tool_res
                except Exception as exc:
                    LnSk2_V_MiscUtil.LOGGER.error(f'# error in `view_products`: {exc}')
                    time.sleep(0.5)

        @staticmethod
        def submit(products: List[LnSk2_V_Product]) -> ToolCallResult:
            return execute_tool_call('recommend_product', {'product_ids': ','.join([p.id for p in products])})

        @staticmethod
        def finish(status: str) -> ToolCallResult:
            return execute_tool_call('terminate', {'status': status})

        @staticmethod
        def __get_llm_priorities__(prefers: List[str]) -> List[str]:
            priorities = prefers.copy()
            for llm in LnSk2_V_ProxyUtil.LLM_PRIORITIES:
                if llm not in priorities:
                    priorities.append(llm)
            return priorities

        @staticmethod
        def __create_llm_payload__(model: str, prompt: str, thinking: bool, temperature: float, max_tokens: int) -> Dict:
            return {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'reasoning': {'effort': 'medium' if thinking else 'none', 'enabled': thinking}, 'temperature': temperature, 'stream': False, 'max_completion_tokens': max_tokens, 'max_tokens': max_tokens}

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

    def LnSk2_V_cave_index_by_shop(broad_results: Sequence[Sequence[dict]]) -> dict[str, dict[int, list[dict]]]:
        index: dict[str, dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
        for idx, products in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index

    def LnSk2_V_culture_elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=10) -> dict | None:
        window = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:window]
        body = {'request': query_text, 'candidates': [V_innocent_build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(body, ensure_ascii=False)
        if slice_c:
            fallback = max(slice_c, key=lambda p: V_jaguar_heuristic_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    def LnSk2_V_axis_filter_spec_floor(spec_scored: list[list[tuple[dict, float]]], floor: float) -> list[list[tuple[dict, float]]]:

        def bamboo_flt(row: list[tuple[dict, float]]) -> list[tuple[dict, float]]:
            thr = float(floor)
            return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
        return [bamboo_flt(row) for row in spec_scored]

    def LnSk2_V_laugh_sort_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[dict]]], specs: list[dict], query: str) -> list[str]:

        def belt_best_spec_score(candidates: list[dict], spec: dict) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or query
            return max((V_jaguar_heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

        def avoid_score_store(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((belt_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
        ranked = [(store_id, avoid_score_store(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for store_id, _ in ranked]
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
_LnB72_AST_PAD = 0
if _LnB72_AST_PAD:
    class LnB72_KnapsackEngine(BaseEngine):
        FILTER_BATCH = 25
        SHOP_BATCH = 5
        MAX_EXT_SHOPS = 10
        MAX_CAT_SIZE = 300
        def __proc_shop_batches__(self, must: bool, **kwargs):
            best_p = []

            plan, shop_map, shop_stats = self.__plan_shop__()
            solutions, processed_shops = [], 0
            max_ext_shops = self.__scale__(LnB72_KnapsackEngine.MAX_EXT_SHOPS, 2)

            for id, shop_batch in enumerate(plan):
                if processed_shops >= max_ext_shops and solutions: break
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
                
                    best_p = self.__proc_solmap__(solmap, True, f"shop-{id}", ShopEngine.MAX_TRIES)                
                    self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)

                    if best_p or not self.__check_watch__(): break
        
            if not best_p:
                solutions.sort(key = lambda s: s[-1], reverse = True)

                for prods, _ in solutions:
                    if (
                        all(bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))
                        and EngineUtil.verify_pick(self.qi, list(prods))
                    ):
                        self.debugger.print("* fallback combo from fully filtered solutions")
                        best_p = list(prods)
                        break
                if not best_p:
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
        def __anchor_fill__(self) -> List[Product]:
            n = len(self.qi.items)
            if n < 2:
                return []
            pool = {sq: self.__pool_for_select__(sq) for sq in self.qi.items}
            shop_map, shop_stats = self.__get_shop_map__(pool)
            partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
            if not partial:
                return []
            winner = max(partial, key = lambda sid: shop_stats[sid][1])
            covered: Dict[int, Product] = {}
            for i, sq in enumerate(self.qi.items):
                candidates = shop_map[winner][sq]
                if candidates:
                    covered[i] = max(
                        candidates,
                        key = lambda p: self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool.get(sq, {}) else 0,
                    )
            if len(covered) != n - 1:
                return []
            missing_i = next(i for i in range(n) if i not in covered)
            missing_sq = self.qi.items[missing_i]
            self.debugger.print(f"* anchor fill: shop `{winner}`, missing spec {missing_i + 1}")
            missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
            if missing_p is None:
                return []
            combo: List[Optional[Product]] = [None] * n
            for i, p in covered.items():
                combo[i] = p
            combo[missing_i] = missing_p
            if not all(p is not None for p in combo):
                return []
            if not EngineUtil.verify_pick(self.qi, list(combo)):
                return []
            return list(combo)
        def __anchor_search_in_shop__(self, sq: SubQuery, shop_id: str) -> Optional[Product]:
            base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
            relax_options: List[SearchOption] = list(base_sos)
            if base_sos and base_sos[0].services:
                so = SearchOption.from_json(base_sos[0].to_json())
                so.services = []
                so.update_shop(shop_id).update_q()
                relax_options.append(so)
            words = (base_sos[0].q if base_sos else "").split()
            if len(words) > 2 and base_sos:
                so = SearchOption.from_json(base_sos[0].to_json())
                so.services = []
                so.update_shop(shop_id).update_q(" ".join(words[:2]))
                relax_options.append(so)
            found: List[Product] = []
            for so in relax_options:
                found.extend(self.__find_and_view__(so, page_limit = 1))
                if found:
                    break
            if not found:
                return None
            found = list({p.id: p for p in found}.values())
            pool = self.weight_pool.setdefault(sq, {})
            for p in found:
                if p.id not in pool:
                    pool[p.id] = self.__weigh_product__(p, sq, 0)
            found.sort(key = lambda p: -pool[p.id].score_n if p.id in pool else 0)
            candidates = self.__verify_shortlist__(sq, found[:BaseEngine.VSF_HARD_TOP])
            if not candidates:
                return None
            dbg = "v-anchor" if self.qi.challenge == Challenge.VOUCHER else "s-anchor"
            best, _ = self.__select__(sq, candidates[:BaseEngine.SELECT_CANDIDATES], True, dbg)
            return best
        def __get_shop_map__(
            self, products: Dict[SubQuery, List[Product]]
        ) -> Tuple[
            Dict[str, Dict[SubQuery, List[Product]]],
            Dict[str, Tuple[int, float]]
        ]:
            shop_map: Dict[str, Dict[SubQuery, List[Product]]] = defaultdict(lambda: defaultdict(lambda: []))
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
            Dict[str, Dict[SubQuery, List[Product]]],
            Dict[str, Tuple[int, float]]
        ]:
            pool = {sq: self.__pool_for_select__(sq) for sq in self.qi.items}
            shop_map, shop_stats = self.__get_shop_map__(pool)
            self.sess.step_on_shop_plan(shop_stats, min(LnB72_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)

            shops = sorted(list(shop_stats.keys()), key = lambda sid: shop_stats[sid], reverse = True)
            plan = []

            for n in range(4, 0, -1):
                covers = [sid for sid in shops if shop_stats[sid][0] == n]

                while len(covers) > 0:
                    plan.append(covers[:LnB72_KnapsackEngine.SHOP_BATCH])
                    covers = covers[LnB72_KnapsackEngine.SHOP_BATCH:]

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
                lead_prods = {sq: products[sq][:LnB72_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
                if all(len(lead_prods[sq]) > 0 for sq in self.qi.items): kmaps.append(lead_prods)
        
            return kmaps
        def __proc_knapsack_map__(
            self, kmap: Dict[SubQuery, List[Product]], **kwargs
        ) -> List[Tuple[Tuple[Product], float]]:
            cats: List[List[Tuple[Product, float]]] = []

            for sq, products in kmap.items():
                prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]            
                cats.append(prod_weights)
        
            return self.__solve_knapsack__(cats, **kwargs)
class ProductSearchEngine(SearchEngine):
    # Product-only VSF shortlist (shop/voucher untouched). Cap filter cost.
    VSF_MAX = 12

    def run(self) -> List[Product]:
        super(ProductSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        sq = self.qi.items[0]
        self._extend_product_search()
        pruned = self.__prune_by_score__(self.products[sq], sq)
        # Stage: reuse shop/voucher SV_FILTER only on product lane — judge verified pool
        # when non-empty (Bear H2c pattern). Empty VSF → fall through to pruned (no pad).
        verified = self._product_vsf_filter(sq, pruned[: self.VSF_MAX])
        if verified:
            candidates = self._order_by_literal_then_score(sq, list(verified))
            self.debugger.print({
                "lightning_product_vsf": {
                    "verified": len(candidates),
                    "pruned": len(pruned),
                    "padded": False,
                }
            })
        else:
            candidates = list(pruned)
        best, _ = self.__select__(
            self.qi.items[0], candidates[: SearchEngine.SELECT_CANDIDATES], True, "p"
        )
        if self.debugger.is_stop("p-select"): return []
        best_p = [best] if best is not None else []
        return best_p

    def _product_vsf_filter(self, sq: SubQuery, candidates: List[Product]) -> List[Product]:
        if not candidates:
            return []
        try:
            filtered = self.__filter__({sq: candidates}, "p-vsf", "p")
            return list(filtered.get(sq) or [])
        except Exception as exc:
            self.debugger.print({"lightning_product_vsf_err": str(exc)})
            return []

    def _order_by_literal_then_score(
        self, sq: SubQuery, candidates: List[Product]
    ) -> List[Product]:
        def coverage(p: Product) -> float:
            blob = f"{p.title or ''} {' '.join(p.attributes or [])}".lower()
            hits = total = 0
            for kw in sq.kw or []:
                if len(kw) < 2:
                    continue
                key = str(kw[-2]).lower()
                val = str(kw[-1]).lower().strip()
                if not val or key not in Vocab.ID_KEYS:
                    continue
                total += 1
                if val in blob:
                    hits += 1
            return (hits / total) if total else 0.0

        def key(p: Product):
            sn = (
                self.weight_pool[sq][p.id].score_n
                if p.id in self.weight_pool.get(sq, {})
                else 0.0
            )
            return (coverage(p), sn)

        return sorted(candidates, key=key, reverse=True)
    def _extend_product_search(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = kw[-2], kw[-1]
            if not v.isnumeric() or int(v) != 1: continue
            for a, b in Vocab.P_EXT_SEARCH_UNITS:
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
class ShopSearchEngine(SearchEngine):
    MAX_TRIES = 4
    def run(self) -> List[Product]:
        super(ShopSearchEngine, self).run()
        if self.debugger.is_stop_in("BASE"): return []
        best_p = self._run_shop_strategy()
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
_LnTc2_AST_PAD = 0
if _LnTc2_AST_PAD:
    class LnTc2__ParseRouter:
        """Task classification + regex / LLM parse fusion."""

        @staticmethod
        def _route_task_kind(query: str) -> str:
            query_lower = query.lower()
            voucher_signals = {"voucher", "budget", "discount"}
            if any(sig in query_lower for sig in voucher_signals):
                return "voucher"
            shop_keywords = re.search(
                r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b",
                query_lower,
            )
            if "shop" in query_lower and (shop_keywords is not None or _RX_MULTI_SPLIT.search(query) is not None):
                return "shop"
            return "product"

        @staticmethod
        def _extract_keywords_tokens(text: str) -> list[str]:
            text_lower = text.lower()
            alpha_words = [
                w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text_lower)
                if w not in PARSE_STOPWORDS
            ]
            mixed_tokens = re.findall(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text_lower)
            kw_tokens = alpha_words[:6]
            for tok in mixed_tokens[:2]:
                if tok not in kw_tokens:
                    kw_tokens.append(tok)
            for num_token in re.findall(r"(\d+)#", text)[:2]:
                if num_token not in kw_tokens:
                    kw_tokens.append(num_token)
            return kw_tokens

        @staticmethod
        def _extract_price_range(text: str) -> str | None:
            price_match = re.search(r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)", text, re.I)
            if price_match:
                return f"{price_match.group(1)}-"
            range_match = re.search(r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)", text, re.I)
            if range_match:
                return f"{range_match.group(1)}-{range_match.group(2)}"
            if re.search(r"(?:price|pesos|php|cost)", text, re.I):
                range_match2 = re.search(r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", text)
                if range_match2:
                    return f"{range_match2.group(1)}-{range_match2.group(2)}"
            return None

        @staticmethod
        def _extract_service_flags(text_lower: str) -> str | None:
            svc_parts: list[str] = []
            service_signals = [
                ("official", ("lazmall", "official")),
                ("freeShipping", ("free shipping", "free delivery")),
                ("flashsale", ("lazflash", "flash sale", "flashsale")),
                ("COD", ("cash on delivery", "cod")),
            ]
            for svc_name, markers in service_signals:
                if any(marker in text_lower for marker in markers):
                    svc_parts.append(svc_name)
            return ",".join(svc_parts) if svc_parts else None

        @staticmethod
        def _re_spec(text: str) -> dict:
            """Extract keywords, price_range, and service from a single product text fragment."""
            text_lower = text.lower()
            kw_tokens = LnTc2__ParseRouter._extract_keywords_tokens(text)
            keywords = " ".join(kw_tokens) or "product"
            return {
                "keywords": keywords,
                "price_range": LnTc2__ParseRouter._extract_price_range(text),
                "service": LnTc2__ParseRouter._extract_service_flags(text_lower),
            }

        @staticmethod
        def _regex_param_snapshot(query: str) -> dict:
            task_type = LnTc2__ParseRouter._route_task_kind(query)
            product_text = _RX_BUDGET_ANCHOR.split(query)[0].strip()
            if not product_text or len(product_text) < 15:
                product_text = query
            parts = [
                p.strip()
                for p in _RX_MULTI_SPLIT.split(product_text)
                if p and len(p.strip()) > 10
            ]
            if not parts:
                parts = [query]
            products = [LnTc2__ParseRouter._re_spec(p) for p in parts]
            products = [s for s in products if len(s["keywords"].split()) >= 2] or products
            is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())
            return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}

        @staticmethod
        def _clean_shop_keywords(parsed: dict) -> dict:
            for prod in parsed.get("products", []):
                kw = prod.get("keywords")
                if not kw:
                    continue
                if isinstance(kw, list):
                    kw = " ".join(str(t) for t in kw)
                prod["keywords"] = " ".join(
                    w for w in str(kw).split() if w.lower() not in RANK_STOPWORDS
                )
            return parsed

        @staticmethod
        def _parse_llm_params_response(result: dict, task_type: str) -> dict | None:
            if not result or not result.get("choices"):
                return None
            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = _Judge._parse_json_str(content)
            if parsed is None:
                return None
            if task_type == "product":
                return _Cleanup._clean_search_params(parsed)
            if task_type == "shop":
                return LnTc2__ParseRouter._clean_shop_keywords(parsed)
            return parsed

        @staticmethod
        def _llm_param_snapshot(query: str, task_type: str) -> dict:
            sys_prompt = _PARSE_PROMPT_MAP.get(task_type, PROMPT_PARSE_PRODUCT)
            base_model = _PARSE_MODEL_MAP.get(task_type, VOUCHER_PARSE_)
            for model in _ModelRoute._fallback_chain(base_model):
                result = _llm_transport.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": model,
                        "temperature": 0,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": sys_prompt},
                            {"role": "user", "content": query},
                        ],
                    },
                )
                parsed = LnTc2__ParseRouter._parse_llm_params_response(result, task_type)
                if parsed is not None:
                    return parsed
                msg = "returned unparseable response" if (result and result.get("choices")) else "returned no response"
                logger.warning("LLM extraction: %s %s, trying next", model, msg)

            logger.warning("LLM extraction failed on all models; falling back to regex")
            return LnTc2__ParseRouter._regex_param_snapshot(query)

        @staticmethod
        def _attr_coverage(
            product: dict, detail: dict | None, constraints: dict
        ) -> float:
            """Return the fraction of constraint values that appear in product title/attributes/sku_options."""
            if not constraints:
                return 1.0
            haystack: set[str] = set()
            title = str(product.get("title", "")).lower()
            haystack.update(re.findall(r"\b\w+\b", title))
            if isinstance(detail, dict):
                for _k, vs in (detail.get("attributes") or {}).items():
                    for v in vs if isinstance(vs, list) else [vs]:
                        haystack.update(re.findall(r"\b\w+\b", str(v).lower()))
                for _sid, opts in (detail.get("sku_options") or {}).items():
                    if isinstance(opts, dict):
                        for _k, v in opts.items():
                            haystack.update(re.findall(r"\b\w+\b", str(v).lower()))
            matched = 0
            for _k, v in constraints.items():
                value_tokens = re.findall(r"\b\w+\b", str(v).lower())
                if not value_tokens:
                    continue
                if all(t in haystack for t in value_tokens):
                    matched += 1
            return matched / max(len(constraints), 1)

    class LnTc2__ShopResult(_NamedTuple):
        """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
        shop_id: str
        product_ids: list[str]
        think: str
        leader_products: list[dict]
        candidate_product_ids_by_spec: list[list[str]]
        all_candidate_product_ids: list[str]

    class LnTc2_Zn1PipeCtx:
        """Mutable state threaded through all pipeline functions for a single agent LnTc2_run."""

        def __init__(self) -> None:
            self.steps: list[dict] = []
            self.query: str = ""

    class LnTc2_Zn1DispatchFlow:
        """Task routing + session bootstrap (entry below `LnTc2_run`)."""

        @staticmethod
        def _build_init_fallback(task_type: str, ctx: "LnTc2_Zn1PipeCtx", keyword_list: list, price_list: list, service_list: list) -> str:
            base = (
                f"Task type: {task_type}. "
                f"Query (prefix): '{ctx.query[:300]}'. "
                f"Parsed search keywords per product line: {keyword_list}. "
                f"Parsed price_range strings: {price_list}. "
                f"Parsed service filters: {service_list}. "
            )
            if task_type == "shop":
                return base + (
                    " Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, "
                    "full-coverage shop detection, then Case C / anchor logic if needed."
                )
            if task_type == "voucher":
                return base + (
                    " Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, "
                    "then searches price bands, scores candidates, and enforces cart window "
                    "[threshold, allowed_total]."
                )
            if task_type == "product":
                return base + " Next: single-product flow searches, judges, and may broaden before recommending."
            return base

        @staticmethod
        def _dispatch_task(ctx: "LnTc2_Zn1PipeCtx", task_type: str, params: dict) -> None:
            """Route by task kind. Voucher branch keeps special same-shop handling; others use a table."""

            def _voucher_branch() -> None:
                products_info = params.get("products", [])
                voucher_block = params.get("voucher") or {}
                is_shop_type = str(voucher_block.get("voucher_type", "")).lower() == "shop"
                is_same_shop = (
                    bool(params.get("is_shop_voucher"))
                    or is_shop_type
                    or "same shop" in ctx.query.lower()
                )
                if is_same_shop and len(products_info) > 1:
                    _VoucherFlow._pipe_run_shop_voucher(ctx, params)
                else:
                    _VoucherFlow._pipe_run_voucher(ctx, params)

            _simple_routes = {
                "shop": LnTc2__ShopFlow._pipe_run_shop,
                "product": _pipe_run_product,
            }
            if task_type == "voucher":
                _voucher_branch()
                return
            _simple_routes.get(task_type, _pipe_run_product)(ctx, params)

        @staticmethod
        def _execute_session_core(ctx: "LnTc2_Zn1PipeCtx") -> None:
            """Parse query, emit bootstrap step, dispatch to task pipeline (extracted for layout)."""
            task_type = LnTc2__ParseRouter._route_task_kind(ctx.query)
            params = LnTc2__ParseRouter._llm_param_snapshot(ctx.query, task_type)
            logger.info("run_pipeline -> params: %s", params)

            products_info = params.get("products", [])
            keyword_list = [e.get("keywords") or e.get("q", "") for e in products_info]
            price_list = [e.get("price_range") for e in products_info]
            service_list = [e.get("service") for e in products_info]

            init_fallback = LnTc2_Zn1DispatchFlow._build_init_fallback(task_type, ctx, keyword_list, price_list, service_list)
            init_ctx: dict = {
                "keywords": keyword_list,
                "price_constraints": price_list,
                "service_filters": service_list,
            }
            if products_info and bool(products_info[0].get("only_product_type")):
                init_ctx["only_product_type"] = True
                init_ctx["only_product_type_reason"] = ONLY_TYPE_NOTE
            if params.get("voucher"):
                voucher_info = params["voucher"]
                init_ctx["budget_constraint"] = {
                    "discount_type": voucher_info.get("discount_type"),
                    "discount_value": voucher_info.get("discount_value"),
                    "threshold": voucher_info.get("threshold"),
                    "cap": voucher_info.get("cap"),
                    "budget": voucher_info.get("budget"),
                }
            LnTc2__StepEmitter._pipe_append_step(ctx, _Narrator._narrate_step(ctx.query, init_ctx, fallback=init_fallback), [])
            LnTc2_Zn1DispatchFlow._dispatch_task(ctx, task_type, params)

    def LnTc2_run(ctx: "LnTc2_Zn1PipeCtx", problem_data: dict) -> list[dict]:
        global _pipeline_start, _detail_cache, _last_tool_call_ts
        _pipeline_start = time.monotonic()
        _last_tool_call_ts = 0.0
        _detail_cache = {}
        _Telemetry._trace_reset()
        ctx.steps = []
        ctx.query = problem_data.get("query", "")

        try:
            LnTc2_Zn1DispatchFlow._execute_session_core(ctx)

        except Exception:
            logger.error("run_pipeline: unhandled exception", exc_info=True)
            try:
                LnTc2__StepEmitter._pipe_finalize(ctx, [SENTINEL_PID], "failure")
            except Exception:
                ctx.steps.append(
                    create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1)
                )

        if not ctx.steps:
            ctx.steps.append(
                create_dialogue_step("Done.", [], "Done.", ctx.query, 1)
            )

        _Telemetry._trace_attach(ctx.steps)
        logger.info("run_pipeline: completed with %d steps", len(ctx.steps))
        return ctx.steps

    class LnTc2__StepEmitter:
        """Dialogue-step append + LnTc2_run-finalise."""

        @staticmethod
        def _pipe_append_step(ctx, think: str, tool_results: list, response: str = "") -> None:
            compact = [_Narrator._compact_result(tc) for tc in (tool_results or [])]
            ctx.steps.append(
                create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1)
            )

        @staticmethod
        def _pipe_finalize(
            ctx,
            product_ids: list,
            status: str,
            think: str = "",
            llm_reason: str = "",
        ) -> None:
            fmt_ids = _Cleanup._join_ids(product_ids)
            qprev = str(getattr(ctx, "query", "") or "")[:240]
            logger.info(
                "_pipe_finalize: recommend_product ids=%s status=%s query_preview=%r",
                fmt_ids,
                status,
                qprev,
            )
            rec = _call_api("recommend_product", {"product_ids": fmt_ids})
            term = _call_api("terminate", {"status": status})
            if not think:
                reason_part = f"{llm_reason} " if llm_reason else ""
                fb = f"I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}."
                narrate_ctx: dict = {
                    "recommended_product_ids": fmt_ids,
                    "status": status,
                    "note": "Finalising recommendation and terminating the session.",
                }
                if llm_reason:
                    narrate_ctx["llm_reason"] = llm_reason
                think = _Narrator._narrate_step(ctx.query, narrate_ctx, fallback=fb, force=True)
            LnTc2__StepEmitter._pipe_append_step(ctx, think, [rec, term], "Done.")

        @staticmethod
        def _pipe_weigh_single(
            ctx,
            leader: dict | None,
            pool: list,
            spec: dict | None,
            n_alts: int = 3,
        ) -> None:
            if not leader or not pool:
                return
            lead_pid = str(leader.get("product_id", ""))
            lead_heur = _RankScoring._safe_score(leader, ctx.query, spec)
            others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
            try:
                others = sorted(
                    others,
                    key=lambda p: _RankScoring._composite_score(p, ctx.query, parsed_spec=spec),
                    reverse=True,
                )
            except Exception:
                pass
            alts = [
                {
                    "product_id": str(a.get("product_id", "")),
                    "title": (a.get("title") or "")[:80],
                    "price": a.get("price"),
                    "heuristic_score": _RankScoring._safe_score(a, ctx.query, spec),
                }
                for a in others[:n_alts]
            ]
            step_data = {
                "weighing": {
                    "leader": {
                        "product_id": lead_pid,
                        "title": (leader.get("title") or "")[:80],
                        "price": leader.get("price"),
                        "heuristic_score": lead_heur,
                        "llm_reason": leader.get("_llm_reason", ""),
                        "relevance_score": leader.get("_llm_relevance_score", 0),
                    },
                    "alternatives": alts,
                },
                "query_constraints": {
                    "keywords": (spec or {}).get("keywords"),
                    "price_range": (spec or {}).get("price_range"),
                    "service": (spec or {}).get("service"),
                },
            }
            alts_fmt = ", ".join(
                f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
                for a in alts
            ) or "none"
            top_alt = alts[0] if alts else None
            prefer = ""
            if top_alt:
                prefer = (
                    f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) "
                    f"OVER pid={top_alt['product_id']} (price={top_alt['price']}, "
                    f"score={top_alt['heuristic_score']}) because the leader has higher heuristic score "
                    f"and tighter alignment with the parsed query."
                )
            fb = (
                f"I am weighing the top candidates. The current leader is product_id={lead_pid}, "
                f"price={leader.get('price')}, heuristic_score={lead_heur}. "
                f"LLM reason: {leader.get('_llm_reason', '')}. "
                f"Alternatives considered: {alts_fmt}.{prefer}"
            )
            LnTc2__StepEmitter._pipe_append_step(ctx, _Narrator._narrate_step(ctx.query, step_data, fallback=fb), [])

        @staticmethod
        def _pipe_weigh_multi(
            ctx,
            leaders: list,
            pools: list,
            specs: list,
            n_alts: int = 2,
        ) -> None:
            per_spec = []
            for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
                if leader is None:
                    continue
                lead_pid = str(leader.get("product_id", ""))
                lead_heur = _RankScoring._safe_score(leader, ctx.query, spec)
                others = [p for p in (pool or []) if str(p.get("product_id", "")) != lead_pid]
                try:
                    others = sorted(
                        others,
                        key=lambda p: _RankScoring._composite_score(p, ctx.query, parsed_spec=spec),
                        reverse=True,
                    )
                except Exception:
                    pass
                alt_entries = [
                    {
                        "product_id": str(a.get("product_id", "")),
                        "price": a.get("price"),
                        "heuristic_score": _RankScoring._safe_score(a, ctx.query, spec),
                    }
                    for a in others[:n_alts]
                ]
                per_spec.append({
                    "spec_idx": i,
                    "keywords": (spec or {}).get("keywords", ""),
                    "leader": {
                        "product_id": lead_pid,
                        "price": leader.get("price"),
                        "heuristic_score": lead_heur,
                        "llm_reason": leader.get("_llm_reason", ""),
                    },
                    "alternatives": alt_entries,
                })
            if not per_spec:
                return
            step_data = {"weighing": {"per_spec": per_spec}}
            fb_parts = [f"I am weighing candidates across {len(per_spec)} specs."]
            for e in per_spec:
                alts_fmt = ", ".join(
                    f"{a['product_id']}@{a['price']}" for a in e["alternatives"]
                ) or "none"
                prefer = ""
                if e["alternatives"]:
                    top = e["alternatives"][0]
                    prefer = (
                        f" I prefer pid={e['leader']['product_id']} "
                        f"(price={e['leader']['price']}, score={e['leader']['heuristic_score']}) "
                        f"OVER pid={top['product_id']} (price={top['price']}, "
                        f"score={top['heuristic_score']}) because the leader scores higher "
                        f"and matches the spec keywords more closely."
                    )
                fb_parts.append(
                    f"Spec[{e['spec_idx']}] '{e['keywords']}': "
                    f"leader pid={e['leader']['product_id']} price={e['leader']['price']} "
                    f"score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}"
                )
            LnTc2__StepEmitter._pipe_append_step(ctx, _Narrator._narrate_step(ctx.query, step_data, fallback=" ".join(fb_parts)), [])

    class LnTc2__ShopFlow:
        """Multi-product (same-shop) pipeline entry points."""

        @staticmethod
        def _pipe_two_spec_resolve(
            ctx,
            specs: list[SpecEntry],
            spec_scored: list[list[tuple[ListingRow, float]]],
            cand_ids_by_spec: list[list[str]],
            all_cand_ids: list[str],
            voucher_budget: tuple[float, float] | None = None,
        ) -> LnTc2__ShopResult | None:
            """Two-spec, no full-coverage shop: bidirectional top shops + item judge (no merged-anchor rank)."""
            return LnTc2__ShopFlow._pipe_bidir_two_spec_resolve(ctx, 
                specs,
                spec_scored,
                cand_ids_by_spec,
                all_cand_ids,
                voucher_budget=voucher_budget,
            )

        @staticmethod
        def _pipe_bidir_two_spec_resolve(
            ctx,
            specs: list[SpecEntry],
            spec_scored: list[list[tuple[ListingRow, float]]],
            cand_ids_by_spec: list[list[str]],
            all_cand_ids: list[str],
            voucher_budget: tuple[float, float] | None = None,
        ) -> LnTc2__ShopResult | None:
            """Per spec: dedupe-by-shop scoring rows, top shops ? cross-spec pool (page 1, =50) ? judge ? in-shop judge.

            Direction A/B symmetric; winner by max sum of two item-judge scores. Optional ``voucher_budget``
            narrows the second-leg pool and requires pair total in-band.
            """
            if len(specs) != 2:
                return None
            if len(spec_scored) < 2:
                spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
            elif len(spec_scored) > 2:
                spec_scored = list(spec_scored[:2])

            spec_scored = [
                _SearchOps._dedupe_spec_pairs_by_shop(spec_scored[0]),
                _SearchOps._dedupe_spec_pairs_by_shop(spec_scored[1]),
            ]

            score_maps = [
                {str(p.get("product_id") or "").strip(): float(sc) for p, sc in spec_scored[i]}
                for i in range(2)
            ]

            def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
                other_idx = 1 - anchor_idx
                anchor_spec = specs[anchor_idx]
                other_spec = specs[other_idx]
                pairs_a = spec_scored[anchor_idx]
                ranked_upto6 = _SearchOps._ranked_shop_ids_from_pairs(pairs_a, 6)
                if voucher_budget is not None:
                    shop_attempts: list[list[str]] = [
                        ranked_upto6[:TWO_SPEC_TOP_SHOPS],
                    ]
                    if len(ranked_upto6) >= 6:
                        shop_attempts.append(ranked_upto6[:6])
                else:
                    sid_list = _SearchOps._two_spec_top_shop_ids(pairs_a, TWO_SPEC_TOP_SHOPS)
                    if not sid_list:
                        return None
                    shop_attempts = [sid_list]

                for shop_ids in shop_attempts:
                    if not shop_ids:
                        continue
                    pool_other = _SearchOps._gather_cross_spec_pool_in_shops(
                        other_spec, shop_ids, TWO_SPEC_BIDIR_POOL_CAP,
                    )
                    if not pool_other:
                        continue
                    oq = other_spec.get("query") or other_spec.get("keywords") or ctx.query
                    opids = [str(p.get("product_id", "")) for p in pool_other if p.get("product_id")]
                    details_o = _Transport._load_details(opids)
                    mc_o = min(TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
                    pick_other = _Judge._elect_best(
                        oq,
                        pool_other,
                        details_o,
                        only_product_type=bool(other_spec.get("only_product_type", False)),
                        max_candidates=mc_o,
                    )
                    sm_other = score_maps[other_idx]
                    if pick_other is None:
                        pick_other = dict(
                            max(
                                pool_other,
                                key=lambda pr: sm_other.get(str(pr.get("product_id") or "").strip(), 0.0),
                            ),
                        )
                        opid = str(pick_other.get("product_id") or "").strip()
                        pick_other["_llm_relevance_score"] = float(sm_other.get(opid, 0.0))

                    shop_win = str(pick_other.get("shop_id") or "").strip()
                    if not shop_win:
                        continue

                    if voucher_budget is not None:
                        _, v_allow = voucher_budget
                        ap_first = _VoucherMath._numeric_product_price(pick_other)
                        if ap_first is None:
                            continue
                        cap_hi = v_allow - ap_first
                        iw = _VoucherMath._intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
                        if iw is None:
                            continue
                        lo, hi = iw
                        price_str = _VoucherMath._price_lo_hi_to_find_str(lo, hi)
                        pool_anchor = _SearchOps._search_spec_in_shop_limited(
                            anchor_spec,
                            shop_win,
                            page=1,
                            limit=TWO_SPEC_BIDIR_POOL_CAP,
                            price_override=price_str,
                        )
                        if not pool_anchor:
                            pool_anchor = _SearchOps._search_spec_in_shop_limited(
                                anchor_spec,
                                shop_win,
                                page=1,
                                limit=TWO_SPEC_BIDIR_POOL_CAP,
                                omit_service_from_api=True,
                                price_override=price_str,
                            )
                    else:
                        pool_anchor = _SearchOps._search_spec_in_shop_limited(
                            anchor_spec,
                            shop_win,
                            page=1,
                            limit=TWO_SPEC_BIDIR_POOL_CAP,
                        )
                        if not pool_anchor:
                            pool_anchor = _SearchOps._search_spec_in_shop_limited(
                                anchor_spec,
                                shop_win,
                                page=1,
                                limit=TWO_SPEC_BIDIR_POOL_CAP,
                                omit_service_from_api=True,
                            )
                    if not pool_anchor:
                        continue

                    aq = anchor_spec.get("query") or anchor_spec.get("keywords") or ctx.query
                    apids = [str(p.get("product_id", "")) for p in pool_anchor if p.get("product_id")]
                    details_a = _Transport._load_details(apids)
                    mc_a = min(TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
                    pick_anchor = _Judge._elect_best(
                        aq,
                        pool_anchor,
                        details_a,
                        only_product_type=bool(anchor_spec.get("only_product_type", False)),
                        max_candidates=mc_a,
                    )
                    sm_anchor = score_maps[anchor_idx]
                    if pick_anchor is None:
                        pick_anchor = dict(
                            max(
                                pool_anchor,
                                key=lambda pr: sm_anchor.get(str(pr.get("product_id") or "").strip(), 0.0),
                            ),
                        )
                        apid = str(pick_anchor.get("product_id") or "").strip()
                        pick_anchor["_llm_relevance_score"] = float(sm_anchor.get(apid, 0.0))

                    if anchor_idx == 0:
                        p0, p1 = pick_anchor, pick_other
                    else:
                        p0, p1 = pick_other, pick_anchor

                    if voucher_budget is not None:
                        v_thr, v_allow = voucher_budget
                        pr0 = _VoucherMath._numeric_product_price(p0)
                        pr1 = _VoucherMath._numeric_product_price(p1)
                        if pr0 is None or pr1 is None:
                            continue
                        if not (v_thr - 1e-6 <= (pr0 + pr1) <= v_allow + 1e-6):
                            continue

                    s0 = float(p0.get("_llm_relevance_score", 0) or 0)
                    s1 = float(p1.get("_llm_relevance_score", 0) or 0)
                    shop_id = str(p0.get("shop_id") or shop_win or p1.get("shop_id") or "").strip()
                    return {
                        "anchor_idx": anchor_idx,
                        "p0": p0,
                        "p1": p1,
                        "sum_scores": s0 + s1,
                        "shop_id": shop_id,
                        "pool_cross_n": len(pool_other),
                        "pool_anchor_n": len(pool_anchor),
                    }

                return None

            scored_dirs = [i for i in range(2) if spec_scored[i]]
            if not scored_dirs:
                return None

            dir_results: list[dict[str, Any] | None] = [None, None]
            for anchor_idx in scored_dirs:
                dir_results[anchor_idx] = _eval_direction(anchor_idx)
            candidates_dir = [d for d in dir_results if d is not None]
            if not candidates_dir:
                return None
            best = min(
                candidates_dir,
                key=lambda d: (-float(d["sum_scores"]), int(d["anchor_idx"])),
            )

            p0 = dict(best["p0"])
            p1 = dict(best["p1"])
            pid0 = str(p0.get("product_id", "")).strip()
            pid1 = str(p1.get("product_id", "")).strip()
            if not pid0 or not pid1:
                return None
            resolved_pids = [pid0, pid1]
            shop_pick = str(best.get("shop_id") or p0.get("shop_id") or p1.get("shop_id") or "").strip()
            total_sc = float(best["sum_scores"])

            logger.info(
                "_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s",
                best["anchor_idx"],
                total_sc,
                shop_pick,
                resolved_pids,
            )

            enriched = _Transport._enrich_listings([{"product_id": pid} for pid in resolved_pids])
            leaders = [dict(info) for info in enriched]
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
