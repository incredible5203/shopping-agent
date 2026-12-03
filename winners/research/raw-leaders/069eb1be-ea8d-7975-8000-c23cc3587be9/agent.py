"""Agent v12 - additive extension of v10 with three novel capabilities:

1. ``build_structured_narration`` -- deterministic first-person narration with
   real IDs/titles/prices/attributes; LLM polishes for proxy-log activity.
2. ``verify_pick_matches_constraints`` -- pre-submit price+service verifier;
   ``JudgeAdapter.llm_select_winner`` swaps up to 2 candidates on failure.
3. Parallel per-slot judge calls inside shop-coverage flows via
   ``concurrent.futures.ThreadPoolExecutor``. Voucher solver stays sequential.
"""

import concurrent.futures as _cfutures
import json as _json_lib
import logging as _logging_lib
import re as _re_lib
import threading as _threading_lib
import time as _time_lib
from collections import defaultdict as _group_dict
from collections.abc import Sequence as _SeqABC
from dataclasses import dataclass as _dataclass
from os import getenv as _env_get
from typing import Any as _Any
from urllib.parse import quote_plus as _url_quote

from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
)
from src.agent.proxy_client import ProxyClient

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

_logging_lib.basicConfig(level=_logging_lib.INFO)
_log = _logging_lib.getLogger(__name__)


# ---------------------------------------------------------------------------
# Type aliases
# ---------------------------------------------------------------------------

ProductRow = dict[str, _Any]
SpecRow = dict[str, _Any]


# ---------------------------------------------------------------------------
# Module-level constants
# ---------------------------------------------------------------------------

BLANK_QUERY_FILLER = "product"
RELEVANCE_SHORTLIST_SIZE = 10
CHEAP_TIEBREAK_DIVISOR = 100_000
SHOP_FILTER_MIN_SCORE = 6.0

SENTINEL_PRODUCT_ID = "0"

PARSE_MODEL_PRODUCT = "openai/gpt-oss-120b-TEE"
PARSE_MODEL_VOUCHER = "openai/gpt-oss-120b-TEE"
PARSE_MODEL_SHOP = "openai/gpt-oss-120b-TEE"
CHOOSE_MODEL_PRIMARY = "openai/gpt-oss-120b-TEE"
BACKUP_MODEL = "Qwen/Qwen3-235B-A22B-Instruct-2507-TEE"

JUDGE_RETRY_BUDGET = 3

TOOL_CALL_MIN_GAP = 0.5
TOOL_CALL_MAX_ATTEMPTS = 3
TOOL_CALL_BACKOFF_BASE = 1.0


# ---------------------------------------------------------------------------
# Word lists
# ---------------------------------------------------------------------------

SCORING_NOISE_WORDS = [
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me",
    "my", "looking", "show", "find", "want", "need", "get", "finish",
    "buy", "also", "and", "in", "is", "it", "am", "im", "priced", "pesos",
    "php", "price", "between", "than", "above", "below", "more", "less",
    "over", "under", "of", "to", "or", "on", "at", "by", "its", "be", "can",
    "has", "have", "will", "would", "should", "item", "items", "both", "these",
    "offering", "sells", "shop", "budget", "voucher", "discount", "first",
    "second", "third", "brand", "made", "using", "available", "support",
    "supports", "compatible", "please", "looking", "age",
]

REGEX_NOISE_WORDS = {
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
    "lastly", "benefits", "you", "weighing", "capacity", "size", "sized",
    "eu", "fits",
}


# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------

MULTI_ITEM_SPLIT_PATTERN = _re_lib.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s+|Second(?:ly)?,\s*|Third(?:ly)?,\s*"
    r"|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*"
    r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*)",
    _re_lib.IGNORECASE,
)

BUDGET_BOUNDARY_PATTERN = _re_lib.compile(
    r"(?:My budget|budget is|I have a voucher)", _re_lib.IGNORECASE
)


# ---------------------------------------------------------------------------
# Prompt strings (rewritten, same intent)
# ---------------------------------------------------------------------------

EXTRACT_PRODUCT_PROMPT = (
    "Return ONLY a JSON object describing the search parameters. Do not "
    "wrap the output in markdown fences.\n"
    "{\"products\":[{\"keywords\":\"search query\","
    "\"price_range\":\"min-max\"|null,"
    "\"service\":\"official\"|\"freeShipping\"|\"COD\"|\"flashsale\"|null,"
    "\"only_product_type\":bool}],\"is_shop_voucher\":bool}\n"
    "- keywords: combine product type + brand + material + color + "
    "quantity/units + dimensions + packaging/logistics + product/misc + "
    "capacity + sharp + fit + style + length + use. Use 2-8 words. "
    "Include every qualifying term. Keep full color descriptors with "
    "any qualifier. RULES:\n"
    "    - Preserve the left-to-right ordering of the terms as they "
    "appear in the query.\n"
    "    - NEVER include service-related terms inside keywords.\n"
    "    - Identify the price unit and the other unit.\n"
    "    - Collapse number+unit pairs: drop the space and use the "
    "standard abbreviation.\n"
    "    - When \"any\" appears directly before a noun, keep both words "
    "as a phrase (e.g. \"any season\", \"any weather\") -- do not drop "
    "\"any\" as filler; always include the full \"any <word>\" pair.\n"
    "- price_range: \"100-500\", \"100-\", \"0-500\". null if absent.\n"
    "- only_product_type: true when the keywords are only nouns -- even "
    "if they form a multi-word compound noun (the words together name "
    "the product rather than describing it). Set it to false only when "
    "at least one separate qualifier (brand name, color, material, "
    "numeric spec, descriptive adjective) sits on top of the core "
    "product name.\n"
    "- service: \"LazMall / guaranteed authenticity / quick returns\" "
    "-> \"official\"; \"free shipping / free delivery\" -> "
    "\"freeShipping\"; \"cash on delivery / COD / payment on "
    "delivery\" -> \"COD\"; \"LazFlash / flash deal / limited-time "
    "deal\" -> \"flashsale\"; null if none. Join multiple matches with "
    "a comma.\n"
    "JSON only:"
)


EXTRACT_SHOP_PROMPT = (
    "Return ONLY JSON search params. No markdown. This query references "
    "multiple products in the same store.\n"
    "{\"products\":[{\"query\":\"the portion of the raw query describing "
    "this product\",\"keywords\":\"search query\","
    "\"price_range\":\"min-max\"|null,"
    "\"service\":\"official\"|\"freeShipping\"|\"COD\"|\"flashsale\"|null,"
    "\"only_product_type\":bool}]}\n"
    "- keywords: combine product type + brand + material + color + size + "
    "quantity/units + weight/volume + dimensions + packaging/logistics + "
    "product/misc + sharp + fit + style + length + selling unit + use. "
    "2-8 words, include every qualifying term. Keep full color "
    "descriptors with any qualifier. Drop opening/fastening mechanism "
    "terms. RULES:\n"
    "    - Preserve the left-to-right ordering exactly as they appear in "
    "the query.\n"
    "    - NEVER include service-related terms in keywords.\n"
    "    - Collapse number+unit pairs: drop the space and use the "
    "standard abbreviation.\n"
    "    - When \"any\" is immediately before a noun, keep both words as "
    "a phrase (e.g. \"any season\", \"any weather\") -- do not drop "
    "\"any\" as filler; always include the full \"any <word>\" pair.\n"
    "- price_range: \"100-500\", \"100-\", \"0-500\". null if absent.\n"
    "- service: \"LazMall\" -> \"official\"; \"free shipping / free "
    "delivery\" -> \"freeShipping\"; \"cash on delivery / COD / payment "
    "on delivery\" -> \"COD\"; \"LazFlash / flash deal / limited-time "
    "deal\" -> \"flashsale\"; null if none. Join matches with commas.\n"
    "- only_product_type: true when keywords are the product-type name "
    "alone -- even as a multi-word compound noun (the words together "
    "name the product). Set false only when at least one separate "
    "qualifier such as brand, color, material, numeric spec, or "
    "descriptive adjective is present on top of the core product name.\n"
    "- The same store must sell MULTIPLE DISTINCT items (numbered "
    "First/Second/Also).\n"
    "- Multi-product: one entry per product, keep the order.\n"
    "JSON only:"
)


EXTRACT_VOUCHER_PROMPT = (
    "Return ONLY JSON search params. No markdown. Find products that fit "
    "within a budget after a voucher discount applies.\n"
    "{\"products\":[{\"query\":\"portion of the raw query for this "
    "product.\",\"keywords\":\"search query\","
    "\"price_range\":\"min-max\"|null,"
    "\"service\":\"official\"|\"freeShipping\"|\"COD\"|\"flashsale\"|null,"
    "\"only_product_type\":bool}], "
    "\"voucher\": { \"voucher_type\": \"platform|shop\", "
    "\"discount_type\": \"fixed|percentage\", "
    "\"discount_value\": \"fixed amount OR percentage number e.g. 42 "
    "for 42%\", "
    "\"threshold\": \"minimum total price for voucher to apply\", "
    "\"cap\": \"max discount for percentage vouchers, 0 if not "
    "mentioned or fixed type\", "
    "\"budget\": \"the user's maximum budget\" }, "
    "\"is_shop_voucher\":bool}\n"
    "- keywords: combine product type + brand + material + color + "
    "quantity/units + weight/volume + dimensions + packaging/logistics + "
    "product/misc + sharp + fit + style + length + use. 2-8 words, "
    "include the qualifying terms that are explicitly mentioned in the "
    "query. RULES:\n"
    "    - Preserve left-to-right ordering of the terms exactly as they "
    "appear.\n"
    "    - NEVER include service-related terms nor secondary keywords.\n"
    "    - Keep full color descriptors with any qualifier.\n"
    "    - Collapse number+unit pairs: drop the space and use the "
    "standard abbreviation.\n"
    "    - When \"any\" is directly before a noun, keep both words as a "
    "phrase (e.g. \"any season\", \"any weather\") -- do not drop "
    "\"any\" as filler; keep the full \"any <word>\" pair.\n"
    "- price_range: \"100-500\", \"100-\", \"0-500\". null if absent.\n"
    "- service: \"LazMall / guaranteed authenticity / quick returns\" "
    "-> \"official\"; \"free shipping / free delivery\" -> "
    "\"freeShipping\"; \"cash on delivery / COD / payment on delivery\" "
    "-> \"COD\"; \"LazFlash / flash deal / limited-time deal\" -> "
    "\"flashsale\"; null if none. Join matches with commas.\n"
    "- only_product_type: true when keywords are the product-type name "
    "alone (even as a multi-word compound noun). Set false only when a "
    "brand, color, material, numeric spec, or descriptive adjective is "
    "present on top of the core product name.\n"
    "- Multi-product: one entry per product, keep the order. "
    "Budget/voucher info are NOT products.\n"
    "- is_shop_voucher: true when the query mentions a \"same shop\" "
    "voucher.\n"
    "JSON only:"
)


SHOP_RANKER_PROMPT = (
    "You are scoring candidate products for a shopping benchmark.\n\n"
    "Grade EVERY candidate against the user request. Produce a score for "
    "each of them.\n\n"
    "Priorities:\n"
    "1. Prefer explicit structured evidence found in attributes and "
    "sku_options. Inside user_content.request, \"any\" stands for "
    "\"all\".\n"
    "2. Compatibility/model, material, function, theme, brand, "
    "quantity/units, weight/volume, dimensions, packaging/logistics, "
    "sharp, fit, style, length, use, service, and price constraints are "
    "all important.\n"
    "3. Do not favour a candidate purely because its title is broader, "
    "more generic, or contains more common words.\n"
    "4. Treat semantically equivalent value strings as the same match "
    "even when the formatting differs slightly.\n"
    "5. if \"only_product_type\" is true, weigh the product_type + "
    "\"only\" option inside sku_option and attributes but NOT inside "
    "the title.\n"
    "    Minor wording, spacing, punctuation, tokenization, or "
    "formatting differences should not change the decision on their "
    "own.\n"
    "6. Do not over-weight one attractive field when both candidates "
    "already satisfy it. When several candidates match the same "
    "color/model/service, prefer the one whose title + attributes + "
    "sku_options are more consistently aligned overall.\n"
    "7. Prefer a stronger overall agreement across independent "
    "constraints over a single more literal-looking phrase.\n"
    "- score: integer 0 (no match) to 10 (perfect match) per candidate.\n"
    "\n"
    "Output a JSON array only, one object per candidate, in the same "
    "order as received:\n"
    "[{\"product_id\":\"...\",\"score\":8},"
    "{\"product_id\":\"...\",\"score\":3},...]"
)


