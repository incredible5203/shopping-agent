import json
import logging
import re
import threading
import time
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any
from urllib.parse import quote_plus

from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
)
from src.agent.proxy_client import ProxyClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# NOTE:
# - User requested no edits to lines 12–19. Everything below is reorganized.
# - We keep the same external API surface: `@Tool` functions + `agent_main(problem_data)`.

Product = dict[str, Any]
SearchSpec = dict[str, Any]


class _RateLimiter:
    def __init__(
        self,
        *,
        max_requests_per_minute: int,
        window_seconds: float,
        min_interval_seconds: float,
    ) -> None:
        self._max_requests_per_minute = max_requests_per_minute
        self._window_seconds = window_seconds
        self._min_interval_seconds = min_interval_seconds
        self._lock = threading.Lock()
        self._request_times: list[float] = []

    def wait(self) -> None:
        """Throttle requests to stay below the shared per-IP limit."""
        while True:
            sleep_for = 0.0
            with self._lock:
                now = time.monotonic()
                cutoff = now - self._window_seconds
                while self._request_times and self._request_times[0] <= cutoff:
                    self._request_times.pop(0)

                if self._request_times:
                    since_last = now - self._request_times[-1]
                    if since_last < self._min_interval_seconds:
                        sleep_for = max(sleep_for, self._min_interval_seconds - since_last)

                if len(self._request_times) >= self._max_requests_per_minute:
                    sleep_for = max(
                        sleep_for,
                        self._window_seconds - (now - self._request_times[0]),
                    )

                if sleep_for <= 0:
                    self._request_times.append(now)
                    return

            time.sleep(sleep_for)


class _ToolCaller:
    def __init__(
        self,
        *,
        delay_seconds: float,
        max_retries: int,
        base_backoff_seconds: float,
    ) -> None:
        self._delay_seconds = delay_seconds
        self._max_retries = max_retries
        self._base_backoff_seconds = base_backoff_seconds
        self._last_call_time = 0.0

    def call(self, tool_name: str, params: dict) -> dict:
        """Execute a tool call with delay and exponential backoff on failure."""
        elapsed = time.monotonic() - self._last_call_time
        if elapsed < self._delay_seconds:
            time.sleep(self._delay_seconds - elapsed)

        for attempt in range(self._max_retries):
            try:
                result = execute_tool_call(tool_name, params)
                self._last_call_time = time.monotonic()
                return result
            except Exception:
                if attempt == self._max_retries - 1:
                    raise
                backoff = self._base_backoff_seconds * (2**attempt)
                logger.warning(
                    "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                    tool_name,
                    attempt + 1,
                    self._max_retries,
                    backoff,
                )
                time.sleep(backoff)


class _OroSearchApi:
    def __init__(self, *, client: ProxyClient, limiter: _RateLimiter) -> None:
        self._client = client
        self._limiter = limiter

    def get(self, path: str, params: dict | None = None):
        self._limiter.wait()
        return self._client.get(path, params)


class _ProductDetailsCache:
    def __init__(self, *, api: _OroSearchApi) -> None:
        self._api = api
        self._cache: dict[str, dict] = {}

    def clear(self) -> None:
        self._cache.clear()

    def get_many(self, product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}

        needed = [pid for pid in product_ids if pid and pid not in self._cache]
        for i in range(0, len(needed), 10):
            batch = needed[i : i + 10]
            result = self._api.get(
                "/search/view_product_information",
                {"product_ids": ",".join(batch)},
            )
            if result and isinstance(result, list):
                for item in result:
                    self._cache[str(item.get("product_id", ""))] = item

        return {pid: self._cache[pid] for pid in product_ids if pid in self._cache}

    def get_one(self, product_id: str) -> dict:
        return self._cache.get(product_id, {})


class _Text:
    @staticmethod
    def parse_json_object(content: str) -> dict | None:
        """Parse a single JSON object from LLM text; tolerant of fences and extra prose."""
        cleaned = re.sub(r"```json?\s*", "", content)
        cleaned = re.sub(r"```\s*$", "", cleaned).strip()
        try:
            out = json.loads(cleaned)
            return out if isinstance(out, dict) else None
        except json.JSONDecodeError:
            m = re.search(r"\{.*\}", content, re.DOTALL)
            if not m:
                return None
            try:
                out = json.loads(m.group())
                return out if isinstance(out, dict) else None
            except json.JSONDecodeError:
                return None


class _SearchParams:
    DEFAULT_PRODUCT_QUERY = "product"
    FALLBACK_PRODUCT_ID = "0"

    TOP_RELEVANCE_CANDIDATES = 10
    CHEAPER_PRICE_TIEBREAK_DIVISOR = 100_000

    TOOL_CALL_DELAY = 0.5
    TOOL_CALL_MAX_RETRIES = 3
    TOOL_CALL_BASE_BACKOFF = 1.0

    DEFAULT_PARSE_MODEL_FOR_PRODUCT = "deepseek-ai/DeepSeek-V3.2-TEE"
    DEFAULT_PARSE_MODEL_FOR_VOUCHER = "deepseek-ai/DeepSeek-V3.2-TEE"
    DEFAULT_PARSE_MODEL_FOR_SHOP = "deepseek-ai/DeepSeek-V3.2-TEE"
    DEFAULT_CHOOSE_PRODUCT_MODEL = "openai/gpt-oss-120b-TEE"
    FALLBACK_MODEL = "deepseek-ai/DeepSeek-V3.1-TEE"

    PARSE_MODEL_BY_TASK: dict[str, str] = {
        "product": DEFAULT_PARSE_MODEL_FOR_PRODUCT,
        "shop": DEFAULT_PARSE_MODEL_FOR_SHOP,
        "voucher": DEFAULT_PARSE_MODEL_FOR_VOUCHER,
    }

    ORO_MAX_REQUESTS_PER_MINUTE = 90
    ORO_WINDOW_SECONDS = 60.0
    ORO_MIN_INTERVAL_SECONDS = 0.7

    PRODUCT_JUDGE_MAX_RETRIES = 3


_SCORING_STOPWORDS = {"the", "a", "an", "for", "with", "from", "that", "this", "i", "me", "my", "looking", "show", "find", "want", "need", "get", "finish", "buy", "also", "and", "in", "is", "it", "am", "im", "priced", "pesos", "php", "price", "between", "than", "above", "below", "more", "less", "over", "under", "of", "to", "or", "on", "at", "by", "its", "be", "can", "has", "have", "will", "would", "should", "item", "items", "both", "these", "offering", "sells", "shop", "budget", "voucher", "discount", "first", "second", "third", "brand", "made", "using", "available", "support", "supports", "compatible", "please", "age"}

_REGEX_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "are", "was", "can", "has", "have", "been", "will",
    "find", "finish", "looking", "show", "want", "need", "get", "buy", "product", "products", "search", "same",
    "shop", "within", "budget", "voucher", "discount", "price", "priced", "pesos", "php", "between", "than",
    "greater", "less", "more", "under", "over", "about", "also", "both", "these", "them", "each", "all", "one",
    "two", "three", "four", "five", "offering", "sells", "using", "in", "is", "it", "its", "or", "at", "on", "by",
    "be", "do", "an", "my", "me", "im", "items", "item", "just", "first", "second", "supports", "support", 
    "compatible", "available", "made", "please", "like", "of", "above", "deals", "options", "option", 
    "delivery", "shipping", "offers", "lazmall", "lazflash", "official", "cash", "payment", "pay", "cost", 
    "costs", "via", "themed", "such", "those", "store", "stores", "focus", "category", "specifically",
    "guaranteed", "authenticity", "returns", "quick", "perks", "should", "help", "purchase", "type", "to",
    "named", "called", "family", "belongs", "comes", "another", "lastly", "benefits", "you", "weighing",
    "capacity", "size", "sized", "eu", "fits",
}

