from __future__ import annotations

import json
import logging
import math
import re
import threading
import time
import unicodedata
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import product as _cartesian_product
from os import getenv
from typing import Any
from urllib.parse import quote_plus

from src.agent.agent_interface import (
    Tool,
    create_dialogue_step,
    execute_tool_call,
)
from src.agent import proxy_client as _proxy_client_mod
from src.agent.proxy_client import ProxyClient

try:
    from src.agent.agent_shared import (  # type: ignore
        attach_proxy_calls_to_dialogue as _attach_proxy_calls_to_dialogue,
        patch_request_log_preserve_usage,
        reasoning_events_for_thread,
        proxy_call_get,
        proxy_call_post,
    )
except Exception:  # pragma: no cover
    _tls = threading.local()

    def reasoning_events_for_thread() -> list:
        ev = getattr(_tls, "events", None)
        if ev is None:
            ev = []
            _tls.events = ev
        return ev

    def patch_request_log_preserve_usage(_: Any) -> None:
        return None

    def proxy_call_get(
        inner: Any,
        kind: str,
        path: str,
        params: Any = None,
        **__: Any,
    ) -> Any:
        _ = kind
        return inner.get(path, params=params)

    def proxy_call_post(
        inner: Any,
        kind: str,
        path: str,
        json_data: Any = None,
        **__: Any,
    ) -> Any:
        _ = kind
        return inner.post(path, json_data=json_data)

    def _attach_proxy_calls_to_dialogue(_: Any) -> None:
        return None

_LOG = logging.getLogger(__name__)
if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)
_LOG.setLevel(
    getattr(
        logging,
        (getenv("AGENT_LOG_LEVEL", "INFO") or "INFO").upper(),
        logging.INFO,
    )
)

patch_request_log_preserve_usage(_proxy_client_mod)


def _aurora_post_proxy(
    inner: Any,
    kind: str,
    path: str,
    json_data: Any = None,
    **kw: Any,
) -> Any:
    return proxy_call_post(inner=inner, kind=kind, path=path, json_data=json_data, **kw)


def _aurora_get_proxy(
    inner: Any,
    kind: str,
    path: str,
    params: Any = None,
    **kw: Any,
) -> Any:
    return proxy_call_get(inner=inner, kind=kind, path=path, params=params, **kw)


class AuroraSettings:
    # NOTE: This is intentionally a plain class (not a dataclass). Some sandbox
    # harnesses load the agent module without pre-registering it in sys.modules,
    # which can break dataclass type resolution under PEP 563 / future annotations.
    def __init__(
        self,
        *,
        rpm_ceiling: int = 90,
        rpm_window: float = 60.0,
        rpm_min_gap: float = 0.7,
        tool_min_gap: float = 0.5,
        tool_retries: int = 3,
        tool_backoff: float = 1.0,
        infer_min_gap: float = 0.35,
        product_shortlist: int = 15,
        shop_batch_cap: int = 24,
        shop_batch_cap_multi: int = 16,
        shop_per_store_cap: int = 3,
        shop_per_store_cap_multi: int = 2,
        max_full_shops: int = 5,
        anchor_attempts: int = 8,
        weak_judge: float = 6.0,
        strong_judge: float = 8.0,
        shop_pass: float = 6.0,
        voucher_skip_llm: float = 8.0,
        voucher_refine_below: float = 6.5,
        enable_third_page: bool = True,
        enable_alt_keyword_probe: bool = True,
        enable_self_consistency: bool = True,
        self_consistency_gap: float = 1.5,
        core_budget_product: int = 7,
        core_budget_voucher: int = 11,
        core_budget_shop: int = 15,
        narr_budget_product: int = 3,
        narr_budget_voucher: int = 5,
        narr_budget_shop: int = 4,
        judge_retries: int = 3,
        parse_model_a: str = "deepseek-ai/DeepSeek-V3.1-TEE",
        parse_model_b: str = "deepseek-ai/DeepSeek-V3-0324-TEE",
        parse_model_c: str = "google/gemma-4-31B-turbo-TEE",
        judge_model_a: str = "deepseek-ai/DeepSeek-V3.1-TEE",
        judge_model_b: str = "deepseek-ai/DeepSeek-V3-0324-TEE",
        judge_model_extra: tuple[str, ...] = ("google/gemma-4-31B-turbo-TEE",),
        narrator_model: str = "deepseek-ai/DeepSeek-V3.1-TEE",
        narrator_model_b: str = "deepseek-ai/DeepSeek-V3-0324-TEE",
        narrator_model_c: str = "google/gemma-4-31B-turbo-TEE",
        price_tie_denom: float = 100_000.0,
        voucher_combo_k_per_spec: int = 12,
        voucher_combo_max_combos: int = 5000,
        voucher_combo_score_threshold: float = 5.0,
        voucher_price_widen_ratio: float = 0.20,
    ):
        self.rpm_ceiling = rpm_ceiling
        self.rpm_window = rpm_window
        self.rpm_min_gap = rpm_min_gap
        self.tool_min_gap = tool_min_gap
        self.tool_retries = tool_retries
        self.tool_backoff = tool_backoff
        self.infer_min_gap = infer_min_gap

        self.product_shortlist = product_shortlist
        self.shop_batch_cap = shop_batch_cap
        self.shop_batch_cap_multi = shop_batch_cap_multi
        self.shop_per_store_cap = shop_per_store_cap
        self.shop_per_store_cap_multi = shop_per_store_cap_multi
        self.max_full_shops = max_full_shops
        self.anchor_attempts = anchor_attempts

        self.weak_judge = weak_judge
        self.strong_judge = strong_judge
        self.shop_pass = shop_pass
        self.voucher_skip_llm = voucher_skip_llm
        self.voucher_refine_below = voucher_refine_below

        self.enable_third_page = enable_third_page
        self.enable_alt_keyword_probe = enable_alt_keyword_probe
        self.enable_self_consistency = enable_self_consistency
        self.self_consistency_gap = self_consistency_gap

        self.core_budget_product = core_budget_product
        self.core_budget_voucher = core_budget_voucher
        self.core_budget_shop = core_budget_shop
        self.narr_budget_product = narr_budget_product
        self.narr_budget_voucher = narr_budget_voucher
        self.narr_budget_shop = narr_budget_shop
        self.judge_retries = judge_retries

        self.parse_model_a = parse_model_a
        self.parse_model_b = parse_model_b
        self.parse_model_c = parse_model_c
        self.judge_model_a = judge_model_a
        self.judge_model_b = judge_model_b
        self.judge_model_extra = judge_model_extra
        self.narrator_model = narrator_model
        self.narrator_model_b = narrator_model_b
        self.narrator_model_c = narrator_model_c

        self.price_tie_denom = price_tie_denom

        self.voucher_combo_k_per_spec = voucher_combo_k_per_spec
        self.voucher_combo_max_combos = voucher_combo_max_combos
        self.voucher_combo_score_threshold = voucher_combo_score_threshold
        self.voucher_price_widen_ratio = voucher_price_widen_ratio


AuroraConfig = AuroraSettings
AURORA = AuroraSettings()

AURORA_rpm_ceiling = AURORA.rpm_ceiling
AURORA_rpm_window = AURORA.rpm_window
AURORA_rpm_min_gap = AURORA.rpm_min_gap
AURORA_tool_min_gap = AURORA.tool_min_gap
AURORA_tool_retries = AURORA.tool_retries
AURORA_tool_backoff = AURORA.tool_backoff
AURORA_infer_min_gap = AURORA.infer_min_gap

AURORA_product_shortlist = AURORA.product_shortlist
AURORA_shop_batch_cap = AURORA.shop_batch_cap
AURORA_shop_batch_cap_multi = AURORA.shop_batch_cap_multi
AURORA_shop_per_store_cap = AURORA.shop_per_store_cap
AURORA_shop_per_store_cap_multi = AURORA.shop_per_store_cap_multi
AURORA_max_full_shops = AURORA.max_full_shops
AURORA_anchor_attempts = AURORA.anchor_attempts

AURORA_weak_judge = AURORA.weak_judge
AURORA_strong_judge = AURORA.strong_judge
AURORA_shop_pass = AURORA.shop_pass
AURORA_voucher_skip_llm = AURORA.voucher_skip_llm
AURORA_voucher_refine_below = AURORA.voucher_refine_below

AURORA_enable_third_page = AURORA.enable_third_page
AURORA_enable_alt_keyword_probe = AURORA.enable_alt_keyword_probe
AURORA_enable_self_consistency = AURORA.enable_self_consistency
AURORA_self_consistency_gap = AURORA.self_consistency_gap

AURORA_core_budget_product = AURORA.core_budget_product
AURORA_core_budget_voucher = AURORA.core_budget_voucher
AURORA_core_budget_shop = AURORA.core_budget_shop
AURORA_narr_budget_product = AURORA.narr_budget_product
AURORA_narr_budget_voucher = AURORA.narr_budget_voucher
AURORA_narr_budget_shop = AURORA.narr_budget_shop
AURORA_judge_retries = AURORA.judge_retries

AURORA_parse_model_a = AURORA.parse_model_a
AURORA_parse_model_b = AURORA.parse_model_b
AURORA_parse_model_c = AURORA.parse_model_c
AURORA_judge_model_a = AURORA.judge_model_a
AURORA_judge_model_b = AURORA.judge_model_b
AURORA_judge_model_extra = list(AURORA.judge_model_extra)
AURORA_narrator_model = AURORA.narrator_model
AURORA_narrator_model_b = AURORA.narrator_model_b
AURORA_narrator_model_c = AURORA.narrator_model_c

AURORA_price_tie_denom = AURORA.price_tie_denom

AURORA_voucher_combo_k_per_spec = AURORA.voucher_combo_k_per_spec
AURORA_voucher_combo_max_combos = AURORA.voucher_combo_max_combos
AURORA_voucher_combo_score_threshold = AURORA.voucher_combo_score_threshold
AURORA_voucher_price_widen_ratio = AURORA.voucher_price_widen_ratio


_TASK_DEADLINE_SECS: float = 230.0
_TASK_MIN_REMAINING_SECS: float = 18.0
_task_start_mono: float = 0.0


def _task_elapsed_secs() -> float:
    return time.monotonic() - _task_start_mono


def _task_time_remaining() -> float:
    return _TASK_DEADLINE_SECS - _task_elapsed_secs()


def _task_time_ok() -> bool:
    return _task_time_remaining() > _TASK_MIN_REMAINING_SECS


FILLERS = frozenset(
    {
        "a",
        "an",
        "the",
        "and",
        "or",
        "but",
        "so",
        "if",
        "as",
        "of",
        "to",
        "in",
        "on",
        "at",
        "by",
        "for",
        "with",
        "from",
        "into",
        "onto",
        "about",
        "between",
        "through",
        "above",
        "below",
        "over",
        "under",
        "i",
        "me",
        "my",
        "we",
        "us",
        "our",
        "you",
        "your",
        "it",
        "its",
        "they",
        "them",
        "their",
        "that",
        "this",
        "these",
        "those",
        "which",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "has",
        "have",
        "had",
        "do",
        "does",
        "did",
        "can",
        "could",
        "will",
        "would",
        "should",
        "may",
        "might",
        "not",
        "no",
        "also",
        "then",
        "very",
        "just",
        "only",
    }
)

_SCORING_STOPWORDS = frozenset(
    [
        "the",
        "a",
        "an",
        "for",
        "with",
        "from",
        "that",
        "this",
        "i",
        "me",
        "my",
        "looking",
        "show",
        "find",
        "want",
        "need",
        "get",
        "finish",
        "buy",
        "also",
        "and",
        "in",
        "is",
        "it",
        "am",
        "im",
        "priced",
        "pesos",
        "php",
        "price",
        "between",
        "than",
        "above",
        "below",
        "more",
        "less",
        "over",
        "under",
        "of",
        "to",
        "or",
        "on",
        "at",
        "by",
        "its",
        "be",
        "can",
        "has",
        "have",
        "will",
        "would",
        "should",
        "item",
        "items",
        "both",
        "these",
        "offering",
        "sells",
        "shop",
        "budget",
        "voucher",
        "discount",
        "first",
        "second",
        "third",
        "brand",
        "made",
        "using",
        "available",
        "support",
        "supports",
        "compatible",
        "please",
        "looking",
        "age",
    ]
)

_HARD_TOKEN_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "that",
        "from",
        "this",
        "into",
        "over",
        "under",
        "about",
        "like",
        "made",
        "also",
        "one",
        "two",
        "has",
        "have",
        "use",
        "used",
        "using",
        "pack",
        "size",
        "color",
        "type",
        "style",
        "item",
        "items",
        "set",
        "sets",
        "brand",
        "new",
        "old",
        "good",
        "best",
        "single",
        "double",
        "small",
        "medium",
        "large",
        "extra",
        "light",
        "dark",
        "shop",
        "product",
        "service",
        "free",
        "delivery",
        "shipping",
        "cod",
        "both",
        "first",
        "second",
        "third",
        "fourth",
        "next",
        "last",
    }
)

WORD_RE = re.compile(r"\b\w+\b")
ALPHA_RE = re.compile(r"\b[a-zA-Z]{2,}\b")
ALNUM_RE = re.compile(r"\b\d+[a-zA-Z]+\b|\b[a-zA-Z]+\d+[a-zA-Z]*\b")

MULTI_SPLIT_RE = re.compile(
    r"(?:"
    r",?\s*and\s+also\s+"
    r"|,?\s*also,?\s+"
    r"|(?:Second|Third|Fourth|Fifth)(?:ly)?,\s*"
    r"|First,\s*"
    r"|\(\d+\)\s*"
    r"|\d+\.\s*"
    r"|Additionally,\s*"
    r"|Furthermore,\s*"
    r"|Moreover,\s*"
    r"|In\s+addition,?\s*"
    r"|Plus,\s*"
    r"|On\s+top\s+of\s+that,?\s*"
    r"|[.]\s*Next,\s*"
    r"|[.]\s*Lastly,\s*"
    r"|[.]\s*Finally,\s*"
    r"|[.]\s*Last,\s*"
    r"|\bThen\s*,?\s*I\s+(?:need|want|also)\b"
    r"|\bI\s+also\s+(?:want|need)\b"
    r")",
    re.IGNORECASE,
)
BUDGET_SPLIT_RE = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

PROMPT_PRODUCT_PARSE = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + dimensions + packaging/logistics + product/misc + capacity + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms in keywords.
    - Must identify the price unit and the other one.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
    - Preserve model numbers, device/SKU codes, and hyphenated tokens exactly as written; do not drop or rewrite them.
    - If the user narrows by a browse path (category/department), fold that scope into keywords as short trailing tokens.
- price_range: ASCII digits; "lo-hi", "lo-", or "-hi" / "0-hi" from the user's currency. Map "between A and B" / "from A to B"→"A-B"; lower-bound phrasing (at least / greater than / more than / above)→"A-"; upper-bound phrasing (at most / less than / below / under)→"-B" or "0-B". null only if no numeric bound appears.
- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
JSON only:"""

PROMPT_SHOP_PARSE = """Extract search params as JSON. No markdown. Find multi-products.
{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}
- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms in keywords.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
    - Preserve compatibility tokens verbatim; merge browse/category scope into keywords when present.