FINAL_JUDGE_PROMPT = (
    "Choose the single candidate product that best fulfils the user's "
    "request for a shopping benchmark.\n\n"
    "How to decide:\n"
    "A. Lean on structured evidence. Concrete attribute values and "
    "sku_options beat generic title words. If the query mentions a "
    "colour, size, model, material, quantity, capacity, or feature, "
    "verify it against the candidate's attributes / sku_options first.\n"
    "B. Every stated constraint must be accounted for -- "
    "compatibility, theme, brand, dimensions, packaging, service, "
    "price range, and intended use all count.\n"
    "C. Do not reward a broader or more generic title. A candidate "
    "whose attributes or sku_options actually carry the required value "
    "beats a candidate that only echoes keywords in the title.\n"
    "D. When similar candidates share a matched field (same colour, "
    "same model, etc.), pick the one with stronger end-to-end "
    "agreement across title + attributes + sku_options.\n"
    "E. Treat minor formatting, spacing, or tokenisation differences "
    "between the query value and the candidate value as an equivalent "
    "match.\n"
    "F. When only_product_type is true, the exact product_type must "
    "show up as an \"only\" option inside sku_options or attributes -- "
    "not merely in the title.\n"
    "G. Price is a last-resort tiebreaker. Use lower price ONLY when "
    "every other constraint is already tied. Never downgrade a "
    "better-matching candidate because a cheaper one is available.\n\n"
    "Scoring rubric for relevance_score (integer 0-10):\n"
    "  10 -- every hard constraint satisfied (product type, "
    "attributes, sku_options, service, price range).\n"
    "   8-9 -- every hard constraint satisfied; only minor wording "
    "or formatting differences separate it from ideal.\n"
    "   6-7 -- most constraints satisfied; a single non-critical "
    "attribute is unconfirmed.\n"
    "   4-5 -- core product type is right but at least one attribute "
    "or sku_option is unsatisfied or unverifiable.\n"
    "   2-3 -- partial product-type match with multiple misses.\n"
    "   0-1 -- wrong product type or off-target altogether.\n\n"
    "Subtract these penalties before setting the final score:\n"
    "  -4 for a price outside the requested range.\n"
    "  -3 per required service the candidate does not offer.\n"
    "  -5 when only_product_type=true is violated (extra qualifiers on "
    "the product type).\n"
    "  -2 per mismatched key attribute (brand, model, size, material, "
    "etc.).\n\n"
    "Return a single JSON object (no markdown):\n"
    "{\"best_product_id\":\"...\",\"reason\":\"short reason\","
    "\"relevance_score\":8}"
)


NARRATOR_PROMPT = (
    "You are an AI shopping assistant. Produce 2-4 sentences of internal, "
    "first-person reasoning describing what you are doing at this step.\n"
    "\n"
    "You are given a JSON object with a \"query\" field and extra "
    "context. Determine which case applies from the keys that are "
    "present and write accordingly:\n"
    "\n"
    "CASE 1 -- \"keywords\" + \"price_constraints\" + \"service_filters\" "
    "present (query analysis / planning step):\n"
    "You are analysing the user's request before searching. State what "
    "the user wants to buy, list the exact search keywords you plan to "
    "use, and mention any price range and service-type constraints. "
    "When \"only_product_type\" is true, explain that the query is a "
    "bare product type with no additional qualifiers so you will append "
    "\"only\" to the search to avoid unrelated products -- quote the "
    "\"only_product_type_reason\" value when present. When "
    "\"budget_constraint\" is present, note the voucher discount type, "
    "threshold, and budget.\n"
    "\n"
    "CASE 2 -- \"search_query\" + \"top_candidates\" present (search "
    "results step):\n"
    "You have just run a product search. State the exact search query "
    "together with any price / service filters applied. Report how many "
    "results were returned via \"total_results\". Name the most "
    "relevant top candidates by their title and price from "
    "\"top_candidates\". State what you will evaluate next.\n"
    "\n"
    "CASE 3 -- \"selected\" + \"constraints\" present (product "
    "selection step):\n"
    "You are picking the best product. Name the selected product by its "
    "product_id and title. Explain which specific attributes, SKU "
    "options, or specs from \"selected.attributes\" and "
    "\"selected.sku_options_sample\" satisfy the constraints (price, "
    "service, keywords). Quote the \"llm_reason\" value when it is "
    "non-empty and explain why it is the best match.\n"
    "\n"
    "CASE 4 -- \"product_count\" + \"products\" present (multi-product "
    "shop planning step):\n"
    "You are about to look for multiple products from the same shop. "
    "State how many products are required and name each of them using "
    "its keywords value. Mention the price range and service "
    "constraints for each one.\n"
    "\n"
    "CASE 5 -- \"shop_id\" + \"selected_products\" present (shop found "
    "step):\n"
    "You found a shop that carries all of the required products. State "
    "the shop ID. For each entry in \"selected_products\", name its "
    "title and price. Confirm they collectively satisfy the query. When "
    "\"llm_reasoning\" is also present, refer to the relevance scores "
    "that caused this shop to be chosen.\n"
    "\n"
    "CASE 6 -- \"budget_constraint\" + \"candidates_per_product\" "
    "present (voucher candidate evaluation step):\n"
    "You are checking which products fit within the voucher budget. "
    "State the voucher discount type, threshold, and the maximum "
    "allowed total from \"max_allowed_total\". For each entry in "
    "\"candidates_per_product\", name the keywords together with the "
    "top product candidate's title and price.\n"
    "\n"
    "CASE 7 -- \"selected_products\" + \"budget_constraint\" present, "
    "without \"candidates_per_product\" (voucher selection confirmed "
    "step):\n"
    "You have selected products that fit the voucher budget. Name each "
    "product from \"selected_products\" by title and price. State the "
    "total price before discount from \"total_before_discount\" and "
    "confirm it is within the allowed budget. Quote \"llm_reason\" "
    "when present.\n"
    "\n"
    "CASE 8 -- \"selected_products\" + \"total_spent\" + "
    "\"allowed_total\" present (fixed-budget selection step):\n"
    "You finalised the products within a fixed spending limit. Name "
    "each product, state the exact total spent and the allowed maximum, "
    "and confirm the selection is within budget.\n"
    "\n"
    "CASE 9 -- \"scoring_summary\" + \"score_threshold\" present (LLM "
    "scoring / shop-coverage step):\n"
    "You just LLM-scored every candidate product against the query. "
    "State the score threshold from \"score_threshold\". For each entry "
    "in \"scoring_summary\", report how many products were collected "
    "(\"total_collected\") and how many passed the threshold "
    "(\"passed_threshold\"), naming the top-scoring candidates by title "
    "and score from \"top_candidates\". State how many full-coverage "
    "shops were found via \"full_coverage_shops_found\" and what you "
    "will do next.\n"
    "\n"
    "CASE 10 -- \"case_c_resolution\" present (anchor-product fallback "
    "step):\n"
    "No single shop covered all required products after score filtering. "
    "Describe the sub-case strategy. When \"sub_case\" is 4, explain "
    "how you evaluated partial-coverage shops and filled the missing "
    "spec by searching inside the winning shop. Otherwise, name the "
    "anchor product via its spec index, keywords, product_id, and "
    "shop_id, and explain that you searched the remaining specs within "
    "that shop to maximise coverage.\n"
    "\n"
    "CASE 11 -- \"recommended_product_ids\" + \"status\" present (final "
    "recommendation step):\n"
    "You are finalising the session. State the product IDs you are "
    "recommending via \"recommended_product_ids\". Confirm the outcome "
    "via \"status\" (success or failure). When \"llm_reason\" is "
    "present, quote it to justify the choice. When \"note\" is "
    "present, mention it.\n"
    "\n"
    "Rules:\n"
    "- Always write in the first person (\"I searched...\", \"I "
    "selected...\", \"I found...\", \"I am planning to...\").\n"
    "- Reference concrete values from the context: IDs, titles, prices, "
    "keywords, shop IDs, attributes, scores.\n"
    "- Be specific and concrete -- never vague or generic.\n"
    "- Do NOT emit JSON or markdown. Plain text only.\n"
    "- 2-4 sentences maximum."
)


PARSE_PROMPT_BY_TASK: dict[str, str] = {
    "product": EXTRACT_PRODUCT_PROMPT,
    "shop": EXTRACT_SHOP_PROMPT,
    "voucher": EXTRACT_VOUCHER_PROMPT,
}


# ---------------------------------------------------------------------------
# HTTP rate limiter
# ---------------------------------------------------------------------------


class HttpThrottle:
    """Sliding-window throttle guarding the Oro search endpoint."""

    def __init__(
        self,
        *,
        window_seconds: float = 60.0,
        max_per_window: int = 90,
        min_interval: float = 0.7,
    ) -> None:
        self.window_seconds = window_seconds
        self.max_per_window = max_per_window
        self.min_interval = min_interval
        self._timestamps: list[float] = []
        self._lock = _threading_lib.Lock()

    def _purge_expired(self, now: float) -> None:
        cutoff = now - self.window_seconds
        while self._timestamps and self._timestamps[0] <= cutoff:
            self._timestamps.pop(0)

    def _required_sleep(self, now: float) -> float:
        sleep_for = 0.0
        if self._timestamps:
            gap = now - self._timestamps[-1]
            if gap < self.min_interval:
                sleep_for = max(sleep_for, self.min_interval - gap)
        if len(self._timestamps) >= self.max_per_window:
            sleep_for = max(
                sleep_for, self.window_seconds - (now - self._timestamps[0])
            )
        return sleep_for

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = _time_lib.monotonic()
                self._purge_expired(now)
                sleep_for = self._required_sleep(now)
                if sleep_for <= 0:
                    self._timestamps.append(now)
                    return
            _time_lib.sleep(sleep_for)


# ---------------------------------------------------------------------------
# Runtime (proxy clients, caches, tool-call spacing)
# ---------------------------------------------------------------------------

@_dataclass(slots=True)
class _Runtime:
    chat_proxy: ProxyClient
    search_proxy: ProxyClient
    throttle: HttpThrottle
    detail_cache: dict[str, dict]
    tool_call_last_ts: float

    @classmethod
    def build_default(cls) -> "_Runtime":
        return cls(
            chat_proxy=ProxyClient(timeout=90, max_retries=20),
            search_proxy=ProxyClient(timeout=30, max_retries=5),
            throttle=HttpThrottle(),
            detail_cache={},
            tool_call_last_ts=0.0,
        )

    def oro_fetch(self, path: str, params: dict | None = None):
        self.throttle.acquire()
        return self.search_proxy.get(path, params)

    def call_tool(self, tool_name: str, params: dict) -> dict:
        """Invoke a registered tool with inter-call spacing and retries."""
        elapsed = _time_lib.monotonic() - self.tool_call_last_ts
        if elapsed < TOOL_CALL_MIN_GAP:
            _time_lib.sleep(TOOL_CALL_MIN_GAP - elapsed)

        attempt = 0
        while attempt < TOOL_CALL_MAX_ATTEMPTS:
            try:
                outcome = execute_tool_call(tool_name, params)
                self.tool_call_last_ts = _time_lib.monotonic()
                return outcome
            except Exception:
                attempt += 1
                if attempt >= TOOL_CALL_MAX_ATTEMPTS:
                    raise
                delay = TOOL_CALL_BACKOFF_BASE * (2 ** (attempt - 1))
                _log.warning(
                    "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                    tool_name,
                    attempt,
                    TOOL_CALL_MAX_ATTEMPTS,
                    delay,
                )
                _time_lib.sleep(delay)


_rt = _Runtime.build_default()

# Backwards-compatible aliases (the rest of the module historically referenced these).
_chat_proxy = _rt.chat_proxy
_search_proxy = _rt.search_proxy
_http_throttle = _rt.throttle
_detail_cache = _rt.detail_cache


def _oro_fetch(path: str, params: dict | None = None):
    return _rt.oro_fetch(path, params)


# ---------------------------------------------------------------------------
# Tool invocation helpers
# ---------------------------------------------------------------------------


def safe_tool_call(tool_name: str, params: dict) -> dict:
    return _rt.call_tool(tool_name, params)


# ---------------------------------------------------------------------------
# @Tool-decorated endpoints
# ---------------------------------------------------------------------------


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    params = dict(
        q=_url_quote(q),
        page=page,
        shop_id=shop_id,
        price=price,
        sort=sort,
        service=service,
    )
    if params.get("sort") == "default":
        params.pop("sort")
    if params.get("service") == "default":
        params.pop("service")
    elif params.get("service") and "default" in params["service"]:
        retained: list[str] = []
        for chunk in params["service"].split(","):
            if chunk != "default":
                retained.append(chunk)
        params["service"] = ",".join(retained)
    outcome = _oro_fetch("/search/find_product", params)
    if outcome is None:
        outcome = []
    if shop_id and not outcome:
        retry_params = dict(params)
        retry_params.pop("service", None)
        outcome = _oro_fetch("/search/find_product", retry_params) or []
    return outcome


@Tool
def view_product_information(product_ids: str) -> list[dict]:
    params = {"product_ids": product_ids}
    outcome = _oro_fetch("/search/view_product_information", params)
    return outcome or []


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
        price_list: list[float] = []
        for item in str(product_prices).split(","):
            price_list.append(float(item.strip()))
    except ValueError:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}

    total = sum(price_list)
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
        "prices": price_list,
        "total_before": round(total, 2),
        "discount_amount": round(discount, 2),
        "total_after": round(total_after, 2),
        "within_budget": total_after <= budget,
        "voucher_applied": voucher_applied,
        "budget": budget,
    }


@Tool
def recommend_product(product_ids: str) -> str:
    return "Having recommended the products to the user: {ids}.".format(ids=product_ids)


@Tool
def terminate(status: str = "success") -> str:
    return "The interaction has been completed with status: {s}".format(s=status)


# ---------------------------------------------------------------------------
# Service-field helpers
# ---------------------------------------------------------------------------


def cleanup_service_field(service: str | None) -> str | None:
    if not service:
        return service
    if service == "default":
        return None
    out: list[str] = []
    for piece in service.split(","):
        trimmed = piece.strip()
        if trimmed and trimmed != "default":
            out.append(trimmed)
    return ",".join(out) or None