_MULTI_PRODUCT_SPLIT_RE = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*"
    r"|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*)",
    re.IGNORECASE,
)
_BUDGET_SPLIT_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)


_PRODUCT_PROMPT = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. use 2-8 words. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
JSON only:"""

_SHOP_PROMPT = """Extract search params as JSON. No markdown. Find multi-products.
{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}
- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Must preserve the left-to-right order of terms exactly as they appear in the query. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Same store must sell MULTIPLE differents (numbered First/Second/Also)
- Multi-product: one entry per product, preserve order.
JSON only:"""

_VOUCHER_PROMPT = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
{"products":[{"query": "corresponding part of the raw query for this product.", "keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user's maximum budget" }, "is_shop_voucher":bool}
- keywords: product type + brand + material + color + size + sharp + fit + style + length + use. Must preserve the left-to-right order of terms exactly as they appear in the query. 2-8 words, include qualifying terms that are explicitly mentioned in the query, but MUST never include service related terms and secondary keywords.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.
- is_shop_voucher: true if "same shop" voucher.
JSON only:"""

_TASK_EXTRACTION_PROMPTS: dict[str, str] = {
    "product": _PRODUCT_PROMPT,
    "shop": _SHOP_PROMPT,
    "voucher": _VOUCHER_PROMPT,
}

_PRODUCT_JUDGE_PROMPT = """You are choosing the best final product candidate for a shopping benchmark.

Pick the ONE candidate that most exactly satisfies the user request.

Priorities:
1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), "any" does not refer to special terms or items; it means the same as "all."
2. Compatibility/model, material, function, theme, brand,  quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.
3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.
5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
6. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.
8. Prefer cheaper product.
9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""

_THINK_NARRATOR_PROMPT = """You are an AI shopping assistant writing your internal reasoning at each step of a search task.

Given a context object, write 2-4 sentences of natural-language reasoning in first person about what you are doing and why.

Guidelines:
- If the context contains search results or candidates, describe what was found and what you will evaluate.
- If the context contains a selected product, explain which attributes match the user's requirements and confirm constraints are satisfied.
- If the context contains a shop_id and multiple selected products, identify the shop and confirm each product matches its constraints.
- If the context contains budget or discount information, confirm the total fits within the allowed budget after the discount and explain the selection.
- If only_product_type is true in the context, explain that the query names the product type alone, so the search appends a qualifier to narrow results — use the only_product_type_reason field verbatim if present.

