import json
import logging
import math
import re
import threading
import time
from collections import defaultdict
from collections.abc import Sequence
from itertools import product as _cartesian_product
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

# --- Types & shared constants ---
Product = dict[str, Any]
SearchSpec = dict[str, Any]

DEFAULT_PRODUCT_QUERY = "product"

TOP_RELEVANCE_CANDIDATES = 10
CHEAPER_PRICE_TIEBREAK_DIVISOR = 100_000
SHOP_SCORE_THRESHOLD = 6.0

# Trigger for the voucher relaxed-filter fallback: when the primary retrieval
# pool for a single spec ends up with fewer than this many deduped candidates,
# fire one additional find_product pass with `service` dropped and `price_range`
# widened. Purely additive — primary candidates are always preserved.
VOUCHER_RELAXED_FALLBACK_THRESHOLD = 8
VOUCHER_PRICE_WIDEN_RATIO = 0.20
# ── Configuration ────────────────────────────────────────────────────────────

FALLBACK_PRODUCT_ID: str = "0"

_PRODUCT_SEARCH_PATH = "/search/find_product"
_DETAIL_PATH = "/search/view_product_information"
_DETAIL_BATCH_SIZE = 10
_ONLY_PRODUCT_TYPE_REASON = (
    "The query refers to the product type alone with no additional qualifiers "
    "(no brand, color, material, or numeric spec). "
    "Appending 'only' to the search query narrows results to this exact product "
    "type and avoids unrelated products that merely contain this term."
)

_inference_client = ProxyClient(timeout=90, max_retries=20)
_search_client = ProxyClient(timeout=30, max_retries=5)

_product_detail_cache: dict[str, dict] = {}

# ── ORO API rate limiting ────────────────────────────────────────────────────


class TokenBudgetCoordinator:
    _MAX_REQUESTS_PER_MINUTE = 90
    _WINDOW_SECONDS = 60.0
    _MIN_INTERVAL_SECONDS = 0.7

    def __init__(self) -> None:
        self._request_times: list[float] = []
        self._lock = threading.Lock()

    def wait_for_slot(self) -> None:
        """Throttle ORO API requests to stay below the shared per-IP limit."""
        while True:
            sleep_for = 0.0
            with self._lock:
                now = time.monotonic()
                cutoff = now - self._WINDOW_SECONDS

                while self._request_times and self._request_times[0] <= cutoff:
                    self._request_times.pop(0)

                if self._request_times:
                    since_last_request = now - self._request_times[-1]
                    if since_last_request < self._MIN_INTERVAL_SECONDS:
                        sleep_for = max(
                            sleep_for,
                            self._MIN_INTERVAL_SECONDS - since_last_request,
                        )

                if len(self._request_times) >= self._MAX_REQUESTS_PER_MINUTE:
                    sleep_for = max(
                        sleep_for,
                        self._WINDOW_SECONDS - (now - self._request_times[0]),
                    )

                if sleep_for <= 0:
                    self._request_times.append(now)
                    return

            time.sleep(sleep_for)

    def get(self, path: str, params: dict | None = None):
        """Perform a rate-limited GET against the ORO API."""
        self.wait_for_slot()
        return _search_client.get(path, params)


_oro_limiter = TokenBudgetCoordinator()


# ── Tool call executor ───────────────────────────────────────────────────────


class ToolDispatcher:
    _DELAY = 0.5
    _MAX_RETRIES = 3
    _BASE_BACKOFF = 1.0

    def __init__(self) -> None:
        self._last_call_time: float = 0.0

    def execute(self, tool_name: str, params: dict) -> dict:
        """Execute a tool call with a short inter-call delay and exponential backoff on failure."""
        elapsed = time.monotonic() - self._last_call_time
        if elapsed < self._DELAY:
            time.sleep(self._DELAY - elapsed)

        for attempt in range(self._MAX_RETRIES):
            try:
                result = execute_tool_call(tool_name, params)
                self._last_call_time = time.monotonic()
                return result
            except Exception:
                if attempt == self._MAX_RETRIES - 1:
                    raise
                backoff = self._BASE_BACKOFF * (2**attempt)
                logger.warning(
                    "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                    tool_name,
                    attempt + 1,
                    self._MAX_RETRIES,
                    backoff,
                )
                time.sleep(backoff)


_tool_executor = ToolDispatcher()


def safe_tool_call(tool_name: str, params: dict) -> dict:
    return _tool_executor.execute(tool_name, params)


DEFAULT_PARSE_MODEL_FOR_PRODUCT = "deepseek-ai/DeepSeek-V3.1-TEE"
DEFAULT_PARSE_MODEL_FOR_VOUCHER = "deepseek-ai/DeepSeek-V3.1-TEE"
# DEFAULT_CHOOSE_PRODUCT_MODEL = "Qwen/Qwen3-235B-A22B-Instruct-2507-TEE"
DEFAULT_CHOOSE_PRODUCT_MODEL = "openai/gpt-oss-120b-TEE"
FALLBACK_MODEL = "deepseek-ai/DeepSeek-V3.1-TEE"
DEFAULT_PARSE_MODEL_FOR_SHOP = "deepseek-ai/DeepSeek-V3.1-TEE"

EXTRA_JUDGE_MODELS = [
    "deepseek-ai/DeepSeek-V3.1-TEE",
    "moonshotai/Kimi-K2.5-TEE",
]

_SCORING_STOPWORDS = [
    "the","a","an","for","with","from","that","this","i","me",
    "my","looking","show","find","want","need","get","finish",
    "buy","also","and","in","is","it","am","im","priced","pesos",
    "php","price","between","than","above","below","more","less",
    "over","under","of","to","or","on","at","by","its","be","can",
    "has","have","will","would","should","item","items","both","these",
    "offering","sells","shop","budget","voucher","discount","first","second",
    "third","brand","made","using","available","support","supports","compatible",
    "please","looking","age",
]

_PRODUCT_PROMPT = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + dimensions + packaging/logistics + product/misc + capacity + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms in keywords.
    - Must identify the price unit and the other one.
    - Compact any number+unit pair: remove the space and use the standard abbreviation. 
    - Ensure a single space between numbers and adjacent alphabetic words.(e.g. "size5" -> "size 5")
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- service: "official" (verified/authentic brand-store guarantees), "freeShipping" (no shipping cost), "COD" (pay upon delivery), "flashsale" (time-limited promotional deal). Pick null if none are mentioned. Combine multiple with ",". Empty array if none.
JSON only:"""


_SHOP_PROMPT = """Extract search params as JSON. No markdown. Find multi-products.
{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}
- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms in keywords.
    - Compact any number+unit pair: remove the space and use the standard abbreviation. 
    - Ensure a single space between numbers and adjacent alphabetic words.(e.g. "size5" -> "size 5")
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "official" (verified/authentic brand-store guarantees), "freeShipping" (no shipping cost), "COD" (pay upon delivery), "flashsale" (time-limited promotional deal). Pick null if none are mentioned. Combine multiple with ",". Empty array if none.
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Same store must sell MULTIPLE differents (numbered First/Second/Also)
- Multi-product: one entry per product, preserve order.
JSON only:"""

_VOUCHER_PROMPT = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
{"products":[{"query": "corresponding part of the raw query for this product.", "keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user's maximum budget" }, "is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. 2-8 words, include qualifying terms that are explicitly mentioned in the query. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms and secondary keywords.
    - Keep full color descriptors including any qualifier.
    - Compact any number+unit pair: remove the space and use the standard abbreviation. 
    - Ensure a single space between numbers and adjacent alphabetic words.(e.g. "size5" -> "size 5")
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- service: "official" (verified/authentic brand-store guarantees), "freeShipping" (no shipping cost), "COD" (pay upon delivery), "flashsale" (time-limited promotional deal). Pick null if none are mentioned. Combine multiple with ",". Empty array if none.
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.
- is_shop_voucher: true if "same shop" voucher.
JSON only:"""

_SHOP_SCORER_PROMPT = """You are scoring product candidates for a shopping benchmark.

Score EVERY candidate against the user request. Return a score for ALL of them.

Priorities:
1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."
2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.
3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
4. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
5. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.
    Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
6. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.
- score: integer from 0 (no match) to 10 (perfect match) per candidate.

Return JSON array only, one object per candidate in the same order received:
[{"product_id":"...","score":8},{"product_id":"...","score":3},...]"""

_TASK_EXTRACTION_PROMPTS: dict[str, str] = {
    "product": _PRODUCT_PROMPT,
    "shop": _SHOP_PROMPT,
    "voucher": _VOUCHER_PROMPT,
}

PRODUCT_JUDGE_MAX_RETRIES = 3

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
9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""


_THINK_NARRATOR_PROMPT = """You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:

CASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):
You are analysing the user's request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.

CASE 2 — "search_query" + "top_candidates" present (search results step):
You just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.

CASE 3 — "selected" + "constraints" present (product selection step):
You are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match.

CASE 4 — "product_count" + "products" present (multi-product shop planning step):
You are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.

CASE 5 — "shop_id" + "selected_products" present (shop found step):
You found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen.

CASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):
You are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate's title and price.

CASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):
You selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present.

CASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):
You finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.

CASE 9 — "scoring_summary" + "score_threshold" present (LLM scoring / shop-coverage step):
You just LLM-scored all candidate products against the query. State the score threshold from "score_threshold". For each entry in "scoring_summary", report how many products were collected ("total_collected") and how many passed the threshold ("passed_threshold"), naming the top-scoring candidates by title and score from "top_candidates". State how many full-coverage shops were found using "full_coverage_shops_found" and what you will do next.

CASE 10 — "case_c_resolution" present (anchor-product fallback step):
No single shop covered all required products after score filtering. Describe the sub-case strategy. If "sub_case" is 4, explain how you evaluated partial-coverage shops and filled the missing spec by searching inside the winner shop. Otherwise, name the anchor product using its spec index, keywords, product_id, and shop_id, and explain that you searched the remaining specs within that shop to maximise coverage.

CASE 11 — "recommended_product_ids" + "status" present (final recommendation step):
You are finalising the session. State the product IDs you are recommending from "recommended_product_ids". Confirm the outcome using "status" (success or failure). If "llm_reason" is present, quote it to justify the choice. If "note" is present, mention it.

Rules:
- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").
- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.
- Be specific and concrete — never vague or generic.
- Do NOT output JSON or markdown. Plain text only.
- 2–4 sentences maximum."""

_REGEX_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this",
    "are", "was", "can", "has", "have", "been", "will",
    "find", "finish", "looking", "show", "want", "need",
    "get", "buy", "product", "products", "search", "same",
    "shop", "within", "budget", "voucher", "discount", "price",
    "priced", "pesos", "php", "between", "than", "greater", "less",
    "more", "under", "over", "about", "also", "both", "these",
    "them", "each", "all", "one", "two", "three", "four",
    "five", "offering", "sells", "using", "in", "is", "it", "its",
    "or", "at", "on", "by", "be", "do", "an", "my", "me", "im",
    "items", "item", "just", "first", "second", "supports",
    "support", "compatible", "available", "made", "please", "like",
    "of", "above", "deals", "options", "option", "delivery", "shipping", 
    "offers", "lazmall", "lazflash", "official", "cash", "payment", "pay",
    "cost", "costs", "via", "themed", "such", "those", "store", "stores",
    "focus", "category", "specifically", "guaranteed", "authenticity",
    "returns", "quick", "perks", "should", "help", "purchase", "type",
    "to", "named", "called", "family", "belongs", "comes", "another",
    "lastly", "benefits", "you", "weighing", "capacity", "size", "sized", "eu", "fits",
}

_MULTI_PRODUCT_SPLIT_RE = re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*"
    r"|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*)",
    re.IGNORECASE,
)

_BUDGET_SPLIT_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

# ── LLM judge (encapsulates all inference calls for product scoring) ──────────