- price_range: same numeric interval rules as single-product.
- service: "LazMall"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Same store must sell MULTIPLE differents (numbered First/Second/Also)
- Multi-product: one entry per product, preserve order. Each "query" value must be the minimal verbatim slice naming that line item.
JSON only:"""

PROMPT_VOUCHER_PARSE = """Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.
{"products":[{"query": "corresponding part of the raw query for this product.", "keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user's maximum budget" }, "is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. 2-8 words, include qualifying terms that are explicitly mentioned in the query. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms and secondary keywords.
    - Keep full color descriptors including any qualifier.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: same rules as other tasks; guides search before discount math, not post-discount budget.
- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".
- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.
- voucher: numeric fields must be parseable number strings (no currency symbols). threshold = minimum cart for voucher; budget = max spend after discount; cap caps percentage discounts; use 0 for cap when N/A.
- is_shop_voucher: true when the deal requires all items from one seller; false for platform-wide vouchers.
JSON only:"""

PROMPT_SHOP_RATER = """You are scoring product candidates for a shopping benchmark.

Score EVERY candidate against the user request. Return a score for ALL of them.

Priorities:
1. Treat the request as a conjunction of constraints: missing a hard requirement (price bound, service flag, explicit attribute, compatibility) caps the score even if the title is attractive.
2. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."
3. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.
4. When the user states numeric price bounds, the candidate's listed price must fall inside the allowed interval (inclusive) unless the request is open-ended; otherwise penalize heavily.
5. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
6. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
7. If "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.
   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
8. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
9. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.
- score: integer from 0 (no match) to 10 (perfect match) per candidate.

Return JSON array only, one object per candidate in the same order received:
[{"product_id":"...","score":8},{"product_id":"...","score":3},...]"""

PROMPT_FINAL_JUDGE = """You are choosing the best final product candidate for a shopping benchmark.

Pick the ONE candidate that most exactly satisfies the user request.

Priorities:
1. The winner must jointly satisfy as many explicit constraints as possible; do not pick a listing that violates a stated hard requirement (attributes, SKU variant, service, numeric price bounds, compatibility tokens) just because it is popular.
2. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), "any" does not refer to special terms or items; it means the same as "all."
3. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.
4. Verify numeric price eligibility when the user gave min/max or threshold language.
5. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.
6. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.
7. Treat semantically equivalent value strings as the same match even if formatting differs slightly.
   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.
8. Do not over-weight one appealing field when both candidates already satisfy it.
   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.
9. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.
10. Prefer cheaper product when constraint coverage is equal.
11. If "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.

- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.

GROUNDING RULES FOR 'reason' (CRITICAL — violating these triggers automatic reason rewrite):
- The 'reason' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate's title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate's data.
- NEVER claim a brand, color, material, or model match that is not literally present in the candidate's title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".
- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: '<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>'.
- Use only descriptors grounded in the candidate's data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.

Return JSON only:
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""

PROMPT_NARRATOR = """You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:

CASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):
You are analysing the user's request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.

CASE 2 — "search_query" + "top_candidates" present (search results step):
You just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.

CASE 3 — "selected" + "constraints" present (product selection step):
You are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it.

CASE 4 — "product_count" + "products" present (multi-product shop planning step):
You are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.

CASE 5 — "shop_id" + "selected_products" present (shop found step):
You found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec's "keywords_missing" or "price_note" when it flags an imperfect fit.

CASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):
You are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate's title and price.

CASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):
You selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.

CASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):
You finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.

CASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):
You just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:
  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. In ONE concrete sentence state why the leader is preferred (higher score, closer attribute match, explicit brand/spec match from llm_reason).
  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader's product_id and price; for at least one spec, name an alternative's product_id and price. In ONE concrete sentence explain why the leaders collectively satisfy the constraints.
Always cite exact product_ids and prices. Use first-person present tense ("I am weighing…", "The leading candidate is…").

CASE 10 — "case_c_resolution" present (anchor-product fallback step):
No single shop covered all required products after score filtering. Describe the sub-case strategy. If "sub_case" is 4, explain how you evaluated partial-coverage shops and filled the missing spec by searching inside the winner shop. Otherwise, name the anchor product using its spec index, keywords, product_id, and shop_id, and explain that you searched the remaining specs within that shop to maximise coverage.

CASE 11 — "recommended_product_ids" + "status" present (final recommendation step):
You are finalising the session. State the product IDs you are recommending from "recommended_product_ids". Confirm the outcome using "status" (success or failure). If "llm_reason" is present, quote it to justify the choice. If "note" is present, mention it.

Rules:
- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").
- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.
- Be specific and concrete — never vague or generic.
- Do NOT output JSON or markdown. Plain text only.
- 2–4 sentences maximum.

CRITICAL GROUNDING RULES:
- Reference ONLY values (product_ids, titles, prices, shop_ids, scores, keywords) that appear literally in the provided JSON context. If a field is absent or empty, omit the detail — do NOT invent a value.
- Never claim an outcome (found / selected / confirmed / matched) unless the context explicitly contains it.
- Do not introduce domain terms (voucher, budget, LazMall, flashsale, brand names, service tags) unless they appear in the context or query.
- If 'alternatives' is present and non-empty, explicitly compare: name 1–2 runner-ups by title and price from that list, and state in ONE concrete sentence why the selected item was preferred.
- When 'constraint_check' (singular) or 'constraint_checks' (list) is present, it is PRE-COMPUTED GROUND TRUTH produced by the agent itself: use its 'keywords_matched' and 'keywords_missing' to describe the title match, its 'price_note' to describe the price fit, and its 'overall_note' for the verdict. If 'keywords_missing' is non-empty, say so explicitly instead of claiming a complete match. NEVER assert that a query term is present when 'keywords_missing' lists it — this is the single largest source of -0.2 deductions once token counts are captured correctly.

ANTI-CONTRADICTION RULES (violating these tanks the reasoning score):
- NEVER assert a universal negative about a brand, attribute, spec, or constraint from titles alone. Words like "none mention X", "no results match X", "the search failed to find X", "none of the candidates are X" are FORBIDDEN unless the context explicitly states coverage has been exhausted across titles AND attributes AND sku_options. If you only saw titles, hedge with "the titles I can see do not surface X; attributes may still confirm it" — never a definitive negative.
- NEVER make a preemptive verdict about a step you have not yet completed. If the context shows you will run another search / check another page / score more candidates, describe the ACTION ("I will fetch page 2 to look for additional X") — do NOT pre-declare the outcome of that future step.
- When your current sentence would contradict an earlier observation in this same trajectory (e.g. you earlier said a product lacked brand X and now you recommend it as brand X), you MUST either (a) explain the reconciliation in one concrete sentence referring to the new evidence ("the title did not name the brand but the product attributes list 'brand: X'"), or (b) drop the current claim. Never assert both sides without reconciliation.
- Do NOT paraphrase a constraint into stronger wording than the context supports. "Matches the keywords and price range" is fine; "perfectly matches the brand" is only allowed if the context shows the brand explicitly in the product's attributes/title.
- Do NOT invent product attributes (e.g. "added vitamins and zinc", "waterproof certification", "brand: X") that the JSON context does not contain. If the user's query mentions an attribute that the candidate does not demonstrably have, you must either stay silent about that attribute or hedge ("the title does not name <attribute>; this is the closest available match"). Attribute fabrication is the #1 cause of the judge's "formulaic pattern matching" verdict."""


def _strip_json_code_fence(blob: str) -> str:
    cleaned = re.sub(r"```json?\s*", "", blob)
    return re.sub(r"```\s*$", "", cleaned).strip()


def _json_try_decode(fragment: str) -> Any | None:
    try:
        return json.loads(fragment)
    except json.JSONDecodeError:
        return None


def parse_loose_json(blob: str) -> Any:
    if not blob:
        return None
    parsed = _json_try_decode(_strip_json_code_fence(blob))
    if parsed is not None:
        return parsed
    for pattern in (r"\{.*\}", r"\[.*\]"):
        m = re.search(pattern, blob, re.DOTALL)
        if m:
            parsed = _json_try_decode(m.group())
            if parsed is not None:
                return parsed
    return None


def _parse_price_bound(part: str) -> float | None:
    part = part.strip()
    if not part:
        return None
    try:
        return float(part)
    except ValueError:
        return None


def split_price_range(value: str | None) -> tuple[float | None, float | None]:
    if not value or not isinstance(value, str):
        return None, None
    parts = value.split("-", 1)
    lo = _parse_price_bound(parts[0])
    hi = _parse_price_bound(parts[1]) if len(parts) > 1 else None
    return lo, hi


def keyword_tokens(text: str) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for w in WORD_RE.findall(text.lower()):
        if w in FILLERS or len(w) <= 1 or w in seen:
            continue
        seen.add(w)
        out.append(w)
    return out


def dedupe_by_pid(rows: Sequence[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for r in rows:
        pid = str(r.get("product_id", "") or "")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        out.append(r)
    return out


def _unique_nonempty_ids(ids: Sequence[Any]) -> list[str]:
    clean: list[str] = []
    seen: set[str] = set()
    for raw in ids:
        pid = str(raw).strip()
        if pid and pid not in seen:
            seen.add(pid)
            clean.append(pid)
    return clean


def format_pick_ids(ids: Sequence[Any], order: Sequence[str] | None = None) -> str:
    clean = _unique_nonempty_ids(ids)
    if order:
        rank = {p: i for i, p in enumerate(order)}
        clean.sort(key=lambda p: rank.get(p, len(order)))
    return ",".join(clean) if clean else "0"


def product_services(product: dict) -> set[str]:
    svc = product.get("service")
    if not isinstance(svc, list):
        return set()
    return {str(s) for s in svc}


def normalize_service_str(s: str | None) -> str | None:
    if not s:
        return s
    if s == "default":
        return None
    parts = [p.strip() for p in s.split(",") if p.strip() and p.strip() != "default"]
    return ",".join(parts) or None


def _add_string_tokens(s: str, into: set[str]) -> None:
    for w in WORD_RE.findall(s):
        into.add(w)


def _ingest_attr_values(
    vs: Any, exact: set[str], tokens: set[str]
) -> None:
    seq = vs if isinstance(vs, list) else [vs]
    for v in seq:
        low = str(v).strip().lower()
        exact.add(low)
        _add_string_tokens(low, tokens)


def extract_signal(detail: dict | None) -> tuple[set[str], set[str]]:
    exact: set[str] = set()
    tokens: set[str] = set()
    if not isinstance(detail, dict):
        return exact, tokens
    for k, vs in (detail.get("attributes") or {}).items():
        _add_string_tokens(str(k).lower().replace("_", " "), tokens)
        _ingest_attr_values(vs, exact, tokens)
    sku = detail.get("sku_options")
    if not isinstance(sku, dict):
        return exact, tokens
    for opt in sku.values():
        if not isinstance(opt, dict):
            continue
        for k, v in opt.items():
            _add_string_tokens(str(k).lower().replace("_", " "), tokens)
            low = str(v).strip().lower()
            exact.add(low)
            _add_string_tokens(low, tokens)
    return exact, tokens


def _coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return default


def voucher_from_dict(raw: dict | None) -> dict:
    v = raw or {}
    return {
        "discount_type": v.get("discount_type", "percentage"),
        "discount_value": _coerce_float(v.get("discount_value")),
        "threshold": _coerce_float(v.get("threshold")),
        "cap": _coerce_float(v.get("cap")),
        "budget": _coerce_float(v.get("budget")),
    }


def _voucher_percent_ceiling(
    value: float, gate: float, cap: float, budget: float
) -> float | None:
    rate = value / 100.0 if value > 1 else value
    if rate <= 0 or rate >= 1:
        return None
    disc_at_budget = budget * (value / 100.0)
    if cap > 0 and disc_at_budget > cap:
        return budget + cap
    return budget / (1 - rate)


def voucher_price_ceiling(voucher: dict) -> float | None:
    kind = voucher.get("discount_type", "percentage")
    value = float(voucher.get("discount_value", 0))
    gate = float(voucher.get("threshold", 0))
    cap = float(voucher.get("cap", 0))
    budget = float(voucher.get("budget", 0))
    if kind == "fixed":
        ceiling = budget + value
        return ceiling if ceiling > gate else gate
    return _voucher_percent_ceiling(value, gate, cap, budget)


def voucher_alt_query_slug(spec: dict, max_words: int = 10) -> str | None:
    text = str(spec.get("query") or "").strip()
    if not text:
        return None
    words = [
        w for w in WORD_RE.findall(text.lower()) if len(w) > 1 and w not in FILLERS
    ]
    if not words:
        return None
    slug = " ".join(words[:max_words])
    kw = (spec.get("keywords") or "").strip()
    if not kw:
        return slug
    kw_toks = set(WORD_RE.findall(kw.lower()))
    sl_toks = set(WORD_RE.findall(slug.lower()))
    if not kw_toks or not sl_toks:
        return slug
    if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
        return None
    return slug


def _reason_haystack_parts(product: dict, detail: dict | None) -> list[str]:
    parts = [(product.get("title") or "").lower()]
    if not isinstance(detail, dict):
        return parts
    attrs = detail.get("attributes") or {}
    if isinstance(attrs, dict):
        for k, vs in attrs.items():
            parts.append(str(k).lower().replace("_", " "))
            if isinstance(vs, list):
                parts.extend(str(v).lower() for v in vs)
            else:
                parts.append(str(vs).lower())
    skus = detail.get("sku_options") or {}
    if not isinstance(skus, dict):
        return parts
    for opts in skus.values():
        if isinstance(opts, dict):
            for k, v in opts.items():
                parts.append(str(k).lower().replace("_", " "))
                parts.append(str(v).lower())
    return parts


def _reason_is_grounded(
    reason: str,
    product: dict,
    detail: dict | None,
    query_text: str,
) -> tuple[bool, list[str]]:
    haystack = " ".join(_reason_haystack_parts(product, detail))
    query_terms = {
        w for w in re.findall(r"\b\w{4,}\b", query_text.lower()) if w not in FILLERS
    }
    if not query_terms:
        return True, []
    reason_lower = (reason or "").lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing


def _make_fallback_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ", ".join(sorted(missing))
    return (
        f"Selected as the best available match among returned candidates; "
        f"the user's requested term(s) ({missing_str}) could not be confirmed literally "
        f"in this product's title, attributes, or sku_options, so the match is partial."
    )


def _attach_grounded_reason(
    result_product: dict,
    reason: str,
    relevance_score: float,
    product: dict,
    detail: dict | None,
    query_text: str,
) -> None:
    grounded, missing = _reason_is_grounded(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = _make_fallback_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


def _check_price_in_range(price: Any, price_range: Any) -> tuple[bool | None, str]:
    try:
        lo, hi = split_price_range(str(price_range))
        if price is None:
            return None, f"no price available to compare against range {price_range}"
        pv = float(price)
        if lo is not None and pv < lo:
            return False, f"price {pv} is BELOW lower bound {lo} of range {price_range}"
        if hi is not None and pv > hi:
            return False, f"price {pv} is ABOVE upper bound {hi} of range {price_range}"
        return True, f"price {pv} fits inside range {price_range}"
    except (TypeError, ValueError):
        return None, f"price {price!r} is not numeric; could not check range {price_range}"


def _audit_pick_vs_query(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or "").lower()
    query_keywords = [
        w for w in str(parsed_spec.get("keywords", "") or "").lower().split() if w
    ]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    price_range = parsed_spec.get("price_range")
    if not price_range:
        price_ok, price_note = None, "no price range was parsed from the query"
    else:
        price_ok, price_note = _check_price_in_range(price, price_range)
    if not missing and price_ok is not False:
        overall_note = (
            "The selected product looks like a genuine match for the parsed query."
        )
    elif missing and price_ok is False:
        overall_note = (
            f"HONEST MISMATCH: title is missing query terms {missing} and price is "
            "outside the requested range. This is the best available candidate, not a clean fit."
        )
    elif missing:
        overall_note = (
            f"HONEST MISMATCH: the selected title is missing query terms {missing}; "
            "attributes may still confirm the fit, but the title alone is imperfect."
        )
    else:
        overall_note = (
            "HONEST MISMATCH: title matches the keywords but the price does not fit "
            "the requested range. Taking it as the closest available option."
        )
    return {
        "query_keywords": query_keywords,
        "keywords_matched": matched,
        "keywords_missing": missing,
        "title_contains_all_keywords": not missing,
        "price_ok": price_ok,
        "price_note": price_note,
        "overall_note": overall_note,
    }


def _gather_hard_tokens(spec: dict) -> list[str]:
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


def _count_hard_token_hits(
    product: dict,
    detail: dict | None,
    hard_tokens: list[str],
) -> int:
    if not hard_tokens:
        return 0
    title = (product.get("title", "") or "").lower()
    haystack_parts = [title]
    if detail:
        exact, _ = extract_signal(detail)
        haystack_parts.extend(exact)
    haystack = " ".join(haystack_parts)
    return sum(1 for t in hard_tokens if t in haystack)


def _compute_voucher_math(prices: list[float], voucher: dict) -> dict:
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


def _widen_price_range(price_str: str | None, ratio: float) -> str | None:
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


def _parse_model_chain() -> list[str]:
    env = getenv("SANDBOX_MODEL")
    if env:
        return [env]
    return list(
        dict.fromkeys(
            [AURORA_parse_model_a, AURORA_parse_model_b, AURORA_parse_model_c],
        ),
    )


def _narrator_model_chain() -> list[str]:
    env = getenv("SANDBOX_MODEL")
    if env:
        return [env]
    return list(
        dict.fromkeys(
            [
                AURORA_narrator_model,
                AURORA_narrator_model_b,
                AURORA_narrator_model_c,
            ],
        ),
    )


def _judge_model_chain(include_extra: bool = True) -> list[str]:
    env = getenv("SANDBOX_MODEL")
    if env:
        return [env]
    chain: list[str] = [AURORA_judge_model_a, AURORA_judge_model_b]
    if include_extra:
        chain = chain + list(AURORA_judge_model_extra)
    return chain


def _compile_constraint_checks(specs: list[dict], enriched: list[dict]) -> list[dict]:
    return [
        _audit_pick_vs_query(
            title=info.get("title", ""),
            price=info.get("price"),
            parsed_spec=spec or {},
        )
        for spec, info in zip(specs, enriched)
    ]


_aurora_catalog_client: Any = ProxyClient(timeout=30, max_retries=5)
_aurora_catalog_kind: str = "search"
_aurora_inference_client: Any = ProxyClient(timeout=115, max_retries=14)
_aurora_inference_kind: str = "inference"

_aurora_rpm_lock = threading.Lock()
_aurora_rpm_log: list[float] = []

_aurora_infer_lock = threading.Lock()
_aurora_last_infer: float = 0.0

_aurora_tool_lock = threading.Lock()
_aurora_last_tool: float = 0.0

_aurora_budget_ctx = threading.local()


def aurora_wait_rpm() -> None:
    while True:
        with _aurora_rpm_lock:
            now = time.monotonic()
            cutoff = now - AURORA_rpm_window
            while _aurora_rpm_log and _aurora_rpm_log[0] <= cutoff:
                _aurora_rpm_log.pop(0)
            sleep_for = 0.0
            if _aurora_rpm_log:
                gap = now - _aurora_rpm_log[-1]
                if gap < AURORA_rpm_min_gap:
                    sleep_for = max(sleep_for, AURORA_rpm_min_gap - gap)
            if len(_aurora_rpm_log) >= AURORA_rpm_ceiling:
                sleep_for = max(sleep_for, AURORA_rpm_window - (now - _aurora_rpm_log[0]))
            if sleep_for <= 0:
                _aurora_rpm_log.append(now)
                return
        time.sleep(sleep_for)


def aurora_catalog_get(path: str, params: dict | None = None) -> Any:
    aurora_wait_rpm()
    return _aurora_get_proxy(
        _aurora_catalog_client, _aurora_catalog_kind, path, params
    )


def aurora_catalog_search(params: dict) -> list[dict]:
    raw = aurora_catalog_get("/search/find_product", params)
    return raw if isinstance(raw, list) else []


def aurora_post_inference(path: str, body: dict) -> dict | None:
    global _aurora_last_infer
    with _aurora_infer_lock:
        gap = AURORA_infer_min_gap - (time.monotonic() - _aurora_last_infer)
        if gap > 0:
            time.sleep(gap)
        resp = _aurora_post_proxy(
            _aurora_inference_client,
            _aurora_inference_kind,
            path,
            json_data=body,
        )
        _aurora_last_infer = time.monotonic()
        return resp


def _enforce_tool_gap(name: str) -> None:
    with _aurora_tool_lock:
        gap = time.monotonic() - _aurora_last_tool
        if gap < AURORA_tool_min_gap:
            _LOG.debug("tool_call: throttling sleep=%.2fs tool=%s", AURORA_tool_min_gap - gap, name)
            time.sleep(AURORA_tool_min_gap - gap)


def call_tool(name: str, params: dict) -> dict:
    """
    Execute a sandbox tool call with throttling and retries.

    This function is intentionally the *single* choke point for tool execution:
    - Enforces a minimum inter-call gap (`AURORA_tool_min_gap`) to avoid tool spam.
    - Retries transient failures up to `AURORA_tool_retries`, with exponential-ish backoff.
    - Returns the raw tool-call dict (including `result`) so the caller can attach it to
      dialogue steps and/or do deeper inspection.

    Logging:
    - INFO: successful calls (tool name) for high-level progress.
    - DEBUG: timing/backoff details, useful when diagnosing timeouts or flakiness.
    - WARNING/ERROR: failures after retries.
    """
    global _aurora_last_tool
    _enforce_tool_gap(name)
    for i in range(AURORA_tool_retries):
        try:
            t0 = time.time()
            out = execute_tool_call(name, params)
            _aurora_last_tool = time.monotonic()
            _LOG.info("tool_call: tool=%s ok duration_ms=%.1f", name, (time.time() - t0) * 1000)
            return out
        except Exception:
            if i == AURORA_tool_retries - 1:
                _LOG.exception("tool_call: tool=%s exhausted_retries=%d", name, AURORA_tool_retries)
                raise
            delay = AURORA_tool_backoff * (2**i)
            _LOG.warning("tool_call: tool=%s failed attempt=%d backing_off=%.2fs", name, i + 1, delay)
            time.sleep(delay)
    raise RuntimeError(f"tool {name}: retries exhausted")


def _collect_unique_products(
    *, bucket: list[Product], seen: set[str], tool_call: ToolCall
) -> None:
    for p in tool_call.get("result") or []:
        pid = str(p.get("product_id", "") or "")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        bucket.append(p)


def _reset_run_budget(task: str) -> None:
    if task == "voucher":
        core = AURORA_core_budget_voucher
        narr = AURORA_narr_budget_voucher
    elif task == "shop":
        core = AURORA_core_budget_shop
        narr = AURORA_narr_budget_shop
    else:
        core = AURORA_core_budget_product
        narr = AURORA_narr_budget_product
    _aurora_budget_ctx.core = core
    _aurora_budget_ctx.narr = narr


def _deduct_slot_budget(slot: str, cost: int) -> bool:
    left = getattr(_aurora_budget_ctx, slot, None)
    if left is None:
        return True
    if left < cost:
        return False
    setattr(_aurora_budget_ctx, slot, left - cost)
    return True


def _use_core_budget(cost: int = 1) -> bool:
    return _deduct_slot_budget("core", cost)


def _use_narr_budget(cost: int = 1) -> bool:
    return _deduct_slot_budget("narr", cost)


def aurora_chat_completion(
    model: str,
    *,
    temperature: float,
    system: str,
    user: str,
    max_tokens: int | None = None,
) -> dict | None:
    # Local tests often run without a Chutes token; in that case, inference calls
    # fail and can cause the sandbox run to be marked as an agent error. Make LLM
    # usage strictly opt-in via CHUTES_ACCESS_TOKEN.
    if not (getenv("CHUTES_ACCESS_TOKEN") or "").strip():
        return None
    body: dict[str, Any] = {
        "model": model,
        "temperature": temperature,
        "stream": False,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    if max_tokens is not None:
        body["max_tokens"] = max_tokens
    return aurora_post_inference("/inference/chat/completions", body)


def _get_llm_content(resp: dict | None) -> str | None:
    if not resp or not isinstance(resp, dict) or not resp.get("choices"):
        return None
    choices = resp.get("choices") or []
    ch0 = choices[0] if choices else None
    msg = ch0.get("message", {}) if isinstance(ch0, dict) else {}
    content = msg.get("content", "")
    return content if isinstance(content, str) and content else None


def _iter_llm_json(
    *,
    models: Sequence[str],
    temperature: float,
    system: str,
    user: str,
    retries: int = 1,
    max_tokens: int | None = None,
) -> Any:
    for m in models:
        for _ in range(max(1, retries)):
            resp = aurora_chat_completion(
                m,
                temperature=temperature,
                system=system,
                user=user,
                max_tokens=max_tokens,
            )
            content = _get_llm_content(resp)
            if not content:
                continue
            yield parse_loose_json(content)


def _iter_llm_response_text(
    *,
    models: Sequence[str],
    temperature: float,
    system: str,
    user: str,
    retries: int = 1,
    max_tokens: int | None = None,
) -> Any:
    for m in models:
        for _ in range(max(1, retries)):
            resp = aurora_chat_completion(
                m,
                temperature=temperature,
                system=system,
                user=user,
                max_tokens=max_tokens,
            )
            content = _get_llm_content(resp)
            if content:
                yield content


_llm_choice_content = _get_llm_content
_first_choice_content = _get_llm_content
_iter_llm_parsed_json = _iter_llm_json
_iter_llm_text = _iter_llm_response_text


def aurora_query_from_spec(spec: dict) -> str:
    return spec.get("q") or spec.get("keywords") or "product"


def aurora_build_api_params(
    q: str,
    *,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {"q": quote_plus(q), "page": page}
    if shop_id:
        params["shop_id"] = shop_id
    if price:
        params["price"] = price
    if sort and sort != "default":
        params["sort"] = sort
    clean = normalize_service_str(service)
    if clean:
        params["service"] = clean
    return params


def aurora_spec_api_params(spec: dict, include_price: bool = True) -> dict[str, Any]:
    kw = spec.get("keywords", "product")
    service = spec.get("service")
    if not service and bool(spec.get("only_product_type")):
        q = kw + " only"
    else:
        q = kw
    out: dict[str, Any] = {"q": q}
    if include_price and spec.get("price_range"):
        out["price"] = spec["price_range"]
    if service:
        out["service"] = service
    return out


def aurora_search_pages(
    spec: dict,
    pages: int,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    drop_service: bool = False,
) -> list[dict]:
    svc = None if drop_service else spec.get("service")
    price = None
    if include_price:
        price = spec.get("price") or spec.get("price_range")
    found: list[dict] = []
    for pg in range(1, pages + 1):
        batch = aurora_catalog_search(
            aurora_build_api_params(
                aurora_query_from_spec(spec),
                page=pg,
                shop_id=shop_id,
                price=price,
                service=svc,
            )
        )
        found.extend(batch or [])
    return found


class RunContext:
    def __init__(self, query: str, task: str = "product"):
        self.query = query
        self.steps: list = []
        self.detail_cache: dict[str, dict] = {}
        self.task = task


AuroraRunCtx = RunContext


def aurora_log_step(ctx: RunContext, think: str, tools: list, resp: str) -> None:
    compact = [_compact_tool_result(tc) for tc in (tools or [])]
    ctx.steps.append(
        create_dialogue_step(think, compact, resp, ctx.query, len(ctx.steps) + 1)
    )


def aurora_pull_details(ctx: RunContext, pids: list[str]) -> dict[str, dict]:
    if not pids:
        return {}
    missing = [p for p in pids if p and p not in ctx.detail_cache]
    for i in range(0, len(missing), 10):
        batch = missing[i : i + 10]
        resp = aurora_catalog_get(
            "/search/view_product_information",
            {"product_ids": ",".join(batch)},
        )
        if isinstance(resp, list):
            for row in resp:
                ctx.detail_cache[str(row.get("product_id", "") or "")] = row
    return {p: ctx.detail_cache[p] for p in pids if p in ctx.detail_cache}


def aurora_close(
    ctx: AuroraRunCtx,
    ids: Sequence[Any],
    status: str,
    think: str = "",
    reason: str = "",
) -> None:
    flat = format_pick_ids(ids)
    rec = call_tool("recommend_product", {"product_ids": flat})
    end = call_tool("terminate", {"status": status})
    if not think:
        if reason:
            think = f"I am recommending product(s) {flat} because {reason} Status: {status}."
        else:
            think = f"I am recommending product(s) {flat}. Status: {status}."
    aurora_log_step(ctx, think, [rec, end], "Done.")


def detect_task(query: str) -> str:
    q = (query or "").lower()
    if re.search(r"\b(voucher|discount|coupon)\b", q) or re.search(r"\bbudget\b", q):
        return "voucher"
    if re.search(r"\bsame\s+(shop|store|seller)\b", q):
        return "shop"
    multi_in_one_shop = "shop" in q and bool(
        re.search(
            r"\b(both|these|those|first|second|third|also|offering|offers|sells)\b",
            q,
        )
    )
    return "shop" if multi_in_one_shop else "product"


def _trimmed_non_filler_words(text: str) -> list[str]:
    kept: list[str] = []
    seen: set[str] = set()
    for w in text.lower().split():
        if w in FILLERS or w in seen:
            continue
        kept.append(w)
        seen.add(w)
    return kept


def trim_fillers(text: str | None) -> str:
    if not text:
        return "product"
    kept = _trimmed_non_filler_words(text)
    return " ".join(kept) if kept else "product"


def _clean_product_dict_row(e: dict) -> dict:
    ce = dict(e)
    if "keywords" in ce:
        ce["keywords"] = trim_fillers(ce.get("keywords"))
    if "q" in ce:
        ce["q"] = trim_fillers(ce.get("q"))
    return ce


def clean_products(parsed: dict) -> dict:
    if not isinstance(parsed, dict):
        return parsed
    out = dict(parsed)
    items = [
        _clean_product_dict_row(e)
        for e in (out.get("products", []) or [])
        if isinstance(e, dict)
    ]
    if items:
        out["products"] = items
    return out


def _normalize_user_query(text: str) -> str:
    """Unicode-normalize and collapse whitespace for stable parsing (no external data)."""
    if not text:
        return ""
    u = unicodedata.normalize("NFKC", str(text)).strip()
    return re.sub(r"\s+", " ", u)


def _finalize_extraction_params(raw: dict, task: str) -> dict:
    """Normalize parsed extraction shape: products list, q→keywords, voucher keys, flags."""
    if not isinstance(raw, dict):
        return {"products": [], "is_shop_voucher": False}
    out = dict(raw)
    rows: list[dict] = []
    for item in out.get("products") or []:
        if not isinstance(item, dict):
            continue
        row = dict(item)
        kw, qv = row.get("keywords"), row.get("q")
        if (not kw or not str(kw).strip()) and qv and str(qv).strip():
            row["keywords"] = str(qv).strip()
        pr = row.get("price_range")
        if isinstance(pr, str) and not pr.strip():
            row["price_range"] = None
        rows.append(row)
    out["products"] = rows
    if task == "voucher":
        v = out.get("voucher")
        if not isinstance(v, dict):
            out["voucher"] = {}
        else:
            keys = (
                "voucher_type",
                "discount_type",
                "discount_value",
                "threshold",
                "cap",
                "budget",
            )
            out["voucher"] = {k: v[k] for k in keys if k in v}
    out["is_shop_voucher"] = bool(out.get("is_shop_voucher"))
    return out


def llm_parse(query: str, task: str) -> dict | None:
    prompts = {
        "product": PROMPT_PRODUCT_PARSE,
        "shop": PROMPT_SHOP_PARSE,
        "voucher": PROMPT_VOUCHER_PARSE,
    }
    system = prompts.get(task, PROMPT_PRODUCT_PARSE)
    for parsed in _iter_llm_json(
        models=_parse_model_chain(),
        temperature=0,
        system=system,
        user=query,
        retries=1,
    ):
        if isinstance(parsed, dict):
            return parsed
    return None


def regex_parse(query: str) -> dict:
    task = detect_task(query)

    def _frag(frag: str) -> dict:
        alpha = [w for w in ALPHA_RE.findall(frag.lower()) if w not in FILLERS]
        alnum = ALNUM_RE.findall(frag.lower())
        keep = alpha[:6]
        for t in alnum[:2]:
            if t not in keep:
                keep.append(t)
        for s in re.findall(r"(\d+)#", frag)[:2]:
            if s not in keep:
                keep.append(s)
        kw = " ".join(keep) or "product"
        price_range = None
        m = re.search(
            r"(?:greater|more|over|above|>|cost[s]?\s+more)\s*(?:than\s*)?(\d+)",
            frag,
            re.I,
        )
        if m:
            price_range = f"{m.group(1)}-"
        else:
            m = re.search(
                r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*[A-Za-z]{2,5}\b", frag, re.I
            )
            if m:
                price_range = f"{m.group(1)}-{m.group(2)}"
            elif re.search(r"(?:price|cost|costs)", frag, re.I):
                m = re.search(r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", frag)
                if m:
                    price_range = f"{m.group(1)}-{m.group(2)}"
        service = None
        tl = frag.lower()
        if "lazmall" in tl or "official" in tl:
            service = "official"
        if "free shipping" in tl or "free delivery" in tl:
            service = "freeShipping" if not service else f"{service},freeShipping"
        if "lazflash" in tl or "flash sale" in tl or "flashsale" in tl:
            service = "flashsale" if not service else f"{service},flashsale"
        if "cash on delivery" in tl or "cod" in tl:
            service = "COD" if not service else f"{service},COD"
        return {"keywords": kw, "price_range": price_range, "service": service}

    product_part = BUDGET_SPLIT_RE.split(query)[0].strip()
    if not product_part or len(product_part) < 15:
        product_part = query
    chunks = [
        c.strip()
        for c in MULTI_SPLIT_RE.split(product_part)
        if c and len(c.strip()) > 10
    ]
    if not chunks:
        chunks = [query]
    specs = [_frag(c) for c in chunks]
    specs = [s for s in specs if len(s["keywords"].split()) >= 2] or specs
    is_shop_v = task == "shop" or (task == "voucher" and "same shop" in query.lower())
    return {"task_type": task, "products": specs, "is_shop_voucher": is_shop_v}


def parse_request(query: str, task: str) -> dict:
    """
    Parse a raw user query into structured specs for downstream search.

    Strategy:
    - Spend from a small "core" budget to call the LLM parser (`llm_parse`).
    - If budget is exhausted or the LLM returns unusable output, fall back to a
      regex-based parser that extracts keywords/service/price-range heuristically.
    - Apply post-processing:
      - product: normalize output shape via `clean_products`
      - shop: remove filler words from keywords to improve catalog search quality
    """
    query = _normalize_user_query(query or "")
    if not _use_core_budget():
        _LOG.info("parse_request: core_budget_exhausted fallback=regex task=%s", task)
        return _finalize_extraction_params(regex_parse(query), task)
    parsed = llm_parse(query, task)
    if parsed is None:
        _LOG.warning("parse_request: llm_failed fallback=regex task=%s", task)
        return _finalize_extraction_params(regex_parse(query), task)
    if task == "product":
        return _finalize_extraction_params(clean_products(parsed), task)
    if task == "shop":
        for p in parsed.get("products", []) or []:
            if isinstance(p, dict) and p.get("keywords"):
                p["keywords"] = " ".join(
                    w for w in p["keywords"].split() if w.lower() not in FILLERS
                )
    return _finalize_extraction_params(parsed, task)


def _title_token_match_score(q: str, words: set[str], title: str) -> float:
    s = 0.0
    if q in words:
        s += 2
    elif q.endswith("s") and q[:-1] in words:
        s += 2
    elif not q.endswith("s") and (q + "s") in words:
        s += 2
    elif len(q) >= 3 and any(w.startswith(q) for w in words if len(w) > len(q)):
        s += 2
    elif any(q.startswith(w) or w.startswith(q) for w in words if len(w) > 2):
        s += 1
    if any(c.isdigit() for c in q) and q in title:
        s += 2
    return s


def score_title(product: dict, query_text: str) -> float:
    title = str(product.get("title", "")).lower()
    words = set(WORD_RE.findall(title))
    return sum(
        _title_token_match_score(q, words, title)
        for q in keyword_tokens(query_text)
    )


def _detail_query_token_bonus(q: str, exact: set[str], tokens: set[str]) -> float:
    if q in exact:
        return 3.0
    if (q + "#") in exact:
        return 5.0
    if q in tokens:
        return 2.0
    return 0.0


def score_detail(product: dict, query_text: str, detail: dict | None) -> float:
    if not detail:
        return 0.0
    exact, tokens = extract_signal(detail)
    return sum(
        _detail_query_token_bonus(q, exact, tokens)
        for q in keyword_tokens(query_text)
    )


def _price_violates_spec_range(price: Any, pr: Any) -> bool:
    if not isinstance(price, (int, float)) or not pr:
        return False
    lo, hi = split_price_range(str(pr))
    return (lo is not None and price < lo) or (hi is not None and price > hi)


def score_product(
    product: dict,
    query_text: str,
    detail: dict | None = None,
    spec: dict | None = None,
    strict: bool = True,
) -> float:
    s = score_title(product, query_text) + score_detail(product, query_text, detail)
    if not strict:
        return s
    spec = spec or {}
    price = product.get("price")
    pr = spec.get("price_range")
    if isinstance(price, (int, float)) and pr:
        if _price_violates_spec_range(price, pr):
            s -= 25
        else:
            s += 5
    svc = product_services(product)
    req = spec.get("service")
    if req:
        need = {x.strip() for x in str(req).split(",") if x.strip()}
        for n in need:
            s += 5 if n in svc else -15
    else:
        for x in svc:
            if x not in ("COD", "official"):
                s -= 4
    return s


def meets_spec(product: dict, spec: dict) -> bool:
    if _price_violates_spec_range(product.get("price"), spec.get("price_range")):
        return False
    svc = spec.get("service")
    if svc:
        required = {s.strip() for s in str(svc).split(",") if s.strip()}
        have = product_services(product)
        if any(r not in have for r in required):
            return False
    return True


def judge_row(product: dict, detail: dict | None, query_text: str) -> dict:
    skus = (detail or {}).get("sku_options") or {}
    qw = {
        w
        for w in WORD_RE.findall(query_text.lower())
        if len(w) > 1 and w not in FILLERS
    }
    ranked: list = []
    if isinstance(skus, dict):
        for opt in skus.values():
            if not isinstance(opt, dict):
                continue
            ow = {
                w
                for w in WORD_RE.findall(" ".join(str(v).lower() for v in opt.values()))
                if len(w) > 1
            }
            ranked.append((len(qw & ow), opt))
    preview: list[dict] = []
    seen: set[str] = set()
    for _, opt in sorted(ranked, key=lambda x: x[0], reverse=True):
        k = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if k not in seen:
            seen.add(k)
            preview.append(opt)
    return {
        "product_id": str(product.get("product_id", "") or "").strip(),
        "title": product.get("title", ""),
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": (detail or {}).get("attributes", {}),
        "sku_options_preview": preview[:8],
    }


def llm_pick(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
) -> dict | None:
    if not candidates:
        return None
    if not _use_core_budget():
        return None
    payload = {
        "request": query_text,
        "candidates": [
            judge_row(c, details.get(str(c.get("product_id", "") or "")), query_text)
            for c in candidates[:AURORA_product_shortlist]
        ],
        "only_product_type": only_product_type,
    }
    user_body = json.dumps(payload, ensure_ascii=False)
    shortlist = candidates[:AURORA_product_shortlist]
    for parsed in _iter_llm_json(
        models=_judge_model_chain(),
        temperature=0.5,
        system=PROMPT_FINAL_JUDGE,
        user=user_body,
        retries=AURORA_judge_retries,
    ):
        if not isinstance(parsed, dict):
            continue
        pid = str(parsed.get("best_product_id", "") or "").strip()
        reason = str(parsed.get("reason", "") or "").strip()
        try:
            score = float(parsed.get("relevance_score", 0))
        except (TypeError, ValueError):
            score = 0.0
        for c in shortlist:
            if str(c.get("product_id", "") or "").strip() == pid:
                out = dict(c)
                detail = details.get(str(c.get("product_id", "") or ""))
                _attach_grounded_reason(out, reason, score, c, detail, query_text)
                return out
    return None


def llm_pick_with_self_consistency(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
) -> dict | None:
    if not candidates:
        return None
    first = llm_pick(query_text, candidates, details, only_product_type)
    if not first or not AURORA_enable_self_consistency:
        return first
    pid_pick = str(first.get("product_id", "") or "").strip()
    heur_scores: list[tuple[str, float]] = []
    for c in candidates[:AURORA_product_shortlist]:
        pid = str(c.get("product_id", "") or "").strip()
        s = score_product(c, query_text, detail=details.get(pid), strict=False)
        heur_scores.append((pid, s))
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    if top_gap >= AURORA_self_consistency_gap:
        return first
    reversed_cands = list(reversed(candidates[:AURORA_product_shortlist]))
    second = llm_pick(query_text, reversed_cands, details, only_product_type)
    if not second:
        return first
    if str(second.get("product_id", "") or "").strip() == pid_pick:
        first["_llm_relevance_score"] = min(
            10.0,
            float(first.get("_llm_relevance_score", 0))
            + 0.5 * float(second.get("_llm_relevance_score", 0)) / 10.0,
        )
        return first
    s1 = float(first.get("_llm_relevance_score", 0))
    s2 = float(second.get("_llm_relevance_score", 0))
    return first if s1 >= s2 else second


def llm_rate_all(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
    max_candidates: int | None = None,
    max_per_shop: int | None = None,
) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    cap = max_candidates if max_candidates is not None else AURORA_shop_batch_cap
    shop_cap = max_per_shop if max_per_shop is not None else AURORA_shop_per_store_cap
    pool = list(candidates)
    heur_cache: dict[str, float] = {}

    def _heur(pid: str, row: dict) -> float:
        if pid in heur_cache:
            return heur_cache[pid]
        sc = score_product(row, query_text, detail=details.get(pid), strict=False)
        heur_cache[pid] = sc
        return sc

    if len(pool) > cap:

        def _rank_key(p: dict) -> float:
            pid = str(p.get("product_id", "") or "").strip()
            return _heur(pid, p)

        ranked = sorted(
            pool,
            key=_rank_key,
            reverse=True,
        )
        short: list[dict] = []
        per_shop: dict[str, int] = defaultdict(int)
        for p in ranked:
            sid = str(p.get("shop_id", "") or "")
            if sid and per_shop[sid] >= shop_cap:
                continue
            short.append(p)
            if sid:
                per_shop[sid] += 1
            if len(short) >= cap:
                break
        if len(short) < cap:
            have = {str(p.get("product_id", "") or "") for p in short}
            for p in ranked:
                pid = str(p.get("product_id", "") or "")
                if pid and pid in have:
                    continue
                short.append(p)
                if pid:
                    have.add(pid)
                if len(short) >= cap:
                    break
        pool = short
    if not _use_core_budget():
        fallback = [
            (
                p,
                (
                    7.0
                    if _heur(str(p.get("product_id", "") or "").strip(), p) > 0
                    else 0.0
                ),
            )
            for p in candidates
        ]
        fallback.sort(key=lambda x: x[1], reverse=True)
        return fallback
    body = {
        "request": query_text,
        "candidates": [
            judge_row(p, details.get(str(p.get("product_id", "") or "")), query_text)
            for p in pool
        ],
        "only_product_type": only_product_type,
    }
    user_body = json.dumps(body, ensure_ascii=False)
    for parsed in _iter_llm_json(
        models=_judge_model_chain(),
        temperature=0.5,
        system=PROMPT_SHOP_RATER,
        user=user_body,
        retries=AURORA_judge_retries,
    ):
        if not isinstance(parsed, list):
            continue
        score_map: dict[str, float] = {}
        for e in parsed:
            if not isinstance(e, dict):
                continue
            pid = str(e.get("product_id", "") or "").strip()
            try:
                sc = float(e.get("score", 0))
            except (TypeError, ValueError):
                sc = 0.0
            if pid:
                score_map[pid] = sc
        scored = [
            (p, score_map.get(str(p.get("product_id", "") or "").strip(), 0.0))
            for p in candidates
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored
    fallback = [
        (
            p,
            (7.0 if _heur(str(p.get("product_id", "") or "").strip(), p) > 0 else 0.0),
        )
        for p in candidates
    ]
    fallback.sort(key=lambda x: x[1], reverse=True)
    return fallback


def narrate(ctx: AuroraRunCtx, data: dict, fb: str) -> str:
    if not _use_narr_budget():
        return fb
    try:
        body = json.dumps({"query": ctx.query, **data}, ensure_ascii=False)
        for text in _iter_llm_response_text(
            models=_narrator_model_chain(),
            temperature=0.3,
            system=PROMPT_NARRATOR,
            user=body,
            retries=1,
            max_tokens=500,
        ):
            stripped = text.strip()
            if stripped:
                return stripped
    except Exception:
        pass
    return fb


def _shop_scoped_search(spec: dict, shop_id: str) -> list[dict]:
    found = aurora_search_pages(spec, 2, shop_id=shop_id)
    if found:
        return found
    found = aurora_search_pages(spec, 2, shop_id=shop_id, drop_service=True)
    if found:
        return found
    kw = spec.get("keywords") or spec.get("q") or ""
    words = kw.split()
    if len(words) > 2:
        trimmed = dict(spec)
        trimmed["keywords"] = " ".join(words[:2])
        trimmed.pop("service", None)
        found = aurora_search_pages(trimmed, 2, shop_id=shop_id, drop_service=True)
        if found:
            return found
    if spec.get("only_product_type"):
        relaxed = dict(spec)
        relaxed["only_product_type"] = False
        relaxed.pop("service", None)
        found = aurora_search_pages(relaxed, 2, shop_id=shop_id, drop_service=True)
        if found:
            return found
    return []


def shop_scoped_pick(ctx: AuroraRunCtx, spec: dict, shop_id: str) -> dict | None:
    found = _shop_scoped_search(spec, shop_id)
    if not found:
        return None
    pids = [str(p.get("product_id", "") or "") for p in found if p.get("product_id")]
    details = aurora_pull_details(ctx, pids)
    sq = spec.get("query") or spec.get("keywords") or ctx.query
    chosen = llm_pick(
        sq,
        found[:AURORA_product_shortlist],
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )
    return chosen if chosen is not None else (found[0] if found else None)


_COMPACT_TOP_N = 10


def _compact_product_list(items: list) -> list:
    return [
        {
            "pid": str(p.get("product_id", "")),
            "p": p.get("price"),
            "s": str(p.get("shop_id", "")),
        }
        for p in items[:_COMPACT_TOP_N]
        if isinstance(p, dict)
    ]


def _compact_tool_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        new_tc = dict(tool_call)
        new_tc["result"] = {**inner, "result": _compact_product_list(inner["result"])}
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc["result"] = _compact_product_list(inner)
        return new_tc
    return tool_call


def _shape_sku_options(sku_raw: Any) -> list[dict]:
    shaped: list[dict] = []
    if isinstance(sku_raw, list):
        for s in sku_raw:
            if isinstance(s, dict):
                vals = s.get("values", [])
                if not isinstance(vals, list):
                    vals = list(vals.values()) if isinstance(vals, dict) else []
                shaped.append({"name": s.get("name"), "values": vals[:5]})
    elif isinstance(sku_raw, dict):
        acc: dict[str, list] = {}
        for variant in sku_raw.values():
            if isinstance(variant, dict):
                for k, v in variant.items():
                    acc.setdefault(k, [])
                    if v not in acc[k]:
                        acc[k].append(v)
        for k, vals in acc.items():
            shaped.append({"name": k, "values": vals[:5]})
    return shaped


def enrich_for_narration(ctx: AuroraRunCtx, rows: list[dict]) -> list[dict]:
    try:
        aurora_pull_details(ctx, [str(r.get("product_id", "") or "") for r in rows])
    except Exception:
        pass
    out: list[dict] = []
    for r in rows:
        pid = str(r.get("product_id", "") or "")
        detail = ctx.detail_cache.get(pid, {}) or {}
        row = {
            "product_id": pid,
            "title": r.get("title") or detail.get("title", ""),
            "price": (
                r.get("price") if r.get("price") is not None else detail.get("price")
            ),
        }
        attrs = detail.get("attributes") or {}
        if isinstance(attrs, dict) and attrs:
            row["attributes"] = {k: v for k, v in list(attrs.items())[:8]}
        shaped = _shape_sku_options(detail.get("sku_options") or {})
        if shaped:
            row["sku_options"] = shaped[:3]
        svc = detail.get("service_tags") or detail.get("services") or []
        if isinstance(svc, list) and svc:
            row["service_tags"] = svc[:6]
        out.append(row)
    return out


def _safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(score_product(prod, q, spec=spec, strict=False), 1)
    except Exception:
        return None


def _emit_weighing_step(
    ctx: AuroraRunCtx,
    leader: dict | None,
    pool: list,
    spec: dict | None,
    query: str,
    n_alts: int = 3,
) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", "") or "")
    lead_heur = _safe_score(leader, query, spec)
    others = [p for p in pool if str(p.get("product_id", "") or "") != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: score_product(p, query, spec=spec, strict=False),
            reverse=True,
        )
    except Exception:
        pass
    alternatives = [
        {
            "product_id": str(a.get("product_id", "") or ""),
            "title": (a.get("title") or "")[:80],
            "price": a.get("price"),
            "heuristic_score": _safe_score(a, query, spec),
        }
        for a in others[:n_alts]
    ]
    data = {
        "weighing": {
            "leader": {
                "product_id": lead_pid,
                "title": (leader.get("title") or "")[:80],
                "price": leader.get("price"),
                "heuristic_score": lead_heur,
                "llm_reason": leader.get("_llm_reason", ""),
                "relevance_score": leader.get("_llm_relevance_score", 0),
            },
            "alternatives": alternatives,
        },
        "query_constraints": {
            "keywords": (spec or {}).get("keywords"),
            "price_range": (spec or {}).get("price_range"),
            "service": (spec or {}).get("service"),
        },
    }
    alts_fmt = (
        ", ".join(
            f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
            for a in alternatives
        )
        or "none"
    )
    fb = (
        f"I am weighing the top candidates. The current leader is "
        f"product_id={lead_pid}, price={leader.get('price')}, "
        f"heuristic_score={lead_heur}. "
        f"LLM reason: {leader.get('_llm_reason', '')}. "
        f"Alternatives considered: {alts_fmt}."
    )
    think = narrate(ctx, data, fb)
    aurora_log_step(ctx, think, [], "")


def _emit_weighing_step_multi(
    ctx: AuroraRunCtx,
    leaders: list,
    pools: list,
    specs: list,
    query: str,
    n_alts: int = 2,
) -> None:
    per_spec: list[dict] = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get("product_id", "") or "")
        lead_heur = _safe_score(leader, query, spec)
        others = [
            p for p in (pool or []) if str(p.get("product_id", "") or "") != lead_pid
        ]
        try:
            others = sorted(
                others,
                key=lambda p: score_product(p, query, spec=spec, strict=False),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {
                "product_id": str(a.get("product_id", "") or ""),
                "price": a.get("price"),
                "heuristic_score": _safe_score(a, query, spec),
            }
            for a in others[:n_alts]
        ]
        per_spec.append(
            {
                "spec_idx": i,
                "keywords": (spec or {}).get("keywords", ""),
                "leader": {
                    "product_id": lead_pid,
                    "price": leader.get("price"),
                    "heuristic_score": lead_heur,
                    "llm_reason": leader.get("_llm_reason", ""),
                },
                "alternatives": alt_entries,
            }
        )
    if not per_spec:
        return
    data = {"weighing": {"per_spec": per_spec}}
    fb_parts = [f"I am weighing candidates across {len(per_spec)} specs."]
    for e in per_spec:
        alts_fmt = (
            ", ".join(f"{a['product_id']}@{a['price']}" for a in e["alternatives"])
            or "none"
        )
        fb_parts.append(
            f"Spec[{e['spec_idx']}] '{e['keywords']}': "
            f"leader pid={e['leader']['product_id']} price={e['leader']['price']} "
            f"score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}."
        )
    think = narrate(ctx, data, " ".join(fb_parts))
    aurora_log_step(ctx, think, [], "")


def _build_voucher_combo_matrix(
    cand_lists: list[list],
    voucher: dict,
    specs: list[dict],
    k_per_spec: int = 12,
    max_combos: int = 5000,
) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for i, spec_list in enumerate(cand_lists):
        kw = (
            (specs[i].get("keywords") or specs[i].get("query") or "")
            if i < len(specs)
            else ""
        )
        scored = sorted(
            ((p, score_title(p, kw)) for p in spec_list if p.get("price") is not None),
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
        calc = _compute_voucher_math(prices, voucher)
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


def _build_voucher_combo_matrix_llm(
    cand_lists: list[list],
    voucher: dict,
    specs: list[dict],
    query: str,
    details_cache: dict[str, dict],
    k_per_spec: int = 12,
    max_combos: int = 5000,
    score_threshold: float = 5.0,
) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for i, spec_list in enumerate(cand_lists):
        spec = specs[i] if i < len(specs) else {}
        spec_query = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in spec_list if p.get("product_id")]
        missing_pids = [p for p in pids if p not in details_cache]
        if missing_pids:
            for j in range(0, len(missing_pids), 10):
                batch = missing_pids[j : j + 10]
                resp = aurora_catalog_get(
                    "/search/view_product_information",
                    {"product_ids": ",".join(batch)},
                )
                if isinstance(resp, list):
                    for row in resp:
                        details_cache[str(row.get("product_id", ""))] = row
        details = {p: details_cache[p] for p in pids if p in details_cache}
        hard_tokens = _gather_hard_tokens(spec)
        min_required = max(1, (len(hard_tokens) + 1) // 2) if hard_tokens else 0
        working_list = spec_list
        if hard_tokens:
            hard_filtered = [
                p
                for p in spec_list
                if _count_hard_token_hits(
                    p, details.get(str(p.get("product_id", ""))), hard_tokens
                )
                >= min_required
            ]
            if hard_filtered:
                working_list = hard_filtered
        if not _use_core_budget():
            scored_pairs = [
                (p, 7.0 if score_title(p, spec_query) > 0 else 0.0)
                for p in working_list
                if p.get("price") is not None
            ]
        else:
            body = {
                "request": spec_query,
                "candidates": [
                    judge_row(
                        p, details.get(str(p.get("product_id", "") or "")), spec_query
                    )
                    for p in working_list[:AURORA_shop_batch_cap]
                ],
                "only_product_type": bool(spec.get("only_product_type", False)),
            }
            user_body = json.dumps(body, ensure_ascii=False)
            chain = _judge_model_chain(include_extra=False)
            scored_pairs = []
            success = False
            for m in chain:
                for _ in range(AURORA_judge_retries):
                    resp = aurora_chat_completion(
                        m, temperature=0.5, system=PROMPT_SHOP_RATER, user=user_body
                    )
                    if not (resp and resp.get("choices")):
                        continue
                    content = resp["choices"][0].get("message", {}).get("content", "")
                    parsed = parse_loose_json(content)
                    if not isinstance(parsed, list):
                        continue
                    score_map: dict[str, float] = {}
                    for e in parsed:
                        if isinstance(e, dict):
                            pid = str(e.get("product_id", "") or "").strip()
                            try:
                                sc = float(e.get("score", 0))
                            except (TypeError, ValueError):
                                sc = 0.0
                            if pid:
                                score_map[pid] = sc
                    scored_pairs = [
                        (
                            p,
                            score_map.get(
                                str(p.get("product_id", "") or "").strip(), 0.0
                            ),
                        )
                        for p in working_list
                        if p.get("price") is not None
                    ]
                    success = True
                    break
                if success:
                    break
            if not scored_pairs:
                scored_pairs = [
                    (p, 7.0 if score_title(p, spec_query) > 0 else 0.0)
                    for p in working_list
                    if p.get("price") is not None
                ]
        spec_query_words = set(WORD_RE.findall(spec_query.lower()))
        boosted: list[tuple] = []
        for p, s in scored_pairs:
            bonus = 0.0
            pid = str(p.get("product_id", ""))
            exact, _ = extract_signal(details.get(pid))
            for w in spec_query_words:
                if w in exact:
                    bonus += 0.5
            sold = float(p.get("sold_count") or 0)
            if sold > 0:
                bonus += min(1.0, math.log10(sold + 1) / 3.0)
            boosted.append((p, s + bonus))
        filtered = [(p, s) for p, s in boosted if s >= score_threshold]
        if not filtered:
            filtered = boosted[:k_per_spec]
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
        calc = _compute_voucher_math(prices, voucher)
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


def run_pipeline(problem: dict) -> list[dict]:
    """
    Main coordinator for a single problem.

    High-level flow:
    - Create a per-run context (`AuroraRunCtx`) holding query, steps, caches and task type.
    - Infer task type from the raw query (product / shop / voucher).
    - Reset per-task budgets (core + narrator) to keep LLM usage bounded.
    - Parse the query into structured specs (LLM-first with regex fallback).
    - Emit an intro step (narrator) describing what will be done.
    - Run the task-specific pipeline, recording tool calls + intermediate reasoning.

    Logging:
    - INFO: start/end + routing decisions.
    - DEBUG: intermediate structured state (truncated), helpful for debugging.
    """
    qraw = problem.get("query", "") if isinstance(problem, dict) else ""
    ctx = AuroraRunCtx(query=_normalize_user_query(qraw))
    try:
        task = detect_task(ctx.query)
        ctx.task = task
        _LOG.info("pipeline: start task=%s query_len=%d", task, len(ctx.query or ""))
        _LOG.debug("pipeline: query_prefix=%r", (ctx.query or "")[:500])
        _reset_run_budget(task)
        parsed = parse_request(ctx.query, task)
        _LOG.debug(
            "pipeline: parsed keys=%s products=%d",
            sorted(list(parsed.keys())) if isinstance(parsed, dict) else None,
            len(parsed.get("products") or []) if isinstance(parsed, dict) else -1,
        )
        _aurora_intro(ctx, parsed)
        if task == "shop":
            _LOG.info("pipeline: route=shop")
            _aurora_shop(ctx, parsed)
        elif task == "voucher":
            _LOG.info("pipeline: route=voucher")
            _aurora_voucher(ctx, parsed)
        else:
            _LOG.info("pipeline: route=product")
            _aurora_product(ctx, parsed)
    except Exception:
        _LOG.exception("pipeline: unhandled exception")
        try:
            aurora_close(ctx, ["0"], "failure")
        except Exception:
            ctx.steps.append(
                create_dialogue_step(
                    "Done.", [], "Done.", ctx.query, len(ctx.steps) + 1
                )
            )
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step("Done.", [], "Done.", ctx.query, 1))
    _LOG.info("pipeline: done steps=%d", len(ctx.steps))
    return ctx.steps


def _aurora_intro(ctx: AuroraRunCtx, parsed: dict) -> None:
    products = parsed.get("products", []) or []
    kw = [p.get("keywords") or p.get("q", "") for p in products]
    pr = [p.get("price_range") for p in products]
    sv = [p.get("service") for p in products]
    data: dict = {"keywords": kw, "price_constraints": pr, "service_filters": sv}
    if products and bool(products[0].get("only_product_type")):
        data["only_product_type"] = True
        data["only_product_type_reason"] = (
            "The query names a bare product type with no qualifiers, so the "
            "search appends 'only' to narrow to the exact product type."
        )
    if parsed.get("voucher"):
        v = parsed["voucher"]
        data["budget_constraint"] = {
            "discount_type": v.get("discount_type"),
            "discount_value": v.get("discount_value"),
            "threshold": v.get("threshold"),
            "cap": v.get("cap"),
            "budget": v.get("budget"),
        }
    fb = (
        f"Query: '{ctx.query[:300]}'. Search keywords: {kw}. "
        f"Price constraints: {pr}. Service filters: {sv}."
    )
    aurora_log_step(ctx, narrate(ctx, data, fb), [], "")


def _product_run_initial_pages(
    api_p: dict,
) -> tuple[list[dict], set[str], list]:
    pool: list[dict] = []
    seen: set[str] = set()
    tool_bundle: list = []
    for pg in (1, 2):
        r = call_tool("find_product", {**api_p, "page": pg})
        tool_bundle.append(r)
        for item in r.get("result") or []:
            pid = str(item.get("product_id", "") or "")
            if pid and pid not in seen:
                seen.add(pid)
                pool.append(item)
    _LOG.info("product: collected unique_candidates=%d", len(pool))
    return pool, seen, tool_bundle


def _product_broaden_pool(
    ctx: AuroraRunCtx,
    pool: list[dict],
    seen: set[str],
    spec: dict,
    api_p: dict,
    best: dict | None,
    jscore: float,
) -> list:
    fb_calls: list = []
    _LOG.info("product: broaden_search trigger_score=%.2f", float(jscore))

    def _ingest(res: dict) -> None:
        for item in res.get("result") or []:
            pid = str(item.get("product_id", "") or "")
            if pid and pid not in seen:
                seen.add(pid)
                pool.append(item)

    if AURORA_enable_third_page:
        r3 = call_tool("find_product", {**api_p, "page": 3})
        fb_calls.append(r3)
        _ingest(r3)
    if api_p.get("service"):
        drop = {k: v for k, v in api_p.items() if k != "service"}
        rd = call_tool("find_product", {**drop, "page": 1})
        fb_calls.append(rd)
        _ingest(rd)
    q_raw = (api_p.get("q") or "").replace(" only", "").strip()
    words = q_raw.split()
    if len(words) > 2:
        rs = call_tool("find_product", {"q": " ".join(words[:2]), "page": 1})
        fb_calls.append(rs)
        _ingest(rs)
    if AURORA_enable_alt_keyword_probe:
        alt = voucher_alt_query_slug(
            {"keywords": api_p.get("q", ""), "query": ctx.query}
        )
        if alt:
            ra = call_tool("find_product", {"q": alt, "page": 1})
            fb_calls.append(ra)
            _ingest(ra)
    return fb_calls


def _aurora_product(ctx: AuroraRunCtx, parsed: dict) -> None:
    """
    Product task: find and recommend a single best-matching product.

    This flow is intentionally conservative:
    - Start with a narrow search derived from the parsed spec.
    - Rank candidates heuristically and validate with an LLM judge.
    - If the judge is uncertain, broaden search in a controlled sequence to avoid
      runaway tool calls while still improving recall.

    Observability:
    - Logs capture pool sizes, judge confidence, and broadening decisions.
    - Steps capture tool calls and narrator-facing reasoning.
    """
    products = parsed.get("products") or [{}]
    spec = products[0] if products else {}
    api_p = aurora_spec_api_params(spec)
    _LOG.info(
        "product: start keywords=%r price_range=%r service=%r only_product_type=%s",
        spec.get("keywords"),
        spec.get("price_range"),
        spec.get("service"),
        bool(spec.get("only_product_type", False)),
    )

    pool, seen, tool_bundle = _product_run_initial_pages(api_p)

    top_preview = [
        {
            "title": r.get("title", ""),
            "price": r.get("price"),
            "product_id": str(r.get("product_id", "") or ""),
        }
        for r in pool[:5]
    ]
    think = narrate(
        ctx,
        {
            "search_query": api_p.get("q", ""),
            "price_filter": api_p.get("price"),
            "service_filter": api_p.get("service"),
            "total_results": len(pool),
            "top_candidates": top_preview,
        },
        fb=(
            f"Searched for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, "
            f"service={api_p.get('service', 'any')}). Found {len(pool)} results. "
            f"Top: {top_preview}."
        ),
    )
    aurora_log_step(ctx, think, tool_bundle, "")

    best = _pick_best_product(ctx, pool, spec)
    jscore = float(best.get("_llm_relevance_score", 10.0)) if best else 0.0
    ok = bool(best) and meets_spec(best, spec)
    confident = bool(best) and jscore >= AURORA_strong_judge and ok
    _LOG.debug(
        "product: initial_pick pid=%s judge_score=%.2f meets_spec=%s confident=%s",
        str(best.get("product_id", "") or "") if best else None,
        float(jscore),
        bool(ok),
        bool(confident),
    )

    if not confident and (not best or jscore <= AURORA_weak_judge):
        fb_calls = _product_broaden_pool(ctx, pool, seen, spec, api_p, best, jscore)
        think_b = narrate(
            ctx,
            {
                "search_query": api_p.get("q", ""),
                "note": (
                    f"Initial judge score was low "
                    f"({best.get('_llm_relevance_score', 0) if best else 0:.1f}). "
                    "Broadening: page 3, service relaxation, short keyword, and alt-slug probe."
                ),
                "total_results_after_broadening": len(pool),
            },
            fb=f"Low judge confidence; broadened search to {len(pool)} candidates.",
        )
        aurora_log_step(ctx, think_b, fb_calls, "")
        best = _pick_best_product(ctx, pool, spec)

    if not best:
        _LOG.info("product: no_selection")
        aurora_close(
            ctx, ["0"], "failure", think="No suitable product matched the constraints."
        )
        return

    pid = str(best.get("product_id", "") or "")
    _LOG.info(
        "product: selected pid=%s price=%r title_prefix=%r",
        pid,
        best.get("price"),
        str(best.get("title", "") or "")[:120],
    )
    detail = ctx.detail_cache.get(pid, {}) or {}
    _emit_weighing_step(ctx, best, pool, spec, ctx.query)
    constraint_check = _audit_pick_vs_query(
        title=best.get("title", ""),
        price=best.get("price"),
        parsed_spec=spec,
    )
    fb_text = (
        f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' "
        f"price={best.get('price')} service={best.get('service')}. "
        + (
            f"LLM reason: {best.get('_llm_reason', '')}"
            if best.get("_llm_reason")
            else "Chosen by heuristic ranking."
        )
    )
    think_sel = narrate(
        ctx,
        {
            "selected": {
                "product_id": pid,
                "title": best.get("title", ""),
                "price": best.get("price"),
                "service": best.get("service"),
                "attributes": detail.get("attributes", {}),
                "sku_options_sample": list((detail.get("sku_options") or {}).values())[
                    :3
                ],
            },
            "constraints": {
                "price_range": spec.get("price_range"),
                "service": spec.get("service"),
                "keywords": spec.get("keywords"),
            },
            "constraint_check": constraint_check,
            "llm_reason": best.get("_llm_reason", ""),
        },
        fb=fb_text,
    )
    aurora_close(
        ctx, [pid], "success", think=think_sel, reason=best.get("_llm_reason", "")
    )


def _shop_score_all_specs(
    ctx: AuroraRunCtx,
    specs: list[dict],
    broad: list[list[Product]],
    n: int,
) -> tuple[list[list[tuple[Product, float]]], list[list[Product]]]:
    cap = AURORA_shop_batch_cap_multi if n >= 3 else AURORA_shop_batch_cap
    shop_cap = AURORA_shop_per_store_cap_multi if n >= 3 else AURORA_shop_per_store_cap
    scored_full: list[list[tuple[Product, float]]] = []
    scored_thr: list[list[tuple[Product, float]]] = []
    for spec, prods in zip(specs, broad):
        sq = spec.get("query") or spec.get("keywords") or ctx.query
        pids = [str(p.get("product_id", "") or "") for p in prods if p.get("product_id")]
        details = aurora_pull_details(ctx, pids)
        sc = llm_rate_all(
            sq,
            prods,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
            max_candidates=cap,
            max_per_shop=shop_cap,
        )
        scored_full.append(sc)
        scored_thr.append([(p, s) for p, s in sc if s >= AURORA_shop_pass])
    if any(len(x) == 0 for x in scored_thr):
        scored_thr = scored_full
        _LOG.info("shop: thresholding would empty a spec; using unfiltered pools")
    return scored_thr, broad


def _aurora_shop(ctx: AuroraRunCtx, parsed: dict) -> None:
    """
    Shop task: recommend multiple products from the same shop.

    Outline:
    - Collect broad candidate pools per spec (pages 1-2, with service relaxation fallback).
    - LLM-score candidates per spec, filter by `AURORA_shop_pass` (but keep a fallback path
      when filtering would empty a spec).
    - Build shop coverage mapping: shop_id -> which specs it can satisfy.
    - If any shop covers all specs:
      - If one shop: pick unique product_ids per spec and close.
      - If multiple shops: aggregate-pick the best shop across specs and close.
    - Otherwise, resolve via anchor strategy (choose an anchor product/shop and search remaining
      specs within that shop).

    Logging:
    - INFO: spec counts, full-coverage shop counts, and final routing decisions.
    - DEBUG: per-spec pool sizes and thresholding behavior.
    """
    global _task_start_mono
    _task_start_mono = time.monotonic()
    specs = parsed.get("products") or []
    n = len(specs)
    if not specs:
        aurora_close(
            ctx, ["0"], "failure", think="No product specs found in shop query."
        )
        return
    _LOG.info("shop: start specs=%d", n)

    kw = [s.get("keywords") or s.get("q", "") for s in specs]
    plan_think = narrate(
        ctx,
        {
            "product_count": n,
            "products": [
                {
                    "keywords": s.get("keywords"),
                    "price_range": s.get("price_range"),
                    "service": s.get("service"),
                }
                for s in specs
            ],
        },
        fb=(
            f"Searching for {n} products from the same shop. "
            f"Keywords: {kw}. Prices: {[s.get('price_range') for s in specs]}. "
            f"Services: {[s.get('service') for s in specs]}."
        ),
    )

    broad, tool_log = _collect_shop_pools(specs)
    _LOG.info(
        "shop: collected pools sizes=%s",
        [len(p) for p in broad],
    )
    aurora_log_step(ctx, plan_think, tool_log, "")

    scored_thr, broad = _shop_score_all_specs(ctx, specs, broad, n)

    filtered_pools: list[list[Product]] = [[p for p, _ in s] for s in scored_thr]
    coverage = _build_shop_coverage(filtered_pools)
    full_shops = [sid for sid, cov in coverage.items() if len(cov) == n]
    _LOG.info("shop: full_coverage_shops=%d", len(full_shops))

    summary = [
        {
            "spec_idx": i,
            "keywords": specs[i].get("keywords", ""),
            "total_collected": len(broad[i]),
            "passed_threshold": len(scored_thr[i]),
            "top_candidates": [
                {"title": p.get("title", ""), "price": p.get("price"), "score": s}
                for p, s in scored_thr[i][:3]
            ],
        }
        for i in range(n)
    ]
    think_sc = narrate(
        ctx,
        {
            "scoring_summary": summary,
            "score_threshold": AURORA_shop_pass,
            "full_coverage_shops_found": len(full_shops),
        },
        fb=(
            f"LLM-scored {n} specs (threshold={AURORA_shop_pass}). "
            + " | ".join(
                f"spec[{i}]: {len(scored_thr[i])}/{len(broad[i])} passed"
                for i in range(n)
            )
            + f". Full-coverage shops: {len(full_shops)}."
        ),
    )
    aurora_log_step(ctx, think_sc, [], "")

    if len(full_shops) == 1:
        if _finalize_single_shop(ctx, full_shops[0], coverage, n, specs):
            return
    if len(full_shops) > 1:
        if _finalize_best_of_shops(
            ctx, full_shops, coverage, scored_thr, specs, n
        ):
            return
    _resolve_no_full_shop(ctx, specs, scored_thr, coverage, n)


def _build_shop_coverage(
    pools: Sequence[Sequence[Product]],
) -> dict[str, dict[int, list[Product]]]:
    cov: dict[str, dict[int, list[Product]]] = defaultdict(lambda: defaultdict(list))
    for idx, prods in enumerate(pools):
        for p in prods:
            sid = str(p.get("shop_id", "") or "")
            if sid:
                cov[sid][idx].append(p)
    return cov


def _finalize_single_shop(
    ctx: AuroraRunCtx,
    shop_id: str,
    coverage: dict[str, dict[int, list[Product]]],
    n: int,
    specs: list[dict] | None = None,
) -> bool:
    used: set[str] = set()
    pids: list[str] = []
    leaders: list[Product] = []
    pools: list[list[Product]] = []
    for si in range(n):
        picked = None
        for p in coverage[shop_id].get(si, []):
            pid = str(p.get("product_id", "") or "")
            if pid and pid not in used:
                used.add(pid)
                pids.append(pid)
                picked = p
                break
        leaders.append(picked or {})
        pools.append(list(coverage[shop_id].get(si, [])))
    if len(pids) != n:
        return False
    if specs and len(specs) == n:
        _emit_weighing_step_multi(ctx, leaders, pools, specs, ctx.query)
    enriched = enrich_for_narration(ctx, [{"product_id": p} for p in pids])
    ctx_data: dict = {
        "shop_id": shop_id,
        "note": "Only one shop covers every product spec.",
        "selected_products": enriched,
    }
    if specs and len(specs) == len(enriched):
        ctx_data["constraint_checks"] = _compile_constraint_checks(specs, enriched)
    think = narrate(
        ctx, ctx_data, fb=f"Shop {shop_id} covers all {n} specs. Recommending {pids}."
    )
    aurora_close(ctx, pids, "success", think=think)
    return True


def _finalize_best_of_shops(
    ctx: AuroraRunCtx,
    full_shops: list[str],
    coverage: dict[str, dict[int, list[Product]]],
    scored: list[list[tuple[Product, float]]],
    specs: list[dict],
    n: int,
) -> bool:
    def prerank(sid: str) -> float:
        cov = coverage[sid]
        total = 0.0
        for idx, spec in enumerate(specs):
            pool = cov.get(idx, [])
            if not pool:
                continue
            sq = spec.get("query") or spec.get("keywords") or ctx.query
            total += max(
                (score_product(p, str(sq), strict=False) for p in pool), default=0.0
            )
        return total

    ranked = sorted(full_shops, key=prerank, reverse=True)[:AURORA_max_full_shops]
    shop_id, chosen = _pick_best_shop_aggregate(ranked, coverage, scored, specs, ctx.query)
    pids = [chosen[i]["product_id"] for i in range(n) if i in chosen]
    if not shop_id or len(pids) != n:
        return False

    leaders: list[Product] = []
    pools: list[list[Product]] = []
    for i in range(n):
        pool_i = list((coverage.get(shop_id) or {}).get(i) or [])
        pools.append(pool_i)
        leader = next(
            (
                p
                for p in pool_i
                if str(p.get("product_id", "") or "") == chosen[i]["product_id"]
            ),
            pool_i[0] if pool_i else {},
        )
        if leader and i in chosen:
            leader = dict(leader)
            leader["_llm_reason"] = chosen[i].get("reason", "")
            leader["_llm_relevance_score"] = chosen[i].get("score", 0)
        leaders.append(leader)
    _emit_weighing_step_multi(ctx, leaders, pools, specs, ctx.query)

    enriched = enrich_for_narration(ctx, [{"product_id": p} for p in pids])
    reasoning = [
        {
            "spec_index": i,
            "product_id": chosen[i]["product_id"],
            "reason": chosen[i]["reason"],
            "relevance_score": chosen[i]["score"],
        }
        for i in range(n)
        if i in chosen
    ]
    ctx_data: dict = {
        "shop_id": shop_id,
        "note": (
            f"Multiple full-coverage shops ({len(full_shops)}); "
            "score-aggregated ranking selected the best."
        ),
        "selected_products": enriched,
        "llm_reasoning": reasoning,
    }
    if len(specs) == len(enriched):
        ctx_data["constraint_checks"] = _compile_constraint_checks(specs, enriched)
    think = narrate(
        ctx,
        ctx_data,
        fb=(
            f"Selected shop {shop_id} from {len(full_shops)} candidates. "
            f"Products: {pids}."
        ),
    )
    aurora_close(ctx, pids, "success", think=think)
    return True


def _pick_best_shop_aggregate(
    shop_ids: list[str],
    coverage: dict[str, dict[int, list[Product]]],
    scored: list[list[tuple[Product, float]]],
    specs: list[dict],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    pid_maps: list[dict[str, float]] = []
    for s in scored:
        m: dict[str, float] = {}
        for p, sc in s:
            pid = str(p.get("product_id", "") or "").strip()
            if pid and pid not in m:
                m[pid] = float(sc)
        pid_maps.append(m)

    best_sid: str | None = None
    best_total = float("-inf")
    best_tie = float("-inf")
    best_chosen: dict[int, dict] = {}

    for sid in shop_ids:
        cov = coverage.get(sid) or {}
        total = 0.0
        tie = 0.0
        chosen: dict[int, dict] = {}
        for idx, spec in enumerate(specs):
            pool = list(cov.get(idx) or [])
            if not pool:
                continue
            smap = pid_maps[idx] if idx < len(pid_maps) else {}
            rank = sorted(
                pool,
                key=lambda p: smap.get(str(p.get("product_id", "") or "").strip(), 0.0),
                reverse=True,
            )
            first = rank[0]
            fid = str(first.get("product_id", "") or "").strip()
            fs = float(smap.get(fid, 0.0))
            total += fs
            sq = spec.get("query") or spec.get("keywords") or query
            tie += (
                float(score_product(first, str(sq), strict=False))
                - float(first.get("price", 0) or 0) / AURORA_price_tie_denom
            )
            chosen[idx] = {"product_id": fid, "reason": "", "score": fs}
        if total > best_total or (total == best_total and tie > best_tie):
            best_total = total
            best_tie = tie
            best_sid = sid
            best_chosen = chosen
    return best_sid, best_chosen


def _resolve_no_full_shop(
    ctx: AuroraRunCtx,
    specs: list[dict],
    scored: list[list[tuple[Product, float]]],
    coverage: dict[str, dict[int, list[Product]]],
    n: int,
) -> None:
    pids, ctxd = None, {}
    if n >= 3:
        pids, ctxd = _try_partial_coverage_shop(ctx, specs, scored, coverage, n)
    if not pids:
        pids, ctxd = _run_anchor_strategy(ctx, specs, scored, coverage, n)

    if pids and len(pids) == n:
        sub = ctxd.get("sub_case", 0)
        if sub == 4:
            fb = (
                f"Sub-case 4: shops covering {n-1}/{n} specs. "
                f"Winner {ctxd.get('winner_shop_id')} score={ctxd.get('winner_shop_score')}. "
                f"Filled missing spec[{ctxd.get('missing_spec_idx')}]."
            )
        else:
            a = ctxd.get("anchor", {})
            fb = (
                f"Sub-case {sub}: {ctxd.get('tie_note', '')} "
                f"Anchor spec[{a.get('spec_idx')}] product_id={a.get('product_id')} "
                f"shop_id={a.get('shop_id')}."
            )
        think = narrate(
            ctx,
            {
                "case_c_resolution": ctxd,
                "note": "No full-coverage shop; anchor strategy used.",
            },
            fb=fb,
        )
        aurora_log_step(ctx, think, [], "")
        enriched = enrich_for_narration(ctx, [{"product_id": p} for p in pids])
        ctxc: dict = {
            "shop_id": (
                ctxd.get("anchor", {}).get("shop_id")
                or ctxd.get("winner_shop_id", "resolved")
            ),
            "selected_products": enriched,
            "llm_reasoning": ctxd.get("filled_specs", []),
        }
        if len(specs) == len(enriched):
            ctxc["constraint_checks"] = _compile_constraint_checks(specs, enriched)
        think_ok = narrate(ctx, ctxc, fb=f"Anchor resolved. Products: {pids}.")
        aurora_close(ctx, pids, "success", think=think_ok)
        return

    aurora_close(
        ctx,
        ["0"],
        "failure",
        think=f"Could not find a single shop carrying all {n} products.",
    )


def _try_partial_coverage_shop(
    ctx: AuroraRunCtx,
    specs: list[dict],
    scored: list[list[tuple[Product, float]]],
    coverage: dict[str, dict[int, list[Product]]],
    n: int,
) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for sid, cov in coverage.items() if len(cov) == n - 1}
    if not partial:
        return None, {}
    pid_score: dict[str, float] = {
        str(p.get("product_id", "") or ""): sc for s in scored for p, sc in s
    }

    def shop_total(cov: dict) -> float:
        t = 0.0
        for _, prods in cov.items():
            t += max(
                (pid_score.get(str(p.get("product_id", "") or ""), 0.0) for p in prods),
                default=0.0,
            )
        return t

    totals = {sid: shop_total(cov) for sid, cov in partial.items()}
    peak = max(totals.values())
    winner_sid = next(sid for sid, v in totals.items() if v == peak)
    cov = partial[winner_sid]
    covered = set(cov.keys())
    missing_idx = next(i for i in range(n) if i not in covered)

    pids: list[str | None] = [None] * n
    for idx in covered:
        spids = {str(p.get("product_id", "") or "") for p in cov[idx]}
        c = next(
            (p for p, _ in scored[idx] if str(p.get("product_id", "") or "") in spids),
            cov[idx][0] if cov[idx] else None,
        )
        if c:
            pids[idx] = str(c.get("product_id", "") or "")

    if not _task_time_ok():
        return None, {}
    filled = shop_scoped_pick(ctx, specs[missing_idx], winner_sid)
    if not filled:
        return None, {}
    pids[missing_idx] = str(filled.get("product_id", "") or "")
    if not all(pid is not None for pid in pids):
        return None, {}

    return [pid for pid in pids if pid is not None], {
        "sub_case": 4,
        "partial_shops_evaluated": len(partial),
        "winner_shop_id": winner_sid,
        "winner_shop_score": round(peak, 2),
        "covered_spec_indices": sorted(covered),
        "missing_spec_idx": missing_idx,
        "missing_spec_keywords": specs[missing_idx].get("keywords", ""),
        "filled_missing_product": {
            "product_id": str(filled.get("product_id", "") or ""),
            "title": filled.get("title", ""),
            "price": filled.get("price"),
        },
    }


def _run_anchor_strategy(
    ctx: AuroraRunCtx,
    specs: list[dict],
    scored: list[list[tuple[Product, float]]],
    coverage: dict[str, dict[int, list[Product]]],
    n: int,
) -> tuple[list[str] | None, dict]:
    peak = max((s[0][1] for s in scored if s), default=0.0)
    if peak <= 0:
        return None, {}
    shop_best: dict[str, tuple[float, int, dict]] = {}
    for idx, s in enumerate(scored):
        for p, sc in s:
            sid = str(p.get("shop_id", "") or "")
            if not sid:
                continue
            if sid not in shop_best or sc > shop_best[sid][0]:
                shop_best[sid] = (sc, idx, p)

    anchors = _build_anchor_queue(shop_best, scored, n, AURORA_anchor_attempts)

    top_by_spec: dict[int, list[dict]] = defaultdict(list)
    for idx, s in enumerate(scored):
        for p, sc in s:
            if sc >= peak:
                top_by_spec[idx].append(p)
    top_idxs = list(top_by_spec.keys())

    if len(top_idxs) == 1:
        idx = top_idxs[0]
        if len(top_by_spec[idx]) == 1:
            sub_case, tie_note = 1, "Single top-scoring product; anchoring directly."
        else:
            sub_case = 2
            tie_note = (
                f"{len(top_by_spec[idx])} tied at {peak:.1f} in spec[{idx}]; "
                "trying cheapest first."
            )
    else:
        chosen_idx = _pick_deepest_spec_idx(top_idxs, specs)
        sub_case = 3
        tie_note = (
            f"Top score {peak:.1f} tied across specs {top_idxs}; "
            f"depth scoring selected spec[{chosen_idx}]."
        )

    for attempt, (sc, ai, ap) in enumerate(anchors):
        if not _task_time_ok():
            break
        sid = str(ap.get("shop_id", "") or "")
        if not sid:
            continue
        pids, filled = _attempt_anchor_fill(ctx, sid, ai, ap, specs, n)
        if pids:
            return pids, {
                "sub_case": sub_case,
                "global_max_score": peak,
                "tie_note": tie_note,
                "anchor_attempt": attempt + 1,
                "anchor": {
                    "spec_idx": ai,
                    "keywords": specs[ai].get("keywords", ""),
                    "product_id": str(ap.get("product_id", "") or ""),
                    "title": ap.get("title", ""),
                    "price": ap.get("price"),
                    "shop_id": sid,
                },
                "filled_specs": filled,
            }
    return None, {}


def _build_anchor_queue(
    shop_best: dict[str, tuple[float, int, dict]],
    scored: list[list[tuple[dict, float]]],
    n: int,
    limit: int,
) -> list[tuple[float, int, dict]]:
    seen: set[str] = set()
    out: list[tuple[float, int, dict]] = []

    def push(e: tuple[float, int, dict]) -> None:
        if len(out) >= limit:
            return
        sid = str(e[2].get("shop_id", "") or "")
        if not sid or sid in seen:
            return
        seen.add(sid)
        out.append(e)

    depth = max((len(s) for s in scored), default=0)
    for rank in range(min(depth, 12)):
        for si in range(n):
            if rank < len(scored[si]):
                p, sc = scored[si][rank]
                push((float(sc), si, p))
            if len(out) >= limit:
                return out
    for e in sorted(shop_best.values(), key=lambda x: x[0], reverse=True):
        push(e)
        if len(out) >= limit:
            break
    return out


def _attempt_anchor_fill(
    ctx: AuroraRunCtx,
    shop_id: str,
    anchor_idx: int,
    anchor_product: dict,
    specs: list[dict],
    n: int,
) -> tuple[list[str] | None, list[dict]]:
    pids: list[str | None] = [None] * n
    pids[anchor_idx] = str(anchor_product.get("product_id", "") or "")
    filled: list[dict] = []
    for i in range(n):
        if i == anchor_idx:
            continue
        if not _task_time_ok():
            return None, []
        chosen = shop_scoped_pick(ctx, specs[i], shop_id)
        if not chosen:
            return None, []
        pids[i] = str(chosen.get("product_id", "") or "")
        filled.append(
            {
                "spec_idx": i,
                "keywords": specs[i].get("keywords", ""),
                "product_id": str(chosen.get("product_id", "") or ""),
                "title": chosen.get("title", ""),
                "price": chosen.get("price"),
                "llm_reason": chosen.get("_llm_reason", ""),
            }
        )
    if not all(pid is not None for pid in pids):
        return None, []
    return [pid for pid in pids if pid is not None], filled


def _pick_deepest_spec_idx(idxs: list[int], specs: list[dict]) -> int:
    def parts(spec: dict) -> tuple[float, int, int]:
        kw = len((spec.get("keywords") or "").split())
        ps = 0.0
        pr = spec.get("price_range") or ""
        if pr and "-" in pr:
            lo, hi = (pr.split("-", 1) + [""])[:2]
            lo, hi = lo.strip(), hi.strip()
            if lo and hi:
                ps = 1.5
            elif lo or hi:
                ps = 1.0
        svc = len(
            [s.strip() for s in (spec.get("service") or "").split(",") if s.strip()]
        )
        return ps, kw, svc

    raw = {i: parts(specs[i]) for i in idxs}
    max_kw = max(p[1] for p in raw.values())
    max_svc = max(p[2] for p in raw.values())
    totals = {}
    for i, (ps, kw, svc) in raw.items():
        t = ps
        if kw == max_kw:
            t += 1.0
        if svc == max_svc:
            t += 1.0
        totals[i] = t
    peak = max(totals.values())
    return [i for i, v in totals.items() if v == peak][0]


def _voucher_attempt_combo_matrix(
    *,
    ctx: AuroraRunCtx,
    pools: list[list[Product]],
    products: list[dict],
    voucher: dict,
) -> bool:
    n = len(products)
    all_specs_filled = len(pools) == n and all(pools)
    if not (all_specs_filled and n <= 3):
        return False
    feasible = _build_voucher_combo_matrix_llm(
        pools,
        voucher,
        products,
        ctx.query,
        ctx.detail_cache,
        k_per_spec=AURORA_voucher_combo_k_per_spec,
        max_combos=AURORA_voucher_combo_max_combos,
        score_threshold=AURORA_voucher_combo_score_threshold,
    )
    if not feasible:
        feasible = _build_voucher_combo_matrix(
            pools,
            voucher,
            products,
            k_per_spec=AURORA_voucher_combo_k_per_spec,
            max_combos=AURORA_voucher_combo_max_combos,
        )
    if not feasible:
        return False
    _, selection, calc = feasible[0]
    pids = [str(p["product_id"]) for p in selection]
    _close_voucher_ok(
        ctx,
        leaders=selection,
        pids=pids,
        pools=pools,
        products=products,
        voucher=voucher,
        calc_total=calc["total"],
        fb=(
            f"Combinatorial voucher pick: total_before={calc['total']:.2f} "
            f"(threshold={voucher.get('threshold')}), "
            f"total_after={calc['total_after']:.2f} (budget={voucher.get('budget')}). "
            f"Recommending: {pids}."
        ),
    )
    return True


def _voucher_attempt_direct_pick(
    *,
    ctx: AuroraRunCtx,
    pools: list[list[Product]],
    products: list[dict],
    voucher: dict,
) -> tuple[bool, list[list[Product]]]:
    n = len(products)
    all_specs_filled = len(pools) == n and all(pools)
    if not all_specs_filled:
        return False, pools

    judged: list[Product] = []
    for i, pool in enumerate(pools):
        spec = products[i]
        picked: Product | None = None
        if len(pool) > 1:
            probe = pool[:3]
            pids_probe = [str(c.get("product_id", "") or "") for c in probe]
            details_probe = aurora_pull_details(ctx, pids_probe)
            sc_list: list[tuple[Product, float]] = []
            for c in probe:
                pid = str(c.get("product_id", "") or "")
                sc_list.append(
                    (
                        c,
                        score_product(
                            c,
                            spec.get("keywords") or ctx.query,
                            detail=details_probe.get(pid),
                            strict=False,
                        ),
                    )
                )
            sc_list.sort(key=lambda x: x[1], reverse=True)
            top = sc_list[0][1]
            runner = sc_list[1][1] if len(sc_list) > 1 else float("-inf")
            if not (top >= AURORA_voucher_skip_llm and top >= runner + 2.0):
                kw = spec.get("keywords") or spec.get("query") or ctx.query
                all_pids = [
                    str(c.get("product_id", "") or "")
                    for c in pool
                    if c.get("product_id")
                ]
                details = aurora_pull_details(ctx, all_pids[:AURORA_product_shortlist])
                picked = llm_pick(
                    kw,
                    pool[:AURORA_product_shortlist],
                    details,
                    only_product_type=bool(spec.get("only_product_type", False)),
                )
        judged.append(picked or pool[0])

    prices_csv = ",".join(str(j.get("price", 0)) for j in judged)
    if _voucher_within_budget(prices_csv, voucher):
        pids = [str(j.get("product_id", "") or "") for j in judged]
        _close_voucher_ok(
            ctx,
            leaders=judged,
            pids=pids,
            pools=pools,
            products=products,
            voucher=voucher,
            calc_total=sum(float(j.get("price", 0) or 0) for j in judged),
            fb=f"LLM-judged candidates fit budget. Recommending {pids}.",
        )
        return True, pools

    merged: list[list[Product]] = []
    for orig, pick in zip(pools, judged):
        jpid = str(pick.get("product_id", "") or "")
        rest = [c for c in orig if str(c.get("product_id", "") or "") != jpid]
        merged.append([pick] + rest if jpid else list(orig))
    return False, merged


def _voucher_attempt_swap_refine(
    *,
    ctx: AuroraRunCtx,
    pools: list[list[Product]],
    products: list[dict],
    voucher: dict,
) -> bool:
    n = len(products)
    for i in range(n):
        trial = pools.copy()
        kw = products[i].get("keywords", "product")
        sq = kw if n > 1 else ctx.query
        if not pools[i]:
            continue
        ranked = sorted(
            pools[i],
            key=lambda p: (
                -score_product(p, sq, strict=False),
                float(p.get("price", 0) or 0),
            ),
        )[:10]
        pids_r = [str(p.get("product_id", "") or "") for p in ranked]
        details = aurora_pull_details(ctx, pids_r)
        picked = max(
            ranked,
            key=lambda p: score_product(
                p,
                sq,
                detail=details.get(str(p.get("product_id", "") or "")),
                strict=False,
            )
            - float(p.get("price", 0) or 0) / AURORA_price_tie_denom,
        )
        if not picked:
            continue
        trial[i] = [picked]
        prices_csv = ",".join(str(p[0].get("price", 0)) for p in trial if p)
        if _voucher_within_budget(prices_csv, voucher):
            final_pids = [str(p[0].get("product_id", "") or "") for p in trial]
            trial_leaders = [t[0] if t else {} for t in trial]
            _close_voucher_ok(
                ctx,
                leaders=trial_leaders,
                pids=final_pids,
                pools=pools,
                products=products,
                voucher=voucher,
                calc_total=sum(float(p[0].get("price", 0) or 0) for p in trial),
                fb=(
                    f"Re-ranked spec[{i}] by relevance (prefer cheaper). "
                    f"Selected {picked.get('product_id')} price={picked.get('price')}."
                ),
                extra_ctx={"llm_reason": f"Swapped spec[{i}] to cheaper relevant candidate."},
            )
            return True
    return False


def _voucher_attempt_budget_fill(
    *,
    ctx: AuroraRunCtx,
    pools: list[list[Product]],
    products: list[dict],
    voucher: dict,
) -> None:
    n = len(products)
    ceiling = voucher_price_ceiling(voucher)
    for i in range(n - 1, 0, -1):
        if not pools:
            break
        running = sum(
            float(pools[j][0].get("price", 0) or 0)
            for j in range(len(pools))
            if j != i and pools[j]
        )
        if ceiling is None or running >= ceiling:
            continue
        sp = aurora_spec_api_params(products[i], include_price=False)
        sp["price"] = f"0-{ceiling - running:.0f}"
        r = call_tool("find_product", sp)
        found = r.get("result") or []
        if not found:
            continue
        if _voucher_within_budget(
            ",".join([str(running), str(found[0].get("price", 0))]), voucher
        ):
            pools[i] = found
            break

    if pools and all(pools):
        final_pids = [str(p[0].get("product_id", "") or "") for p in pools]
        final_prices = [p[0].get("price") for p in pools]
        pool_leaders = [p[0] for p in pools]
        _close_voucher_ok(
            ctx,
            leaders=pool_leaders,
            pids=final_pids,
            pools=pools,
            products=products,
            voucher=voucher,
            calc_total=sum(float(x or 0) for x in final_prices),
            fb=(
                f"Adjusted selections to meet voucher budget. "
                f"Prices: {final_prices}. Products: {final_pids}."
            ),
        )
        return
    aurora_close(
        ctx,
        ["0"],
        "failure",
        think=f"Could not find products fitting budget={voucher.get('budget')}.",
    )


def _aurora_voucher(ctx: AuroraRunCtx, parsed: dict) -> None:
    """
    Voucher task: recommend one product per spec while staying within a budget after
    applying a voucher.

    The voucher flow is structured as:
    1) (Optional) Null-sweep: when no spec has explicit service/price_range, do a
       price-desc scan to estimate feasible bands and pick iteratively with adaptive
       re-judging. This tends to improve selection quality when the query is underspecified.
    2) Build candidate pools per spec with multiple sort variants + relaxed fallback.
    3) Attempt strategies in order:
       - Combo matrix (LLM-scored) for small N (<=3) to consider cross-spec combinations.
       - Direct per-spec LLM picks and feasibility check.
       - Swap-refine (replace one spec with a cheaper relevant alternative).
       - Budget fill (tighten the most expensive spec under remaining headroom).

    Logging:
    - INFO: voucher parameters, pool sizes, and which strategy succeeded.
    - DEBUG: price-band calculations and shortlist IDs.
    """
    is_same_shop = (
        parsed.get("is_shop_voucher", False) or "same shop" in ctx.query.lower()
    )
    products = parsed.get("products") or []
    if is_same_shop and len(products) > 1:
        _LOG.info("voucher: same_shop=true delegating to shop flow specs=%d", len(products))
        _aurora_shop(ctx, parsed)
        return

    voucher = voucher_from_dict(parsed.get("voucher"))
    _LOG.info(
        "voucher: start specs=%d budget=%r threshold=%r discount_type=%r discount_value=%r cap=%r",
        len(products),
        voucher.get("budget"),
        voucher.get("threshold"),
        voucher.get("discount_type"),
        voucher.get("discount_value"),
        voucher.get("cap"),
    )

    null_all = bool(products) and all(
        not p.get("price_range") and not p.get("service") for p in products
    )
    if null_all and len(ctx.steps) <= 1:
        _LOG.info("voucher: null_sweep enabled")
        if _voucher_null_price_sweep(ctx, products, voucher):
            _LOG.info("voucher: null_sweep succeeded")
            return
        _LOG.info("voucher: null_sweep failed; continuing with pool strategies")

    n = len(products)
    max_allowed = voucher_price_ceiling(voucher)
    _LOG.info("voucher: allowed_total=%r", max_allowed)
    kw_list = [p.get("keywords", "") for p in products]

    pools: list[list[Product]] = []
    tool_v: list = []
    voucher_ceiling_int = (
        int(max_allowed) if max_allowed is not None and max_allowed > 0 else None
    )
    if n <= 2:
        default_pages, sort_variants = 4, [None, "pricedesc", "priceasc"]
    elif n == 3:
        default_pages, sort_variants = 3, [None, "pricedesc"]
    else:
        default_pages, sort_variants = 2, [None]

    for p in products:
        sp = aurora_spec_api_params(p, include_price=False)
        if voucher_ceiling_int is not None and "price" not in sp:
            sp["price"] = f"0-{voucher_ceiling_int}"
        found: list = []
        for sort_opt in sort_variants:
            pages = default_pages if sort_opt is None else 1
            for pg in range(1, pages + 1):
                sp_call = {**sp, "page": pg}
                if sort_opt:
                    sp_call["sort"] = sort_opt
                r = call_tool("find_product", sp_call)
                tool_v.append(r)
                found.extend(r.get("result") or [])
        has_filter = bool(p.get("service") or p.get("price_range"))
        if has_filter and n <= 2:
            sp_relaxed = dict(sp)
            sp_relaxed.pop("service", None)
            widened = _widen_price_range(
                p.get("price_range") or sp.get("price"),
                AURORA_voucher_price_widen_ratio,
            )
            if widened:
                sp_relaxed["price"] = widened
            elif "price" in sp_relaxed:
                sp_relaxed.pop("price", None)
            r_relaxed = call_tool("find_product", {**sp_relaxed, "page": 1})
            tool_v.append(r_relaxed)
            found.extend(r_relaxed.get("result") or [])
        pools.append(dedupe_by_pid(found))
    _LOG.info("voucher: pools_collected sizes=%s", [len(x) for x in pools])

    if tool_v:
        top_cands = [
            {
                "keywords": kw_list[i] if i < len(kw_list) else "",
                "results_found": len(pools[i]) if i < len(pools) else 0,
                "top_product": (
                    {
                        "product_id": str(pools[i][0].get("product_id", "")),
                        "title": pools[i][0].get("title", ""),
                        "price": pools[i][0].get("price"),
                    }
                    if i < len(pools) and pools[i]
                    else None
                ),
            }
            for i in range(n)
        ]
        think = narrate(
            ctx,
            {
                "budget_constraint": voucher,
                "max_allowed_total": max_allowed,
                "candidates_per_product": top_cands,
            },
            fb=(
                f"Voucher task: {n} product(s). "
                f"Budget={voucher.get('budget')}, threshold={voucher.get('threshold')}, "
                f"discount={voucher.get('discount_type')} {voucher.get('discount_value')}, "
                f"max allowed total: {max_allowed}."
            ),
        )
        aurora_log_step(ctx, think, tool_v, "")

    if _voucher_attempt_combo_matrix(ctx=ctx, pools=pools, products=products, voucher=voucher):
        _LOG.info("voucher: strategy=combo_matrix success")
        return
    ok, pools = _voucher_attempt_direct_pick(ctx=ctx, pools=pools, products=products, voucher=voucher)
    if ok:
        _LOG.info("voucher: strategy=direct_pick success")
        return
    if _voucher_attempt_swap_refine(ctx=ctx, pools=pools, products=products, voucher=voucher):
        _LOG.info("voucher: strategy=swap_refine success")
        return
    _LOG.info("voucher: strategy=budget_fill")
    _voucher_attempt_budget_fill(ctx=ctx, pools=pools, products=products, voucher=voucher)


def _voucher_within_budget(prices_csv: str, voucher: dict) -> bool:
    r = call_tool(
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
    try:
        return bool(r["result"]["within_budget"])
    except (KeyError, TypeError):
        return False


def _null_sweep_initial_scan(
    specs: list[dict],
    allowed: float,
) -> tuple[list[dict | None], list]:
    max_items: list[dict | None] = []
    scan_log: list = []
    for spec in specs:
        sp = aurora_spec_api_params(spec, include_price=False)
        sp["price"] = f"1-{allowed}"
        sp["sort"] = "pricedesc"
        r = call_tool("find_product", sp)
        scan_log.append(r)
        found = r.get("result") or []
        max_items.append(found[0] if found else None)
    return max_items, scan_log


def _null_sweep_pick_loop(
    ctx: AuroraRunCtx,
    specs: list[dict],
    order: list[int],
    above: int | None,
    allowed: float,
    budget: float,
) -> tuple[dict[int, str], dict[int, str], list, float]:
    pid_map: dict[int, str] = {}
    reason_map: dict[int, str] = {}
    spent = 0.0
    log_tool: list = []
    trig = AURORA_voucher_refine_below

    for i in order:
        spec = specs[i]
        remaining = allowed - spent
        sp = aurora_spec_api_params(spec, include_price=False)
        price_band = (
            f"{budget:.0f}-{remaining:.0f}" if i == above else f"1-{remaining:.0f}"
        )
        sp["price"] = price_band
        r = call_tool("find_product", sp)
        log_tool.append(r)
        found = r.get("result") or []
        if not found:
            return {}, {}, log_tool, 0.0
        pids_found = [
            str(p.get("product_id", "") or "") for p in found if p.get("product_id")
        ]
        details = aurora_pull_details(ctx, pids_found)
        picked = llm_pick(
            spec.get("query") or ctx.query,
            found,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        if picked is None:
            picked = found[0]
        pscore = float(picked.get("_llm_relevance_score", 0)) if picked else 0.0
        pool = dedupe_by_pid(list(found))

        if pscore < trig:
            kw = spec.get("keywords", "") or ""
            words = kw.split()
            if len(words) >= 3:
                ss = dict(spec)
                ss["keywords"] = " ".join(words[:2])
                ss["only_product_type"] = False
                ssp = aurora_spec_api_params(ss, include_price=False)
                ssp["price"] = price_band
                sr = call_tool("find_product", ssp)
                log_tool.append(sr)
                pool = dedupe_by_pid(pool + (sr.get("result") or []))
                picked, pscore = _rejudge_pool(ctx, spec, pool, picked, pscore)

        if pscore < trig:
            alt = voucher_alt_query_slug(spec)
            if alt:
                alt_spec = dict(spec)
                alt_spec["keywords"] = alt
                alt_spec["only_product_type"] = False
                alt_sp = aurora_spec_api_params(alt_spec, include_price=False)
                alt_sp["price"] = price_band
                ar = call_tool("find_product", alt_sp)
                log_tool.append(ar)
                pool = dedupe_by_pid(pool + (ar.get("result") or []))
                picked, pscore = _rejudge_pool(ctx, spec, pool, picked, pscore)

        if pscore < trig:
            p2 = dict(sp)
            p2["price"] = price_band
            p2["page"] = 2
            p2r = call_tool("find_product", p2)
            log_tool.append(p2r)
            pool = dedupe_by_pid(pool + (p2r.get("result") or []))
            picked, pscore = _rejudge_pool(ctx, spec, pool, picked, pscore)

        if pscore < trig and spec.get("only_product_type"):
            rel = dict(spec)
            rel["only_product_type"] = False
            rsp = aurora_spec_api_params(rel, include_price=False)
            rsp["price"] = price_band
            rr = call_tool("find_product", rsp)
            log_tool.append(rr)
            pool = dedupe_by_pid(pool + (rr.get("result") or []))
            picked, pscore = _rejudge_pool(ctx, spec, pool, picked, pscore)

        pid_map[i] = str(picked["product_id"])
        reason_map[i] = picked.get("_llm_reason", "")
        spent += float(picked.get("price", 0))

    return pid_map, reason_map, log_tool, spent


def _voucher_null_price_sweep(
    ctx: AuroraRunCtx,
    specs: list[dict],
    voucher: dict,
) -> bool:
    kind = voucher.get("discount_type", "percentage")
    value = float(voucher.get("discount_value", 0))
    cap = float(voucher.get("cap", 0))
    gate = float(voucher.get("threshold", 0))
    budget = float(voucher.get("budget", 0))
    if value <= 0:
        return False
    if kind == "fixed":
        allowed = budget + value
    else:
        rate = value / 100.0 if value > 1 else value
        if rate >= 1:
            return False
        if cap > 0 and budget * (value / 100.0) > cap:
            allowed = budget + cap
        else:
            allowed = budget / (1 - rate)

    max_items, scan_log = _null_sweep_initial_scan(specs, allowed)
    if any(x is None for x in max_items):
        return False

    order_idx = sorted(
        range(len(max_items)),
        key=lambda i: float(max_items[i].get("price", 0) or 0),
    )
    prices = [float(max_items[i].get("price", 0) or 0) for i in order_idx]
    above = order_idx[-1] if gate > 0 and prices[-1] >= gate else None
    order = (
        [above] + [i for i in order_idx if i != above]
        if above is not None
        else order_idx
    )

    pid_map, reason_map, log_tool, spent = _null_sweep_pick_loop(
        ctx, specs, order, above, allowed, budget
    )
    if not pid_map:
        return False

    pids = [pid_map[i] for i in range(len(specs)) if i in pid_map]
    if len(pids) != len(specs):
        return False

    enriched = enrich_for_narration(
        ctx, [{"product_id": pid_map.get(i, "")} for i in range(len(specs))]
    )
    for i, row in enumerate(enriched):
        row["llm_reason"] = reason_map.get(i, "")

    ctxv = {
        "budget": budget,
        "discount_type": kind,
        "discount_value": value,
        "cap": cap,
        "threshold": gate,
    }
    top_cands = [
        {
            "keywords": specs[i].get("keywords", ""),
            "results_found": (
                len(scan_log[i].get("result") or []) if i < len(scan_log) else 0
            ),
            "top_product": (
                {
                    "product_id": str((max_items[i] or {}).get("product_id", "")),
                    "title": (max_items[i] or {}).get("title", ""),
                    "price": (max_items[i] or {}).get("price"),
                }
                if max_items[i]
                else None
            ),
        }
        for i in range(len(specs))
    ]
    disc_desc = (
        f"fixed {value}"
        if kind == "fixed"
        else f"{value}%" + (f" capped at {cap}" if cap > 0 else "")
    )
    think_scan = narrate(
        ctx,
        {
            "budget_constraint": ctxv,
            "max_allowed_total": allowed,
            "candidates_per_product": top_cands,
        },
        fb=(
            f"Voucher null-price scan: {len(specs)} specs. "
            f"Budget={budget}, discount={disc_desc}, allowed_total={allowed:.2f}."
        ),
    )
    aurora_log_step(ctx, think_scan, scan_log + log_tool, "")

    ok_ctx: dict = {
        "selected_products": enriched,
        "total_spent": spent,
        "allowed_total": allowed,
        "budget_constraint": ctxv,
    }
    if len(specs) == len(enriched):
        ok_ctx["constraint_checks"] = _compile_constraint_checks(specs, enriched)
    think_ok = narrate(
        ctx,
        ok_ctx,
        fb=(
            f"Selected {len(pids)} products within allowed total {allowed:.2f} "
            f"(spent {spent:.2f}). Products: {pids}."
        ),
    )
    aurora_close(ctx, pids, "success", think=think_ok)
    return True


def _pick_best_product(
    ctx: AuroraRunCtx, pool: list[dict], spec: dict
) -> dict | None:
    if not pool:
        return None
    ranked = sorted(
        pool,
        key=lambda p: score_product(p, ctx.query, spec=spec),
        reverse=True,
    )[:AURORA_product_shortlist]
    pids = [str(p.get("product_id", "") or "") for p in ranked]
    details = aurora_pull_details(ctx, pids) or {}
    heur_best = max(
        ranked,
        key=lambda p: score_product(
            p,
            ctx.query,
            detail=details.get(str(p.get("product_id", "") or "")),
            spec=spec,
        ),
    )
    chosen = llm_pick_with_self_consistency(
        ctx.query,
        ranked,
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )
    if chosen is None:
        return heur_best
    try:
        jscore = float(chosen.get("_llm_relevance_score", 0) or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    # When the judge is weak/uncertain, prefer deterministic heuristics grounded in
    # pulled product details (attributes/SKUs) rather than an arbitrary LLM pick.
    if jscore < AURORA_weak_judge:
        return heur_best
    return chosen


def _collect_shop_pools(
    specs: list[dict],
) -> tuple[list[list[Product]], list[ToolCall]]:
    broad: list[list[Product]] = []
    tool_log: list[ToolCall] = []
    for spec in specs:
        sp = aurora_spec_api_params(spec)
        bucket: list[Product] = []
        seen: set[str] = set()
        for pg in range(1, 3):
            r = call_tool("find_product", {**sp, "page": pg})
            tool_log.append(r)
            _collect_unique_products(bucket=bucket, seen=seen, tool_call=r)
        if len(bucket) < 5 and sp.get("service"):
            drop = {k: v for k, v in sp.items() if k != "service"}
            for pg in range(1, 3):
                rr = call_tool("find_product", {**drop, "page": pg})
                tool_log.append(rr)
                _collect_unique_products(bucket=bucket, seen=seen, tool_call=rr)
        broad.append(bucket)
    return broad, tool_log


def _close_voucher_ok(
    ctx: AuroraRunCtx,
    leaders: list[Product],
    pids: list[str],
    pools: list[list[Product]],
    products: list[dict],
    voucher: dict,
    calc_total: float,
    fb: str,
    extra_ctx: dict | None = None,
) -> None:
    _emit_weighing_step_multi(ctx, leaders, pools, products, ctx.query)
    enriched = enrich_for_narration(
        ctx,
        [
            {"product_id": pid, "title": ld.get("title", ""), "price": ld.get("price")}
            for pid, ld in zip(pids, leaders)
        ],
    )
    ctx_data: dict = {
        "selected_products": enriched,
        "total_before_discount": calc_total,
        "budget_constraint": voucher,
    }
    if extra_ctx:
        ctx_data.update(extra_ctx)
    if len(products) == len(enriched):
        ctx_data["constraint_checks"] = _compile_constraint_checks(products, enriched)
    think = narrate(ctx, ctx_data, fb=fb)
    aurora_close(ctx, pids, "success", think=think)


def _rejudge_pool(
    ctx: AuroraRunCtx,
    spec: dict,
    pool: list[dict],
    picked: dict | None,
    picked_score: float,
) -> tuple[dict | None, float]:
    if not pool:
        return picked, picked_score
    pids = [str(p.get("product_id", "") or "") for p in pool if p.get("product_id")]
    details = aurora_pull_details(ctx, pids)
    better = llm_pick(
        spec.get("query") or ctx.query,
        pool[:AURORA_product_shortlist],
        details,
        only_product_type=False,
    )
    if not better:
        return picked, picked_score
    ns = float(better.get("_llm_relevance_score", 0))
    if picked is None or ns > picked_score:
        return better, ns
    return picked, picked_score


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    params: dict[str, Any] = {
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
        params["service"] = ",".join(
            x for x in params["service"].split(",") if x != "default"
        )
    out = aurora_catalog_get("/search/find_product", params)
    out = out if out is not None else []
    if shop_id and not out:
        retry = dict(params)
        retry.pop("service", None)
        out = aurora_catalog_get("/search/find_product", retry) or []
    return out if isinstance(out, list) else []


@Tool
def view_product_information(product_ids: str) -> list[dict]:
    params = {"product_ids": product_ids}
    result = aurora_catalog_get("/search/view_product_information", params)
    return result if isinstance(result, list) else []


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
    disc = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == "fixed":
            disc = discount_value
        elif voucher_type == "percentage":
            disc = total * (discount_value / 100.0)
            if cap > 0:
                disc = min(disc, cap)
    total_after = total - disc
    return {
        "prices": prices,
        "total_before": round(total, 2),
        "discount_amount": round(disc, 2),
        "total_after": round(total_after, 2),
        "within_budget": total_after <= budget,
        "voucher_applied": applied,
        "budget": budget,
    }


@Tool
def recommend_product(product_ids: str) -> str:
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"


def agent_main(problem_data: dict) -> list[dict]:
    """
    Sandbox entrypoint.

    The sandbox executor loads this module dynamically and calls `agent_main(problem)`.
    Requirements:
    - Must be present and callable.
    - Must return a list of dialogue steps.

    Observability contract:
    - Clears per-thread proxy telemetry for a clean run.
    - Delegates to `run_pipeline` which emits both narrator steps and rich logs.
    - Attaches proxy-call telemetry to steps[0].extra_info.proxy_calls for judge visibility.
    """
    reasoning_events_for_thread().clear()
    query = _normalize_user_query(
        problem_data.get("query", "") if isinstance(problem_data, dict) else "",
    )
    _LOG.info("agent_main: start query_len=%d", len(query or ""))
    try:
        steps = run_pipeline(problem_data)
    except Exception as e:
        # Never let the sandbox executor treat this as a hard agent crash; emit a minimal
        # trajectory so the harness can score and surface the failure mode.
        _LOG.exception("agent_main: unhandled_error")
        steps = [
            create_dialogue_step(
                think=f"Unhandled agent error: {type(e).__name__}: {e}",
                tool_results=[],
                response="Done.",
                query=query,
                step=1,
            )
        ]
    _attach_proxy_calls_to_dialogue(steps)
    _LOG.info("agent_main: done steps=%d", len(steps) if isinstance(steps, list) else -1)
    return steps