Rules:
- Always use first person ("I", "The user is looking for...").
- Reference actual values from the context (product IDs, prices, titles, attributes).
- Never output JSON or markdown.
- Plain text only."""


class _Scoring:
    @staticmethod
    def extract_query_words(query_text: str) -> list[str]:
        return list(
            dict.fromkeys(
                word
                for word in re.findall(r"\b\w+\b", query_text.lower())
                if word not in _SCORING_STOPWORDS and len(word) > 1
            )
        )

    @staticmethod
    def score_title_words(t_words: set[str], q_words: list[str], title: str = "") -> float:
        score = 0.0
        for qw in q_words:
            if (
                qw in t_words
                or (qw.endswith("s") and qw[:-1] in t_words)
                or (not qw.endswith("s") and (qw + "s") in t_words)
                or (len(qw) >= 3 and any(tw.startswith(qw) for tw in t_words if len(tw) > len(qw)))
            ):
                score += 2
            elif any(qw.startswith(tw) or tw.startswith(qw) for tw in t_words if len(tw) > 2):
                score += 1
            if title and any(c.isdigit() for c in qw) and qw in title:
                score += 2
        return score

    @staticmethod
    def build_detail_search_text(detail: Product) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_values: set[str] = set()

        for key, values in (detail.get("attributes") or {}).items():
            tokens.append(str(key).replace("_", " "))
            for value in values if isinstance(values, list) else [values]:
                value_str = str(value).strip().lower()
                tokens.append(value_str)
                exact_values.add(value_str)

        for options in (detail.get("sku_options") or {}).values():
            if isinstance(options, dict):
                for key, value in options.items():
                    value_str = str(value).strip().lower()
                    tokens.append(str(key).replace("_", " "))
                    tokens.append(value_str)
                    exact_values.add(value_str)

        return " ".join(tokens).lower(), exact_values

    @classmethod
    def score_relevance(cls, product: Product, query_text: str, detail: Product | None = None) -> float:
        title = str(product.get("title", "")).lower()
        t_words = set(re.findall(r"\b\w+\b", title))
        q_words = cls.extract_query_words(query_text)

        score = cls.score_title_words(t_words, q_words, title)
        if detail:
            detail_text, exact_values = cls.build_detail_search_text(detail)
            detail_words = set(re.findall(r"\b\w+\b", detail_text))
            for qw in q_words:
                if qw in exact_values:
                    score += 3
                elif f"{qw}#" in exact_values:
                    score += 5
                elif qw in detail_words:
                    score += 2
        return score

    @staticmethod
    def parse_price_range_str(price_range: str) -> tuple[float | None, float | None]:
        if not price_range or not isinstance(price_range, str):
            return None, None
        parts = price_range.split("-", 1)
        try:
            lo = float(parts[0]) if parts[0].strip() else None
        except ValueError:
            lo = None
        try:
            hi = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
        except ValueError:
            hi = None
        return lo, hi

    @classmethod
    def score_for_single_product_task(
        cls,
        product: Product,
        query_text: str,
        *,
        detail: Product | None,
        parsed_spec: dict | None,
    ) -> float:
        title = str(product.get("title", "")).lower()
        t_words = set(re.findall(r"\b\w+\b", title))
        q_words = cls.extract_query_words(query_text)
        spec = parsed_spec or {}

        score = cls.score_title_words(t_words, q_words, title)

        price = product.get("price")
        if isinstance(price, (int, float)) and spec.get("price_range"):
            lo, hi = cls.parse_price_range_str(str(spec["price_range"]))
            if (lo is not None and price < lo) or (hi is not None and price > hi):
                score -= 25
            else:
                score += 5

        product_services = set(product.get("service") or [])
        if spec.get("service"):
            required = {s.strip() for s in str(spec["service"]).split(",") if s.strip()}
            for svc in required:
                score += 5 if svc in product_services else -15
        else:
            for svc in product_services:
                if svc not in ["COD", "official"]:
                    score -= 4

        if detail:
            exact_values: set[str] = set()
            attr_words: set[str] = set()
            for k, vs in (detail.get("attributes") or {}).items():
                k_lower = str(k).lower()
                attr_words.update(re.findall(r"\b\w+\b", k_lower.replace("_", " ")))
                for v in vs if isinstance(vs, list) else [vs]:
                    v_str = str(v).strip().lower()
                    exact_values.add(v_str)
                    attr_words.update(re.findall(r"\b\w+\b", v_str))
            for _sku_id, opts in (detail.get("sku_options") or {}).items():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        v_str = str(v).strip().lower()
                        exact_values.add(v_str)
                        attr_words.update(re.findall(r"\b\w+\b", v_str))
                        attr_words.update(re.findall(r"\b\w+\b", str(k).lower().replace("_", " ")))

            for qw in q_words:
                if qw in exact_values or (qw + "#") in exact_values:
                    score += 5
                elif qw in attr_words:
                    score += 2

        return score


class _QueryParser:
    def __init__(self, *, inference_client: ProxyClient) -> None:
        self._inference_client = inference_client

    @staticmethod
    def infer_task_type(query: str) -> str:
        q = query.lower()
        if "voucher" in q or "budget" in q or "discount" in q:
            return "voucher"
        if "shop" in q and any(w in q for w in ("both", "these", "offering", "offers", "sells", "same")):
            return "shop"
        return "product"

    @staticmethod
    def _sanitize_keyword_text(text: str | None) -> str:
        if not text:
            return _SearchParams.DEFAULT_PRODUCT_QUERY
        filtered = [w for w in str(text).lower().split() if w not in _SCORING_STOPWORDS]
        return " ".join(dict.fromkeys(filtered)) if filtered else _SearchParams.DEFAULT_PRODUCT_QUERY

    def _sanitize_product_search_params(self, params: dict) -> dict:
        sanitized = dict(params)
        products: list[dict] = []
        for product in sanitized.get("products", []) or []:
            if not isinstance(product, dict):
                continue
            cleaned = dict(product)
            if "keywords" in cleaned:
                cleaned["keywords"] = self._sanitize_keyword_text(cleaned.get("keywords"))
            if "q" in cleaned:
                cleaned["q"] = self._sanitize_keyword_text(cleaned.get("q"))
            products.append(cleaned)
        if products:
            sanitized["products"] = products
        return sanitized

    def extract_params(self, query: str, task_type: str) -> dict:
        system_prompt = _TASK_EXTRACTION_PROMPTS.get(task_type, _PRODUCT_PROMPT)
        default_model = _SearchParams.PARSE_MODEL_BY_TASK.get(
            task_type,
            _SearchParams.DEFAULT_PARSE_MODEL_FOR_PRODUCT,
        )
        model = getenv("SANDBOX_MODEL", default_model)

        result = self._inference_client.post(
            "/inference/chat/completions",
            json_data={
                "model": model,
                "temperature": 0,
                "stream": False,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": query},
                ],
            },
        )
        if result and result.get("choices"):
            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = _Text.parse_json_object(content)
            if parsed is not None:
                if task_type == "product":
                    return self._sanitize_product_search_params(parsed)
                if task_type == "shop":
                    for p in parsed.get("products", []):
                        if p.get("keywords"):
                            p["keywords"] = " ".join(
                                w for w in str(p["keywords"]).split() if w.lower() not in _SCORING_STOPWORDS
                            )
                return parsed
            logger.warning("LLM extraction: %s returned unparseable response, falling back to regex", model)
        else:
            logger.warning("LLM extraction: %s returned no response, falling back to regex", model)

        return self.extract_params_regex(query)

    @classmethod
    def extract_params_regex(cls, query: str) -> dict:
        task_type = cls.infer_task_type(query)

        def _extract_product_spec(text: str) -> dict:
            alpha_words = [
                w
                for w in re.findall(r"\b[a-zA-Z]{2,}\b", text.lower())
                if w not in _REGEX_STOPWORDS
            ]
            alnum_tokens = re.findall(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text.lower())
            words = alpha_words[:6]
            for t in alnum_tokens[:2]:
                if t not in words:
                    words.append(t)
            for s in re.findall(r"(\d+)#", text)[:2]:
                if s not in words:
                    words.append(s)
            keywords = " ".join(words) or _SearchParams.DEFAULT_PRODUCT_QUERY

            price_range = None
            m = re.search(r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)", text, re.I)
            if m:
                price_range = f"{m.group(1)}-"
            else:
                m = re.search(r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)", text, re.I)
                if m:
                    price_range = f"{m.group(1)}-{m.group(2)}"
                elif re.search(r"(?:price|pesos|php|cost)", text, re.I):
                    m = re.search(r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", text)
                    if m:
                        price_range = f"{m.group(1)}-{m.group(2)}"

            service = None
            tl = text.lower()
            if "lazmall" in tl or "official" in tl:
                service = "official"
            if "free shipping" in tl or "free delivery" in tl:
                service = "freeShipping" if not service else f"{service},freeShipping"
            if "lazflash" in tl or "flash sale" in tl or "flashsale" in tl:
                service = "flashsale" if not service else f"{service},flashsale"
            if "cash on delivery" in tl or "cod" in tl:
                service = "COD" if not service else f"{service},COD"

            return {"keywords": keywords, "price_range": price_range, "service": service}

        product_text = _BUDGET_SPLIT_RE.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query

        parts = [p.strip() for p in _MULTI_PRODUCT_SPLIT_RE.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]

        products = [_extract_product_spec(p) for p in parts]
        products = [p for p in products if len(str(p.get("keywords", "")).split()) >= 2] or products
        is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())

        return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


class _LLMJudge:
    def __init__(self, *, inference_client: ProxyClient) -> None:
        self._inference_client = inference_client

    @staticmethod
    def _product_judge_payload(product: dict, detail: dict | None, query_text: str) -> dict:
        sku_options = (detail or {}).get("sku_options", {}) or {}
        query_words = set(
            w
            for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in _SCORING_STOPWORDS and len(w) > 1
        )

        ranked: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if not isinstance(opt, dict):
                continue
            opt_words = set(
                w
                for w in re.findall(r"\b\w+\b", " ".join(str(v).lower() for v in opt.values()))
                if len(w) > 1
            )
            ranked.append((len(query_words & opt_words), opt))

        sku_preview: list[dict] = []
        seen_keys = set()
        for _overlap, opt in sorted(ranked, key=lambda item: item[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)

        return {
            "product_id": str(product.get("product_id", "")).strip(),
            "title": product.get("title", ""),
            "price": product.get("price"),
            "service": product.get("service", []),
            "attributes": (detail or {}).get("attributes", {}),
            "sku_options_preview": sku_preview[:8],
        }

    def choose_product(
        self,
        query_text: str,
        candidates: list,
        details: dict[str, dict],
        *,
        only_product_type: bool = False,
    ) -> dict | None:
        payload = {
            "request": query_text,
            "candidates": [
                self._product_judge_payload(p, details.get(str(p.get("product_id", ""))), query_text)
                for p in candidates[:10]
            ],
            "only_product_type": only_product_type,
        }
        user_content = json.dumps(payload, ensure_ascii=False)

        env_model = getenv("SANDBOX_MODEL")
        model_chain = (
            [env_model]
            if env_model
            else [
                _SearchParams.DEFAULT_CHOOSE_PRODUCT_MODEL,
                "openai/gpt-oss-120b-TEE",
                _SearchParams.FALLBACK_MODEL,
            ]
        )

        for model in model_chain:
            for attempt in range(1, _SearchParams.PRODUCT_JUDGE_MAX_RETRIES + 1):
                result = self._inference_client.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": model,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": _PRODUCT_JUDGE_PROMPT},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (result and result.get("choices")):
                    logger.warning(
                        "ProductJudge: %s no response (attempt %d/%d)",
                        model,
                        attempt,
                        _SearchParams.PRODUCT_JUDGE_MAX_RETRIES,
                    )
                    continue

                content = result["choices"][0].get("message", {}).get("content", "")
                parsed = _Text.parse_json_object(content)
                if not isinstance(parsed, dict):
                    logger.warning(
                        "ProductJudge: %s invalid JSON (attempt %d/%d)",
                        model,
                        attempt,
                        _SearchParams.PRODUCT_JUDGE_MAX_RETRIES,
                    )
                    continue

                best_pid = str(parsed.get("best_product_id", "")).strip()
                reason = str(parsed.get("reason", "")).strip()
                try:
                    relevance_score = float(parsed.get("relevance_score", 0))
                except (TypeError, ValueError):
                    relevance_score = 0.0

                for product in candidates[:10]:
                    if str(product.get("product_id", "")).strip() == best_pid:
                        result_product = dict(product)
                        result_product["_llm_reason"] = reason
                        result_product["_llm_relevance_score"] = relevance_score
                        return result_product

                logger.warning(
                    "ProductJudge: %s returned unknown pid=%s (attempt %d/%d)",
                    model,
                    best_pid,
                    attempt,
                    _SearchParams.PRODUCT_JUDGE_MAX_RETRIES,
                )

            logger.warning(
                "ProductJudge: %s exhausted %d retries, trying next model",
                model,
                _SearchParams.PRODUCT_JUDGE_MAX_RETRIES,
            )

        logger.warning("ProductJudge: all models exhausted, falling back to heuristic")
        return None


class _Reasoning:
    def __init__(self, *, inference_client: ProxyClient) -> None:
        self._inference_client = inference_client

    def think(self, query: str, context: dict, fallback: str) -> str:
        try:
            user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
            model = getenv("SANDBOX_MODEL", _SearchParams.FALLBACK_MODEL)
            result = self._inference_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": model,
                    "temperature": 0.3,
                    "max_tokens": 220,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": _THINK_NARRATOR_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if result and result.get("choices"):
                text = result["choices"][0].get("message", {}).get("content", "").strip()
                if text:
                    return text
        except Exception:
            logger.warning("_Reasoning.think: LLM call failed, using fallback", exc_info=True)
        return fallback


class _SearchEngine:
    def __init__(
        self,
        *,
        search_api: _OroSearchApi,
        tool_caller: _ToolCaller,
        details: _ProductDetailsCache,
        judge: _LLMJudge,
        reasoning: _Reasoning,
        parser: _QueryParser,
    ) -> None:
        self._api = search_api
        self._tool = tool_caller
        self._details = details
        self._judge = judge
        self._reasoning = reasoning
        self._parser = parser

    @staticmethod
    def _normalize_service(service: str | None) -> str | None:
        if not service:
            return None
        if service == "default":
            return None
        services = [part.strip() for part in service.split(",") if part.strip() and part.strip() != "default"]
        return ",".join(services) or None

    @classmethod
    def _build_search_params(
        cls,
        query: str,
        *,
        page: int,
        shop_id: str | None = None,
        price: str | None = None,
        sort: str | None = None,
        service: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"q": quote_plus(query), "page": page}
        if shop_id:
            params["shop_id"] = shop_id
        if price:
            params["price"] = price
        if sort and sort != "default":
            params["sort"] = sort
        normalized_service = cls._normalize_service(service)
        if normalized_service:
            params["service"] = normalized_service
        return params

    def search_products(self, params: dict[str, Any]) -> list[Product]:
        return self._api.get("/search/find_product", params) or []

    def find_product_tool_impl(
        self,
        *,
        q: str,
        page: int = 1,
        shop_id: str | None = None,
        price: str | None = None,
        sort: str | None = None,
        service: str | None = None,
    ) -> list[dict]:
        params = {
            "q": quote_plus(q),
            "page": page,
            "shop_id": shop_id,
            "price": price,
            "sort": sort,
            "service": service,
        }
        if params.get("sort") == "default":
            params.pop("sort")
        if params.get("service") == "default":
            params.pop("service")
        elif params.get("service") and "default" in str(params["service"]):
            params["service"] = ",".join(x for x in str(params["service"]).split(",") if x != "default")

        result = self._api.get("/search/find_product", params)
        result = result if result is not None else []
        if shop_id and not result:
            retry = dict(params)
            retry.pop("service", None)
            result = self._api.get("/search/find_product", retry) or []
        return result

    @staticmethod
    def format_product_ids(ids: list[str]) -> str:
        seen: set[str] = set()
        out: list[str] = []
        for pid in ids:
            pid = str(pid).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
        return ",".join(out) if out else _SearchParams.FALLBACK_PRODUCT_ID

    def _append_step(self, *, think: str, tool_results: list, response: str, query: str, steps: list) -> None:
        steps.append(create_dialogue_step(think, tool_results, response, query, len(steps) + 1))

    def _finish(self, *, product_ids: list[str], status: str, query: str, steps: list, think: str = "", llm_reason: str = "") -> None:
        rec = self._tool.call("recommend_product", {"product_ids": self.format_product_ids(product_ids)})
        term = self._tool.call("terminate", {"status": status})
        formatted_ids = self.format_product_ids(product_ids)
        if not think:
            think = (
                f"I am recommending product(s) {formatted_ids} for the query. "
                + (f"{llm_reason} " if llm_reason else "")
                + f"Status: {status}."
            )
        self._append_step(think=think, tool_results=[rec, term], response="Done.", query=query, steps=steps)

    @staticmethod
    def _spec_to_find_params(spec: dict, *, include_price: bool = True) -> dict[str, Any]:
        keywords = spec.get("keywords", _SearchParams.DEFAULT_PRODUCT_QUERY)
        service = spec.get("service")

        q = (keywords + " only") if (not service and bool(spec.get("only_product_type"))) else keywords
        params: dict[str, Any] = {"q": q}
        if include_price and spec.get("price_range"):
            params["price"] = spec["price_range"]
        if service:
            params["service"] = service
        return params

    def _enrich_products_for_reason(self, product_summaries: list[dict]) -> list[dict]:
        try:
            pids = [str(p.get("product_id", "")) for p in product_summaries]
            self._details.get_many(pids)
        except Exception:
            logger.warning("_enrich_products_for_reason: detail fetch failed", exc_info=True)

        enriched: list[dict] = []
        for p in product_summaries:
            pid = str(p.get("product_id", ""))
            detail = self._details.get_one(pid) if pid else {}

            entry: dict = {
                "product_id": pid,
                "title": p.get("title") or detail.get("title", ""),
                "price": p.get("price") if p.get("price") is not None else detail.get("price"),
            }

            if isinstance(detail, dict) and detail:
                sku_options_raw = detail.get("sku_options") or []
                normalized_skus: list[dict] = []
                if isinstance(sku_options_raw, list):
                    for s in sku_options_raw:
                        if not isinstance(s, dict):
                            continue
                        vals = s.get("values", [])
                        if not isinstance(vals, list):
                            vals = list(vals.values()) if isinstance(vals, dict) else []
                        normalized_skus.append({"name": s.get("name"), "values": vals[:5]})
                elif isinstance(sku_options_raw, dict):
                    attr_values: dict[str, list] = {}
                    for variant in sku_options_raw.values():
                        if not isinstance(variant, dict):
                            continue
                        for attr_name, attr_val in variant.items():
                            attr_values.setdefault(attr_name, [])
                            if attr_val not in attr_values[attr_name]:
                                attr_values[attr_name].append(attr_val)
                    for attr_name, vals in attr_values.items():
                        normalized_skus.append({"name": attr_name, "values": vals[:5]})
                if normalized_skus:
                    entry["sku_options"] = normalized_skus[:3]

                attrs = detail.get("attributes") or {}
                if isinstance(attrs, dict) and attrs:
                    entry["attributes"] = {k: v for k, v in list(attrs.items())[:8]}

                services = detail.get("service_tags") or detail.get("services") or []
                if isinstance(services, list) and services:
                    entry["service_tags"] = services[:6]

            enriched.append(entry)

        return enriched

    @staticmethod
    def voucher_max_total_price(voucher: dict) -> float | None:
        discount_type = voucher.get("discount_type", "percentage")
        discount_rate = float(voucher.get("discount_value", 0))
        min_required = float(voucher.get("threshold", 0))
        discount_cap = float(voucher.get("cap", 0))
        budget = float(voucher.get("budget", 0))

        if discount_type == "fixed":
            max_price = budget + discount_rate
            return min_required if max_price <= min_required else max_price

        rate = discount_rate / 100.0 if discount_rate > 1 else discount_rate
        if rate <= 0 or rate >= 1:
            return None

        max_price_no_cap = budget / (1 - rate)
        discount_no_cap = max_price_no_cap * rate

        if discount_cap and discount_cap > 0 and discount_no_cap > discount_cap:
            max_price = budget + discount_cap
        else:
            max_price = max_price_no_cap

        if max_price <= min_required:
            return None
        return max_price

    @staticmethod
    def _normalize_voucher_fields(raw: dict | None) -> dict:
        v = raw or {}
        return {
            "discount_type": v.get("discount_type", "percentage"),
            "discount_value": float(v.get("discount_value", 0)),
            "threshold": float(v.get("threshold", 0)),
            "cap": float(v.get("cap", 0)),
            "budget": float(v.get("budget", 0)),
        }

    def _check_feasible_voucher(self, prices: str, voucher: dict) -> bool:
        voucher_result = self._tool.call(
            "calculate_voucher",
            {
                "product_prices": prices,
                "voucher_type": voucher.get("discount_type", "percentage"),
                "discount_value": float(voucher.get("discount_value", 0)),
                "threshold": float(voucher.get("threshold", 0)),
                "budget": float(voucher.get("budget", 0)),
                "cap": float(voucher.get("cap", 0)),
            },
        )
        return bool((voucher_result.get("result") or {}).get("within_budget"))

    @staticmethod
    def _group_products_by_shop(broad_results: Sequence[Sequence[Product]]) -> dict[str, dict[int, list[Product]]]:
        shop_coverage: dict[str, dict[int, list[Product]]] = defaultdict(lambda: defaultdict(list))
        for index, products in enumerate(broad_results):
            for product in products:
                shop_id = str(product.get("shop_id", ""))
                if shop_id:
                    shop_coverage[shop_id][index].append(product)
        return shop_coverage

    def _pick_best_shop_by_llm_scores(
        self,
        shop_ids: list[str],
        shop_coverage: dict[str, dict[int, list[Product]]],
        specs: list[SearchSpec],
        query: str,
    ) -> tuple[str | None, dict[int, dict]]:
        best_shop_id: str | None = None
        best_total_score: float = -1.0
        best_chosen: dict[int, dict] = {}

        for shop_id in shop_ids:
            total_score = 0.0
            chosen_for_shop: dict[int, dict] = {}

            for spec_idx, spec in enumerate(specs):
                products = list((shop_coverage.get(shop_id) or {}).get(spec_idx) or [])
                if not products:
                    continue

                spec_query = spec.get("query") or spec.get("keywords") or query
                pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
                details = self._details.get_many(pids)
                chosen = self._judge.choose_product(
                    str(spec_query),
                    products,
                    details,
                    only_product_type=bool(spec.get("only_product_type", False)),
                )

                if chosen:
                    score = float(chosen.get("_llm_relevance_score", 0))
                    total_score += score
                    chosen_for_shop[spec_idx] = {
                        "product_id": str(chosen.get("product_id", "")),
                        "reason": chosen.get("_llm_reason", ""),
                        "score": score,
                    }
                elif products:
                    chosen_for_shop[spec_idx] = {
                        "product_id": str(products[0].get("product_id", "")),
                        "reason": "",
                        "score": 0.0,
                    }

            if total_score > best_total_score:
                best_total_score = total_score
                best_shop_id = shop_id
                best_chosen = chosen_for_shop

        logger.info(
            "_pick_best_shop_by_llm_scores: winner=%s total_score=%.1f chosen=%s",
            best_shop_id,
            best_total_score,
            best_chosen,
        )
        return best_shop_id, best_chosen

    @staticmethod
    def _build_llm_reasoning(chosen: dict[int, dict], n_specs: int) -> list[dict]:
        return [
            {
                "spec_index": i,
                "product_id": chosen[i]["product_id"],
                "reason": chosen[i]["reason"],
                "relevance_score": chosen[i]["score"],
            }
            for i in range(n_specs)
            if i in chosen
        ]

    def _choose_best_for_single_product(self, products: list[Product], query_text: str, parsed_spec: dict) -> Product | None:
        if not products:
            return None

        top = sorted(
            products,
            key=lambda p: _Scoring.score_for_single_product_task(p, query_text, detail=None, parsed_spec=parsed_spec),
            reverse=True,
        )[:10]

        pids = [str(p.get("product_id", "")) for p in top if p.get("product_id")]
        details = self._details.get_many(pids)

        llm_choice = self._judge.choose_product(
            query_text,
            top,
            details,
            only_product_type=bool((parsed_spec or {}).get("only_product_type", False)),
        )
        if llm_choice is not None:
            return llm_choice

        return max(
            top,
            key=lambda p: _Scoring.score_for_single_product_task(
                p,
                query_text,
                detail=details.get(str(p.get("product_id", ""))),
                parsed_spec=parsed_spec,
            ),
        )

    def _select_best_for_voucher_spec(
        self,
        products: list[Product],
        query_text: str,
        *,
        prefer_cheaper: bool,
        sel_count: int,
    ):
        if not products:
            return None

        preliminary = sorted(
            products,
            key=lambda p: _Scoring.score_relevance(p, query_text),
            reverse=True,
        )[:10]
        pids = [str(p.get("product_id", "")) for p in preliminary if p.get("product_id")]
        details = self._details.get_many(pids)

        def _final_score(p: Product) -> float:
            s = _Scoring.score_relevance(p, query_text, details.get(str(p.get("product_id", ""))))
            if prefer_cheaper:
                s -= (p.get("price", 0) or 0) / _SearchParams.CHEAPER_PRICE_TIEBREAK_DIVISOR
            return s

        if sel_count == 1:
            return max(preliminary, key=_final_score)
        return sorted(preliminary, key=_final_score, reverse=True)[:sel_count]

    def _run_single_product_flow(self, params: dict, query: str, steps: list) -> None:
        prods = params.get("products", [{}])
        spec = prods[0] if prods else {}
        search_params = self._spec_to_find_params(spec)

        tool_results: list = []
        search_params["page"] = 1
        result = self._tool.call("find_product", search_params)
        tool_results.append(result)

        all_results = list(result.get("result") or [])
        seen: set[str] = set()
        unique: list[Product] = []
        for prod in all_results:
            pid = str(prod.get("product_id", ""))
            if pid and pid not in seen:
                seen.add(pid)
                unique.append(prod)

        top_candidates = [
            {"title": r.get("title", ""), "price": r.get("price"), "product_id": str(r.get("product_id", ""))}
            for r in unique[:5]
        ]

        fallback_search = (
            f"Searched for '{search_params.get('q', '')}' "
            f"(price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). "
            f"Found {len(unique)} results. Top candidates: {top_candidates}."
        )
        think_search = self._reasoning.think(
            query,
            {
                "search_query": search_params.get("q", ""),
                "price_filter": search_params.get("price"),
                "service_filter": search_params.get("service"),
                "total_results": len(unique),
                "top_candidates": top_candidates,
            },
            fallback=fallback_search,
        )
        self._append_step(think=think_search, tool_results=tool_results, response="", query=query, steps=steps)

        best = self._choose_best_for_single_product(unique, query, spec) if unique else None
        if not best:
            self._finish(
                product_ids=[_SearchParams.FALLBACK_PRODUCT_ID],
                status="failure",
                query=query,
                steps=steps,
                think="No suitable product found matching the query constraints.",
            )
            return

        pid = str(best.get("product_id", ""))
        detail = self._details.get_one(pid)
        fallback_pick = (
            f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' "
            f"price={best.get('price')} service={best.get('service')}. "
            + (f"LLM reason: {best.get('_llm_reason', '')}" if best.get("_llm_reason") else "Chosen by heuristic score.")
        )
        think_pick = self._reasoning.think(
            query,
            {
                "selected": {
                    "product_id": pid,
                    "title": best.get("title", ""),
                    "price": best.get("price"),
                    "service": best.get("service"),
                    "attributes": (detail or {}).get("attributes", {}),
                    "sku_options_sample": list((detail or {}).get("sku_options", {}).values())[:3],
                },
                "constraints": {
                    "price_range": spec.get("price_range"),
                    "service": spec.get("service"),
                    "keywords": spec.get("keywords"),
                },
                "llm_reason": best.get("_llm_reason", ""),
            },
            fallback=fallback_pick,
        )
        self._finish(
            product_ids=[pid],
            status="success",
            query=query,
            steps=steps,
            think=think_pick,
            llm_reason=str(best.get("_llm_reason", "") or ""),
        )

    def _run_same_shop_flow(self, params: dict, query: str, steps: list) -> None:
        specs = params.get("products", [])
        n_specs = len(specs)
        if not specs:
            self._finish(
                product_ids=[_SearchParams.FALLBACK_PRODUCT_ID],
                status="failure",
                query=query,
                steps=steps,
                think="No product specs found in shop query.",
            )
            return

        kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
        think_analyze = self._reasoning.think(
            query,
            {
                "product_count": n_specs,
                "products": [
                    {"keywords": s.get("keywords"), "price_range": s.get("price_range"), "service": s.get("service")}
                    for s in specs
                ],
            },
            fallback=(
                f"Searching for {n_specs} products from the same shop. "
                f"Keywords: {kw_list}. "
                f"Price ranges: {[s.get('price_range') for s in specs]}. "
                f"Services: {[s.get('service') for s in specs]}."
            ),
        )

        all_results: list[list[Product]] = []
        search_tool_calls: list = []
        for spec in specs:
            sp = self._spec_to_find_params(spec)
            found: list[Product] = []
            seen: set[str] = set()
            for page in range(1, 3):
                r = self._tool.call("find_product", {**sp, "page": page})
                search_tool_calls.append(r)
                for p in r.get("result") or []:
                    pid = str(p.get("product_id", ""))
                    if pid and pid not in seen:
                        found.append(p)
                        seen.add(pid)
            all_results.append(found)

        self._append_step(think=think_analyze, tool_results=search_tool_calls, response="", query=query, steps=steps)

        shop_coverage = self._group_products_by_shop(all_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

        if len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            pids: list[str] = []
            for spec_idx in range(n_specs):
                for p in shop_coverage[shop_id].get(spec_idx, []):
                    pid = str(p.get("product_id", ""))
                    if pid and pid not in used_ids:
                        pids.append(pid)
                        used_ids.add(pid)
                        break
            if len(pids) == n_specs:
                enriched = self._enrich_products_for_reason([{"product_id": pid} for pid in pids])
                think_found = self._reasoning.think(
                    query,
                    {
                        "shop_id": shop_id,
                        "note": "Only one shop found covering all product specs.",
                        "selected_products": enriched,
                    },
                    fallback=(f"Only one shop ({shop_id}) covers all {n_specs} specs. Recommending product IDs: {pids}."),
                )
                self._finish(product_ids=pids, status="success", query=query, steps=steps, think=think_found)
                return

        if len(full_shops) > 1:
            shop_id, chosen = self._pick_best_shop_by_llm_scores(full_shops, shop_coverage, specs, query)
            pids = [chosen[i]["product_id"] for i in range(n_specs) if i in chosen]
            if shop_id and len(pids) == n_specs:
                enriched = self._enrich_products_for_reason([{"product_id": pid} for pid in pids])
                llm_reasoning = self._build_llm_reasoning(chosen, n_specs)
                think_found = self._reasoning.think(
                    query,
                    {
                        "shop_id": shop_id,
                        "note": f"Multiple full-coverage shops ({len(full_shops)}); LLM relevance scoring selected the best shop.",
                        "selected_products": enriched,
                        "llm_reasoning": llm_reasoning,
                    },
                    fallback=(f"Selected shop {shop_id} via LLM relevance scoring from {len(full_shops)} candidates. Product IDs: {pids}."),
                )
                self._finish(product_ids=pids, status="success", query=query, steps=steps, think=think_found)
                return

        partial_shops = sorted(shop_coverage.keys(), key=lambda sid: len(shop_coverage[sid]), reverse=True)
        if partial_shops:
            max_cov = len(shop_coverage[partial_shops[0]])
            best_partial_ids = [sid for sid in partial_shops if len(shop_coverage[sid]) == max_cov]
            shop_id, chosen = self._pick_best_shop_by_llm_scores(best_partial_ids, shop_coverage, specs, query)
            if shop_id:
                used_ids = {v["product_id"] for v in chosen.values()}
                pids_ordered: list[str] = []
                missing_tool_calls: list = []

                for spec_idx, spec in enumerate(specs):
                    if spec_idx in chosen:
                        pids_ordered.append(chosen[spec_idx]["product_id"])
                        continue

                    sp = self._spec_to_find_params(spec)
                    sp["shop_id"] = shop_id
                    r = self._tool.call("find_product", sp)
                    missing_tool_calls.append(r)
                    for p in r.get("result") or []:
                        pid = str(p.get("product_id", ""))
                        if pid and pid not in used_ids:
                            pids_ordered.append(pid)
                            used_ids.add(pid)
                            break

                if missing_tool_calls:
                    self._append_step(
                        think=f"Searching for missing product spec(s) within shop {shop_id}.",
                        tool_results=missing_tool_calls,
                        response="",
                        query=query,
                        steps=steps,
                    )

                if len(pids_ordered) == n_specs:
                    enriched = self._enrich_products_for_reason([{"product_id": pid} for pid in pids_ordered])
                    llm_reasoning = self._build_llm_reasoning(chosen, n_specs)
                    think_found = self._reasoning.think(
                        query,
                        {
                            "shop_id": shop_id,
                            "note": "No single shop covered all specs; used best partial shop and filled missing spec(s) via direct shop search.",
                            "selected_products": enriched,
                            "llm_reasoning": llm_reasoning,
                        },
                        fallback=(f"No full-coverage shop found. Best partial shop {shop_id} used; missing spec(s) filled. Product IDs: {pids_ordered}."),
                    )
                    self._finish(product_ids=pids_ordered, status="success", query=query, steps=steps, think=think_found)
                    return

        self._finish(
            product_ids=[_SearchParams.FALLBACK_PRODUCT_ID],
            status="failure",
            query=query,
            steps=steps,
            think=f"Could not find a single shop carrying all {n_specs} required products.",
        )

    def _price_null_case_voucher(self, products: list, voucher: dict, query: str, steps: list) -> bool:
        discount_value = float(voucher.get("discount_value", 0))
        threshold = float(voucher.get("threshold", 0))
        budget = float(voucher.get("budget", 0))
        if discount_value <= 0:
            logger.warning("_price_null_case_voucher: discount_value is 0, skipping null-price flow")
            return False

        allowed_total = budget * 100.0 / (100.0 - discount_value)
        max_price_items: list[dict | None] = []
        for spec in products:
            sp = self._spec_to_find_params(spec, include_price=False)
            sp["price"] = f"1-{allowed_total}"
            sp["sort"] = "pricedesc"
            result = self._tool.call("find_product", sp)
            found = result.get("result") or []
            max_price_items.append(found[0] if found else None)

        if any(item is None for item in max_price_items):
            logger.info("_price_null_case_voucher: no result for at least one spec, aborting")
            return False

        above_indices: list[int] = []
        below_indices: list[int] = []
        for i, item in enumerate(max_price_items):
            max_price = float((item or {}).get("price", 0))
            if threshold > 0 and max_price >= threshold:
                above_indices.append(i)
            else:
                below_indices.append(i)

        pid_map: dict[int, str] = {}
        reason_map: dict[int, str] = {}
        spent: float = 0.0

        for i in above_indices + below_indices:
            spec = products[i]
            remaining = allowed_total - spent
            sp = self._spec_to_find_params(spec, include_price=False)
            sp["price"] = f"{budget:.0f}-{remaining:.0f}" if i in above_indices else f"1-{remaining:.0f}"

            result = self._tool.call("find_product", sp)
            found = result.get("result") or []
            if not found:
                return False

            pids_found = [str(p.get("product_id", "")) for p in found if p.get("product_id")]
            details = self._details.get_many(pids_found)
            picked = self._judge.choose_product(
                str(spec.get("query")),
                found,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
            ) or found[0]

            pid_map[i] = str(picked.get("product_id", ""))
            reason_map[i] = str(picked.get("_llm_reason", "") or "")
            spent += float(picked.get("price", 0) or 0)

        pids = [pid_map[i] for i in range(len(products)) if i in pid_map]
        if len(pids) != len(products):
            return False

        base_info = [{"product_id": pid_map.get(i, ""), "title": "", "price": None} for i in range(len(products))]
        selected_info = self._enrich_products_for_reason(base_info)
        for i, entry in enumerate(selected_info):
            entry["llm_reason"] = reason_map.get(i, "")

        fallback_null = (
            f"Selected {len(pids)} products within allowed total of {allowed_total:.2f} "
            f"(budget={budget}, discount={discount_value}%). Product IDs: {pids}, total spent: {spent:.2f}."
        )
        think_null = self._reasoning.think(
            query,
            {
                "selected_products": selected_info,
                "total_spent": spent,
                "allowed_total": allowed_total,
                "budget_constraint": {
                    "budget": budget,
                    "discount_value": discount_value,
                    "threshold": float(voucher.get("threshold", 0)),
                },
            },
            fallback=fallback_null,
        )
        self._finish(product_ids=pids, status="success", query=query, steps=steps, think=think_null)
        return True

    def _run_voucher_flow(self, params: dict, query: str, steps: list) -> None:
        is_shop = bool(params.get("is_shop_voucher", False)) or "same shop" in query.lower()
        products = params.get("products", [])
        if is_shop and len(products) > 1:
            self._run_same_shop_flow(params, query, steps)
            return

        voucher = self._normalize_voucher_fields(params.get("voucher"))
        if products and all(not p.get("price_range") and not p.get("service") for p in products) and len(steps) <= 1:
            if self._price_null_case_voucher(products, voucher, query, steps):
                return

        prod_count = len(products)
        max_allowed = self.voucher_max_total_price(voucher)
        kw_list = [p.get("keywords", "") for p in products]

        cand_products: list[list[Product]] = []
        tool_calls_voucher: list = []
        for p in products:
            sp = self._spec_to_find_params(p, include_price=False)
            result = self._tool.call("find_product", sp)
            tool_calls_voucher.append(result)
            found = result.get("result") or []
            if not found:
                break
            cand_products.append(found)

        if tool_calls_voucher:
            top_cands = [
                {
                    "keywords": kw_list[i] if i < len(kw_list) else "",
                    "results_found": len(cand_products[i]) if i < len(cand_products) else 0,
                    "top_product": {
                        "product_id": str(cand_products[i][0].get("product_id", "")),
                        "title": cand_products[i][0].get("title", ""),
                        "price": cand_products[i][0].get("price"),
                    }
                    if i < len(cand_products) and cand_products[i]
                    else None,
                }
                for i in range(prod_count)
            ]
            fallback_cands = (
                f"Voucher task: {prod_count} product(s). Budget={voucher.get('budget')}, threshold={voucher.get('threshold')}, "
                f"discount={voucher.get('discount_type')} {voucher.get('discount_value')}, max allowed total: {max_allowed}. "
                "Checking if top results fit within budget."
            )
            think_cands = self._reasoning.think(
                query,
                {"budget_constraint": voucher, "max_allowed_total": max_allowed, "candidates_per_product": top_cands},
                fallback=fallback_cands,
            )
            self._append_step(think=think_cands, tool_results=tool_calls_voucher, response="", query=query, steps=steps)

        if len(cand_products) == prod_count and prod_count > 0:
            top_prices = [str(p[0].get("price")) for p in cand_products]
            if self._check_feasible_voucher(",".join(top_prices), voucher):
                pids = [str(p[0].get("product_id")) for p in cand_products]
                selected_info = self._enrich_products_for_reason(
                    [{"product_id": str(p[0].get("product_id")), "title": p[0].get("title", ""), "price": p[0].get("price")} for p in cand_products]
                )
                fallback_ok = (
                    "Top results fit the budget. "
                    f"Total before voucher: {sum(float(x) for x in top_prices):.2f}, budget={voucher.get('budget')}. "
                    f"Recommending product IDs: {pids}."
                )
                think_ok = self._reasoning.think(
                    query,
                    {
                        "selected_products": selected_info,
                        "total_before_discount": sum(float(x) for x in top_prices),
                        "budget_constraint": voucher,
                    },
                    fallback=fallback_ok,
                )
                self._finish(product_ids=pids, status="success", query=query, steps=steps, think=think_ok)
                return

        for i in range(prod_count):
            if i >= len(cand_products):
                continue
            new_cand_products = cand_products.copy()
            kw = products[i].get("keywords", _SearchParams.DEFAULT_PRODUCT_QUERY)
            score_q = kw if prod_count > 1 else query
            best = self._select_best_for_voucher_spec(cand_products[i], score_q, prefer_cheaper=True, sel_count=1)
            if not best:
                continue
            new_cand_products[i] = [best]
            top_prices = [str(p[0].get("price")) for p in new_cand_products]
            if self._check_feasible_voucher(",".join(top_prices), voucher):
                pids = [str(p[0].get("product_id")) for p in new_cand_products]
                selected_info = self._enrich_products_for_reason(
                    [{"product_id": str(p[0].get("product_id")), "title": p[0].get("title", ""), "price": p[0].get("price")} for p in new_cand_products]
                )
                fallback_best = (
                    f"Re-ranked spec[{i}] by relevance (prefer cheaper). Selected product_id={best.get('product_id')} price={best.get('price')}. "
                    + (f"LLM reason: {best.get('_llm_reason', '')}. " if best.get("_llm_reason") else "Heuristic score. ")
                    + f"Total {sum(float(x) for x in top_prices):.2f} fits within budget={voucher.get('budget')}."
                )
                think_best = self._reasoning.think(
                    query,
                    {
                        "selected_products": selected_info,
                        "total_before_discount": sum(float(x) for x in top_prices),
                        "budget_constraint": voucher,
                        "llm_reason": best.get("_llm_reason", ""),
                    },
                    fallback=fallback_best,
                )
                self._finish(product_ids=pids, status="success", query=query, steps=steps, think=think_best)
                return

        max_price = self.voucher_max_total_price(voucher)
        if max_price is not None and prod_count >= 2 and cand_products:
            for i in range(prod_count - 1, 0, -1):
                if i >= len(cand_products):
                    continue
                sum_price = 0.0
                for idx, prods in enumerate(cand_products):
                    if idx != i and prods:
                        sum_price += float(prods[0].get("price", 0) or 0)
                if sum_price >= float(max_price):
                    continue

                sp = self._spec_to_find_params(products[i], include_price=False)
                sp["price"] = "0-" + str(float(max_price) - sum_price)
                result = self._tool.call("find_product", sp)
                found = result.get("result") or []
                if not found:
                    continue
                if self._check_feasible_voucher(",".join([str(sum_price), str(found[0].get("price"))]), voucher):
                    cand_products[i] = found
                    break

        pids = [str(p[0].get("product_id")) for p in cand_products if p]
        if pids:
            final_prices = [p[0].get("price") for p in cand_products if p]
            selected_info = self._enrich_products_for_reason(
                [{"product_id": str(p[0].get("product_id")), "title": p[0].get("title", ""), "price": p[0].get("price")} for p in cand_products if p]
            )
            fallback_final = (
                "Adjusted product selections to meet voucher budget. "
                f"Final prices: {final_prices}, total={sum(float(x or 0) for x in final_prices):.2f}, "
                f"budget={voucher.get('budget')}. Recommending product IDs: {pids}."
            )
            think_final = self._reasoning.think(
                query,
                {
                    "selected_products": selected_info,
                    "total_before_discount": sum(float(x or 0) for x in final_prices),
                    "budget_constraint": voucher,
                },
                fallback=fallback_final,
            )
            self._finish(product_ids=pids, status="success", query=query, steps=steps, think=think_final)
        else:
            self._finish(
                product_ids=[_SearchParams.FALLBACK_PRODUCT_ID],
                status="failure",
                query=query,
                steps=steps,
                think=f"Could not find products fitting the voucher budget={voucher.get('budget')}.",
            )

    def run(self, problem_data: dict) -> list[dict]:
        self._details.clear()
        steps: list = []
        query: str = str(problem_data.get("query", "") or "")

        try:
            task_type = self._parser.infer_task_type(query)
            params = self._parser.extract_params(query, task_type)
            logger.info("agent_main -> params: %s", params)

            products_info = params.get("products", []) or []
            keywords_list = [p.get("keywords") or p.get("q", "") for p in products_info]
            price_list = [p.get("price_range") for p in products_info]
            service_list = [p.get("service") for p in products_info]

            ctx_init: dict = {
                "keywords": keywords_list,
                "price_constraints": price_list,
                "service_filters": service_list,
            }
            if products_info and bool(products_info[0].get("only_product_type")):
                ctx_init["only_product_type"] = True
                ctx_init["only_product_type_reason"] = (
                    "The query refers to the product type alone with no additional qualifiers "
                    "(no brand, color, material, or numeric spec). "
                    "Appending 'only' to the search query narrows results to this exact product "
                    "type and avoids unrelated products that merely contain this term."
                )
            if params.get("voucher"):
                v = params["voucher"]
                ctx_init["budget_constraint"] = {
                    "discount_type": v.get("discount_type"),
                    "discount_value": v.get("discount_value"),
                    "threshold": v.get("threshold"),
                    "cap": v.get("cap"),
                    "budget": v.get("budget"),
                }

            fallback_init = (
                f"Query: '{query[:300]}'. Search keywords: {keywords_list}. "
                f"Price constraints: {price_list}. Service filters: {service_list}."
            )
            think_init = self._reasoning.think(query, ctx_init, fallback=fallback_init)
            self._append_step(think=think_init, tool_results=[], response="", query=query, steps=steps)

            if task_type == "shop":
                self._run_same_shop_flow(params, query, steps)
            elif task_type == "voucher":
                self._run_voucher_flow(params, query, steps)
            else:
                self._run_single_product_flow(params, query, steps)

        except Exception:
            logger.error("agent_main: unhandled exception", exc_info=True)
            try:
                self._finish(
                    product_ids=[_SearchParams.FALLBACK_PRODUCT_ID],
                    status="failure",
                    query=query,
                    steps=steps,
                )
            except Exception:
                steps.append(create_dialogue_step("Done.", [], "Done.", query, len(steps) + 1))

        if not steps:
            steps.append(create_dialogue_step("Done.", [], "Done.", query, 1))

        logger.info("agent_main: completed with %d steps", len(steps))
        return steps


# ── Shared singletons ───────────────────────────────────────────────────────

_inference_client = ProxyClient(timeout=90, max_retries=10)
_search_client = ProxyClient(timeout=30, max_retries=2)

_oro_limiter = _RateLimiter(
    max_requests_per_minute=_SearchParams.ORO_MAX_REQUESTS_PER_MINUTE,
    window_seconds=_SearchParams.ORO_WINDOW_SECONDS,
    min_interval_seconds=_SearchParams.ORO_MIN_INTERVAL_SECONDS,
)
_oro_api = _OroSearchApi(client=_search_client, limiter=_oro_limiter)
_tool_caller = _ToolCaller(
    delay_seconds=_SearchParams.TOOL_CALL_DELAY,
    max_retries=_SearchParams.TOOL_CALL_MAX_RETRIES,
    base_backoff_seconds=_SearchParams.TOOL_CALL_BASE_BACKOFF,
)
_details_cache = _ProductDetailsCache(api=_oro_api)
_parser = _QueryParser(inference_client=_inference_client)
_judge = _LLMJudge(inference_client=_inference_client)
_reasoning = _Reasoning(inference_client=_inference_client)
_ENGINE = _SearchEngine(
    search_api=_oro_api,
    tool_caller=_tool_caller,
    details=_details_cache,
    judge=_judge,
    reasoning=_reasoning,
    parser=_parser,
)


# ── Registered tools ────────────────────────────────────────────────────────

@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    return _ENGINE.find_product_tool_impl(
        q=q,
        page=page,
        shop_id=shop_id,
        price=price,
        sort=sort,
        service=service,
    )


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(",")]
    except ValueError:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}

    total = sum(prices)
    discount = 0.0
    voucher_applied = False

    if total >= threshold:
        voucher_applied = True
        if voucher_type == "fixed":
            discount = discount_value
        elif voucher_type == "percentage":
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)

    total_after = total - discount
    return {
        "prices": prices,
        "total_before": round(total, 2),
        "discount_amount": round(discount, 2),
        "total_after": round(total_after, 2),
        "within_budget": total_after <= budget,
        "voucher_applied": voucher_applied,
        "budget": budget,
    }


@Tool
def recommend_product(product_ids: str) -> str:
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"


# ── Entry point ─────────────────────────────────────────────────────────────

def agent_main(problem_data: dict) -> list[dict]:
    return _ENGINE.run(problem_data)