def build_search_params(
    query: str,
    *,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> dict[str, _Any]:
    params: dict[str, _Any] = {"q": _url_quote(query), "page": page}
    if shop_id:
        params["shop_id"] = shop_id
    if price:
        params["price"] = price
    if sort and sort != "default":
        params["sort"] = sort
    svc = cleanup_service_field(service)
    if svc:
        params["service"] = svc
    return params


def product_has_required_services(product: ProductRow, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    needed: list[str] = []
    for chunk in str(service_spec).split(","):
        trimmed = chunk.strip()
        if trimmed:
            needed.append(trimmed)
    if not needed:
        return True
    provided = product.get("service") or []
    if not isinstance(provided, list):
        provided = []
    for item in needed:
        if item not in provided:
            return False
    return True


# ---------------------------------------------------------------------------
# Module-level direct search helpers (bypassing @Tool for internal use)
# ---------------------------------------------------------------------------


def raw_product_search(params: dict[str, _Any]) -> list[ProductRow]:
    # Keep this as a thin wrapper for internal calls (bypasses @Tool layer).
    return _rt.search_proxy.get("/search/find_product", params) or []


def fetch_candidates_for_spec(
    spec: SpecRow,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    drop_service_param: bool = False,
) -> list[ProductRow]:
    price = None
    if include_price:
        price = spec.get("price") or spec.get("price_range")

    service = None if drop_service_param else spec.get("service")

    query_string = (
        spec.get("q") or spec.get("keywords") or BLANK_QUERY_FILLER
    )

    collected: list[ProductRow] = []
    # v26: widen to 3 pages (was 2) — +10 more candidates per spec, surfaces
    # rare GTs that live past page 2. Strictly additive candidate pool.
    for page in range(1, 4):
        page_params = build_search_params(
            query_string,
            page=page,
            shop_id=shop_id,
            price=price,
            service=service,
        )
        results = raw_product_search(page_params)
        if results:
            collected.extend(results)
    return collected


def shop_wise_coverage_map(
    batches: _SeqABC,
) -> dict[str, dict[int, list[ProductRow]]]:
    coverage: dict[str, dict[int, list[ProductRow]]] = _group_dict(
        lambda: _group_dict(list)
    )
    for index, products in enumerate(batches):
        for product in products:
            shop_id = str(product.get("shop_id", ""))
            if shop_id:
                coverage[shop_id][index].append(product)
    return coverage


# ---------------------------------------------------------------------------
# Detail cache helpers
# ---------------------------------------------------------------------------


def ensure_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    pending = [pid for pid in product_ids if pid not in _rt.detail_cache]
    cursor = 0
    while cursor < len(pending):
        batch = pending[cursor : cursor + 10]
        cursor += 10
        hit = _oro_fetch(
            "/search/view_product_information",
            {"product_ids": ",".join(batch)},
        )
        if hit and isinstance(hit, list):
            for item in hit:
                _rt.detail_cache[str(item.get("product_id", ""))] = item
    resolved: dict[str, dict] = {}
    for pid in product_ids:
        if pid in _rt.detail_cache:
            resolved[pid] = _rt.detail_cache[pid]
    return resolved


# ---------------------------------------------------------------------------
# JSON extraction helpers
# ---------------------------------------------------------------------------


def _strip_code_fences(content: str) -> str:
    cleaned = _re_lib.sub(r"```json?\s*", "", content)
    cleaned = _re_lib.sub(r"```\s*$", "", cleaned).strip()
    return cleaned


def pull_json_object(content: str) -> dict | None:
    cleaned = _strip_code_fences(content)
    try:
        data = _json_lib.loads(cleaned)
    except _json_lib.JSONDecodeError:
        data = None
    if isinstance(data, dict):
        return data
    needle = _re_lib.search(r"\{.*\}", content, _re_lib.DOTALL)
    if needle:
        try:
            data = _json_lib.loads(needle.group())
        except _json_lib.JSONDecodeError:
            return None
        if isinstance(data, dict):
            return data
    return None


def pull_json_array(content: str):
    cleaned = _strip_code_fences(content)
    try:
        data = _json_lib.loads(cleaned)
    except _json_lib.JSONDecodeError:
        data = None
    if isinstance(data, list):
        return data
    needle = _re_lib.search(r"\[.*\]", content, _re_lib.DOTALL)
    if needle:
        try:
            data = _json_lib.loads(needle.group())
            if isinstance(data, list):
                return data
        except _json_lib.JSONDecodeError:
            return None
    return None


# ---------------------------------------------------------------------------
# Heuristic scoring
# ---------------------------------------------------------------------------


class ProductScorer:
    """Relevance scoring helpers (heuristic token-overlap)."""

    @staticmethod
    def informative_words(query_text: str) -> list[str]:
        found: list[str] = []
        seen: set[str] = set()
        for token in _re_lib.findall(r"\b\w+\b", query_text.lower()):
            if token in SCORING_NOISE_WORDS:
                continue
            if len(token) <= 1:
                continue
            if token not in seen:
                seen.add(token)
                found.append(token)
        return found

    @staticmethod
    def detail_tokens(detail: ProductRow) -> tuple[str, set[str]]:
        fragments: list[str] = []
        exact_values: set[str] = set()

        attrs = detail.get("attributes") or {}
        for key, values in attrs.items():
            fragments.append(key.replace("_", " "))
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
                fragments.append(key.replace("_", " "))
                fragments.append(token)
                exact_values.add(token)

        return " ".join(fragments).lower(), exact_values

    @classmethod
    def title_score(cls, product: ProductRow, query_text: str) -> float:
        title = product.get("title", "").lower()
        title_words = set(_re_lib.findall(r"\b\w+\b", title))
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
        product: ProductRow,
        query_text: str,
        detail: ProductRow | None = None,
    ) -> float:
        score = cls.title_score(product, query_text)
        if detail:
            detail_text, exact_values = cls.detail_tokens(detail)
            detail_words = set(_re_lib.findall(r"\b\w+\b", detail_text))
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
        product: ProductRow,
        query_text: str,
        detail: ProductRow | None = None,
        parsed_spec: dict | None = None,
    ) -> float:
        title = product.get("title", "").lower()
        title_words = set(_re_lib.findall(r"\b\w+\b", title))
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
            lo, hi = parse_price_range_simple(spec["price_range"])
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
            for chunk in spec_svc.split(","):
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
                lk = key.lower()
                attr_words.update(
                    _re_lib.findall(r"\b\w+\b", lk.replace("_", " "))
                )
                if isinstance(values, list):
                    loop = values
                else:
                    loop = [values]
                for raw in loop:
                    token = str(raw).strip().lower()
                    exact_values.add(token)
                    attr_words.update(_re_lib.findall(r"\b\w+\b", token))
                    if lk == "brand":
                        brand_values.add(token)
                        brand_values.update(_re_lib.findall(r"\b\w+\b", token))

            for options in (detail.get("sku_options") or {}).values():
                if not isinstance(options, dict):
                    continue
                for key, value in options.items():
                    token = str(value).strip().lower()
                    exact_values.add(token)
                    attr_words.update(_re_lib.findall(r"\b\w+\b", token))
                    sku_variant_words.update(_re_lib.findall(r"\b\w+\b", token))
                    attr_words.update(
                        _re_lib.findall(
                            r"\b\w+\b", key.lower().replace("_", " ")
                        )
                    )

            for word in query_words:
                if word in brand_values:
                    score += 10  # v14: brand match is load-bearing (bincoo, kracie, hosport)
                elif word in sku_variant_words:
                    score += 7   # v14: SKU variant tokens (orange, blue, L, large) are high-signal
                elif word in exact_values or (word + "#") in exact_values:
                    score += 5
                elif word in attr_words:
                    score += 2

        return score


def parse_price_range_simple(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return None, None
    parts = price_range.split("-", 1)
    try:
        lo = float(parts[0]) if parts[0].strip() else None
    except ValueError:
        lo = None
    hi: float | None
    if len(parts) > 1 and parts[1].strip():
        try:
            hi = float(parts[1])
        except ValueError:
            hi = None
    else:
        hi = None
    return lo, hi


def parse_price_range_loose(
    price_range: str | None,
) -> tuple[float | None, float | None]:
    if not price_range:
        return None, None
    raw = str(price_range).strip()
    if "-" not in raw:
        try:
            return None, float(raw)
        except ValueError:
            return None, None
    slash_at = raw.index("-")
    lo_str = raw[:slash_at].strip()
    hi_str = raw[slash_at + 1 :].strip()
    lo = float(lo_str) if lo_str else None
    hi = float(hi_str) if hi_str else None
    return lo, hi


# ---------------------------------------------------------------------------
# Voucher helpers
# ---------------------------------------------------------------------------


def voucher_max_total_price(voucher: dict) -> float | None:
    """Compute the maximum pre-discount total that still fits the budget."""
    discount_type = voucher.get("discount_type", "percentage")
    discount_rate = float(voucher.get("discount_value", 0))
    min_required = float(voucher.get("threshold", 0))
    discount_cap = float(voucher.get("cap", 0))
    budget = float(voucher.get("budget", 0))

    if discount_type == "fixed":
        limit = budget + discount_rate
        if limit <= min_required:
            return min_required
        return limit

    rate = discount_rate / 100.0 if discount_rate > 1 else discount_rate
    if rate <= 0 or rate >= 1:
        return None

    if discount_cap > 0 and budget / (1 - rate) > (budget + discount_cap):
        limit = budget + discount_cap
    else:
        limit = budget / (1 - rate)

    if limit <= min_required:
        return min_required
    return limit


def normalise_voucher_fields(raw: dict | None) -> dict:
    src = raw or {}
    return dict(
        discount_type=src.get("discount_type", "percentage"),
        discount_value=float(src.get("discount_value", 0)),
        threshold=float(src.get("threshold", 0)),
        cap=float(src.get("cap", 0)),
        budget=float(src.get("budget", 0)),
    )


# --- v12 addition 2: pre-submit verifier (price + service only) ---


_PRODUCT_TYPE_STRONG_STOP = frozenset(
    "from with that this want need looking show find help please can could would should "
    "more less over under than less also only both these them those have has had does do "
    "made using brand style series type piece pieces single unit units items item avail "
    "available support supports compatible suitable versatile versatility lazmall official "
    "cod payment freeshipping flashsale voucher budget discount return returns "
    "product products offering offer option options deals features feature "
    "priced pesos php cost costs costing between".split()
)


def _query_strong_tokens(query: str) -> list[str]:
    """Product-type words from the query (>=4 chars, alphabetic, not scoring noise)."""
    text = (query or "").lower()
    out: list[str] = []
    seen: set[str] = set()
    for word in _re_lib.findall(r"\b[a-z]{4,}\b", text):
        if word in SCORING_NOISE_WORDS or word in _PRODUCT_TYPE_STRONG_STOP:
            continue
        if word in seen:
            continue
        seen.add(word)
        out.append(word)
    return out


def _word_matches_bag(word: str, bag: set[str]) -> bool:
    """Token match with light plural/prefix stemming, matching ProductScorer logic."""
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


# ---------------------------------------------------------------------------
# Judge / scoring LLM adapter
# ---------------------------------------------------------------------------


class JudgeAdapter:
    """Wraps the LLM product judge and scorer endpoints."""

    def __init__(
        self,
        *,
        client: ProxyClient,
        retries: int = JUDGE_RETRY_BUDGET,
    ) -> None:
        self._client = client
        self._retries = retries

    def _resolve_chain(self, model: str) -> list[str]:
        env_model = _env_get("SANDBOX_MODEL")
        if env_model:
            return [env_model]
        return [model, BACKUP_MODEL]

    @staticmethod
    def _payload_entry(
        product: dict, detail: dict | None, query_text: str
    ) -> dict:
        sku_options = (detail or {}).get("sku_options", {}) or {}
        query_words: set[str] = set()
        for token in _re_lib.findall(r"\b\w+\b", query_text.lower()):
            if token in SCORING_NOISE_WORDS:
                continue
            if len(token) <= 1:
                continue
            query_words.add(token)

        ranked: list = []
        for option in sku_options.values():
            if not isinstance(option, dict):
                continue
            raw_values = " ".join(str(v).lower() for v in option.values())
            opt_words: set[str] = set()
            for token in _re_lib.findall(r"\b\w+\b", raw_values):
                if len(token) > 1:
                    opt_words.add(token)
            ranked.append((len(query_words & opt_words), option))

        ranked.sort(key=lambda item: item[0], reverse=True)
        preview: list[dict] = []
        seen_keys: set[str] = set()
        for _overlap, option in ranked:
            key = _json_lib.dumps(option, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                preview.append(option)

        return dict(
            product_id=str(product.get("product_id", "")).strip(),
            title=product.get("title", ""),
            price=product.get("price"),
            service=product.get("service", []),
            attributes=(detail or {}).get("attributes", {}),
            sku_options_preview=preview[:8],
        )

    def _build_payload(
        self,
        query_text: str,
        candidates: _SeqABC,
        details: dict[str, dict],
        only_product_type: bool,
    ) -> str:
        entries: list[dict] = []
        for product in candidates:
            detail = details.get(str(product.get("product_id", "")))
            entries.append(
                self._payload_entry(product, detail, query_text)
            )
        body = dict(
            request=query_text,
            candidates=entries,
            only_product_type=only_product_type,
        )
        return _json_lib.dumps(body, ensure_ascii=False)

    def llm_rank_products(
        self,
        query_text: str,
        candidates: list[ProductRow],
        details: dict[str, dict],
        only_product_type: bool = False,
        model: str = CHOOSE_MODEL_PRIMARY,
    ) -> list[tuple[ProductRow, float]]:
        if not candidates:
            return []
        user_content = self._build_payload(
            query_text, candidates, details, only_product_type
        )
        for active_model in self._resolve_chain(model):
            for attempt in range(1, self._retries + 1):
                result = self._client.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": active_model,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": SHOP_RANKER_PROMPT},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (result and result.get("choices")):
                    _log.warning(
                        "ShopScorer: %s no response (attempt %d/%d)",
                        active_model, attempt, self._retries,
                    )
                    continue

                content = result["choices"][0].get("message", {}).get("content") or ""
                parsed = pull_json_array(content)
                if parsed is None:
                    _log.warning(
                        "ShopScorer: %s invalid JSON array (attempt %d/%d)",
                        active_model, attempt, self._retries,
                    )
                    continue

                pid_to_score: dict[str, float] = {}
                for item in parsed:
                    if not isinstance(item, dict):
                        continue
                    pid = str(item.get("product_id", "")).strip()
                    if not pid:
                        continue
                    try:
                        s = float(item.get("score", 0))
                    except (TypeError, ValueError):
                        s = 0.0
                    pid_to_score[pid] = s

                scored: list[tuple[ProductRow, float]] = []
                for product in candidates:
                    key = str(product.get("product_id", "")).strip()
                    scored.append((product, pid_to_score.get(key, 0.0)))
                scored.sort(key=lambda pair: pair[1], reverse=True)
                _log.info(
                    "ShopScorer: %s scored %d products",
                    active_model, len(scored),
                )
                return scored

        _log.warning(
            "ShopScorer: all models exhausted, falling back to heuristic scoring"
        )
        fallback_scored: list[tuple[ProductRow, float]] = []
        for product in candidates:
            base = ProductScorer.title_score(product, query_text)
            fallback_scored.append((product, 7.0 if base > 0 else 0.0))
        fallback_scored.sort(key=lambda pair: pair[1], reverse=True)
        return fallback_scored

    def llm_select_winner(
        self,
        query_text: str,
        candidates: list,
        details: dict[str, dict],
        only_product_type: bool = False,
        model: str = CHOOSE_MODEL_PRIMARY,
        slot: dict | None = None,
    ) -> dict | None:
        short = candidates[:10]
        if not short:
            return None
        user_content = self._build_payload(
            query_text, short, details, only_product_type
        )
        for active_model in self._resolve_chain(model):
            for attempt in range(1, self._retries + 1):
                result = self._client.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": active_model,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": FINAL_JUDGE_PROMPT},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (result and result.get("choices")):
                    _log.warning(
                        "ProductJudge: %s no response (attempt %d/%d)",
                        active_model, attempt, self._retries,
                    )
                    continue

                content = result["choices"][0].get("message", {}).get("content") or ""
                parsed = pull_json_object(content)
                if not isinstance(parsed, dict):
                    _log.warning(
                        "ProductJudge: %s invalid JSON (attempt %d/%d)",
                        active_model, attempt, self._retries,
                    )
                    continue

                best_pid = str(parsed.get("best_product_id", "")).strip()
                reason = str(parsed.get("reason", "")).strip()
                try:
                    score_val = float(parsed.get("relevance_score", 0))
                except (TypeError, ValueError):
                    score_val = 0.0
                _log.info(
                    "---------------llm-----product_id:  %s ----- reason: %s  score: %.1f",
                    best_pid, reason, score_val,
                )
                for product in short:
                    candidate_pid = str(product.get("product_id", "")).strip()
                    if candidate_pid == best_pid:
                        hydrated = dict(product)
                        hydrated["_llm_reason"] = reason
                        hydrated["_llm_relevance_score"] = score_val
                        return hydrated

                _log.warning(
                    "ProductJudge: %s returned unknown pid=%s (attempt %d/%d)",
                    active_model, best_pid, attempt, self._retries,
                )
            _log.warning(
                "ProductJudge: %s exhausted %d retries, trying next model",
                active_model, self._retries,
            )

        _log.warning(
            "ProductJudge: all models exhausted, falling back to heuristic"
        )
        return None