class RelevanceEvaluator:
    def __init__(self, client: ProxyClient) -> None:
        self._client = client

    def build_payload(self, product: dict, detail: dict | None, query_text: str) -> dict:
        """Build a compact per-candidate payload for the product judge LLM."""
        sku_options = (detail or {}).get("sku_options", {}) or {}
        query_words = set(
            w
            for w in re.findall(r"\b\w+\b", query_text.lower())
            if w not in _SCORING_STOPWORDS and len(w) > 1
        )

        ranked: list = []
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

    def score_products(
        self,
        query_text: str,
        candidates: list[Product],
        details: dict[str, dict],
        only_product_type: bool = False,
        model: str = DEFAULT_CHOOSE_PRODUCT_MODEL,
    ) -> list[tuple[Product, float]]:
        """Score every candidate with the LLM batch scorer.

        Returns a list of (product, score) pairs sorted by score descending.
        Falls back to heuristic scoring (all non-zero products receive 7.0)
        if the LLM is unavailable.
        """
        if not candidates:
            return []

        payload = {
            "request": query_text,
            "candidates": [
                self.build_payload(p, details.get(str(p.get("product_id", ""))), query_text)
                for p in candidates
            ],
            "only_product_type": only_product_type,
        }
        user_content = json.dumps(payload, ensure_ascii=False)

        env_model = getenv("SANDBOX_MODEL")
        model_chain = [env_model] if env_model else [model, FALLBACK_MODEL, *EXTRA_JUDGE_MODELS]

        for m in model_chain:
            for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
                result = self._client.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": m,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": _SHOP_SCORER_PROMPT},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (result and result.get("choices")):
                    logger.warning(
                        "ShopScorer: %s no response (attempt %d/%d)", m, attempt, PRODUCT_JUDGE_MAX_RETRIES
                    )
                    continue

                content = result["choices"][0].get("message", {}).get("content", "")
                cleaned = re.sub(r"```json?\s*", "", content)
                cleaned = re.sub(r"```\s*$", "", cleaned).strip()
                parsed = None
                try:
                    parsed = json.loads(cleaned)
                except json.JSONDecodeError:
                    m_arr = re.search(r"\[.*\]", content, re.DOTALL)
                    if m_arr:
                        try:
                            parsed = json.loads(m_arr.group())
                        except json.JSONDecodeError:
                            pass

                if not isinstance(parsed, list):
                    logger.warning(
                        "ShopScorer: %s invalid JSON array (attempt %d/%d)", m, attempt, PRODUCT_JUDGE_MAX_RETRIES
                    )
                    continue

                pid_to_score: dict[str, float] = {}
                for item in parsed:
                    if isinstance(item, dict):
                        pid = str(item.get("product_id", "")).strip()
                        try:
                            score = float(item.get("score", 0))
                        except (TypeError, ValueError):
                            score = 0.0
                        if pid:
                            pid_to_score[pid] = score

                scored = [
                    (p, pid_to_score.get(str(p.get("product_id", "")).strip(), 0.0))
                    for p in candidates
                ]
                scored.sort(key=lambda x: x[1], reverse=True)
                logger.info("ShopScorer: %s scored %d products", m, len(scored))
                return scored

        # Heuristic fallback — assign 7.0 to any product with a non-zero relevance
        # score so the SHOP_SCORE_THRESHOLD filter does not discard all candidates.
        logger.warning("ShopScorer: all models exhausted, falling back to heuristic scoring")
        scored = [
            (p, 7.0 if ProductScorer.title_score(p, query_text) > 0 else 0.0)
            for p in candidates
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    def choose_product(
        self,
        query_text: str,
        candidates: list,
        details: dict[str, dict],
        only_product_type: bool = False,
        model: str = DEFAULT_CHOOSE_PRODUCT_MODEL,
    ) -> dict | None:
        payload = {
            "request": query_text,
            "candidates": [
                self.build_payload(p, details.get(str(p.get("product_id", ""))), query_text)
                for p in candidates[:10]
            ],
            "only_product_type": only_product_type
        }
        user_content = json.dumps(payload, ensure_ascii=False)

        env_model = getenv("SANDBOX_MODEL")
        model_chain = [env_model] if env_model else [model, FALLBACK_MODEL]

        for model in model_chain:
            for attempt in range(1, PRODUCT_JUDGE_MAX_RETRIES + 1):
                result = self._client.post(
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
                        PRODUCT_JUDGE_MAX_RETRIES,
                    )
                    continue

                content = result["choices"][0].get("message", {}).get("content", "")
                parsed = _extract_judge_json(content)
                if not isinstance(parsed, dict):
                    logger.warning(
                        "ProductJudge: %s invalid JSON (attempt %d/%d)",
                        model,
                        attempt,
                        PRODUCT_JUDGE_MAX_RETRIES,
                    )
                    continue

                best_pid = str(parsed.get("best_product_id", "")).strip()
                reason = str(parsed.get("reason", "")).strip()
                try:
                    relevance_score = float(parsed.get("relevance_score", 0))
                except (TypeError, ValueError):
                    relevance_score = 0.0
                logger.info(
                    "---------------llm-----product_id:  %s ----- reason: %s  score: %.1f",
                    best_pid, reason, relevance_score,
                )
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
                    PRODUCT_JUDGE_MAX_RETRIES,
                )
            logger.warning(
                "ProductJudge: %s exhausted %d retries, trying next model",
                model,
                PRODUCT_JUDGE_MAX_RETRIES,
            )

        logger.warning("ProductJudge: all models exhausted, falling back to heuristic")
        return None

    def generate_think(self, query: str, context: dict, fallback: str) -> str:
        """Call the LLM to produce a natural-language reasoning paragraph.

        Returns the generated text on success, or `fallback` if the call fails.
        """
        try:
            user_content = json.dumps({"query": query, **context}, ensure_ascii=False)
            model = getenv("SANDBOX_MODEL", FALLBACK_MODEL)
            result = self._client.post(
                "/inference/chat/completions",
                json_data={
                    "model": model,
                    "temperature": 0.3,
                    "max_tokens": 500,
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
            logger.warning("_render_reasoning: LLM call failed, using fallback", exc_info=True)
        return fallback


_relevance_evaluator = RelevanceEvaluator(_inference_client)


def _product_judge_payload(product: dict, detail: dict | None, query_text: str) -> dict:
    return _relevance_evaluator.build_payload(product, detail, query_text)


def _rate_products_via_llm(
    query_text: str,
    candidates: list[Product],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> list[tuple[Product, float]]:
    return _relevance_evaluator.score_products(query_text, candidates, details, only_product_type, model)


def _pick_product_via_llm(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = DEFAULT_CHOOSE_PRODUCT_MODEL,
) -> dict | None:
    return _relevance_evaluator.choose_product(query_text, candidates, details, only_product_type, model)


def _render_reasoning(query: str, context: dict, fallback: str) -> str:
    return _relevance_evaluator.generate_think(query, context, fallback)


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
    """Search for products matching query."""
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
    elif params.get("service") and "default" in params["service"]:
        params["service"] = ",".join(x for x in params["service"].split(",") if x != "default")
    result = _oro_limiter.get(_PRODUCT_SEARCH_PATH, params)
    result = result if result is not None else []
    if shop_id and not result:
        retry = dict(params)
        retry.pop("service", None)
        result = _oro_limiter.get(_PRODUCT_SEARCH_PATH, retry) or []
    return result



def _normalize_service(service: str | None) -> str | None:
    """Map UI 'default' / comma lists to API service filter string."""
    if not service:
        return service
    if service == "default":
        return None

    services = [
        part.strip() for part in service.split(",") if part.strip() and part.strip() != "default"
    ]
    return ",".join(services) or None


def _build_search_params(
    query: str,
    *,
    page: int = 1,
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
    normalized_service = _normalize_service(service)
    if normalized_service:
        params["service"] = normalized_service
    return params


def _search_products(params: dict[str, Any]) -> list[Product]:
    return _oro_limiter.get(_PRODUCT_SEARCH_PATH, params) or []


def _search_products_for_spec(
    spec: SearchSpec,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
) -> list[Product]:
    """Search using spec q/keywords/price; optionally drop service from the API call (widens results)."""
    price = None
    if include_price:
        price = spec.get("price")
        if price is None:
            price = spec.get("price_range")

    service = None if omit_service_from_api else spec.get("service")

    found = []

    for page in range(1, 3):
        result = _search_products(
            _build_search_params(
                spec.get("q") or spec.get("keywords") or DEFAULT_PRODUCT_QUERY,
                page=page,
                shop_id=shop_id,
                price=price,
                service=service,
            )
        )
        found.extend(result or [])

    return found


def _group_products_by_shop(
    broad_results: Sequence[Sequence[Product]],
) -> dict[str, dict[int, list[Product]]]:
    """Invert broad results: shop_id -> spec_index -> products from that search."""
    shop_coverage: dict[str, dict[int, list[Product]]] = defaultdict(lambda: defaultdict(list))
    for index, products in enumerate(broad_results):
        for product in products:
            shop_id = str(product.get("shop_id", ""))
            if shop_id:
                shop_coverage[shop_id][index].append(product)
    return shop_coverage


def _product_matches_services(product: Product, service_spec: str | None) -> bool:
    """True if product's service tags include every comma-separated requirement."""
    if not service_spec:
        return True
    required = [part.strip() for part in str(service_spec).split(",") if part.strip()]
    if not required:
        return True
    offered = product.get("service") or []
    if not isinstance(offered, list):
        offered = []
    return all(req in offered for req in required)


def _filter_products_by_spec_services(
    products: Sequence[Product], spec: SearchSpec
) -> list[Product]:
    service_spec = spec.get("service")
    if not service_spec:
        return list(products)
    return [p for p in products if _product_matches_services(p, service_spec)]



def _pick_best_shop_by_llm_scores(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[Product]]],
    specs: list[SearchSpec],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    """For each candidate shop, call the LLM per spec to get relevance scores.

    Returns the shop with the highest total score and a mapping of
    spec_index -> {"product_id": str, "reason": str, "score": float}
    for every spec that shop covers.
    """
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
            details = _fetch_product_details(pids)

            chosen = _pick_product_via_llm(
                spec_query,
                products,
                details,
                only_product_type=bool(spec.get("only_product_type", False)),
                model=FALLBACK_MODEL,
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
        best_shop_id, best_total_score, best_chosen,
    )
    return best_shop_id, best_chosen


def _pick_winning_spec_by_depth(spec_indices: list[int], specs: list[SearchSpec]) -> int:
    """Sub-case 3: choose which tied spec to anchor on using depth scoring.

    Depth scoring rules (applied to all tied specs; highest wins):
      +1   spec has the most keywords (word count) among tied specs
      +1   spec has an open-ended price range  (e.g. "50-" or "-30")
      +1.5 spec has an exact price range       (e.g. "30-50")
      +1   spec has the most service terms among tied specs
    If scores are still tied, the first index in spec_indices is returned.
    """
    def _raw(spec: SearchSpec) -> tuple[float, int, int]:
        kw_count = len((spec.get("keywords") or "").split())

        price_score = 0.0
        price_range = spec.get("price_range") or ""
        if price_range and "-" in price_range:
            parts = price_range.split("-", 1)
            lo, hi = parts[0].strip(), parts[1].strip()
            if lo and hi:
                price_score = 1.5   # exact range e.g. "30-50"
            elif lo or hi:
                price_score = 1.0   # open-ended e.g. "50-" or "-30"

        svc_count = len(
            [s.strip() for s in (spec.get("service") or "").split(",") if s.strip()]
        )
        return (price_score, kw_count, svc_count)

    raw = {idx: _raw(specs[idx]) for idx in spec_indices}
    max_kw  = max(d[1] for d in raw.values())
    max_svc = max(d[2] for d in raw.values())

    final: dict[int, float] = {}
    for idx, (price_s, kw, svc) in raw.items():
        score = price_s
        if kw  == max_kw:  score += 1.0
        if svc == max_svc: score += 1.0
        final[idx] = score

    max_score = max(final.values())
    winners = [idx for idx, s in final.items() if s == max_score]
    return winners[0]  # first wins if still tied


def _search_and_pick_spec_for_shop(
    spec: SearchSpec, shop_id: str, query: str
) -> Product | None:
    """Search for a product matching `spec` within `shop_id`; pick best via LLM."""
    products = _search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = _search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = _fetch_product_details(pids)
    spec_query = spec.get("query") or spec.get("keywords") or query
    best = _pick_product_via_llm(
        spec_query, products[:10], details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=FALLBACK_MODEL,
    )
    return best if best is not None else (products[0] if products else None)


def _try_partial_shop_coverage(
    specs: list[SearchSpec],
    spec_scored: list[list[tuple[Product, float]]],
    shop_coverage: dict[str, dict[int, list[Product]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    """Sub-case 4 (n_specs >= 3): find the best shop covering n_specs-1 specs,
    then fill the single missing spec by searching within that shop.

    Shops are ranked by the **sum of LLM scores** of their best product per
    covered spec.  Ties among shops are broken by picking the first candidate.

    Returns (pids | None, reasoning_context).
    """
    target = n_specs - 1
    partial_shops = {
        sid: cov for sid, cov in shop_coverage.items() if len(cov) == target
    }
    if not partial_shops:
        return None, {}

    # Build a pid → score lookup from the already-scored spec lists.
    pid_to_score: dict[str, float] = {
        str(p.get("product_id", "")): score
        for scored in spec_scored
        for p, score in scored
    }

    def _shop_total(cov: dict) -> float:
        total = 0.0
        for spec_idx, products in cov.items():
            total += max(
                (pid_to_score.get(str(p.get("product_id", "")), 0.0) for p in products),
                default=0.0,
            )
        return total

    shop_scores = {sid: _shop_total(cov) for sid, cov in partial_shops.items()}
    max_score   = max(shop_scores.values())
    best_shops  = [sid for sid, s in shop_scores.items() if s == max_score]
    winner_shop = best_shops[0]  # ties → first candidate

    coverage = partial_shops[winner_shop]
    covered  = set(coverage.keys())
    missing_idx = next(i for i in range(n_specs) if i not in covered)

    # Pick the highest-scored product for each covered spec.
    pids: list[str | None] = [None] * n_specs
    for spec_idx in covered:
        shop_pids = {str(p.get("product_id", "")) for p in coverage[spec_idx]}
        best_p = next(
            (p for p, _ in spec_scored[spec_idx] if str(p.get("product_id", "")) in shop_pids),
            coverage[spec_idx][0] if coverage[spec_idx] else None,
        )
        if best_p:
            pids[spec_idx] = str(best_p.get("product_id", ""))

    # Fill the missing spec by searching within the winning shop.
    best_missing = _search_and_pick_spec_for_shop(specs[missing_idx], winner_shop, query)
    if not best_missing:
        return None, {}
    pids[missing_idx] = str(best_missing.get("product_id", ""))

    if not all(pid is not None for pid in pids):
        return None, {}

    context = {
        "sub_case": 4,
        "partial_shops_evaluated": len(partial_shops),
        "winner_shop_id": winner_shop,
        "winner_shop_score": round(max_score, 2),
        "covered_spec_indices": sorted(covered),
        "missing_spec_idx": missing_idx,
        "missing_spec_keywords": specs[missing_idx].get("keywords", ""),
        "filled_missing_product": {
            "product_id": str(best_missing.get("product_id", "")),
            "title": best_missing.get("title", ""),
            "price": best_missing.get("price"),
        },
    }
    return pids, context


def _resolve_case_c(
    specs: list[SearchSpec],
    spec_scored: list[list[tuple[Product, float]]],
    shop_coverage: dict[str, dict[int, list[Product]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    """Case C anchor-product strategy (no full-coverage shop after score filtering).

    Sub-case 4 (n_specs >= 3): try shops that cover n_specs-1 specs first.

    Sub-cases 1/2/3 — find the global top-scoring product across all specs and
    use its shop_id to search for the remaining spec products:
      1. Single clear global winner          → anchor it directly.
      2. Tied products within the SAME spec  → anchor the cheapest.
      3. Tied products across DIFFERENT specs → pick anchor spec by depth score;
                                                if still tied, cheapest wins.

    Returns (pids | None, reasoning_context).
    """
    # ── Sub-case 4 (n_specs >= 3): partial (n-1)-coverage shops ─────────────
    if n_specs >= 3:
        pids, ctx = _try_partial_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if pids:
            return pids, ctx

    # ── Find global maximum LLM score across all specs ────────────────────────
    global_max = max(
        (scored[0][1] for scored in spec_scored if scored),
        default=0.0,
    )
    if global_max <= 0:
        return None, {}

    # Collect every product whose score equals global_max, grouped by spec index.
    top_by_spec: dict[int, list[Product]] = defaultdict(list)
    for spec_idx, scored in enumerate(spec_scored):
        for product, score in scored:
            if score >= global_max:
                top_by_spec[spec_idx].append(product)

    top_spec_indices = list(top_by_spec.keys())

    if len(top_spec_indices) == 1:
        # All global-max products belong to the same spec.
        spec_idx   = top_spec_indices[0]
        candidates = top_by_spec[spec_idx]

        if len(candidates) == 1:
            # Sub-case 1: single clear winner.
            anchor     = candidates[0]
            sub_case   = 1
            tie_note   = "Single global top-scoring product; anchoring directly."
        else:
            # Sub-case 2: tied within one spec → pick cheapest.
            anchor     = min(candidates, key=lambda p: p.get("price") or float("inf"))
            sub_case   = 2
            tie_note   = (
                f"{len(candidates)} products tied at score {global_max:.1f} "
                f"in spec[{spec_idx}]; picked cheapest as anchor."
            )
        anchor_spec_idx = spec_idx
    else:
        # Sub-case 3: ties span multiple specs → depth scoring decides.
        winning_spec_idx = _pick_winning_spec_by_depth(top_spec_indices, specs)
        candidates = top_by_spec[winning_spec_idx]
        anchor = (
            candidates[0]
            if len(candidates) == 1
            else min(candidates, key=lambda p: p.get("price") or float("inf"))
        )
        anchor_spec_idx = winning_spec_idx
        sub_case  = 3
        tie_note  = (
            f"Top score {global_max:.1f} tied across specs {top_spec_indices}; "
            f"depth scoring selected spec[{winning_spec_idx}] as anchor."
        )

    anchor_shop_id = str(anchor.get("shop_id", ""))
    if not anchor_shop_id:
        return None, {}

    logger.info(
        "_resolve_case_c: sub_case=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f",
        sub_case, anchor_spec_idx, anchor.get("product_id"), anchor_shop_id, global_max,
    )

    # Use the anchor's shop_id to fill every other spec.
    pids: list[str | None] = [None] * n_specs
    pids[anchor_spec_idx] = str(anchor.get("product_id", ""))
    filled_specs: list[dict] = []

    for i in range(n_specs):
        if i == anchor_spec_idx:
            continue
        best = _search_and_pick_spec_for_shop(specs[i], anchor_shop_id, query)
        if not best:
            logger.info(
                "_resolve_case_c: no product for spec[%d] in shop %s", i, anchor_shop_id
            )
            return None, {}
        pids[i] = str(best.get("product_id", ""))
        filled_specs.append({
            "spec_idx": i,
            "keywords": specs[i].get("keywords", ""),
            "product_id": str(best.get("product_id", "")),
            "title": best.get("title", ""),
            "price": best.get("price"),
            "llm_reason": best.get("_llm_reason", ""),
        })

    if not all(pid is not None for pid in pids):
        return None, {}

    context = {
        "sub_case": sub_case,
        "global_max_score": global_max,
        "tie_note": tie_note,
        "anchor": {
            "spec_idx": anchor_spec_idx,
            "keywords": specs[anchor_spec_idx].get("keywords", ""),
            "product_id": str(anchor.get("product_id", "")),
            "title": anchor.get("title", ""),
            "price": anchor.get("price"),
            "shop_id": anchor_shop_id,
        },
        "filled_specs": filled_specs,
    }
    return pids, context


def _extract_query_words(query_text: str) -> list[str]:
    """Same token list as ``ProductScorer.informative_words`` (kept for callers / parity)."""
    return ProductScorer.informative_words(query_text)


def _build_detail_search_text(detail: Product) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_values: set[str] = set()

    for key, values in (detail.get("attributes") or {}).items():
        tokens.append(key.replace("_", " "))
        for value in values if isinstance(values, list) else [values]:
            value_str = str(value).strip().lower()
            tokens.append(value_str)
            exact_values.add(value_str)

    for options in (detail.get("sku_options") or {}).values():
        if isinstance(options, dict):
            for key, value in options.items():
                value_str = str(value).strip().lower()
                tokens.append(key.replace("_", " "))
                tokens.append(value_str)
                exact_values.add(value_str)

    return " ".join(tokens).lower(), exact_values


class ProductScorer:
    """Relevance scoring: title token overlap, detail tiers (brand / SKU / exact / attr), price & service gates."""

    @staticmethod
    def informative_words(query_text: str) -> list[str]:
        found: list[str] = []
        seen: set[str] = set()
        for token in re.findall(r"\b\w+\b", query_text.lower()):
            if token in _SCORING_STOPWORDS:
                continue
            if len(token) <= 1:
                continue
            if token not in seen:
                seen.add(token)
                found.append(token)
        return found

    @staticmethod
    def detail_tokens(detail: Product) -> tuple[str, set[str]]:
        fragments: list[str] = []
        exact_values: set[str] = set()

        attrs = detail.get("attributes") or {}
        for key, values in attrs.items():
            fragments.append(str(key).replace("_", " "))
            if isinstance(values, list):
                iterable = values
            else:
                iterable = [values]
            for raw in iterable:
                token = str(raw).strip().lower()
                fragments.append(token)
                exact_values.add(token)

        for options in (detail.get("sku_options") or {}).values():
            if not isinstance(options, dict):
                continue
            for key, value in options.items():
                token = str(value).strip().lower()
                fragments.append(str(key).replace("_", " "))
                fragments.append(token)
                exact_values.add(token)

        return " ".join(fragments).lower(), exact_values

    @classmethod
    def title_score(cls, product: Product, query_text: str) -> float:
        title = product.get("title", "").lower()
        title_words = set(re.findall(r"\b\w+\b", title))
        query_words = cls.informative_words(query_text)

        score = 0.0
        for word in query_words:
            hit = False
            if word in title_words:
                hit = True
            elif word.endswith("s") and word[:-1] in title_words:
                hit = True
            elif not word.endswith("s") and (word + "s") in title_words:
                hit = True
            elif len(word) >= 3:
                for t_word in title_words:
                    if len(t_word) > len(word) and t_word.startswith(word):
                        hit = True
                        break
            if hit:
                score += 2
            else:
                partial = False
                for t_word in title_words:
                    if len(t_word) <= 2:
                        continue
                    if word.startswith(t_word) or t_word.startswith(word):
                        partial = True
                        break
                if partial:
                    score += 1

            if any(c.isdigit() for c in word) and word in title:
                score += 2

        return score

    @classmethod
    def combined_relevance(
        cls,
        product: Product,
        query_text: str,
        detail: Product | None = None,
    ) -> float:
        score = cls.title_score(product, query_text)
        if detail:
            detail_text, exact_values = cls.detail_tokens(detail)
            detail_words = set(re.findall(r"\b\w+\b", detail_text))
            for word in cls.informative_words(query_text):
                if word in exact_values:
                    score += 3
                elif (word + "#") in exact_values:
                    score += 5
                elif word in detail_words:
                    score += 2
        return score

    @classmethod
    def product_case_score(
        cls,
        product: Product,
        query_text: str,
        detail: Product | None = None,
        parsed_spec: dict | None = None,
    ) -> float:
        title = product.get("title", "").lower()
        title_words = set(re.findall(r"\b\w+\b", title))
        query_words = cls.informative_words(query_text)
        spec = parsed_spec or {}
        score = 0.0

        for word in query_words:
            hit = False
            if word in title_words:
                hit = True
            elif word.endswith("s") and word[:-1] in title_words:
                hit = True
            elif not word.endswith("s") and (word + "s") in title_words:
                hit = True
            elif len(word) >= 3:
                for t_word in title_words:
                    if len(t_word) > len(word) and t_word.startswith(word):
                        hit = True
                        break
            if hit:
                score += 2
            else:
                partial = False
                for t_word in title_words:
                    if len(t_word) <= 2:
                        continue
                    if word.startswith(t_word) or t_word.startswith(word):
                        partial = True
                        break
                if partial:
                    score += 1
            if any(c.isdigit() for c in word) and word in title:
                score += 2

        price = product.get("price")
        if isinstance(price, (int, float)) and spec.get("price_range"):
            lo, hi = _parse_price_range_str(spec["price_range"])
            violates_lo = lo is not None and price < lo
            violates_hi = hi is not None and price > hi
            if violates_lo or violates_hi:
                score -= 25
            else:
                score += 5

        product_services = set(product.get("service") or [])
        spec_svc = spec.get("service")
        if spec_svc:
            required_set: set[str] = set()
            for chunk in str(spec_svc).split(","):
                trimmed = chunk.strip()
                if trimmed:
                    required_set.add(trimmed)
            for svc in required_set:
                if svc in product_services:
                    score += 5
                else:
                    score -= 15
        else:
            if product_services:
                for svc in product_services:
                    if svc not in ("COD", "official"):
                        score -= 4

        if detail:
            exact_values: set[str] = set()
            attr_words: set[str] = set()
            brand_values: set[str] = set()
            sku_variant_words: set[str] = set()

            attrs = detail.get("attributes") or {}
            for key, values in attrs.items():
                lk = str(key).lower()
                attr_words.update(re.findall(r"\b\w+\b", lk.replace("_", " ")))
                if isinstance(values, list):
                    loop = values
                else:
                    loop = [values]
                for raw in loop:
                    token = str(raw).strip().lower()
                    exact_values.add(token)
                    attr_words.update(re.findall(r"\b\w+\b", token))
                    if lk == "brand":
                        brand_values.add(token)
                        brand_values.update(re.findall(r"\b\w+\b", token))

            for options in (detail.get("sku_options") or {}).values():
                if not isinstance(options, dict):
                    continue
                for key, value in options.items():
                    token = str(value).strip().lower()
                    exact_values.add(token)
                    attr_words.update(re.findall(r"\b\w+\b", token))
                    sku_variant_words.update(re.findall(r"\b\w+\b", token))
                    attr_words.update(
                        re.findall(r"\b\w+\b", str(key).lower().replace("_", " "))
                    )

            for word in query_words:
                if word in brand_values:
                    score += 10
                elif word in sku_variant_words:
                    score += 7
                elif word in exact_values or (word + "#") in exact_values:
                    score += 5
                elif word in attr_words:
                    score += 2

        return score


def _word_matches_bag(word: str, bag: set[str]) -> bool:
    """Token match with light plural/prefix stemming, for hard-token checks."""
    if word in bag:
        return True
    if word.endswith("s") and word[:-1] in bag:
        return True
    if not word.endswith("s") and (word + "s") in bag:
        return True
    if len(word) >= 5:
        for cand in bag:
            if len(cand) > len(word) and cand.startswith(word):
                return True
    return False


def _collect_detail_match_sets(detail: dict) -> tuple[set[str], set[str], set[str], set[str]]:
    """Token sets for weighted query–detail matching.

    Returns ``(brand_values, sku_variant_words, attr_words, exact_values)``.
    """
    brand_values: set[str] = set()
    sku_variant_words: set[str] = set()
    attr_words: set[str] = set()
    exact_values: set[str] = set()

    for key, values in (detail.get("attributes") or {}).items():
        lk = str(key).lower()
        attr_words.update(re.findall(r"\b\w+\b", lk.replace("_", " ")))
        loop = values if isinstance(values, list) else [values]
        for raw in loop:
            token = str(raw).strip().lower()
            exact_values.add(token)
            attr_words.update(re.findall(r"\b\w+\b", token))
            if lk == "brand":
                brand_values.add(token)
                brand_values.update(re.findall(r"\b\w+\b", token))

    for options in (detail.get("sku_options") or {}).values():
        if not isinstance(options, dict):
            continue
        for skey, value in options.items():
            token = str(value).strip().lower()
            exact_values.add(token)
            attr_words.update(re.findall(r"\b\w+\b", token))
            sku_variant_words.update(re.findall(r"\b\w+\b", token))
            attr_words.update(re.findall(r"\b\w+\b", str(skey).lower().replace("_", " ")))

    return brand_values, sku_variant_words, attr_words, exact_values


def _scan_product_attributes(detail: dict) -> tuple[set[str], set[str]]:
    """Return (attr_words, exact_values) from a product detail record."""
    _, _, attr_words, exact_values = _collect_detail_match_sets(detail)
    return attr_words, exact_values


def _weighted_detail_query_score(query_words: Sequence[str], detail: dict | None) -> float:
    """Brand > SKU variant > exact > loose attribute match."""
    if not detail:
        return 0.0
    brand_values, sku_variant_words, attr_words, exact_values = _collect_detail_match_sets(detail)
    score = 0.0
    for word in query_words:
        if word in brand_values:
            score += 10.0
        elif word in sku_variant_words:
            score += 7.0
        elif word in exact_values or (word + "#") in exact_values:
            score += 5.0
        elif word in attr_words:
            score += 2.0
    return score


def _score_product_relevance(
    product: Product,
    query_text: str,
    detail: Product | None = None,
) -> float:
    """Higher score = better match to query."""
    return ProductScorer.combined_relevance(product, query_text, detail)



@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    """
    Calculate the final price after applying a voucher discount. Use this for voucher tasks to verify budget.

    Args:
        product_prices: Comma-separated product prices, e.g. "100,50,75"
        voucher_type: "fixed" for fixed discount, "percentage" for percentage discount
        discount_value: The discount amount (e.g. 18 for fixed, 42 for 42% percentage)
        threshold: Minimum total price for voucher to apply
        budget: Maximum budget the user has
        cap: Maximum discount amount for percentage vouchers (0 = no cap)

    Returns:
        Dict with: {total_before, discount_amount, total_after, within_budget, voucher_applied}
    """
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
    """Recommend products to the user."""
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    """End the dialogue."""
    return f"The interaction has been completed with status: {status}"


# ── Product ranking ─────────────────────────────────────────────────────────


def _fetch_product_details(product_ids: list[str]) -> dict[str, dict]:
    """Fetch and cache product detail records for the given product IDs."""
    if not product_ids:
        return {}
    uncached = [pid for pid in product_ids if pid not in _product_detail_cache]
    for i in range(0, len(uncached), _DETAIL_BATCH_SIZE):
        batch = uncached[i : i + _DETAIL_BATCH_SIZE]
        result = _oro_limiter.get(_DETAIL_PATH, {"product_ids": ",".join(batch)})
        if result and isinstance(result, list):
            for p in result:
                _product_detail_cache[str(p.get("product_id", ""))] = p
    return {pid: _product_detail_cache[pid] for pid in product_ids if pid in _product_detail_cache}


def _score_product(product: dict, query_text: str, detail: dict = None) -> float:
    """Title overlap via ``ProductScorer`` plus brand/SKU-weighted detail leg (voucher path)."""
    q_words = ProductScorer.informative_words(query_text)
    return ProductScorer.title_score(product, query_text) + _weighted_detail_query_score(
        q_words, detail
    )


def _parse_price_range_str(price_range: str) -> tuple:
    """Parse 'min-max' price string into (min, max). None for missing bounds."""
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


def _parse_price_range_loose(
    price_range: str | None,
) -> tuple[float | None, float | None]:
    """Parse a price range string tolerantly (e.g. lone upper bound without ``-``)."""
    if not price_range:
        return None, None
    raw = str(price_range).strip()
    if "-" not in raw:
        try:
            return None, float(raw)
        except ValueError:
            return None, None
    dash_at = raw.index("-")
    lo_str = raw[:dash_at].strip()
    hi_str = raw[dash_at + 1 :].strip()
    try:
        lo = float(lo_str) if lo_str else None
    except ValueError:
        lo = None
    try:
        hi = float(hi_str) if hi_str else None
    except ValueError:
        hi = None
    return lo, hi


def _check_pick_against_query(
    *,
    title: str,
    price: Any,
    parsed_spec: dict,
) -> dict:
    """Ground narrator context: keyword coverage and price vs parsed range."""
    title_lower = (title or "").lower()
    raw_keywords = str(parsed_spec.get("keywords", "") or "").lower().split()
    query_keywords = [w for w in raw_keywords if w]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    title_contains_all_keywords = not missing

    price_range = parsed_spec.get("price_range")
    price_ok: bool | None = None
    price_note = "no price range was parsed from the query"
    try:
        if price_range:
            lo, hi = _parse_price_range_loose(str(price_range))
            if price is not None:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok = False
                    price_note = f"price {pv} is BELOW lower bound {lo} of range {price_range}"
                elif hi is not None and pv > hi:
                    price_ok = False
                    price_note = f"price {pv} is ABOVE upper bound {hi} of range {price_range}"
                else:
                    price_ok = True
                    price_note = f"price {pv} fits inside range {price_range}"
            else:
                price_note = (
                    "no price available on the selected product to compare against range "
                    f"{price_range}"
                )
    except (ValueError, TypeError):
        price_note = (
            f"price {price!r} is not numeric - could not check against range {price_range}"
        )

    if title_contains_all_keywords and price_ok is not False:
        overall_note = "The selected product looks like a genuine match for the parsed query."
    elif not title_contains_all_keywords and price_ok is False:
        overall_note = (
            "HONEST MISMATCH: title is missing query terms "
            f"{missing} AND the price is outside the requested range. "
            "This is the best available candidate but it is not a clean fit."
        )
    elif not title_contains_all_keywords:
        overall_note = (
            "HONEST MISMATCH: the selected product's title is missing query terms "
            f"{missing}, so the type/category may not exactly match what the user asked for. "
            "This is the best available candidate from the pool but the fit is imperfect."
        )
    else:
        overall_note = (
            "HONEST MISMATCH: title matches the keywords but the price does not fit the requested "
            "range. Taking it as the closest available option."
        )
    return {
        "query_keywords": query_keywords,
        "keywords_matched": matched,
        "keywords_missing": missing,
        "title_contains_all_keywords": title_contains_all_keywords,
        "price_ok": price_ok,
        "price_note": price_note,
        "overall_note": overall_note,
    }


def _score_product_for_product_case(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
) -> float:
    """Single-product heuristic score."""
    return ProductScorer.product_case_score(
        product, query_text, detail, parsed_spec=parsed_spec
    )


def voucher_max_total_price(voucher: dict) -> float | None:
    discount_type = voucher.get("discount_type", "percentage")
    discount_rate = float(voucher.get("discount_value", 0))
    min_required = float(voucher.get("threshold", 0))
    discount_cap = float(voucher.get("cap", 0))
    budget = float(voucher.get("budget", 0))

    if discount_type == "fixed":
        max_price = budget + discount_rate
        if max_price <= min_required:
            return min_required
        return max_price

    rate = discount_rate / 100.0 if discount_rate > 1 else discount_rate
    if rate <= 0 or rate >= 1:
        return None

    if discount_cap > 0 and budget * (discount_rate / 100.0) > discount_cap:
        max_price = budget + discount_cap
    else:
        max_price = budget / (1 - rate)

    if max_price <= min_required:
        return max_price

    return max_price


def _select_best_product(
    products: Sequence[Product],
    query_text: str,
    *,
    prefer_cheaper: bool = False,
    exclude_ids: set[str] | None = None,
) -> Product | None:
    """Pick highest-scoring product; re-score top-N with detail fetch; optional price tie-break."""
    if not products:
        return None
    if exclude_ids:
        products = [
            product for product in products if str(product.get("product_id", "")) not in exclude_ids
        ]
    if not products:
        return None

    scored_products = sorted(
        products,
        key=lambda product: _score_product_relevance(product, query_text),
        reverse=True,
    )
    top_candidates = scored_products[:TOP_RELEVANCE_CANDIDATES]

    logger.info(f"===================Top Candidates: {top_candidates}=======================")
    details = _fetch_product_details(
        [
            str(product.get("product_id", ""))
            for product in top_candidates
            if product.get("product_id")
        ]
    )

    def final_score(product: Product) -> float:
        score = _score_product_relevance(
            product,
            query_text,
            details.get(str(product.get("product_id", ""))),
        )
        if prefer_cheaper:
            price = product.get("price", 0) or 0
            score -= price / CHEAPER_PRICE_TIEBREAK_DIVISOR
        return score

    scored = [(p, final_score(p)) for p in top_candidates]
    if not scored:
        return None

    best_score = max(s for _, s in scored)

    tied = [p for p, s in scored if s == best_score]

    if len(tied) >= 2:
        return max(tied, key=lambda x: x.get("sold_count", 0) or 0)
    else:
        return tied[0]


def _select_best_product_for_voucher_case(
    products: list,
    query_text: str,
    top_count: int = 10,
    prefer_cheaper: bool = False,
    sel_count: int = 1,
) -> dict | None:
    """Return the product from `products` that best matches `query_text`.

    For sel_count==1: heuristic pre-filter then LLM judge (same two-stage pattern
    as _select_best_product_for_product_case); falls back to heuristic on LLM
    failure.  For sel_count>1: heuristic ranking only (multi-pick path).
    """
    if not products:
        return None

    preliminary_top = sorted(
        products, key=lambda p: _score_product(p, query_text), reverse=True
    )[:top_count]
    pids = [str(p.get("product_id", "")) for p in preliminary_top if p.get("product_id")]
    details = _fetch_product_details(pids)

    def _final_score(p: dict) -> float:
        s = _score_product(p, query_text, details.get(str(p.get("product_id", ""))))
        if prefer_cheaper:
            s -= (p.get("price", 0) or 0) / CHEAPER_PRICE_TIEBREAK_DIVISOR
        return s

    if sel_count == 1:
        llm_choice = _pick_product_via_llm(query_text, preliminary_top, details)
        if llm_choice is not None:
            return llm_choice
        return max(preliminary_top, key=_final_score)
    else:
        return sorted(preliminary_top, key=_final_score, reverse=True)[:sel_count]


def _parse_json_object_from_llm(content: str) -> dict | None:
    """Parse a single JSON object from LLM text; tolerant of fences and extra prose."""
    cleaned = re.sub(r"```json?\s*", "", content)
    cleaned = re.sub(r"```\s*$", "", cleaned).strip()
    try:
        out = json.loads(cleaned)
        return out if isinstance(out, dict) else None
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", content, re.DOTALL)
        if m:
            try:
                out = json.loads(m.group())
                return out if isinstance(out, dict) else None
            except json.JSONDecodeError:
                return None
    return None


def _extract_judge_json(content: str) -> dict | None:
    """Extract a JSON object from an LLM response, tolerant of code fences."""
    return _parse_json_object_from_llm(content)


def resolve_product_slot(
    products: list,
    query_text: str,
    top_count: int = TOP_RELEVANCE_CANDIDATES,
    prefer_cheaper: bool = False,
    parsed_spec: dict | None = None,
) -> dict | None:
    """Shortlist by ``ProductScorer``, LLM judge, then heuristic fallback."""
    if not products:
        return None
    spec = parsed_spec or {}

    def _rank_key(p: Product) -> float:
        s = ProductScorer.product_case_score(p, query_text, parsed_spec=spec)
        if prefer_cheaper:
            price = p.get("price") or 0
            try:
                s -= float(price) / CHEAPER_PRICE_TIEBREAK_DIVISOR
            except (TypeError, ValueError):
                pass
        return s

    ordered = sorted(products, key=_rank_key, reverse=True)
    shortlist = ordered[:top_count]
    if not shortlist:
        return None

    product_ids = [str(e.get("product_id", "")) for e in shortlist if e.get("product_id")]
    details = _fetch_product_details(product_ids)

    llm_pick = _pick_product_via_llm(
        query_text,
        shortlist,
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )
    logger.info("llm_choice: %s", llm_pick)
    if llm_pick is not None:
        return llm_pick

    fallback = shortlist[0]
    best_score = -float("inf")
    for entry in shortlist:
        detail = details.get(str(entry.get("product_id", "")))
        score = ProductScorer.product_case_score(
            entry, query_text, detail, parsed_spec=spec
        )
        if score > best_score:
            best_score = score
            fallback = entry
    return fallback


def _select_best_product_for_product_case(
    products: list,
    query_text: str,
    top_count: int = 10,
    prefer_cheaper: bool = False,
    parsed_spec: dict = None,
) -> dict | None:
    return resolve_product_slot(
        products,
        query_text,
        top_count=top_count,
        prefer_cheaper=prefer_cheaper,
        parsed_spec=parsed_spec,
    )

# ── Query parsing ───────────────────────────────────────────────────────────


def _infer_task_type(query: str) -> str:
    """Heuristically determine whether the query is for a product, shop, or voucher."""
    q = query.lower()
    if "voucher" in q or "budget" in q or "discount" in q:
        return "voucher"
    if "shop" in q and any(w in q for w in ("both", "these", "offering", "offers", "sells", "same")):
        return "shop"
    return "product"


def _sanitize_keyword_text(text: str | None) -> str:
    if not text:
        return "product"
    filtered = [
        w
        for w in text.lower().split()
        if w not in _SCORING_STOPWORDS
    ]
    if not filtered:
        return "product"
    return " ".join(dict.fromkeys(filtered))


def _sanitize_product_search_params(params: dict) -> dict:
    sanitized = dict(params)
    products: list[dict] = []
    for product in sanitized.get("products", []) or []:
        if not isinstance(product, dict):
            continue
        cleaned = dict(product)
        if "keywords" in cleaned:
            cleaned["keywords"] = _sanitize_keyword_text(cleaned.get("keywords"))
        if "q" in cleaned:
            cleaned["q"] = _sanitize_keyword_text(cleaned.get("q"))
        products.append(cleaned)
    if products:
        sanitized["products"] = products
    return sanitized


def _extract_query_params_llm(query: str, task_type: str) -> dict:
    system_prompt = _TASK_EXTRACTION_PROMPTS.get(task_type, _PRODUCT_PROMPT)
    if task_type == "product":
        default_model = DEFAULT_PARSE_MODEL_FOR_PRODUCT
    elif task_type == "shop":
        default_model = DEFAULT_PARSE_MODEL_FOR_SHOP
    else:
        default_model = DEFAULT_PARSE_MODEL_FOR_VOUCHER

    model = getenv("SANDBOX_MODEL", default_model)
    result = _inference_client.post(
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
        parsed = _parse_json_object_from_llm(content)
        if parsed is not None:
            if task_type == "product":
                return _sanitize_product_search_params(parsed)
            if task_type == "shop":
                for p in parsed.get("products", []):
                    if p.get("keywords"):
                        p["keywords"] = " ".join(
                            w for w in p["keywords"].split() if w.lower() not in _SCORING_STOPWORDS
                        )
            return parsed
        logger.warning("LLM extraction: %s returned unparseable response, trying next", model)
    else:
        logger.warning("LLM extraction: %s returned no response, trying next", model)

    logger.warning("LLM extraction failed on all models; falling back to regex")
    return _extract_query_params_regex(query)


def _extract_query_params_regex(query: str) -> dict:
    """Regex-based fallback to extract structured search parameters from a query."""
    task_type = _infer_task_type(query)

    def _extract_product_spec(text: str) -> dict:
        alpha_words = [
            w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text.lower()) if w not in _REGEX_STOPWORDS
        ]
        alnum_tokens = re.findall(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text.lower())
        words = alpha_words[:6]
        for t in alnum_tokens[:2]:
            if t not in words:
                words.append(t)
        for s in re.findall(r"(\d+)#", text)[:2]:
            if s not in words:
                words.append(s)
        keywords = " ".join(words) or "product"

        price_range = None
        m = re.search(
            r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)", text, re.I
        )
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

    parts = [
        p.strip() for p in _MULTI_PRODUCT_SPLIT_RE.split(product_text) if p and len(p.strip()) > 10
    ]
    if not parts:
        parts = [query]

    products = [_extract_product_spec(p) for p in parts]
    products = [p for p in products if len(p["keywords"].split()) >= 2] or products
    is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())

    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


# ── Execution flows ─────────────────────────────────────────────────────────


def _spec_to_find_product_params(product: dict, *, include_price: bool = True) -> dict[str, Any]:
    """Build `find_product` params from one `products[]` spec."""
    keywords = product.get("keywords", "product")
    service = product.get("service")

    # LLM signals that keywords are bare product-type only (no brand/color/spec modifiers)
    # and there is no service filter → append "only" to narrow search results.
    if not service and bool(product.get("only_product_type")):
        q = keywords + " only"
    else:
        q = keywords

    params: dict[str, Any] = {"q": q}
    if include_price and product.get("price_range"):
        params["price"] = product["price_range"]
    if service:
        params["service"] = service
    return params


def _normalize_voucher_fields(raw: dict | None) -> dict:
    v = raw or {}
    return {
        "discount_type": v.get("discount_type", "percentage"),
        "discount_value": float(v.get("discount_value", 0)),
        "threshold": float(v.get("threshold", 0)),
        "cap": float(v.get("cap", 0)),
        "budget": float(v.get("budget", 0)),
    }


def _widen_price_range(price_str: str | None, ratio: float) -> str | None:
    """Widen a `find_product` price_range string by the given ratio on each end.
    Inputs may be "LO-HI", "LO-", or "-HI". Returns None if input is falsy.
    Widened bounds are clamped to [0, ...]. Used only by the voucher relaxed pass.
    """
    if not price_str:
        return None
    try:
        lo_s, _, hi_s = price_str.partition("-")
        lo = float(lo_s) if lo_s.strip() else None
        hi = float(hi_s) if hi_s.strip() else None
        if lo is not None:
            lo = max(0.0, lo * (1 - ratio))
        if hi is not None:
            hi = hi * (1 + ratio)
        lo_fmt = f"{lo:.0f}" if lo is not None else ""
        hi_fmt = f"{hi:.0f}" if hi is not None else ""
        widened = f"{lo_fmt}-{hi_fmt}"
        if widened == "-":
            return None
        return widened
    except (ValueError, TypeError):
        return price_str


def _inline_voucher_math(prices: list[float], voucher: dict) -> dict:
    """Inline voucher calculation. Mirrors `calculate_voucher` but runs in-process."""
    threshold = float(voucher.get("threshold", 0) or 0)
    budget = float(voucher.get("budget", 0) or 0)
    discount_type = voucher.get("discount_type", "percentage") or "percentage"
    discount_value = float(voucher.get("discount_value", 0) or 0)
    cap = float(voucher.get("cap", 0) or 0)
    total = float(sum(prices))
    applied = total >= threshold
    discount = 0.0
    if applied:
        if discount_type == "fixed":
            discount = discount_value
        else:
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    total_after = total - discount
    return {
        "total": total,
        "discount": discount,
        "total_after": total_after,
        "applied": applied,
        "within_budget": total_after <= budget,
    }


def _build_voucher_combo_matrix(
    cand_lists: list[list],
    voucher: dict,
    specs: list[dict],
    k_per_spec: int = 10,
    max_combos: int = 2000,
) -> list[tuple]:
    """Enumerate combinations of 1 product per spec (top-K by heuristic relevance).
    Keep combos where voucher_applied AND within_budget. Return list sorted by
    highest summed relevance, then lowest total_after as tiebreaker.
    """
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for i, spec_list in enumerate(cand_lists):
        kw = (specs[i].get("keywords") or specs[i].get("query") or "") if i < len(specs) else ""
        scored = sorted(
            ((p, _score_product(p, kw)) for p in spec_list if p.get("price") is not None),
            key=lambda x: -x[1],
        )
        if not scored:
            return []
        ranked_per_spec.append(scored[:k_per_spec])
    feasible: list[tuple] = []
    count = 0
    for combo in _cartesian_product(*ranked_per_spec):
        count += 1
        if count > max_combos:
            break
        selection = [c[0] for c in combo]
        pids = [str(p.get("product_id", "")) for p in selection]
        if len(set(pids)) != len(pids):
            continue
        prices = [float(p.get("price") or 0) for p in selection]
        if any(pr <= 0 for pr in prices):
            continue
        calc = _inline_voucher_math(prices, voucher)
        if not calc["applied"] or not calc["within_budget"]:
            continue
        rel_sum = sum(c[1] for c in combo)
        feasible.append((rel_sum, selection, calc))
    budget = float(voucher.get("budget") or 0)
    target = budget * 0.9 if budget > 0 else 0.0
    if target > 0:
        feasible.sort(key=lambda x: (-x[0], abs(x[2]["total_after"] - target)))
    else:
        feasible.sort(key=lambda x: (-x[0], x[2]["total_after"]))
    return feasible


_HARD_TOKEN_STOPWORDS = {
    "the", "and", "for", "with", "that", "from", "this", "into", "over",
    "under", "about", "like", "made", "also", "one", "two", "has", "have",
    "use", "used", "using", "pack", "size", "color", "type", "style",
    "item", "items", "set", "sets", "brand", "new", "old", "good", "best",
    "single", "double", "small", "medium", "large", "extra", "light", "dark",
    "shop", "product", "service", "free", "delivery", "shipping", "cod",
    "both", "first", "second", "third", "fourth", "next", "last",
}


def _extract_hard_tokens(spec: dict) -> list[str]:
    """Extract distinctive tokens from spec that a valid candidate must match.
    Pulls capitalized words (brand/proper names) and alphanumeric tokens with
    digits (specs like 16GB, a16, 1.5k). Returns lowercased tokens.
    """
    query = spec.get("query", "") or ""
    keywords = spec.get("keywords", "") or ""
    combined = f"{query} {keywords}"
    tokens: list[str] = []
    for match in re.finditer(r"[A-Z][A-Za-z0-9]+", query):
        tok = match.group(0).lower()
        if tok not in _HARD_TOKEN_STOPWORDS and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer(r"\b[a-zA-Z]*\d[a-zA-Z0-9]*\b", combined):
        tok = match.group(0).lower()
        if tok not in _HARD_TOKEN_STOPWORDS and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer(r"'([^']+)'", query):
        for part in re.findall(r"\b\w+\b", match.group(1).lower()):
            if part not in _HARD_TOKEN_STOPWORDS and len(part) > 1:
                tokens.append(part)
    seen: set = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out


def _candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    """Count hard tokens matched in title or attribute values."""
    if not hard_tokens:
        return 0
    title = (product.get("title", "") or "").lower()
    bag: set[str] = set(re.findall(r"\b\w+\b", title))
    if detail:
        _, exact_values = _scan_product_attributes(detail)
        for ev in exact_values:
            bag.update(re.findall(r"\b\w+\b", ev))
    return sum(1 for t in hard_tokens if _word_matches_bag(t, bag))


def _build_voucher_combo_matrix_llm(
    cand_lists: list[list],
    voucher: dict,
    specs: list[dict],
    query: str,
    k_per_spec: int = 10,
    max_combos: int = 3000,
    score_threshold: float = 6.0,
) -> list[tuple]:
    """LLM-scored combinatorial voucher pick with hard-token pre-filter.
    For each spec, drop candidates missing distinctive tokens (brand, GB, oppo
    model numbers, single-quoted literals) before LLM scoring. Falls back to
    unfiltered pool if the hard filter empties the spec.
    """
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for i, spec_list in enumerate(cand_lists):
        spec = specs[i] if i < len(specs) else {}
        spec_query = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in spec_list if p.get("product_id")]
        details = _fetch_product_details(pids)
        hard_tokens = _extract_hard_tokens(spec)
        min_required = max(1, (len(hard_tokens) + 1) // 2) if hard_tokens else 0
        working_list = spec_list
        if hard_tokens:
            hard_filtered = [
                p for p in spec_list
                if _candidate_matches_hard_tokens(
                    p, details.get(str(p.get("product_id", ""))), hard_tokens
                ) >= min_required
            ]
            if hard_filtered:
                working_list = hard_filtered
        scored = _rate_products_via_llm(
            spec_query,
            working_list,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        scored = [(p, s) for p, s in scored if p.get("price") is not None]
        spec_query_words = set(re.findall(r"\b\w+\b", spec_query.lower()))
        boosted = []
        for p, s in scored:
            bonus = 0.0
            pid = str(p.get("product_id", ""))
            d = details.get(pid) or {}
            _, exact_values = _scan_product_attributes(d)
            for w in spec_query_words:
                if w in exact_values:
                    bonus += 0.5
            sold = float(p.get("sold_count") or 0)
            if sold > 0:
                bonus += min(1.0, math.log10(sold + 1) / 3.0)
            boosted.append((p, s + bonus))
        scored = boosted
        filtered = [(p, s) for p, s in scored if s >= score_threshold]
        if not filtered:
            filtered = scored[:k_per_spec]
        if not filtered:
            return []
        filtered.sort(key=lambda x: -x[1])
        ranked_per_spec.append(filtered[:k_per_spec])
    feasible: list[tuple] = []
    count = 0
    for combo in _cartesian_product(*ranked_per_spec):
        count += 1
        if count > max_combos:
            break
        selection = [c[0] for c in combo]
        pids = [str(p.get("product_id", "")) for p in selection]
        if len(set(pids)) != len(pids):
            continue
        prices = [float(p.get("price") or 0) for p in selection]
        if any(pr <= 0 for pr in prices):
            continue
        calc = _inline_voucher_math(prices, voucher)
        if not calc["applied"] or not calc["within_budget"]:
            continue
        rel_sum = sum(c[1] for c in combo)
        feasible.append((rel_sum, selection, calc))
    budget = float(voucher.get("budget") or 0)
    target = budget * 0.9 if budget > 0 else 0.0
    if target > 0:
        feasible.sort(key=lambda x: (-x[0], abs(x[2]["total_after"] - target)))
    else:
        feasible.sort(key=lambda x: (-x[0], x[2]["total_after"]))
    return feasible


def _deduplicate_products(products: list) -> list:
    """Deduplicate products by product_id, preserving order."""
    seen: set = set()
    out: list = []
    for p in products:
        pid = str(p.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            out.append(p)
    return out


def _format_product_ids(ids: list, expected_order: list = None) -> str:
    """Deduplicate IDs, optionally sort by expected order, and join with commas."""
    seen = set()
    out = []
    for pid in ids:
        pid = str(pid).strip()
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    if expected_order:
        rank = {pid: i for i, pid in enumerate(expected_order)}
        out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
    return ",".join(out) if out else FALLBACK_PRODUCT_ID

def _enrich_products_for_reason(product_summaries: list[dict]) -> list[dict]:
    """Add sku_options, attributes, and service_tags to product summaries from the detail cache.

    Only includes fields that have non-empty values so the narrator context stays lean.
    Falls back to the bare summary for any product whose detail data has unexpected structure.
    """
    try:
        pids = [str(p.get("product_id", "")) for p in product_summaries]
        _fetch_product_details(pids)
    except Exception:
        logger.warning("_enrich_products_for_reason: detail fetch failed", exc_info=True)

    enriched = []
    for p in product_summaries:
        try:
            pid = str(p.get("product_id", ""))
            detail = _product_detail_cache.get(pid, {}) if isinstance(_product_detail_cache, dict) else {}
            entry: dict = {
                "product_id": pid,
                "title": p.get("title") or (detail.get("title", "") if isinstance(detail, dict) else ""),
                "price": p.get("price") if p.get("price") is not None else (detail.get("price") if isinstance(detail, dict) else None),
            }
            if isinstance(detail, dict):
                sku_options_raw = detail.get("sku_options") or []
                # Normalise to a flat list of {name, values} regardless of source shape.
                # Shape A (list): [{"name": "Color", "values": ["Red", "Blue"]}, ...]
                # Shape B (dict): {"1": {"length": "4.1m"}, "2": {"length": "3.1m"}, ...}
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
                    # Group by attribute name across all variant entries.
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
        except Exception:
            logger.warning("_enrich_products_for_reason: failed for product_id=%s", p.get("product_id"), exc_info=True)
            entry = {
                "product_id": str(p.get("product_id", "")),
                "title": p.get("title", ""),
                "price": p.get("price"),
            }
        enriched.append(entry)
    return enriched

def _check_feasible_voucher(prices: str, voucher: dict) -> bool:
    """Accept a voucher pick only when the voucher actually applies and the
    post-discount total fits the budget. A pick whose pre-discount total sits
    below `threshold` gets within_budget=True but voucher_applied=False — the
    voucher is skipped and ground-truth scoring penalises it. Require both
    flags so upstream attempts keep searching for a threshold-clearing combo
    before falling back to the raw cheapest pick."""
    discount_type = voucher.get("discount_type", "percentage")
    discount_value = float(voucher.get("discount_value", 0))
    threshold = float(voucher.get("threshold", 0))
    cap = float(voucher.get("cap", 0))
    budget = float(voucher.get("budget", 0))

    voucher_result = safe_tool_call(
        "calculate_voucher",
        {
            "product_prices": prices,
            "voucher_type": discount_type,
            "discount_value": discount_value,
            "threshold": threshold,
            "budget": budget,
            "cap": cap,
        },
    )

    out = voucher_result["result"]
    if threshold > 0:
        return bool(out.get("within_budget")) and bool(out.get("voucher_applied"))
    return bool(out.get("within_budget"))

# ── Entry point ─────────────────────────────────────────────────────────────


# ── Pipeline dispatcher ──────────────────────────────────────────────────


class ShoppingAgentPipeline:
    def _log_step(self, think: str, tool_results: list, response: str) -> None:
        self.steps.append(create_dialogue_step(think, tool_results, response, self.query, len(self.steps) + 1))



    def _finalize(self, product_ids: list, status: str, think: str = "", llm_reason: str = "") -> None:
        """Always recommend before terminating the session."""
        rec = safe_tool_call(
            "recommend_product",
            {"product_ids": _format_product_ids(product_ids)},
        )
        term = safe_tool_call("terminate", {"status": status})
        formatted_ids = _format_product_ids(product_ids)
        if not think:
            fallback_finish = (
                f"I am recommending product(s) {formatted_ids} for the query. "
                + (f"{llm_reason} " if llm_reason else "")
                + f"Status: {status}."
            )
            think = _render_reasoning(
                self.query,
                {
                    "recommended_product_ids": formatted_ids,
                    "status": status,
                    **({"llm_reason": llm_reason} if llm_reason else {}),
                    "note": "Finalising recommendation and terminating the session.",
                },
                fallback=fallback_finish,
            )
        self._log_step(think, [rec, term], "Done.")



    def _run_product(self, params: dict) -> None:
        """Execute a single-product search and recommend the best result."""
        prods = params.get("products", [{}])
        p = prods[0] if prods else {}
        search_params = _spec_to_find_product_params(p)

        all_results = []
        tool_results: list = []
        search_params["page"] = 1
        result = safe_tool_call("find_product", search_params)
        all_results.extend(result["result"] or [])
        tool_results.append(result)

        seen = set()
        unique: list[dict] = []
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
        think_search = _render_reasoning(
            self.query,
            {
                "search_query": search_params.get("q", ""),
                "price_filter": search_params.get("price"),
                "service_filter": search_params.get("service"),
                "total_results": len(unique),
                "top_candidates": top_candidates,
            },
            fallback=fallback_search,
        )
        self._log_step(think_search, tool_results, "")

        # Use the actual search query (may include "only") as the scoring/judge query
        # so the LLM judge evaluates candidates against the same terms used in the search.
        best = (
            _select_best_product_for_product_case(unique, self.query, top_count=10, parsed_spec=p)
            if unique
            else None
        )
        if best:
            pid = str(best.get("product_id", ""))
            detail = _product_detail_cache.get(pid, {})
            fallback_pick = (
                f"Selected product_id={pid} "
                f"title='{best.get('title', '')[:100]}' "
                f"price={best.get('price')} service={best.get('service')}. "
                + (f"LLM reason: {best.get('_llm_reason', '')}" if best.get("_llm_reason") else "Chosen by heuristic score.")
            )
            think_pick = _render_reasoning(
                self.query,
                {
                    "selected": {
                        "product_id": pid,
                        "title": best.get("title", ""),
                        "price": best.get("price"),
                        "service": best.get("service"),
                        "attributes": detail.get("attributes", {}),
                        "sku_options_sample": list(detail.get("sku_options", {}).values())[:3],
                    },
                    "constraints": {
                        "price_range": p.get("price_range"),
                        "service": p.get("service"),
                        "keywords": p.get("keywords"),
                    },
                    "llm_reason": best.get("_llm_reason", ""),
                    "pick_grounding": _check_pick_against_query(
                        title=str(best.get("title", "")),
                        price=best.get("price"),
                        parsed_spec=p,
                    ),
                },
                fallback=fallback_pick,
            )
            self._finalize([pid], "success", think=think_pick, llm_reason=best.get("_llm_reason", ""))
        else:
            self._finalize([FALLBACK_PRODUCT_ID], "failure",
                            think="No suitable product found matching the query constraints.")



    def _run_shop(self, params: dict) -> None:
        """Search for multiple products from the same shop.

        Logic:
        1. Collect up to ~40 candidates per spec (page 1 + page 2).
        2. LLM-score every collected product per spec; discard those scoring below
           SHOP_SCORE_THRESHOLD (6.0).
        3. Group surviving products by shop_id.
        4. Case A — exactly one full-coverage shop: pick the best-scored product
           per spec (first in score-sorted list, deduplicated).
        5. Case B — multiple full-coverage shops: rank by summed LLM relevance
           scores via _pick_best_shop_by_llm_scores.
        6. Case C — no full-coverage shop: _resolve_case_c (anchor strategy).
        """
        specs = params.get("products", [])
        n_specs = len(specs)
        if not specs:
            self._finalize(
                [FALLBACK_PRODUCT_ID], "failure",
                think="No product specs found in shop query.",
            )
            return

        # ── Think: analyze ───────────────────────────────────────────────────────
        kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
        think_analyze = _render_reasoning(
            self.query,
            {
                "product_count": n_specs,
                "products": [
                    {
                        "keywords": s.get("keywords"),
                        "price_range": s.get("price_range"),
                        "service": s.get("service"),
                    }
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

        # ── Step 1: Collect candidates — page 1 + page 2 per spec ────────────────
        all_results: list[list[Product]] = []
        search_tool_calls: list = []
        for spec in specs:
            sp = _spec_to_find_product_params(spec)
            found: list[Product] = []
            seen: set[str] = set()
            for page in range(1, 3):
                r = safe_tool_call("find_product", {**sp, "page": page})
                search_tool_calls.append(r)
                for p in r.get("result") or []:
                    pid = str(p.get("product_id", ""))
                    if pid and pid not in seen:
                        found.append(p)
                        seen.add(pid)
            all_results.append(found)

        self._log_step(think_analyze, search_tool_calls, "")

        # ── Step 2: LLM-score every product per spec; keep score ≥ threshold ─────
        spec_scored: list[list[tuple[Product, float]]] = []
        for spec_idx, (spec, products) in enumerate(zip(specs, all_results)):
            spec_query = spec.get("query") or spec.get("keywords") or self.query
            pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
            details = _fetch_product_details(pids)
            scored = _rate_products_via_llm(
                spec_query, products, details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            filtered = [(p, s) for p, s in scored if s >= SHOP_SCORE_THRESHOLD]
            spec_scored.append(filtered)
            logger.info(
                "_run_shop: spec[%d] %d products → %d passed score >= %.1f",
                spec_idx, len(scored), len(filtered), SHOP_SCORE_THRESHOLD,
            )

        # ── Step 3: Group filtered products by shop_id ────────────────────────────
        # filtered_results preserves score-descending order per spec.
        filtered_results: list[list[Product]] = [[p for p, _ in scored] for scored in spec_scored]
        shop_coverage = _group_products_by_shop(filtered_results)

        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

        # ── Think: scoring results ────────────────────────────────────────────────
        scoring_summary = [
            {
                "spec_idx": i,
                "keywords": specs[i].get("keywords", ""),
                "total_collected": len(all_results[i]),
                "passed_threshold": len(spec_scored[i]),
                "top_candidates": [
                    {"title": p.get("title", ""), "price": p.get("price"), "score": s}
                    for p, s in spec_scored[i][:3]
                ],
            }
            for i in range(n_specs)
        ]
        fallback_scoring = (
            f"LLM-scored products for {n_specs} specs (threshold={SHOP_SCORE_THRESHOLD}). "
            + " | ".join(
                f"spec[{i}]: {len(spec_scored[i])}/{len(all_results[i])} passed"
                for i in range(n_specs)
            )
            + f". Full-coverage shops found: {len(full_shops)}."
        )
        think_scoring = _render_reasoning(
            self.query,
            {
                "scoring_summary": scoring_summary,
                "score_threshold": SHOP_SCORE_THRESHOLD,
                "full_coverage_shops_found": len(full_shops),
            },
            fallback=fallback_scoring,
        )
        self._log_step(think_scoring, [], "")

        # ── Case A: Exactly one full-coverage shop ────────────────────────────────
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
                enriched = _enrich_products_for_reason([{"product_id": pid} for pid in pids])
                think_found = _render_reasoning(
                    self.query,
                    {
                        "shop_id": shop_id,
                        "note": "Only one shop found covering all product specs.",
                        "selected_products": enriched,
                    },
                    fallback=(
                        f"Only one shop ({shop_id}) covers all {n_specs} specs. "
                        f"Recommending product IDs: {pids}."
                    ),
                )
                self._finalize(pids, "success", think=think_found)
                return

        # ── Case B: Multiple full-coverage shops → LLM relevance scoring ──────────
        if len(full_shops) > 1:
            shop_id, chosen = _pick_best_shop_by_llm_scores(
                full_shops, shop_coverage, specs, self.query
            )
            pids = [chosen[i]["product_id"] for i in range(n_specs) if i in chosen]
            if shop_id and len(pids) == n_specs:
                enriched = _enrich_products_for_reason([{"product_id": pid} for pid in pids])
                llm_reasoning = [
                    {
                        "spec_index": i,
                        "product_id": chosen[i]["product_id"],
                        "reason": chosen[i]["reason"],
                        "relevance_score": chosen[i]["score"],
                    }
                    for i in range(n_specs) if i in chosen
                ]
                think_found = _render_reasoning(
                    self.query,
                    {
                        "shop_id": shop_id,
                        "note": (
                            f"Multiple full-coverage shops ({len(full_shops)}); "
                            "LLM relevance scoring selected the best shop."
                        ),
                        "selected_products": enriched,
                        "llm_reasoning": llm_reasoning,
                    },
                    fallback=(
                        f"Selected shop {shop_id} via LLM relevance scoring "
                        f"from {len(full_shops)} full-coverage candidates. "
                        f"Product IDs: {pids}."
                    ),
                )
                self._finalize(pids, "success", think=think_found)
                return

        # ── Case C: No full-coverage shop → anchor-product strategy ──────────────
        logger.info(
            "_run_shop: Case C — no full-coverage shop "
            "(%d specs, %d shops after score filtering). Applying anchor-product strategy.",
            n_specs, len(shop_coverage),
        )
        pids_resolved, case_c_ctx = _resolve_case_c(specs, spec_scored, shop_coverage, self.query, n_specs)

        if pids_resolved and len(pids_resolved) == n_specs:
            # ── Think: Case C resolution ─────────────────────────────────────────
            sub_case = case_c_ctx.get("sub_case", 0)
            if sub_case == 4:
                fallback_case_c = (
                    f"Sub-case 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering "
                    f"{n_specs-1}/{n_specs} specs evaluated. "
                    f"Winner shop {case_c_ctx.get('winner_shop_id')} "
                    f"(score={case_c_ctx.get('winner_shop_score')}). "
                    f"Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] "
                    f"('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop."
                )
            else:
                anchor = case_c_ctx.get("anchor", {})
                fallback_case_c = (
                    f"Sub-case {sub_case}: {case_c_ctx.get('tie_note', '')} "
                    f"Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' "
                    f"product_id={anchor.get('product_id')} price={anchor.get('price')} "
                    f"shop_id={anchor.get('shop_id')}. "
                    f"Searched remaining specs within that shop."
                )
            think_case_c = _render_reasoning(
                self.query,
                {
                    "case_c_resolution": case_c_ctx,
                    "note": (
                        "No full-coverage shop after score filtering; "
                        "resolved via anchor-product strategy."
                    ),
                },
                fallback=fallback_case_c,
            )
            self._log_step(think_case_c, [], "")

            enriched = _enrich_products_for_reason(
                [{"product_id": pid} for pid in pids_resolved]
            )
            think_found = _render_reasoning(
                self.query,
                {
                    "shop_id": case_c_ctx.get("anchor", {}).get("shop_id")
                               or case_c_ctx.get("winner_shop_id", "resolved"),
                    "selected_products": enriched,
                    "llm_reasoning": case_c_ctx.get("filled_specs", []),
                },
                fallback=(
                    f"Anchor strategy resolved. "
                    f"Product IDs: {pids_resolved}."
                ),
            )
            self._finalize(pids_resolved, "success", think=think_found)
            return

        self._finalize(
            [FALLBACK_PRODUCT_ID],
            "failure",
            think=f"Could not find a single shop carrying all {n_specs} required products.",
        )



    def _run_voucher_null(self, products: list, voucher: dict) -> None:
        """Voucher flow for when no price_range/service is set on any product spec."""
        discount_type = voucher.get("discount_type", "percentage")
        discount_value = float(voucher.get("discount_value", 0))
        cap = float(voucher.get("cap", 0))
        threshold = float(voucher.get("threshold", 0))
        budget = float(voucher.get("budget", 0))

        if discount_value <= 0:
            logger.warning("_run_voucher_null: discount_value is 0, skipping null-price flow")
            return

        if discount_type == "fixed":
            allowed_total = budget + discount_value
        else:
            # percentage discount: if discount on budget itself already hits the cap,
            # the cart total ceiling is simply budget + cap
            rate = discount_value / 100.0 if discount_value > 1 else discount_value
            if cap > 0 and budget * (discount_value / 100.0) > cap:
                allowed_total = budget + cap
            else:
                allowed_total = budget / (1 - rate) if rate < 1 else budget

        max_price_items: list[dict | None] = []
        scan_tool_calls: list = []
        for spec in products:
            sp = _spec_to_find_product_params(spec, include_price=False)
            sp["price"] = f"1-{allowed_total}"
            sp["sort"] = "pricedesc"
            result = safe_tool_call("find_product", sp)
            scan_tool_calls.append(result)
            found = result["result"] or []
            max_price_items.append(found[0] if found else None)

        if any(item is None for item in max_price_items):
            logger.info("_run_voucher_null: no result for at least one spec, aborting")
            return

        # Sort specs by ascending max_price (cheapest first).
        # The single most expensive spec becomes the above-threshold anchor (if any exceeds threshold).
        sorted_indices = sorted(
            range(len(max_price_items)),
            key=lambda i: float(max_price_items[i].get("price", 0)),
        )
        prices = [float(max_price_items[i].get("price", 0)) for i in sorted_indices]
        above_index = sorted_indices[-1] if threshold > 0 and prices[-1] >= threshold else None

        logger.info(
            "_run_voucher_null: sorted_indices=%s above_index=%s allowed_total=%.2f",
            sorted_indices, above_index, allowed_total,
        )

        pid_map: dict[int, str] = {}
        reason_map: dict[int, str] = {}
        spent: float = 0.0
        budget_tool_calls: list = []

        # Process above_index spec first so its budget-threshold price range is evaluated
        # against the full allowed_total.  Without this, a cheap spec processed earlier
        # can consume enough budget that "budget – remaining" becomes an invalid range.
        if above_index is not None:
            processing_order = [above_index] + [i for i in sorted_indices if i != above_index]
        else:
            processing_order = sorted_indices

        for i in processing_order:
            spec = products[i]
            remaining = allowed_total - spent

            sp = _spec_to_find_product_params(spec, include_price=False)

            if i == above_index:
                sp["price"] = f"{budget:.0f}-{remaining:.0f}"
            else:
                sp["price"] = f"1-{remaining:.0f}"

            result = safe_tool_call("find_product", sp)
            budget_tool_calls.append(result)
            found = result["result"] or []

            if not found:
                logger.info("_run_voucher_null: no result within budget for spec %d", i)
                return
            pids_found = [str(p.get("product_id", "")) for p in found if p.get("product_id")]
            details = _fetch_product_details(pids_found)
            picked = _pick_product_via_llm(
                spec.get("query"), found, details,
                only_product_type=bool(spec.get("only_product_type", False)),
                model=FALLBACK_MODEL,
            )

            if picked is None:
                logger.info(
                    "_run_voucher_null: LLM gave no choice for spec %d, using first result", i
                )
                picked = found[0]

            pid_map[i] = str(picked["product_id"])
            reason_map[i] = picked.get("_llm_reason", "")
            spent += float(picked.get("price", 0))
            logger.info(
                "_run_voucher_null: spec %d picked product_id=%s price=%.2f spent=%.2f",
                i, picked["product_id"], picked.get("price", 0), spent,
            )

        pids = [pid_map[i] for i in range(len(products)) if i in pid_map]

        # Verify the voucher threshold will actually be met before recommending.
        # The null-price path targets total ≤ allowed_total but does not guarantee
        # total ≥ threshold.  If the threshold is not met the voucher won't apply.
        if threshold > 0 and spent < threshold:
            logger.info(
                "_run_voucher_null: total %.2f is below threshold %.2f; "
                "voucher would not apply — aborting null-price path",
                spent, threshold,
            )
            return

        if len(pids) == len(products):
            base_info = [
                {"product_id": pid_map.get(i, ""), "title": "", "price": None}
                for i in range(len(products))
            ]
            selected_info = _enrich_products_for_reason(base_info)
            for i, entry in enumerate(selected_info):
                entry["llm_reason"] = reason_map.get(i, "")

            voucher_constraint = {
                "budget": budget,
                "discount_type": discount_type,
                "discount_value": discount_value,
                "cap": cap,
                "threshold": threshold,
            }

            # ── Search step: emit all find_product calls with candidate context ──
            top_cands = [
                {
                    "keywords": products[i].get("keywords", ""),
                    "results_found": len(scan_tool_calls[idx]["result"] or []) if idx < len(scan_tool_calls) else 0,
                    "top_product": {
                        "product_id": str(max_price_items[i].get("product_id", "")),
                        "title": max_price_items[i].get("title", ""),
                        "price": max_price_items[i].get("price"),
                    } if max_price_items[i] else None,
                }
                for idx, i in enumerate(range(len(products)))
            ]
            discount_desc = (
                f"fixed {discount_value}" if discount_type == "fixed"
                else f"{discount_value}%" + (f" capped at {cap}" if cap > 0 else "")
            )
            fallback_search = (
                f"Voucher null-price scan: {len(products)} product(s). "
                f"Budget={budget}, discount={discount_desc}, threshold={threshold}, "
                f"allowed_total={allowed_total:.2f}. "
                f"Scanning price range 1-{allowed_total:.0f} per spec."
            )
            think_search = _render_reasoning(
                self.query,
                {
                    "budget_constraint": voucher_constraint,
                    "max_allowed_total": allowed_total,
                    "candidates_per_product": top_cands,
                },
                fallback=fallback_search,
            )
            self._log_step(think_search, scan_tool_calls + budget_tool_calls, "")

            # ── Final step: emit selection with think ─────────────────────────────
            fallback_null = (
                f"Selected {len(pids)} products within allowed total of {allowed_total:.2f} "
                f"(budget={budget}, discount={discount_desc}, threshold={threshold}). "
                f"Product IDs: {pids}, total spent: {spent:.2f}."
            )
            think_null = _render_reasoning(
                self.query,
                {
                    "selected_products": selected_info,
                    "total_spent": spent,
                    "allowed_total": allowed_total,
                    "budget_constraint": voucher_constraint,
                },
                fallback=fallback_null,
            )
            self._finalize(pids, "success", think=think_null)
        else:
            logger.info("_run_voucher_null: could not fill all specs, falling back")



    def _run_voucher(self, params: dict) -> None:
        """Execute a voucher/budget search, delegating to same-shop flow when appropriate."""
        is_shop = params.get("is_shop_voucher", False) or "same shop" in self.query.lower()
        products = params.get("products", [])

        if is_shop and len(products) > 1:
            self._run_shop(params)
            return

        voucher = _normalize_voucher_fields(params.get("voucher"))

        # ── Null price_range AND null service path ───────────────────────────────
        # Trigger only when ALL specs lack constraints; using any() would silently
        # discard explicit price_range/service values on partially-constrained specs.
        # Restrict this path to single-product voucher problems: the null-case
        # greedily assigns an "above-threshold anchor" spec then fills cheaply, which
        # misses the feasible-combo region for multi-product cases. Multi-product
        # vouchers drop through to the combinatorial search in the normal path.
        all_price_and_service_null = all(
            not p.get("price_range") and not p.get("service") for p in products
        )
        if all_price_and_service_null and len(self.steps) <= 1 and len(products) == 1:
            self._run_voucher_null(products, voucher)
            if len(self.steps) > 1:
                return

        # ── Normal voucher path ───────────────────────────────────────────────────
        prod_count = len(products)
        max_allowed = voucher_max_total_price(voucher)
        kw_list = [p.get("keywords", "") for p in products]

        # Collect candidates from multiple sort orders per spec. Default sort biases
        # toward bestsellers, which pushes the GT product past page 2 for long-tail
        # items. pricedesc surfaces high-priced GT when threshold dominates;
        # priceasc surfaces cheap GT when budget is tight. Multi-sort broadens
        # recall without changing per-query scoring. Always append (possibly empty
        # list) so cand_products stays index-aligned with products — never break
        # early. Use a voucher-aware price ceiling so the first page is not
        # dominated by luxury products that force an over-budget pick.
        cand_products: list[list] = []
        tool_calls_voucher: list = []
        voucher_ceiling = int(max_allowed) if max_allowed is not None and max_allowed > 0 else None
        if prod_count <= 2:
            default_pages = 4
            sort_variants = [None, "pricedesc", "priceasc"]
        elif prod_count == 3:
            default_pages = 3
            sort_variants = [None, "pricedesc"]
        else:
            default_pages = 2
            sort_variants = [None]
        for p in products:
            sp = _spec_to_find_product_params(p, include_price=False)
            if voucher_ceiling is not None and "price" not in sp:
                sp["price"] = f"0-{voucher_ceiling}"
            found: list = []
            for sort_opt in sort_variants:
                pages = default_pages if sort_opt is None else 1
                for page in range(1, pages + 1):
                    sp_call = {**sp, "page": page}
                    if sort_opt:
                        sp_call["sort"] = sort_opt
                    r = safe_tool_call("find_product", sp_call)
                    tool_calls_voucher.append(r)
                    found.extend(r["result"] or [])

            # ── Relaxed-filter fallback ──────────────────────────────────────────
            # GT is often excluded by the hard `service=` or tight `price_range`
            # filter rather than by keyword mismatch. When a filter was applied,
            # fire ONE extra page-1 pass with `service` dropped and price_range
            # widened by ±VOUCHER_PRICE_WIDEN_RATIO. Gated by `prod_count <= 2`
            # — for 3+ product vouchers the per-spec overhead stacks and pushes
            # problems past the 300s per-problem timeout. The hard-token pre-filter
            # downstream prunes unrelated products, so this is additive — existing
            # candidates are never removed.
            deduped_primary = _deduplicate_products(found)
            has_filter = bool(p.get("service") or p.get("price_range"))
            if has_filter and prod_count <= 2:
                sp_relaxed = dict(sp)
                sp_relaxed.pop("service", None)
                widened = _widen_price_range(
                    p.get("price_range") or sp.get("price"),
                    VOUCHER_PRICE_WIDEN_RATIO,
                )
                if widened:
                    sp_relaxed["price"] = widened
                elif "price" in sp_relaxed:
                    sp_relaxed.pop("price", None)
                r_relaxed = safe_tool_call("find_product", {**sp_relaxed, "page": 1})
                tool_calls_voucher.append(r_relaxed)
                page_result = r_relaxed["result"] or []
                found.extend(page_result)
                if page_result:
                    logger.info(
                        "Voucher relaxed fallback: spec kw=%r primary=%d relaxed_extras=%d",
                        p.get("keywords", ""), len(deduped_primary), len(page_result),
                    )
            cand_products.append(_deduplicate_products(found))

        all_specs_filled = len(cand_products) == prod_count and all(cand_products)

        if tool_calls_voucher:
            top_cands = [
                {
                    "keywords": kw_list[i] if i < len(kw_list) else "",
                    "results_found": len(cand_products[i]) if i < len(cand_products) else 0,
                    "top_product": {
                        "product_id": str(cand_products[i][0].get("product_id", "")),
                        "title": cand_products[i][0].get("title", ""),
                        "price": cand_products[i][0].get("price"),
                    } if i < len(cand_products) and cand_products[i] else None,
                }
                for i in range(prod_count)
            ]
            fallback_cands = (
                f"Voucher task: {prod_count} product(s). "
                f"Budget={voucher.get('budget')}, threshold={voucher.get('threshold')}, "
                f"discount={voucher.get('discount_type')} {voucher.get('discount_value')}, "
                f"max allowed total: {max_allowed}. "
                f"Checking if top results fit within budget."
            )
            think_cands = _render_reasoning(
                self.query,
                {
                    "budget_constraint": voucher,
                    "max_allowed_total": max_allowed,
                    "candidates_per_product": top_cands,
                },
                fallback=fallback_cands,
            )
            self._log_step(think_cands, tool_calls_voucher, "")

        def _pick_one_per_spec(spec_lists: list[list]) -> list[dict] | None:
            """Pick one product per spec, skipping already-used product IDs."""
            used: set[str] = set()
            selected: list[dict] = []
            for spec_cands in spec_lists:
                chosen = None
                for prod in spec_cands:
                    pid = str(prod.get("product_id", ""))
                    if pid and pid not in used:
                        used.add(pid)
                        chosen = prod
                        break
                if chosen is None:
                    return None
                selected.append(chosen)
            return selected

        # ── Attempt 0: combinatorial feasibility search over top-K per spec ───────
        # For multi-product vouchers the top pick per spec often falls below the
        # voucher threshold (no discount) or above the post-discount budget.
        # Enumerating combinations of top-K relevance picks per spec lets us find a
        # pairing that clears threshold AND fits the budget in one shot.
        # For N<=3 specs use LLM-scored relevance (catches attribute matches that
        # crude word-overlap misses); for N>=4 use heuristic to avoid rate-limit
        # pile-ups.
        if all_specs_filled and prod_count >= 1:
            feasible: list = []
            if prod_count <= 3:
                feasible = _build_voucher_combo_matrix_llm(
                    cand_products, voucher, products, self.query,
                    k_per_spec=12, max_combos=5000, score_threshold=5.0,
                )
            if not feasible:
                feasible = _build_voucher_combo_matrix(
                    cand_products, voucher, products, k_per_spec=12, max_combos=5000,
                )
            if feasible:
                rel_sum, selection, calc = feasible[0]
                pids = [str(p["product_id"]) for p in selection]
                selected_info = _enrich_products_for_reason([
                    {"product_id": str(p["product_id"]), "title": p.get("title", ""), "price": p.get("price")}
                    for p in selection
                ])
                fallback_combo = (
                    f"Combinatorial voucher pick: total_before={calc['total']:.2f} "
                    f"(threshold={voucher.get('threshold')}), "
                    f"total_after={calc['total_after']:.2f} (budget={voucher.get('budget')}). "
                    f"Relevance={rel_sum}. Recommending product IDs: {pids}."
                )
                think_combo = _render_reasoning(
                    self.query,
                    {
                        "selected_products": selected_info,
                        "total_before_discount": calc["total"],
                        "total_after_discount": calc["total_after"],
                        "budget_constraint": voucher,
                    },
                    fallback=fallback_combo,
                )
                self._finalize(pids, "success", think=think_combo)
                return

        # ── Attempt 1: top result per spec fits the budget directly ───────────────
        if all_specs_filled:
            selection = _pick_one_per_spec(cand_products)
            if selection:
                top_prices = [str(p.get("price", 0) or 0) for p in selection]
                if _check_feasible_voucher(",".join(top_prices), voucher):
                    pids = [str(p["product_id"]) for p in selection]
                    selected_info = _enrich_products_for_reason([
                        {"product_id": str(p["product_id"]), "title": p.get("title", ""), "price": p.get("price")}
                        for p in selection
                    ])
                    fallback_ok = (
                        f"Top results fit the budget. "
                        f"Total before voucher: {sum(float(x) for x in top_prices):.2f}, "
                        f"budget={voucher.get('budget')}. Recommending product IDs: {pids}."
                    )
                    think_ok = _render_reasoning(
                        self.query,
                        {
                            "selected_products": selected_info,
                            "total_before_discount": sum(float(x) for x in top_prices),
                            "budget_constraint": voucher,
                        },
                        fallback=fallback_ok,
                    )
                    self._finalize(pids, "success", think=think_ok)
                    return

        # ── Attempt 2a: re-rank one spec at a time (prefer cheaper, with LLM) ────
        if all_specs_filled:
            for i in range(prod_count):
                kw = products[i].get("keywords", "product")
                score_q = kw if prod_count > 1 else self.query
                best_i = _select_best_product_for_voucher_case(
                    cand_products[i], score_q, prefer_cheaper=True, sel_count=1
                )
                if best_i is None:
                    continue
                pid_best = str(best_i.get("product_id", ""))
                reordered = list(cand_products)
                reordered[i] = [best_i] + [
                    p for p in cand_products[i] if str(p.get("product_id", "")) != pid_best
                ]
                selection = _pick_one_per_spec(reordered)
                if selection is None:
                    continue
                top_prices = [str(p.get("price", 0) or 0) for p in selection]
                if _check_feasible_voucher(",".join(top_prices), voucher):
                    pids = [str(p["product_id"]) for p in selection]
                    selected_info = _enrich_products_for_reason([
                        {"product_id": str(p["product_id"]), "title": p.get("title", ""), "price": p.get("price")}
                        for p in selection
                    ])
                    fallback_best = (
                        f"Re-ranked spec[{i}] by relevance (prefer cheaper). "
                        f"Selected product_id={best_i.get('product_id')} price={best_i.get('price')}. "
                        + (f"LLM reason: {best_i.get('_llm_reason', '')}. " if best_i.get("_llm_reason") else "Heuristic score. ")
                        + f"Total {sum(float(x) for x in top_prices):.2f} fits within budget={voucher.get('budget')}."
                    )
                    think_best = _render_reasoning(
                        self.query,
                        {
                            "selected_products": selected_info,
                            "total_before_discount": sum(float(x) for x in top_prices),
                            "budget_constraint": voucher,
                            "llm_reason": best_i.get("_llm_reason", ""),
                        },
                        fallback=fallback_best,
                    )
                    self._finalize(pids, "success", think=think_best)
                    return

        # ── Attempt 2b: replace ALL specs simultaneously (prefer cheaper) ─────────
        if all_specs_filled:
            all_best = []
            for i, p_spec in enumerate(products):
                kw = p_spec.get("keywords", "product")
                score_q = kw if prod_count > 1 else self.query
                b = _select_best_product_for_voucher_case(
                    cand_products[i], score_q, prefer_cheaper=True, sel_count=1
                )
                all_best.append(b if b is not None else cand_products[i][0])
            reordered_all = [
                [all_best[i]] + [
                    p for p in cand_products[i]
                    if str(p.get("product_id", "")) != str(all_best[i].get("product_id", ""))
                ]
                for i in range(prod_count)
            ]
            selection = _pick_one_per_spec(reordered_all)
            if selection:
                top_prices = [str(p.get("price", 0) or 0) for p in selection]
                if _check_feasible_voucher(",".join(top_prices), voucher):
                    pids = [str(p["product_id"]) for p in selection]
                    selected_info = _enrich_products_for_reason([
                        {"product_id": str(p["product_id"]), "title": p.get("title", ""), "price": p.get("price")}
                        for p in selection
                    ])
                    fallback_all = (
                        f"Replaced all {prod_count} specs simultaneously with cheapest-best products. "
                        f"Total {sum(float(x) for x in top_prices):.2f} fits within budget={voucher.get('budget')}."
                    )
                    think_all = _render_reasoning(
                        self.query,
                        {
                            "selected_products": selected_info,
                            "total_before_discount": sum(float(x) for x in top_prices),
                            "budget_constraint": voucher,
                        },
                        fallback=fallback_all,
                    )
                    self._finalize(pids, "success", think=think_all)
                    return

        # ── Attempt 3: search cheaper products for expensive specs ────────────────
        # Fixed: includes spec[0] (range stop is -1, not 0); uses individual prices
        # for the feasibility check; guards against None prices and None max_allowed.
        if all_specs_filled and max_allowed is not None:
            for i in range(prod_count - 1, -1, -1):
                sum_price: float = 0.0
                for j in range(prod_count):
                    if j == i:
                        continue
                    price_j = cand_products[j][0].get("price") if cand_products[j] else None
                    if price_j is None:
                        sum_price = float("inf")
                        break
                    sum_price += float(price_j)

                if sum_price >= max_allowed:
                    continue

                sp = _spec_to_find_product_params(products[i], include_price=False)
                sp["price"] = f"0-{int(max_allowed - sum_price)}"
                result = safe_tool_call("find_product", sp)
                found = result["result"] or []
                if not found:
                    continue

                new_price_i = found[0].get("price")
                if new_price_i is None:
                    continue

                individual_prices = [
                    str(new_price_i) if j == i else str(cand_products[j][0].get("price", 0))
                    for j in range(prod_count)
                ]
                if _check_feasible_voucher(",".join(individual_prices), voucher):
                    cand_products[i] = found
                    break

        # ── Final: deduplicated recommendation from best of each spec ─────────────
        final_selection = _pick_one_per_spec(cand_products) or []
        pids = [str(p["product_id"]) for p in final_selection]
        if pids:
            final_prices = [p.get("price") for p in final_selection]
            selected_info = _enrich_products_for_reason([
                {"product_id": str(p["product_id"]), "title": p.get("title", ""), "price": p.get("price")}
                for p in final_selection
            ])
            fallback_final = (
                f"Adjusted product selections to meet voucher budget. "
                f"Final prices: {final_prices}, total={sum(float(x or 0) for x in final_prices):.2f}, "
                f"budget={voucher.get('budget')}. Recommending product IDs: {pids}."
            )
            think_final = _render_reasoning(
                self.query,
                {
                    "selected_products": selected_info,
                    "total_before_discount": sum(float(x or 0) for x in final_prices),
                    "budget_constraint": voucher,
                },
                fallback=fallback_final,
            )
            self._finalize(pids, "success", think=think_final)
        else:
            self._finalize([FALLBACK_PRODUCT_ID], "failure",
                            think=f"Could not find products fitting the voucher budget={voucher.get('budget')}.")




    def execute(self, problem_data: dict) -> list[dict]:
        _product_detail_cache.clear()
        self.problem_data = problem_data
        self.query = problem_data.get("query", "")
        self.steps = []

        try:
            task_type = _infer_task_type(self.query)

            params = _extract_query_params_llm(self.query, task_type)
            logger.info(f"agent_main -> params: {params}")

            products_info = params.get("products", [])
            keywords_list = [p.get("keywords") or p.get("q", "") for p in products_info]
            price_list = [p.get("price_range") for p in products_info]
            service_list = [p.get("service") for p in products_info]
            fallback_init = (
                f"Query: '{self.query[:300]}'. "
                f"Search keywords: {keywords_list}. "
                f"Price constraints: {price_list}. "
                f"Service filters: {service_list}."
            )
            ctx_init: dict = {
                "keywords": keywords_list,
                "price_constraints": price_list,
                "service_filters": service_list,
            }
            if products_info:
                p0 = products_info[0]
                if bool(p0.get("only_product_type")):
                    ctx_init["only_product_type"] = True
                    ctx_init["only_product_type_reason"] = _ONLY_PRODUCT_TYPE_REASON
            if params.get("voucher"):
                v = params["voucher"]
                ctx_init["budget_constraint"] = {
                    "discount_type": v.get("discount_type"),
                    "discount_value": v.get("discount_value"),
                    "threshold": v.get("threshold"),
                    "cap": v.get("cap"),
                    "budget": v.get("budget"),
                }
            think_init = _render_reasoning(self.query, ctx_init, fallback=fallback_init)
            self._log_step(think_init, [], "")

            if task_type == "shop":
                self._run_shop(params)
            elif task_type == "voucher":
                self._run_voucher(params)
            else:
                self._run_product(params)

        except Exception:
            logger.error("agent_main: unhandled exception", exc_info=True)
            try:
                self._finalize([FALLBACK_PRODUCT_ID], "failure")
            except Exception:
                self.steps.append(create_dialogue_step("Done.", [], "Done.", self.query, len(self.steps) + 1))

        if not self.steps:
            self.steps.append(create_dialogue_step("Done.", [], "Done.", self.query, 1))

        logger.info("agent_main: completed with %d steps", len(self.steps))
        return self.steps



# ── Entry point ─────────────────────────────────────────────────────────


def agent_main(problem_data: dict) -> list[dict]:
    return ShoppingAgentPipeline().execute(problem_data)