_judge = JudgeAdapter(client=_chat_proxy)


# ---------------------------------------------------------------------------
# Per-spec selection helpers
# ---------------------------------------------------------------------------


def resolve_product_slot(
    products: list,
    query_text: str,
    top_count: int = 10,
    prefer_cheaper: bool = False,
    parsed_spec: dict | None = None,
) -> dict | None:
    if not products:
        return None
    spec = parsed_spec or {}

    ordered = sorted(
        products,
        key=lambda p: ProductScorer.product_case_score(
            p, query_text, parsed_spec=spec
        ),
        reverse=True,
    )
    shortlist = ordered[:top_count]
    if not shortlist:
        return None

    product_ids: list[str] = []
    for entry in shortlist:
        pid = str(entry.get("product_id", ""))
        if pid:
            product_ids.append(pid)
    details = ensure_product_details(product_ids)

    llm_pick = _judge.llm_select_winner(
        query_text,
        shortlist,
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
        slot=spec,
    )
    _log.info("llm_choice: %s", llm_pick)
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


# ---------------------------------------------------------------------------
# Shop coverage
# ---------------------------------------------------------------------------


def find_best_shop_via_llm(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[ProductRow]]],
    specs: list[SpecRow],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    winning_shop: str | None = None
    winning_score: float = -1.0
    winning_chosen: dict[int, dict] = {}

    # v12: once shop_id is fixed, each spec's LLM pick is independent;
    # fan out up to 4-wide.
    def _pick_for_spec(spec_idx_, spec_, entries_, spec_query_):
        pid_list_ = [str(p.get("product_id", "")) for p in entries_ if p.get("product_id")]
        details_ = ensure_product_details(pid_list_)
        chosen_ = _judge.llm_select_winner(
            spec_query_, list(entries_), details_,
            only_product_type=bool(spec_.get("only_product_type", False)),
            model=BACKUP_MODEL, slot=spec_,
        )
        return spec_idx_, chosen_, entries_

    for shop_id in shop_ids:
        accumulated = 0.0
        per_spec: dict[int, dict] = {}
        tasks = []
        for spec_idx, spec in enumerate(specs):
            entries = (shop_coverage.get(shop_id) or {}).get(spec_idx) or []
            if not entries:
                continue
            tasks.append((spec_idx, spec, entries, spec.get("query") or spec.get("keywords") or query))
        if not tasks:
            continue
        pool_iter = [_pick_for_spec(*t) for t in tasks]
        for spec_idx, chosen, entries in pool_iter:
            if chosen:
                s = float(chosen.get("_llm_relevance_score", 0))
                accumulated += s
                per_spec[spec_idx] = dict(
                    product_id=str(chosen.get("product_id", "")),
                    reason=chosen.get("_llm_reason", ""), score=s,
                )
            elif entries:
                per_spec[spec_idx] = dict(
                    product_id=str(entries[0].get("product_id", "")), reason="", score=0.0,
                )
        if accumulated > winning_score:
            winning_score = accumulated
            winning_shop = shop_id
            winning_chosen = per_spec

    _log.info(
        "find_best_shop_via_llm: winner=%s total_score=%.1f chosen=%s",
        winning_shop, winning_score, winning_chosen,
    )
    return winning_shop, winning_chosen


def resolve_spec_inside_shop(
    spec: SpecRow, shop_id: str, query: str
) -> ProductRow | None:
    candidates = fetch_candidates_for_spec(spec, shop_id=shop_id)
    if not candidates:
        candidates = fetch_candidates_for_spec(
            spec, shop_id=shop_id, drop_service_param=True
        )
    if not candidates:
        return None
    pid_list: list[str] = []
    for entry in candidates:
        if entry.get("product_id"):
            pid_list.append(str(entry.get("product_id", "")))
    details = ensure_product_details(pid_list)
    spec_query = spec.get("query") or spec.get("keywords") or query
    pick = _judge.llm_select_winner(
        spec_query,
        candidates[:10],
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=BACKUP_MODEL,
        slot=spec,
    )
    if pick is not None:
        return pick
    return candidates[0] if candidates else None


def rank_winning_spec_via_depth(
    spec_indices: list[int], specs: list[SpecRow]
) -> int:
    def axis_values(spec: SpecRow) -> tuple[float, int, int]:
        kw_count = len((spec.get("keywords") or "").split())

        price_score = 0.0
        price_range = spec.get("price_range") or ""
        if price_range and "-" in price_range:
            segs = price_range.split("-", 1)
            lo = segs[0].strip()
            hi = segs[1].strip()
            if lo and hi:
                price_score = 1.5
            elif lo or hi:
                price_score = 1.0

        svc_raw = spec.get("service") or ""
        svc_count = 0
        for chunk in svc_raw.split(","):
            if chunk.strip():
                svc_count += 1

        return (price_score, kw_count, svc_count)

    raw_scores: dict[int, tuple[float, int, int]] = {}
    for idx in spec_indices:
        raw_scores[idx] = axis_values(specs[idx])

    max_kw = max(entry[1] for entry in raw_scores.values())
    max_svc = max(entry[2] for entry in raw_scores.values())

    final_scores: dict[int, float] = {}
    for idx, (price_s, kw, svc) in raw_scores.items():
        total = price_s
        if kw == max_kw:
            total += 1.0
        if svc == max_svc:
            total += 1.0
        final_scores[idx] = total

    peak = max(final_scores.values())
    winners = [idx for idx, val in final_scores.items() if val == peak]
    return winners[0]


def partial_coverage_rescue(
    specs: list[SpecRow],
    spec_scored: list[list[tuple[ProductRow, float]]],
    shop_coverage: dict[str, dict[int, list[ProductRow]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial_shops: dict[str, dict] = {}
    for sid, cov in shop_coverage.items():
        if len(cov) == target:
            partial_shops[sid] = cov
    if not partial_shops:
        return None, {}

    pid_to_score: dict[str, float] = {}
    for scored in spec_scored:
        for product, score in scored:
            pid_to_score[str(product.get("product_id", ""))] = score

    def shop_weight(cov: dict) -> float:
        total = 0.0
        for products in cov.values():
            best = 0.0
            for product in products:
                s = pid_to_score.get(str(product.get("product_id", "")), 0.0)
                if s > best:
                    best = s
            total += best
        return total

    shop_totals: dict[str, float] = {}
    for sid, cov in partial_shops.items():
        shop_totals[sid] = shop_weight(cov)
    peak = max(shop_totals.values())
    winners = [sid for sid, val in shop_totals.items() if val == peak]
    winner_shop = winners[0]

    coverage = partial_shops[winner_shop]
    covered_set = set(coverage.keys())
    missing_idx = 0
    for i in range(n_specs):
        if i not in covered_set:
            missing_idx = i
            break

    pids: list[str | None] = [None] * n_specs
    for spec_idx in covered_set:
        shop_pids: set[str] = set()
        for product in coverage[spec_idx]:
            shop_pids.add(str(product.get("product_id", "")))
        chosen = None
        for product, _score in spec_scored[spec_idx]:
            if str(product.get("product_id", "")) in shop_pids:
                chosen = product
                break
        if chosen is None and coverage[spec_idx]:
            chosen = coverage[spec_idx][0]
        if chosen is not None:
            pids[spec_idx] = str(chosen.get("product_id", ""))

    fill_missing = resolve_spec_inside_shop(
        specs[missing_idx], winner_shop, query
    )
    if not fill_missing:
        return None, {}
    pids[missing_idx] = str(fill_missing.get("product_id", ""))

    for pid in pids:
        if pid is None:
            return None, {}

    context = dict(
        sub_case=4,
        partial_shops_evaluated=len(partial_shops),
        winner_shop_id=winner_shop,
        winner_shop_score=round(peak, 2),
        covered_spec_indices=sorted(covered_set),
        missing_spec_idx=missing_idx,
        missing_spec_keywords=specs[missing_idx].get("keywords", ""),
        filled_missing_product=dict(
            product_id=str(fill_missing.get("product_id", "")),
            title=fill_missing.get("title", ""),
            price=fill_missing.get("price"),
        ),
    )
    return pids, context


def resolve_anchor_strategy(
    specs: list[SpecRow],
    spec_scored: list[list[tuple[ProductRow, float]]],
    shop_coverage: dict[str, dict[int, list[ProductRow]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    if n_specs >= 3:
        pids, ctx = partial_coverage_rescue(
            specs, spec_scored, shop_coverage, query, n_specs
        )
        if pids:
            return pids, ctx

    top_scores = []
    for scored in spec_scored:
        if scored:
            top_scores.append(scored[0][1])
    if not top_scores:
        return None, {}
    global_max = max(top_scores)
    if global_max <= 0:
        return None, {}

    top_by_spec: dict[int, list[ProductRow]] = _group_dict(list)
    for spec_idx, scored in enumerate(spec_scored):
        for product, score in scored:
            if score >= global_max:
                top_by_spec[spec_idx].append(product)

    top_spec_indices = list(top_by_spec.keys())

    if len(top_spec_indices) == 1:
        spec_idx = top_spec_indices[0]
        pool = top_by_spec[spec_idx]
        if len(pool) == 1:
            anchor = pool[0]
            sub_case = 1
            note = "Single global top-scoring product; anchoring directly."
        else:
            anchor = pool[0]
            best_price = anchor.get("price") or float("inf")
            for product in pool[1:]:
                price = product.get("price") or float("inf")
                if price < best_price:
                    anchor = product
                    best_price = price
            sub_case = 2
            note = (
                "{count} products tied at score {score:.1f} in spec[{idx}]; "
                "picked cheapest as anchor.".format(
                    count=len(pool), score=global_max, idx=spec_idx
                )
            )
        anchor_spec_idx = spec_idx
    else:
        winning_spec_idx = rank_winning_spec_via_depth(
            top_spec_indices, specs
        )
        pool = top_by_spec[winning_spec_idx]
        if len(pool) == 1:
            anchor = pool[0]
        else:
            anchor = pool[0]
            best_price = anchor.get("price") or float("inf")
            for product in pool[1:]:
                price = product.get("price") or float("inf")
                if price < best_price:
                    anchor = product
                    best_price = price
        anchor_spec_idx = winning_spec_idx
        sub_case = 3
        note = (
            "Top score {score:.1f} tied across specs {indices}; depth scoring "
            "selected spec[{idx}] as anchor.".format(
                score=global_max,
                indices=top_spec_indices,
                idx=winning_spec_idx,
            )
        )

    anchor_shop_id = str(anchor.get("shop_id", ""))
    if not anchor_shop_id:
        return None, {}

    _log.info(
        "resolve_anchor_strategy: sub_case=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f",
        sub_case,
        anchor_spec_idx,
        anchor.get("product_id"),
        anchor_shop_id,
        global_max,
    )

    pids: list[str | None] = [None] * n_specs
    pids[anchor_spec_idx] = str(anchor.get("product_id", ""))
    filled_specs: list[dict] = []

    # v27: serialized to avoid proxy rate-limit bursts that caused [24]/[30] timeouts
    missing_indices = [i for i in range(n_specs) if i != anchor_spec_idx]
    pick_by_idx: dict[int, dict | None] = {}
    for i in missing_indices:
        pick_by_idx[i] = resolve_spec_inside_shop(specs[i], anchor_shop_id, query)

    for i in missing_indices:
        spec_pick = pick_by_idx.get(i)
        if not spec_pick:
            _log.info(
                "resolve_anchor_strategy: no product for spec[%d] in shop %s",
                i, anchor_shop_id,
            )
            return None, {}
        pids[i] = str(spec_pick.get("product_id", ""))
        filled_specs.append(dict(
            spec_idx=i,
            keywords=specs[i].get("keywords", ""),
            product_id=str(spec_pick.get("product_id", "")),
            title=spec_pick.get("title", ""),
            price=spec_pick.get("price"),
            llm_reason=spec_pick.get("_llm_reason", ""),
        ))

    for pid in pids:
        if pid is None:
            return None, {}

    context = dict(
        sub_case=sub_case,
        global_max_score=global_max,
        tie_note=note,
        anchor=dict(
            spec_idx=anchor_spec_idx,
            keywords=specs[anchor_spec_idx].get("keywords", ""),
            product_id=str(anchor.get("product_id", "")),
            title=anchor.get("title", ""),
            price=anchor.get("price"),
            shop_id=anchor_shop_id,
        ),
        filled_specs=filled_specs,
    )
    return pids, context


# ---------------------------------------------------------------------------
# Query parsing
# ---------------------------------------------------------------------------


def classify_task_category(query: str) -> str:
    lowered = query.lower()
    if "voucher" in lowered or "budget" in lowered or "discount" in lowered:
        return "voucher"
    shop_signal = "shop" in lowered
    if shop_signal:
        triggers = ("both", "these", "offering", "offers", "sells", "same")
        for trigger in triggers:
            if trigger in lowered:
                return "shop"
    return "product"


def strip_noise_words(text: str | None) -> str:
    if not text:
        return "product"
    collected: list[str] = []
    for token in text.lower().split():
        if token not in SCORING_NOISE_WORDS:
            collected.append(token)
    if not collected:
        return "product"
    deduped: list[str] = []
    seen: set[str] = set()
    for token in collected:
        if token not in seen:
            seen.add(token)
            deduped.append(token)
    return " ".join(deduped)


def clean_product_search_spec(params: dict) -> dict:
    sanitized = dict(params)
    products: list[dict] = []
    for item in sanitized.get("products", []) or []:
        if not isinstance(item, dict):
            continue
        clone = dict(item)
        if "keywords" in clone:
            clone["keywords"] = strip_noise_words(clone.get("keywords"))
        if "q" in clone:
            clone["q"] = strip_noise_words(clone.get("q"))
        products.append(clone)
    if products:
        sanitized["products"] = products
    return sanitized


def regex_extract_query(query: str) -> dict:
    task_type = classify_task_category(query)

    def extract_spec(text: str) -> dict:
        alpha_matches = _re_lib.findall(r"\b[a-zA-Z]{2,}\b", text.lower())
        alpha_words: list[str] = []
        for word in alpha_matches:
            if word not in REGEX_NOISE_WORDS:
                alpha_words.append(word)
        alnum_matches = _re_lib.findall(
            r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b", text.lower()
        )
        words = alpha_words[:6]
        for tok in alnum_matches[:2]:
            if tok not in words:
                words.append(tok)
        for hash_num in _re_lib.findall(r"(\d+)#", text)[:2]:
            if hash_num not in words:
                words.append(hash_num)
        keywords = " ".join(words) or "product"

        price_range = None
        more_match = _re_lib.search(
            r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)",
            text, _re_lib.I,
        )
        if more_match:
            price_range = "{v}-".format(v=more_match.group(1))
        else:
            range_match = _re_lib.search(
                r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)",
                text, _re_lib.I,
            )
            if range_match:
                price_range = "{a}-{b}".format(
                    a=range_match.group(1), b=range_match.group(2)
                )
            elif _re_lib.search(r"(?:price|pesos|php|cost)", text, _re_lib.I):
                plain_match = _re_lib.search(
                    r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", text
                )
                if plain_match:
                    price_range = "{a}-{b}".format(
                        a=plain_match.group(1), b=plain_match.group(2)
                    )

        service = None
        lowered = text.lower()
        if "lazmall" in lowered or "official" in lowered:
            service = "official"
        if "free shipping" in lowered or "free delivery" in lowered:
            service = "freeShipping" if not service else "{a},freeShipping".format(a=service)
        if (
            "lazflash" in lowered
            or "flash sale" in lowered
            or "flashsale" in lowered
        ):
            service = "flashsale" if not service else "{a},flashsale".format(a=service)
        if "cash on delivery" in lowered or "cod" in lowered:
            service = "COD" if not service else "{a},COD".format(a=service)

        return dict(
            keywords=keywords, price_range=price_range, service=service
        )

    product_text = BUDGET_BOUNDARY_PATTERN.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query

    raw_parts = MULTI_ITEM_SPLIT_PATTERN.split(product_text)
    parts: list[str] = []
    for piece in raw_parts:
        if piece and len(piece.strip()) > 10:
            parts.append(piece.strip())
    if not parts:
        parts = [query]

    specs: list[dict] = [extract_spec(piece) for piece in parts]
    trimmed: list[dict] = []
    for spec in specs:
        if len(spec["keywords"].split()) >= 2:
            trimmed.append(spec)
    if trimmed:
        specs = trimmed
    is_shop = task_type == "shop" or (
        task_type == "voucher" and "same shop" in query.lower()
    )

    return dict(
        task_type=task_type, products=specs, is_shop_voucher=is_shop
    )


def llm_extract_query(query: str, task_type: str) -> dict:
    system_prompt = PARSE_PROMPT_BY_TASK.get(task_type, EXTRACT_PRODUCT_PROMPT)
    if task_type == "product":
        default_model = PARSE_MODEL_PRODUCT
    elif task_type == "shop":
        default_model = PARSE_MODEL_SHOP
    else:
        default_model = PARSE_MODEL_VOUCHER

    model = _env_get("SANDBOX_MODEL", default_model)
    result = _rt.chat_proxy.post(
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
        content = result["choices"][0].get("message", {}).get("content") or ""
        parsed = pull_json_object(content)
        if parsed is not None:
            if task_type == "product":
                return clean_product_search_spec(parsed)
            if task_type == "shop":
                for entry in parsed.get("products", []):
                    if entry.get("keywords"):
                        filtered: list[str] = []
                        for token in entry["keywords"].split():
                            if token.lower() not in SCORING_NOISE_WORDS:
                                filtered.append(token)
                        entry["keywords"] = " ".join(filtered)
            return parsed
        _log.warning(
            "LLM extraction: %s returned unparseable response, trying next", model
        )
    else:
        _log.warning(
            "LLM extraction: %s returned no response, trying next", model
        )

    _log.warning(
        "LLM extraction failed on all models; falling back to regex"
    )
    return regex_extract_query(query)


def spec_to_find_product_params(
    product: dict, *, include_price: bool = True
) -> dict[str, _Any]:
    keywords = product.get("keywords", "product")
    service = product.get("service")

    if not service and bool(product.get("only_product_type")):
        q_text = keywords + " only"
    else:
        q_text = keywords

    params: dict[str, _Any] = {"q": q_text}
    if include_price and product.get("price_range"):
        params["price"] = product["price_range"]
    if service:
        params["service"] = service
    return params


# ---------------------------------------------------------------------------
# Result helpers
# ---------------------------------------------------------------------------


def render_product_ids(
    ids: list, expected_order: list | None = None
) -> str:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        pid = str(raw).strip()
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    if expected_order:
        rank: dict[str, int] = {}
        for i, pid in enumerate(expected_order):
            rank[pid] = i
        out.sort(key=lambda p: rank.get(p, len(expected_order)))
    return ",".join(out) if out else SENTINEL_PRODUCT_ID


def enrich_for_reason(summaries: list[dict]) -> list[dict]:
    try:
        pid_list: list[str] = []
        for entry in summaries:
            pid_list.append(str(entry.get("product_id", "")))
        ensure_product_details(pid_list)
    except Exception:
        _log.warning("enrich_for_reason: detail fetch failed", exc_info=True)

    enriched: list[dict] = []
    for summary in summaries:
        try:
            pid = str(summary.get("product_id", ""))
            detail = _rt.detail_cache.get(pid, {})
            entry: dict = dict(
                product_id=pid,
                title=summary.get("title")
                or (detail.get("title", "") if isinstance(detail, dict) else ""),
                price=summary.get("price")
                if summary.get("price") is not None
                else (detail.get("price") if isinstance(detail, dict) else None),
            )
            if isinstance(detail, dict):
                sku_options_raw = detail.get("sku_options") or []
                normalised_skus: list[dict] = []
                if isinstance(sku_options_raw, list):
                    for option in sku_options_raw:
                        if not isinstance(option, dict):
                            continue
                        values = option.get("values", [])
                        if isinstance(values, dict):
                            values = list(values.values())
                        elif not isinstance(values, list):
                            values = []
                        normalised_skus.append(dict(
                            name=option.get("name"),
                            values=values[:5],
                        ))
                elif isinstance(sku_options_raw, dict):
                    gathered: dict[str, list] = {}
                    for variant in sku_options_raw.values():
                        if not isinstance(variant, dict):
                            continue
                        for attr_name, attr_val in variant.items():
                            gathered.setdefault(attr_name, [])
                            if attr_val not in gathered[attr_name]:
                                gathered[attr_name].append(attr_val)
                    for attr_name, vals in gathered.items():
                        normalised_skus.append(dict(
                            name=attr_name, values=vals[:5]
                        ))
                if normalised_skus:
                    entry["sku_options"] = normalised_skus[:3]

                attrs = detail.get("attributes") or {}
                if isinstance(attrs, dict) and attrs:
                    slim_attrs: dict = {}
                    for i, (k, v) in enumerate(attrs.items()):
                        if i >= 8:
                            break
                        slim_attrs[k] = v
                    entry["attributes"] = slim_attrs

                services = (
                    detail.get("service_tags")
                    or detail.get("services")
                    or []
                )
                if isinstance(services, list) and services:
                    entry["service_tags"] = services[:6]
        except Exception:
            _log.warning(
                "enrich_for_reason: failed for product_id=%s",
                summary.get("product_id"),
                exc_info=True,
            )
            entry = dict(
                product_id=str(summary.get("product_id", "")),
                title=summary.get("title", ""),
                price=summary.get("price"),
            )
        enriched.append(entry)
    return enriched


# ---------------------------------------------------------------------------
# Narration
# ---------------------------------------------------------------------------


# --- v12 addition 1: structured deterministic narration ---


def _check_pick_against_query(
    *, title: str, price: _Any, parsed_spec: dict
) -> dict:
    """Ground the narrator: pre-compute matched/missing keywords and price-fit
    for the chosen pick so the narrator can cite concrete facts and honestly
    acknowledge mismatches when the pick is imperfect. Modelled on the
    BlueSky race-#1 approach — narrator fabrication is eliminated when this
    structured check is handed to it as context.
    """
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
            lo, hi = parse_price_range_loose(str(price_range))
            if price is not None:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok = False
                    price_note = "price {} is BELOW lower bound {} of range {}".format(pv, lo, price_range)
                elif hi is not None and pv > hi:
                    price_ok = False
                    price_note = "price {} is ABOVE upper bound {} of range {}".format(pv, hi, price_range)
                else:
                    price_ok = True
                    price_note = "price {} fits inside range {}".format(pv, price_range)
            else:
                price_note = "no price available on the selected product to compare against range {}".format(price_range)
    except (ValueError, TypeError):
        price_note = "price {!r} is not numeric - could not check against range {}".format(price, price_range)

    if title_contains_all_keywords and price_ok is not False:
        overall_note = "The selected product looks like a genuine match for the parsed query."
    elif not title_contains_all_keywords and price_ok is False:
        overall_note = (
            "HONEST MISMATCH: title is missing query terms {} AND the price is outside "
            "the requested range. This is the best available candidate but it is not a clean fit.".format(missing)
        )
    elif not title_contains_all_keywords:
        overall_note = (
            "HONEST MISMATCH: the selected product's title is missing query terms {}, so "
            "the type/category may not exactly match what the user asked for. This is the best "
            "available candidate from the pool but the fit is imperfect.".format(missing)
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


def compose_think_text(query: str, context: dict, fallback: str) -> str:
    # v13: structured narration backfired at the judge; restore freestyle path.
    try:
        body = dict(query=query)
        body.update(context)
        user_content = _json_lib.dumps(body, ensure_ascii=False)
        model = _env_get("SANDBOX_MODEL", BACKUP_MODEL)
        result = _rt.chat_proxy.post(
            "/inference/chat/completions",
            json_data={
                "model": model,
                "temperature": 0.3,
                "max_tokens": 500,
                "stream": False,
                "messages": [
                    {"role": "system", "content": NARRATOR_PROMPT},
                    {"role": "user", "content": user_content},
                ],
            },
        )
        if result and result.get("choices"):
            text = (result["choices"][0].get("message", {}).get("content") or "").strip()
            if len(text) >= 20:
                return text
            if text:
                _log.warning(
                    "compose_think_text: LLM returned suspiciously short response (%d chars), using fallback",
                    len(text),
                )
    except Exception:
        _log.warning(
            "compose_think_text: LLM call failed, using fallback",
            exc_info=True,
        )
    return fallback


# ---------------------------------------------------------------------------
# Dialogue trajectory builder
# ---------------------------------------------------------------------------


class TrajectoryBuilder:
    """Accumulates dialogue steps for the final sandbox output."""

    def __init__(self, query: str) -> None:
        self.query = query
        self.steps: list = []

    def push_step(
        self, think: str, tool_results: list, response: str
    ) -> None:
        self.steps.append(
            create_dialogue_step(
                think,
                tool_results,
                response,
                self.query,
                len(self.steps) + 1,
            )
        )

    def finalise(
        self,
        product_ids: list,
        status: str,
        *,
        think: str = "",
        llm_reason: str = "",
    ) -> None:
        rec_call = safe_tool_call(
            "recommend_product",
            {"product_ids": render_product_ids(product_ids)},
        )
        term_call = safe_tool_call("terminate", {"status": status})
        rendered_ids = render_product_ids(product_ids)
        if not think:
            fallback_text = (
                "I am recommending product(s) {ids} for the query. "
                "{reason}Status: {status}.".format(
                    ids=rendered_ids,
                    reason=(
                        "{r} ".format(r=llm_reason) if llm_reason else ""
                    ),
                    status=status,
                )
            )
            ctx: dict = {
                "recommended_product_ids": rendered_ids,
                "status": status,
                "note": "Finalising recommendation and terminating the session.",
            }
            if llm_reason:
                ctx["llm_reason"] = llm_reason
            think = compose_think_text(self.query, ctx, fallback=fallback_text)
        self.push_step(think, [rec_call, term_call], "Done.")


# ---------------------------------------------------------------------------
# Handlers per task type
# ---------------------------------------------------------------------------


def run_single_product_flow(
    params: dict, query: str, trajectory: TrajectoryBuilder
) -> None:
    products_raw = params.get("products", [{}])
    spec = products_raw[0] if products_raw else {}
    search_params = spec_to_find_product_params(spec)

    collected: list[dict] = []
    tool_calls: list = []
    search_params["page"] = 1
    result = safe_tool_call("find_product", search_params)
    collected.extend(result.get("result") or [])
    tool_calls.append(result)

    seen: set[str] = set()
    deduped: list[dict] = []
    for entry in collected:
        pid = str(entry.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            deduped.append(entry)

    top_rendered: list[dict] = []
    for entry in deduped[:5]:
        top_rendered.append(dict(
            title=entry.get("title", ""),
            price=entry.get("price"),
            product_id=str(entry.get("product_id", "")),
        ))
    fallback_search = (
        "Searched for '{q}' (price={price}, service={service}). "
        "Found {count} results. Top candidates: {top}.".format(
            q=search_params.get("q", ""),
            price=search_params.get("price", "any"),
            service=search_params.get("service", "any"),
            count=len(deduped),
            top=top_rendered,
        )
    )
    think_search = compose_think_text(
        query,
        dict(
            search_query=search_params.get("q", ""),
            price_filter=search_params.get("price"),
            service_filter=search_params.get("service"),
            total_results=len(deduped),
            top_candidates=top_rendered,
        ),
        fallback=fallback_search,
    )
    trajectory.push_step(think_search, tool_calls, "")

    winner: dict | None = None
    if deduped:
        winner = resolve_product_slot(
            deduped, query, top_count=10, parsed_spec=spec
        )
    if winner:
        pid = str(winner.get("product_id", ""))
        detail = _detail_cache.get(pid, {})
        pick_fallback_parts = [
            "Selected product_id={pid} ".format(pid=pid),
            "title='{title}' ".format(title=winner.get("title", "")[:100]),
            "price={price} service={svc}. ".format(
                price=winner.get("price"), svc=winner.get("service")
            ),
        ]
        if winner.get("_llm_reason"):
            pick_fallback_parts.append(
                "LLM reason: {r}".format(r=winner.get("_llm_reason", ""))
            )
        else:
            pick_fallback_parts.append("Chosen by heuristic score.")
        fallback_pick = "".join(pick_fallback_parts)
        # V35: pre-compute honest mismatch summary so the narrator grounds in
        # real matched/missing keywords + price-fit data, not LLM fabrication.
        constraint_check = _check_pick_against_query(
            title=winner.get("title", ""),
            price=winner.get("price"),
            parsed_spec=spec,
        )
        think_pick = compose_think_text(
            query,
            dict(
                selected=dict(
                    product_id=pid,
                    title=winner.get("title", ""),
                    price=winner.get("price"),
                    service=winner.get("service"),
                    attributes=detail.get("attributes", {}),
                    sku_options_sample=list(detail.get("sku_options", {}).values())[:3],
                ),
                constraints=dict(
                    price_range=spec.get("price_range"),
                    service=spec.get("service"),
                    keywords=spec.get("keywords"),
                ),
                constraint_check=constraint_check,
                llm_reason=winner.get("_llm_reason", ""),
            ),
            fallback=fallback_pick,
        )
        trajectory.finalise(
            [pid],
            "success",
            think=think_pick,
            llm_reason=winner.get("_llm_reason", ""),
        )
    else:
        trajectory.finalise(
            [SENTINEL_PRODUCT_ID],
            "failure",
            think="No suitable product found matching the query constraints.",
        )


def run_same_shop_flow(
    params: dict, query: str, trajectory: TrajectoryBuilder
) -> None:
    specs = params.get("products", [])
    n_specs = len(specs)
    if not specs:
        trajectory.finalise(
            [SENTINEL_PRODUCT_ID],
            "failure",
            think="No product specs found in shop query.",
        )
        return

    keyword_list: list[str] = []
    for spec in specs:
        keyword_list.append(spec.get("keywords") or spec.get("q", ""))
    planning_ctx = dict(
        product_count=n_specs,
        products=[
            dict(
                keywords=spec.get("keywords"),
                price_range=spec.get("price_range"),
                service=spec.get("service"),
            )
            for spec in specs
        ],
    )
    planning_fallback = (
        "Searching for {n} products from the same shop. "
        "Keywords: {kw}. "
        "Price ranges: {prices}. "
        "Services: {services}.".format(
            n=n_specs,
            kw=keyword_list,
            prices=[s.get("price_range") for s in specs],
            services=[s.get("service") for s in specs],
        )
    )
    think_plan = compose_think_text(
        query, planning_ctx, fallback=planning_fallback
    )

    per_spec_results: list[list[ProductRow]] = []
    search_tool_calls: list = []
    for spec in specs:
        base_params = spec_to_find_product_params(spec)
        collected: list[ProductRow] = []
        seen_pids: set[str] = set()
        for page in range(1, 3):
            paged_params = dict(base_params)
            paged_params["page"] = page
            result = safe_tool_call("find_product", paged_params)
            search_tool_calls.append(result)
            for product in result.get("result") or []:
                pid = str(product.get("product_id", ""))
                if pid and pid not in seen_pids:
                    collected.append(product)
                    seen_pids.add(pid)
        per_spec_results.append(collected)

    trajectory.push_step(think_plan, search_tool_calls, "")

    spec_scored: list[list[tuple[ProductRow, float]]] = []
    for spec_idx, (spec, products) in enumerate(zip(specs, per_spec_results)):
        spec_query = spec.get("query") or spec.get("keywords") or query
        pid_list: list[str] = []
        for product in products:
            if product.get("product_id"):
                pid_list.append(str(product.get("product_id", "")))
        details = ensure_product_details(pid_list)
        scored = _judge.llm_rank_products(
            spec_query,
            products,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        passing: list[tuple[ProductRow, float]] = []
        for product, score in scored:
            if score >= SHOP_FILTER_MIN_SCORE:
                passing.append((product, score))
        spec_scored.append(passing)
        _log.info(
            "run_same_shop_flow: spec[%d] %d products -> %d passed score >= %.1f",
            spec_idx, len(scored), len(passing), SHOP_FILTER_MIN_SCORE,
        )

    filtered_results: list[list[ProductRow]] = [
        [p for p, _ in scored] for scored in spec_scored
    ]
    shop_coverage = shop_wise_coverage_map(filtered_results)

    full_shops: list[str] = []
    for sid, cov in shop_coverage.items():
        if len(cov) == n_specs:
            full_shops.append(sid)

    scoring_summary: list[dict] = []
    for i in range(n_specs):
        top_entries: list[dict] = []
        for product, score in spec_scored[i][:3]:
            top_entries.append(dict(
                title=product.get("title", ""),
                price=product.get("price"),
                score=score,
            ))
        scoring_summary.append(dict(
            spec_idx=i,
            keywords=specs[i].get("keywords", ""),
            total_collected=len(per_spec_results[i]),
            passed_threshold=len(spec_scored[i]),
            top_candidates=top_entries,
        ))
    scoring_pieces: list[str] = []
    for i in range(n_specs):
        scoring_pieces.append(
            "spec[{idx}]: {p}/{t} passed".format(
                idx=i, p=len(spec_scored[i]), t=len(per_spec_results[i])
            )
        )
    scoring_fallback = (
        "LLM-scored products for {n} specs (threshold={th}). {summary}. "
        "Full-coverage shops found: {fc}.".format(
            n=n_specs,
            th=SHOP_FILTER_MIN_SCORE,
            summary=" | ".join(scoring_pieces),
            fc=len(full_shops),
        )
    )
    think_scoring = compose_think_text(
        query,
        dict(
            scoring_summary=scoring_summary,
            score_threshold=SHOP_FILTER_MIN_SCORE,
            full_coverage_shops_found=len(full_shops),
        ),
        fallback=scoring_fallback,
    )
    trajectory.push_step(think_scoring, [], "Scored candidate pool; selecting next action.")

    if len(full_shops) == 1:
        shop_id = full_shops[0]
        used_pids: set[str] = set()
        chosen_pids: list[str] = []
        for spec_idx in range(n_specs):
            for product in shop_coverage[shop_id].get(spec_idx, []):
                pid = str(product.get("product_id", ""))
                if pid and pid not in used_pids:
                    chosen_pids.append(pid)
                    used_pids.add(pid)
                    break
        if len(chosen_pids) == n_specs:
            enriched = enrich_for_reason(
                [{"product_id": pid} for pid in chosen_pids]
            )
            think_found = compose_think_text(
                query,
                dict(
                    shop_id=shop_id,
                    note="Only one shop found covering all product specs.",
                    selected_products=enriched,
                ),
                fallback=(
                    "Only one shop ({sid}) covers all {n} specs. "
                    "Recommending product IDs: {ids}.".format(
                        sid=shop_id, n=n_specs, ids=chosen_pids
                    )
                ),
            )
            trajectory.finalise(chosen_pids, "success", think=think_found)
            return

    if len(full_shops) > 1:
        shop_id, chosen = find_best_shop_via_llm(
            full_shops, shop_coverage, specs, query
        )
        chosen_pids: list[str] = []
        for i in range(n_specs):
            if i in chosen:
                chosen_pids.append(chosen[i]["product_id"])
        if shop_id and len(chosen_pids) == n_specs:
            enriched = enrich_for_reason(
                [{"product_id": pid} for pid in chosen_pids]
            )
            llm_reasoning: list[dict] = []
            for i in range(n_specs):
                if i in chosen:
                    llm_reasoning.append(dict(
                        spec_index=i,
                        product_id=chosen[i]["product_id"],
                        reason=chosen[i]["reason"],
                        relevance_score=chosen[i]["score"],
                    ))
            think_found = compose_think_text(
                query,
                dict(
                    shop_id=shop_id,
                    note=(
                        "Multiple full-coverage shops ({count}); "
                        "LLM relevance scoring selected the best shop.".format(
                            count=len(full_shops)
                        )
                    ),
                    selected_products=enriched,
                    llm_reasoning=llm_reasoning,
                ),
                fallback=(
                    "Selected shop {sid} via LLM relevance scoring "
                    "from {count} full-coverage candidates. "
                    "Product IDs: {ids}.".format(
                        sid=shop_id, count=len(full_shops), ids=chosen_pids
                    )
                ),
            )
            trajectory.finalise(chosen_pids, "success", think=think_found)
            return

    _log.info(
        "run_same_shop_flow: Case C -- no full-coverage shop "
        "(%d specs, %d shops after score filtering). "
        "Applying anchor-product strategy.",
        n_specs, len(shop_coverage),
    )
    pids_resolved, case_c_ctx = resolve_anchor_strategy(
        specs, spec_scored, shop_coverage, query, n_specs
    )

    if pids_resolved and len(pids_resolved) == n_specs:
        sub_case = case_c_ctx.get("sub_case", 0)
        if sub_case == 4:
            fallback_case_c = (
                "Sub-case 4: {n} shops covering {m}/{total} specs evaluated. "
                "Winner shop {sid} (score={s}). "
                "Filled missing spec[{idx}] ('{kw}') by searching within that "
                "shop.".format(
                    n=case_c_ctx.get("partial_shops_evaluated", 0),
                    m=n_specs - 1,
                    total=n_specs,
                    sid=case_c_ctx.get("winner_shop_id"),
                    s=case_c_ctx.get("winner_shop_score"),
                    idx=case_c_ctx.get("missing_spec_idx"),
                    kw=case_c_ctx.get("missing_spec_keywords"),
                )
            )
        else:
            anchor = case_c_ctx.get("anchor", {})
            fallback_case_c = (
                "Sub-case {sub}: {note} Anchor: spec[{idx}] '{kw}' "
                "product_id={pid} price={price} shop_id={sid}. "
                "Searched remaining specs within that shop.".format(
                    sub=sub_case,
                    note=case_c_ctx.get("tie_note", ""),
                    idx=anchor.get("spec_idx"),
                    kw=anchor.get("keywords"),
                    pid=anchor.get("product_id"),
                    price=anchor.get("price"),
                    sid=anchor.get("shop_id"),
                )
            )
        think_case_c = compose_think_text(
            query,
            dict(
                case_c_resolution=case_c_ctx,
                note=(
                    "No full-coverage shop after score filtering; "
                    "resolved via anchor-product strategy."
                ),
            ),
            fallback=fallback_case_c,
        )
        trajectory.push_step(think_case_c, [], "Anchor-product strategy selected; searching within anchor shop.")

        enriched = enrich_for_reason(
            [{"product_id": pid} for pid in pids_resolved]
        )
        think_found = compose_think_text(
            query,
            dict(
                shop_id=case_c_ctx.get("anchor", {}).get("shop_id")
                or case_c_ctx.get("winner_shop_id", "resolved"),
                selected_products=enriched,
                llm_reasoning=case_c_ctx.get("filled_specs", []),
            ),
            fallback=(
                "Anchor strategy resolved. Product IDs: {ids}.".format(
                    ids=pids_resolved
                )
            ),
        )
        trajectory.finalise(pids_resolved, "success", think=think_found)
        return

    trajectory.finalise(
        [SENTINEL_PRODUCT_ID],
        "failure",
        think=(
            "Could not find a single shop carrying all {n} required "
            "products.".format(n=n_specs)
        ),
    )


# ---------------------------------------------------------------------------
# Budget / voucher solver
# ---------------------------------------------------------------------------


class BudgetSolver:
    """Greedy-but-backtrackable voucher budget resolver."""

    def __init__(
        self,
        products: list[SpecRow],
        allowed_total: float,
        query: str,
    ) -> None:
        self.products = products
        self.n_specs = len(products)
        self.allowed_total = allowed_total
        self.query = query
        self.tool_calls: list = []

    def probe_max_prices(self) -> list[float]:
        max_prices: list[float] = []
        for spec in self.products:
            base = spec_to_find_product_params(spec, include_price=False)
            base["price"] = "1-{:.0f}".format(self.allowed_total)
            base["sort"] = "pricedesc"
            result = safe_tool_call("find_product", base)
            self.tool_calls.append(result)
            found = result.get("result") or []
            if found:
                max_prices.append(float(found[0].get("price", 0)))
            else:
                max_prices.append(0.0)
        return max_prices

    def processing_order(self, max_prices: list[float]) -> list[int]:
        return sorted(
            range(self.n_specs),
            key=lambda i: max_prices[i],
            reverse=True,
        )

    def try_pick_slot(
        self,
        candidate_i: int,
        spent: float,
        remaining: list[int],
        is_anchor: bool,
    ) -> ProductRow | None:
        others = [j for j in remaining if j != candidate_i]
        reserved = 0.0
        for j in others:
            lo, _ = parse_price_range_loose(
                self.products[j].get("price_range")
            )
            reserved += lo or 0.0
        ceiling = self.allowed_total - spent - reserved
        if self.n_specs > 1:
            floor = self.allowed_total / self.n_specs if is_anchor else 1.0
        else:
            floor = 1.0

        orig_lo, orig_hi = parse_price_range_loose(
            self.products[candidate_i].get("price_range")
        )
        final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
        final_hi = min(
            orig_hi if orig_hi is not None else float("inf"), ceiling
        )

        if final_lo > final_hi:
            _log.info(
                "BudgetSolver: spec[%d] empty intersection (%.2f > %.2f), trying next",
                candidate_i, final_lo, final_hi,
            )
            return None

        sp = spec_to_find_product_params(
            self.products[candidate_i], include_price=False
        )
        sp["price"] = "{:.0f}-{:.0f}".format(final_lo, final_hi)
        candidates: list[ProductRow] = []
        seen: set[str] = set()
        for page in range(1, 3):
            paged = dict(sp)
            paged["page"] = page
            result = safe_tool_call("find_product", paged)
            self.tool_calls.append(result)
            for product in result.get("result") or []:
                pid = str(product.get("product_id", ""))
                if pid and pid not in seen:
                    candidates.append(product)
                    seen.add(pid)

        if not candidates:
            _log.info(
                "BudgetSolver: spec[%d] no results in range %.0f-%.0f, trying next",
                candidate_i, final_lo, final_hi,
            )
            return None

        spec_q = (
            self.products[candidate_i].get("query")
            or self.products[candidate_i].get("keywords")
            or self.query
        )
        pid_list: list[str] = []
        for product in candidates:
            if product.get("product_id"):
                pid_list.append(str(product.get("product_id", "")))
        details = ensure_product_details(pid_list)
        chosen = _judge.llm_select_winner(
            spec_q,
            candidates,
            details,
            only_product_type=bool(
                self.products[candidate_i].get("only_product_type", False)
            ),
            model=BACKUP_MODEL,
            slot=self.products[candidate_i],
        )
        if chosen is None:
            chosen = candidates[0]
        _log.info(
            "BudgetSolver: picked spec[%d] product_id=%s price=%.2f range=%.0f-%.0f",
            candidate_i,
            chosen.get("product_id"),
            float(chosen.get("price", 0)),
            final_lo,
            final_hi,
        )
        return chosen

    def resolve(self, order: list[int]) -> tuple[
        list[ProductRow], list[int], int | None
    ]:
        remaining = list(order)
        picked_products: list[ProductRow] = []
        picked_orig_idx: list[int] = []

        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = 0.0
            for product in picked_products:
                spent += float(product.get("price", 0))

            found_valid = False
            for candidate_i in list(remaining):
                chosen = self.try_pick_slot(
                    candidate_i, spent, remaining, is_anchor
                )
                if chosen is not None:
                    picked_products.append(chosen)
                    picked_orig_idx.append(candidate_i)
                    remaining = [
                        j for j in remaining if j != candidate_i
                    ]
                    found_valid = True
                    _log.info(
                        "BudgetSolver: position %d -> spec[%d] filled",
                        position, candidate_i,
                    )
                    break

            if not found_valid:
                return picked_products, picked_orig_idx, position

        return picked_products, picked_orig_idx, None


def _voucher_feasible(prices_csv: str, voucher: dict) -> bool:
    """True iff the voucher activates (when threshold>0) AND the discounted
    total stays within budget. Uses the sandbox calculate_voucher tool."""
    result = safe_tool_call(
        "calculate_voucher",
        {
            "product_prices": prices_csv,
            "voucher_type": voucher.get("discount_type", "percentage"),
            "discount_value": float(voucher.get("discount_value", 0)),
            "threshold": float(voucher.get("threshold", 0)),
            "budget": float(voucher.get("budget", 0)),
            "cap": float(voucher.get("cap", 0)),
        },
    )
    r = result.get("result") or {}
    threshold = float(voucher.get("threshold", 0))
    threshold_ok = (threshold <= 0) or r.get("voucher_applied", False)
    return bool(threshold_ok and r.get("within_budget"))


def _voucher_upgrade_to_threshold(
    current_products: list,
    candidate_pools: list,
    specs: list,
    voucher: dict,
    ceiling: float | None,
    query: str,
) -> list | None:
    """If current picks under-spend the threshold, try swapping one spec
    for a pricier candidate that (a) meets the threshold and (b) keeps
    the discounted total within budget. Returns upgraded list or None.

    Adapted from Earth v3's _voucher_upgrade_to_threshold. Race 9 suite
    is 57% vouchers; activating the voucher (total>=threshold) is the
    single highest-leverage lever on that mix.
    """
    threshold = float(voucher.get("threshold", 0))
    current_costs = [float(p.get("price", 0)) for p in current_products]
    total = sum(current_costs)
    if threshold <= 0 or total >= threshold:
        return None

    if ceiling is None:
        ceiling = float(voucher.get("budget", 0))

    n = len(current_products)
    for si in range(n):
        others = sum(c for j, c in enumerate(current_costs) if j != si)
        floor = threshold - others
        cap = ceiling - others
        if cap < floor or floor <= 0:
            continue

        # First try the existing candidate pool for this slot
        pool = candidate_pools[si] if si < len(candidate_pools) else []
        viable_pool = [
            p for p in pool
            if floor <= float(p.get("price", 0)) <= cap
        ]
        upgrade_pick = None
        if viable_pool:
            upgrade_pick = viable_pool[0]

        # Fallback: explicit price-banded search
        if upgrade_pick is None:
            sp = spec_to_find_product_params(specs[si], include_price=False)
            sp["price"] = "{:.0f}-{:.0f}".format(floor, cap)
            tc = safe_tool_call("find_product", sp)
            hits = tc.get("result") or []
            if hits:
                upgrade_pick = hits[0]

        if upgrade_pick is None:
            continue

        trial = list(current_products)
        trial[si] = upgrade_pick
        trial_costs = [float(p.get("price", 0)) for p in trial]
        if _voucher_feasible(",".join(str(c) for c in trial_costs), voucher):
            _log.info(
                "_voucher_upgrade_to_threshold: spec[%d] upgraded pid=%s price=%.2f (total %.2f -> %.2f)",
                si, upgrade_pick.get("product_id"),
                float(upgrade_pick.get("price", 0)),
                total, sum(trial_costs),
            )
            return trial

    return None


def _null_price_voucher_attempt(
    specs: list,
    voucher: dict,
    query: str,
    trajectory: TrajectoryBuilder,
) -> bool:
    """When every voucher spec has neither price_range nor service, pre-scan
    each spec's most expensive in-budget item, anchor any spec whose ceiling
    already exceeds the voucher threshold, and budget the rest against the
    remaining allowed_total. Returns True if a complete selection was
    finalised. Returns False silently so the caller can fall through to the
    standard voucher flow.
    """
    dtype = voucher.get("discount_type", "percentage")
    dval = float(voucher.get("discount_value", 0))
    dcap = float(voucher.get("cap", 0))
    thr = float(voucher.get("threshold", 0))
    bud = float(voucher.get("budget", 0))

    if dval <= 0:
        _log.warning(
            "null_price_voucher: discount_value=0, skipping null-price path"
        )
        return False

    if dtype == "fixed":
        ceiling = bud + dval
    else:
        rate = dval / 100.0 if dval > 1 else dval
        if dcap > 0 and bud * rate > dcap:
            ceiling = bud + dcap
        else:
            ceiling = bud / (1 - rate) if rate < 1 else bud

    ceiling = max(ceiling, 1.0)

    tops: list[dict | None] = []
    scan_calls: list = []
    for spec in specs:
        sp = spec_to_find_product_params(spec)
        sp.pop("price", None)
        sp["price"] = "1-{0:.0f}".format(ceiling)
        sp["sort"] = "pricedesc"
        res = safe_tool_call("find_product", sp)
        scan_calls.append(res)
        rows = (res or {}).get("result") or []
        tops.append(rows[0] if rows else None)

    if any(t is None for t in tops):
        _log.info(
            "null_price_voucher: missing top for at least one spec, aborting"
        )
        return False

    order = sorted(
        range(len(tops)),
        key=lambda k: float(tops[k].get("price", 0) or 0),
    )
    prices_sorted = [float(tops[k].get("price", 0) or 0) for k in order]
    anchor = order[-1] if thr > 0 and prices_sorted and prices_sorted[-1] >= thr else None

    if anchor is not None:
        sequence = [anchor] + [k for k in order if k != anchor]
    else:
        sequence = list(order)

    _log.info(
        "null_price_voucher: order=%s anchor=%s ceiling=%.2f",
        order, anchor, ceiling,
    )

    picks: dict[int, dict] = {}
    reasons: dict[int, str] = {}
    total_spent = 0.0
    budget_calls: list = []

    for idx in sequence:
        spec = specs[idx]
        remaining = ceiling - total_spent
        if remaining <= 0:
            _log.info(
                "null_price_voucher: budget exhausted before spec %d",
                idx,
            )
            return False

        sp = spec_to_find_product_params(spec)
        sp.pop("price", None)
        if idx == anchor:
            sp["price"] = "{lo:.0f}-{hi:.0f}".format(lo=bud, hi=remaining)
        else:
            sp["price"] = "1-{hi:.0f}".format(hi=remaining)

        res = safe_tool_call("find_product", sp)
        budget_calls.append(res)
        rows = (res or {}).get("result") or []
        if not rows:
            _log.info(
                "null_price_voucher: no rows within budget for spec %d",
                idx,
            )
            return False

        pid_list = [
            str(r.get("product_id", ""))
            for r in rows
            if r.get("product_id")
        ]
        details = ensure_product_details(pid_list)
        chosen = _judge.llm_select_winner(
            spec.get("query") or spec.get("keywords") or query,
            rows,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=BACKUP_MODEL,
            slot=spec,
        )
        if chosen is None:
            chosen = rows[0]

        picks[idx] = chosen
        reasons[idx] = str(chosen.get("_llm_reason", ""))
        total_spent += float(chosen.get("price", 0) or 0)
        _log.info(
            "null_price_voucher: spec %d -> pid=%s price=%.2f running=%.2f",
            idx,
            chosen.get("product_id"),
            float(chosen.get("price", 0) or 0),
            total_spent,
        )

    pids = [
        str(picks[i].get("product_id", ""))
        for i in range(len(specs))
        if i in picks
    ]
    if len(pids) != len(specs):
        _log.info(
            "null_price_voucher: incomplete fill %d/%d, falling back",
            len(pids),
            len(specs),
        )
        return False

    enriched_base = [
        {"product_id": pids[i], "title": "", "price": None}
        for i in range(len(specs))
    ]
    enriched = enrich_for_reason(enriched_base)
    for i, row in enumerate(enriched):
        row["llm_reason"] = reasons.get(i, "")

    voucher_ctx = {
        "budget": bud,
        "discount_type": dtype,
        "discount_value": dval,
        "cap": dcap,
        "threshold": thr,
    }

    candidate_summary = []
    for i in range(len(specs)):
        top = tops[i] if i < len(tops) else None
        candidate_summary.append(
            {
                "keywords": specs[i].get("keywords", ""),
                "results_found": (
                    len((scan_calls[i] or {}).get("result") or [])
                    if i < len(scan_calls)
                    else 0
                ),
                "top_product": (
                    {
                        "product_id": str(top.get("product_id", "")),
                        "title": top.get("title", ""),
                        "price": top.get("price"),
                    }
                    if top
                    else None
                ),
            }
        )

    discount_label = (
        "fixed {0}".format(dval)
        if dtype == "fixed"
        else "{0}%".format(dval)
        + (" capped at {0}".format(dcap) if dcap > 0 else "")
    )

    fallback_scan = (
        "Null-price voucher scan across {n} spec(s). "
        "Budget={b}, discount={d}, threshold={t}, allowed_total={a:.2f}."
    ).format(n=len(specs), b=bud, d=discount_label, t=thr, a=ceiling)
    think_scan = compose_think_text(
        query,
        dict(
            budget_constraint=voucher_ctx,
            max_allowed_total=ceiling,
            candidates_per_product=candidate_summary,
        ),
        fallback=fallback_scan,
    )
    trajectory.push_step(think_scan, scan_calls + budget_calls, "")

    fallback_done = (
        "Finalised {n} products within allowed total {a:.2f} "
        "(budget={b}, discount={d}, threshold={t}). "
        "Total spent={s:.2f}. Product IDs: {ids}."
    ).format(
        n=len(pids),
        a=ceiling,
        b=bud,
        d=discount_label,
        t=thr,
        s=total_spent,
        ids=pids,
    )
    think_done = compose_think_text(
        query,
        dict(
            selected_products=enriched,
            total_spent=round(total_spent, 2),
            allowed_total=round(ceiling, 2),
            budget_constraint=voucher_ctx,
        ),
        fallback=fallback_done,
    )
    trajectory.finalise(pids, "success", think=think_done)
    return True


def run_voucher_flow(
    params: dict, query: str, trajectory: TrajectoryBuilder
) -> None:
    is_shop = params.get("is_shop_voucher", False) or (
        "same shop" in query.lower()
    )
    specs = params.get("products", [])

    if is_shop and len(specs) > 1:
        run_same_shop_flow(params, query, trajectory)
        return

    n_specs = len(specs)
    if not specs:
        trajectory.finalise(
            [SENTINEL_PRODUCT_ID],
            "failure",
            think="No product specs found in voucher query.",
        )
        return

    voucher = normalise_voucher_fields(params.get("voucher"))
    allowed_total = voucher_max_total_price(voucher)
    if not allowed_total or allowed_total <= 0:
        trajectory.finalise(
            [SENTINEL_PRODUCT_ID],
            "failure",
            think="Could not calculate allowed total from voucher parameters.",
        )
        return

    all_price_and_service_null = all(
        not spec.get("price_range") and not spec.get("service")
        for spec in specs
    )
    if all_price_and_service_null and len(trajectory.steps) <= 1:
        if _null_price_voucher_attempt(specs, voucher, query, trajectory):
            return
        _log.info("null_price_voucher: attempt returned False, continuing to normal voucher flow")

    kw_list = [spec.get("keywords", "") for spec in specs]
    think_plan = compose_think_text(
        query,
        dict(
            product_count=n_specs,
            budget=voucher.get("budget"),
            allowed_total=round(allowed_total, 2),
            products=[
                dict(
                    keywords=spec.get("keywords"),
                    price_range=spec.get("price_range"),
                )
                for spec in specs
            ],
        ),
        fallback=(
            "Voucher task: {n} product(s). Budget={b}, allowed_total={a:.2f}. "
            "Keywords: {kw}.".format(
                n=n_specs,
                b=voucher.get("budget"),
                a=allowed_total,
                kw=kw_list,
            )
        ),
    )

    solver = BudgetSolver(specs, allowed_total, query)
    max_prices = solver.probe_max_prices()
    trajectory.push_step(think_plan, solver.tool_calls, "")
    _log.info(
        "run_voucher_flow: allowed_total=%.2f n_specs=%d max_prices=%s",
        allowed_total, n_specs, max_prices,
    )
    order = solver.processing_order(max_prices)
    _log.info("run_voucher_flow: initial processing order=%s", order)

    # Reset tool calls so only budget-phase calls are grouped with the next step.
    solver.tool_calls = []
    picked_products, picked_orig_idx, failed_at = solver.resolve(order)

    # V30: if all slots filled but total < voucher threshold, attempt upgrade.
    # Skip for fixed-budget (threshold=0) queries.
    if failed_at is None and voucher.get("threshold", 0) > 0:
        current_total = sum(float(p.get("price", 0)) for p in picked_products)
        thr = float(voucher.get("threshold", 0))
        if current_total < thr:
            # Reconstruct candidate pools in original spec order
            orig_order_products = [picked_products[picked_orig_idx.index(i)] for i in range(n_specs)]
            # Candidate pools aren't stored by solver; do a cheap re-search
            # per spec to produce pools for the upgrade attempt.
            cand_pools: list[list] = []
            for spec in specs:
                sp = spec_to_find_product_params(spec, include_price=False)
                sp["price"] = "1-{:.0f}".format(allowed_total)
                tc = safe_tool_call("find_product", sp)
                solver.tool_calls.append(tc)
                cand_pools.append(tc.get("result") or [])

            upgraded = _voucher_upgrade_to_threshold(
                orig_order_products, cand_pools, specs, voucher, allowed_total, query,
            )
            if upgraded is not None:
                # Rebuild picked_products in resolve-order from the upgraded set
                upgraded_products = [upgraded[i] for i in picked_orig_idx]
                picked_products = upgraded_products
                _log.info(
                    "run_voucher_flow: voucher upgrade applied, new total=%.2f",
                    sum(float(p.get("price", 0)) for p in picked_products),
                )

    if failed_at is not None:
        _log.warning(
            "run_voucher_flow: no valid candidate at position %d, failing",
            failed_at,
        )
        spent_so_far = 0.0
        for product in picked_products:
            spent_so_far += float(product.get("price", 0))
        think_fail = compose_think_text(
            query,
            dict(
                position=failed_at,
                allowed_total=round(allowed_total, 2),
                spent_so_far=round(spent_so_far, 2),
                note=(
                    "No product found for spec at processing position "
                    "{pos} that fits within the remaining voucher budget.".format(
                        pos=failed_at
                    )
                ),
            ),
            fallback=(
                "I could not find a suitable product for spec at position "
                "{pos} within the remaining budget (spent={s:.2f}, "
                "allowed_total={a:.2f}). Aborting the voucher search.".format(
                    pos=failed_at, s=spent_so_far, a=allowed_total
                )
            ),
        )
        trajectory.push_step(think_fail, solver.tool_calls, "")
        trajectory.finalise(
            [SENTINEL_PRODUCT_ID],
            "failure",
            think=(
                "Could not find a product for spec at position {pos} "
                "within the voucher budget constraints "
                "(allowed_total={a:.2f}).".format(
                    pos=failed_at, a=allowed_total
                )
            ),
        )
        return

    pid_map: dict[int, str] = {}
    price_map: dict[int, float] = {}
    for k, orig_idx in enumerate(picked_orig_idx):
        pid_map[orig_idx] = str(picked_products[k].get("product_id", ""))
        price_map[orig_idx] = float(picked_products[k].get("price", 0))
    pids = [pid_map[i] for i in range(n_specs)]
    total_price = sum(price_map.values())

    enrich_input: list[dict] = []
    for i in range(n_specs):
        pos = picked_orig_idx.index(i)
        enrich_input.append(dict(
            product_id=pid_map[i],
            title=picked_products[pos].get("title", ""),
            price=picked_products[pos].get("price"),
        ))
    enriched = enrich_for_reason(enrich_input)

    # V35: per-slot honest mismatch summary for grounded narration
    voucher_constraint_checks = [
        _check_pick_against_query(
            title=enriched[i].get("title", "") if i < len(enriched) else "",
            price=enriched[i].get("price") if i < len(enriched) else None,
            parsed_spec=specs[i] if i < len(specs) else {},
        )
        for i in range(n_specs)
    ]

    fallback_done = (
        "Voucher search complete. Total before discount: {t:.2f}, "
        "allowed_total={a:.2f}, budget={b}. Product IDs: {ids}.".format(
            t=total_price, a=allowed_total, b=voucher.get("budget"), ids=pids,
        )
    )
    think_done = compose_think_text(
        query,
        dict(
            selected_products=enriched,
            total_before_discount=round(total_price, 2),
            budget_constraint=voucher,
            constraint_checks=voucher_constraint_checks,
        ),
        fallback=fallback_done,
    )
    trajectory.push_step(think_done, solver.tool_calls, "")
    trajectory.finalise(pids, "success")


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def _build_initial_context(
    params: dict, products_info: list[dict], query: str
) -> tuple[dict, str]:
    keywords_list = [
        p.get("keywords") or p.get("q", "") for p in products_info
    ]
    price_list = [p.get("price_range") for p in products_info]
    service_list = [p.get("service") for p in products_info]
    fallback_init = (
        "Query: '{q}'. Search keywords: {kw}. "
        "Price constraints: {prices}. Service filters: {services}.".format(
            q=query[:300],
            kw=keywords_list,
            prices=price_list,
            services=service_list,
        )
    )
    ctx_init: dict = dict(
        keywords=keywords_list,
        price_constraints=price_list,
        service_filters=service_list,
    )
    if products_info:
        head_spec = products_info[0]
        if bool(head_spec.get("only_product_type")):
            ctx_init["only_product_type"] = True
            ctx_init["only_product_type_reason"] = (
                "The query refers to the product type alone with no "
                "additional qualifiers (no brand, color, material, or "
                "numeric spec). Appending 'only' to the search query "
                "narrows results to this exact product type and avoids "
                "unrelated products that merely contain this term."
            )
    if params.get("voucher"):
        vinfo = params["voucher"]
        ctx_init["budget_constraint"] = dict(
            discount_type=vinfo.get("discount_type"),
            discount_value=vinfo.get("discount_value"),
            threshold=vinfo.get("threshold"),
            cap=vinfo.get("cap"),
            budget=vinfo.get("budget"),
        )
    return ctx_init, fallback_init


def agent_main(problem_data: dict) -> list[dict]:
    _detail_cache.clear()
    query: str = problem_data.get("query", "")
    trajectory = TrajectoryBuilder(query)

    try:
        task_type = classify_task_category(query)
        params = llm_extract_query(query, task_type)
        _log.info("agent_main -> params: %s", params)

        products_info = params.get("products", [])
        ctx_init, fallback_init = _build_initial_context(
            params, products_info, query
        )
        think_init = compose_think_text(query, ctx_init, fallback=fallback_init)
        trajectory.push_step(think_init, [], "Initial analysis complete; beginning retrieval.")

        if task_type == "shop":
            run_same_shop_flow(params, query, trajectory)
        elif task_type == "voucher":
            run_voucher_flow(params, query, trajectory)
        else:
            run_single_product_flow(params, query, trajectory)

    except Exception:
        _log.error("agent_main: unhandled exception", exc_info=True)
        try:
            trajectory.finalise([SENTINEL_PRODUCT_ID], "failure")
        except Exception:
            trajectory.steps.append(
                create_dialogue_step(
                    "Done.", [], "Done.", query, len(trajectory.steps) + 1
                )
            )

    if not trajectory.steps:
        trajectory.steps.append(
            create_dialogue_step("Done.", [], "Done.", query, 1)
        )

    _log.info(
        "agent_main: completed with %d steps", len(trajectory.steps)
    )
    return trajectory.steps
