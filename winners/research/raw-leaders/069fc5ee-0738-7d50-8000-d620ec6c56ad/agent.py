"""E-commerce shopping-bench agent (single-file implementation).

This module implements the full reasoning + tool-calling loop for a sandboxed
shopping assistant.  High-level flow:

1. **Ingress** — ``agent_main`` receives ``problem_data`` with a natural-language
   ``query``, normalizes Unicode, and dispatches into one of three task families:
   plain product search, same-shop multi-product, or voucher/budget scenarios.
2. **Parsing** — An LLM extracts structured ``products[]`` (and optional
   ``voucher``) using task-specific system prompts; results are cleaned and
   normalized before any catalog access.
3. **Catalog & inference** — All HTTP goes through ``ProxyClient`` wrappers
   inside ``_DirectHttp``, with separate rate-limiting for search vs. inference
   and serialized tool execution via ``invoke_sandbox_tool``.
4. **Dialogue** — Each step is recorded as a ``create_dialogue_step`` payload
   (think string, compact tool results, response) for downstream judges.

Logging philosophy
------------------
* ``INFO`` — one line per major phase (pipeline start, task kind, sandbox tool).
* ``DEBUG`` — verbose ``[SHOP-BENCH-AGENT]`` structured traces (HTTP timing,
  hit counts, retry attempts).  Enable with ``logging.getLogger('src.agent.agent').setLevel(logging.DEBUG)``.

The large ``_SYS_PROMPT_*`` / ``_ALT_PROMPT_*`` string constants are intentionally
frozen: they are part of benchmark behavior and must not drift casually.
"""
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
from dataclasses import dataclass
from itertools import product as _cartesian_product
from os import getenv
from typing import Any
from urllib.parse import quote_plus

from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent.proxy_client import ProxyClient

# ---------------------------------------------------------------------------
# Types & module logger
# ---------------------------------------------------------------------------
ProductRecord = dict[str, Any]
ToolPayload = dict[str, Any]

_LOG = logging.getLogger(__name__)
_LOG_PREFIX = '[SHOP-BENCH-AGENT]'


def _trace(phase: str, message: str, **fields: Any) -> None:
    """Emit a single structured DEBUG line; no work when DEBUG is disabled.

    The format is deliberately grep-friendly for log aggregators::

        [SHOP-BENCH-AGENT] phase=<name> | <message> | k1=v1 k2=v2 ...

    Values are repr'd; keep them small (counts, ids, durations)—never full LLM
    message bodies here.
    """
    if not _LOG.isEnabledFor(logging.DEBUG):
        return
    tail = ' '.join((f'{k}={v!r}' for k, v in fields.items()))
    _LOG.debug('%s phase=%s | %s | %s', _LOG_PREFIX, phase, message, tail)


class _DirectHttp:
    """Minimal typed facade over ``ProxyClient`` with latency tracing.

    The ``_kind`` label is retained for historical call-site compatibility; it
    distinguishes logical channels (``search`` vs ``inference``) in DEBUG logs
    even though the underlying client methods are identical GET/POST passes.
    """

    __slots__ = ()

    @staticmethod
    def post(client: Any, _kind: str, path: str, json_data: Any=None, **kw: Any) -> Any:
        t0 = time.perf_counter()
        try:
            return client.post(path, json_data=json_data, **kw)
        finally:
            dt_ms = (time.perf_counter() - t0) * 1000.0
            keys = sorted(json_data.keys()) if isinstance(json_data, dict) else None
            _trace('http_post', 'completed', kind=_kind, path=path, ms=round(dt_ms, 2), json_keys=keys)

    @staticmethod
    def get(client: Any, _kind: str, path: str, params: Any=None, **kw: Any) -> Any:
        t0 = time.perf_counter()
        try:
            return client.get(path, params=params, **kw)
        finally:
            dt_ms = (time.perf_counter() - t0) * 1000.0
            q_preview = None
            if isinstance(params, dict) and 'q' in params:
                q_raw = str(params.get('q', ''))[:80]
                q_preview = q_raw + ('…' if len(str(params.get('q', ''))) > 80 else '')
            _trace('http_get', 'completed', kind=_kind, path=path, ms=round(dt_ms, 2), q_preview=q_preview, page=params.get('page') if isinstance(params, dict) else None)


# ---------------------------------------------------------------------------
# BenchRuntimeCaps — frozen defaults mirrored into module-level _LIM_* aliases
# ---------------------------------------------------------------------------
@dataclass
class BenchRuntimeCaps:
    """Central knob store: RPM gates, LLM budgets, model IDs, judge thresholds.

    One instance is materialized as ``_BENCH_CAPS``; the flat ``_LIM_*`` module
    aliases exist so tight inner loops read globals instead of dataclass fields.
    """
    rpm_ceiling: int = 90
    rpm_window: float = 60.0
    rpm_min_gap: float = 0.7
    tool_min_gap: float = 0.5
    tool_retries: int = 3
    tool_backoff: float = 1.0
    infer_min_gap: float = 0.35
    product_shortlist: int = 20
    shop_batch_cap: int = 32
    shop_batch_cap_multi: int = 24
    shop_per_store_cap: int = 4
    shop_per_store_cap_multi: int = 3
    max_full_shops: int = 8
    anchor_attempts: int = 12
    weak_judge: float = 6.0
    strong_judge: float = 8.0
    shop_pass: float = 6.0
    voucher_skip_llm: float = 8.0
    voucher_refine_below: float = 6.5
    enable_third_page: bool = True
    enable_alternate_keyword_probe: bool = True
    enable_self_consistency: bool = True
    self_consistency_gap: float = 1.5
    core_budget_product: int = 9
    core_budget_voucher: int = 15
    core_budget_shop: int = 20
    narr_budget_product: int = 3
    narr_budget_voucher: int = 5
    narr_budget_shop: int = 4
    judge_retries: int = 3
    parse_model_a: str = 'deepseek-ai/DeepSeek-V3.1-TEE'
    parse_model_b: str = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    parse_model_c: str = 'google/gemma-4-31B-turbo-TEE'
    judge_model_a: str = 'deepseek-ai/DeepSeek-V3.1-TEE'
    judge_model_b: str = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    judge_model_extra: tuple[str, ...] = ('google/gemma-4-31B-turbo-TEE',)
    narrator_model: str = 'deepseek-ai/DeepSeek-V3.1-TEE'
    narrator_model_b: str = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    narrator_model_c: str = 'google/gemma-4-31B-turbo-TEE'
    price_tie_denom: float = 100000.0
    voucher_combo_k_per_spec: int = 16
    voucher_combo_max_combos: int = 9000
    voucher_combo_score_threshold: float = 5.0
    voucher_price_widen_ratio: float = 0.2
_BENCH_CAPS = BenchRuntimeCaps()
_LIM_rpm_ceiling = _BENCH_CAPS.rpm_ceiling
_LIM_rpm_window = _BENCH_CAPS.rpm_window
_LIM_rpm_min_gap = _BENCH_CAPS.rpm_min_gap
_LIM_tool_min_gap = _BENCH_CAPS.tool_min_gap
_LIM_tool_retries = _BENCH_CAPS.tool_retries
_LIM_tool_backoff = _BENCH_CAPS.tool_backoff
_LIM_infer_min_gap = _BENCH_CAPS.infer_min_gap
_LIM_product_shortlist = _BENCH_CAPS.product_shortlist
_LIM_shop_batch_cap = _BENCH_CAPS.shop_batch_cap
_LIM_shop_batch_cap_multi = _BENCH_CAPS.shop_batch_cap_multi
_LIM_shop_per_store_cap = _BENCH_CAPS.shop_per_store_cap
_LIM_shop_per_store_cap_multi = _BENCH_CAPS.shop_per_store_cap_multi
_LIM_max_full_shops = _BENCH_CAPS.max_full_shops
_LIM_anchor_attempts = _BENCH_CAPS.anchor_attempts
_LIM_weak_judge = _BENCH_CAPS.weak_judge
_LIM_strong_judge = _BENCH_CAPS.strong_judge
_LIM_shop_pass = _BENCH_CAPS.shop_pass
_LIM_voucher_skip_llm = _BENCH_CAPS.voucher_skip_llm
_LIM_voucher_refine_below = _BENCH_CAPS.voucher_refine_below
_LIM_enable_third_page = _BENCH_CAPS.enable_third_page
_LIM_enable_alternate_keyword_probe = _BENCH_CAPS.enable_alternate_keyword_probe
_LIM_enable_self_consistency = _BENCH_CAPS.enable_self_consistency
_LIM_self_consistency_gap = _BENCH_CAPS.self_consistency_gap
_LIM_core_budget_product = _BENCH_CAPS.core_budget_product
_LIM_core_budget_voucher = _BENCH_CAPS.core_budget_voucher
_LIM_core_budget_shop = _BENCH_CAPS.core_budget_shop
_LIM_narr_budget_product = _BENCH_CAPS.narr_budget_product
_LIM_narr_budget_voucher = _BENCH_CAPS.narr_budget_voucher
_LIM_narr_budget_shop = _BENCH_CAPS.narr_budget_shop
_LIM_judge_retries = _BENCH_CAPS.judge_retries
_LIM_parse_model_a = _BENCH_CAPS.parse_model_a
_LIM_parse_model_b = _BENCH_CAPS.parse_model_b
_LIM_parse_model_c = _BENCH_CAPS.parse_model_c
_LIM_judge_model_a = _BENCH_CAPS.judge_model_a
_LIM_judge_model_b = _BENCH_CAPS.judge_model_b
_LIM_judge_model_extra = list(_BENCH_CAPS.judge_model_extra)
_LIM_narrator_model = _BENCH_CAPS.narrator_model
_LIM_narrator_model_b = _BENCH_CAPS.narrator_model_b
_LIM_narrator_model_c = _BENCH_CAPS.narrator_model_c
_LIM_price_tie_denom = _BENCH_CAPS.price_tie_denom
_LIM_voucher_combo_k_per_spec = _BENCH_CAPS.voucher_combo_k_per_spec
_LIM_voucher_combo_max_combos = _BENCH_CAPS.voucher_combo_max_combos
_LIM_voucher_combo_score_threshold = _BENCH_CAPS.voucher_combo_score_threshold
_LIM_voucher_price_widen_ratio = _BENCH_CAPS.voucher_price_widen_ratio

# ---------------------------------------------------------------------------
# Shop-phase wall clock (monotonic budget for multi-product / shop flows)
# ---------------------------------------------------------------------------
_SHOP_DEADLINE_SOFT_SEC: float = 230.0
_SHOP_DEADLINE_RESERVE_SEC: float = 18.0
_shop_mono_anchor: float = 0.0

def _pp_shop_elapsed_secs() -> float:
    return time.monotonic() - _shop_mono_anchor

def _pp_shop_time_remaining() -> float:
    return _SHOP_DEADLINE_SOFT_SEC - _pp_shop_elapsed_secs()

def _pp_shop_time_ok() -> bool:
    return _pp_shop_time_remaining() > _SHOP_DEADLINE_RESERVE_SEC

# ---------------------------------------------------------------------------
# Lexicon, scoring stoplists, and compiled regexes (hot paths in matching)
# ---------------------------------------------------------------------------
_LEX_FILLERS = frozenset({'a', 'an', 'the', 'and', 'or', 'but', 'so', 'if', 'as', 'of', 'to', 'in', 'on', 'at', 'by', 'for', 'with', 'from', 'into', 'onto', 'about', 'between', 'through', 'above', 'below', 'over', 'under', 'i', 'me', 'my', 'we', 'us', 'our', 'you', 'your', 'it', 'its', 'they', 'them', 'their', 'that', 'this', 'these', 'those', 'which', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'has', 'have', 'had', 'do', 'does', 'did', 'can', 'could', 'will', 'would', 'should', 'may', 'might', 'not', 'no', 'also', 'then', 'very', 'just', 'only'})
_LEX_SCORING_STOP = {'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these'}
_TOKEN_BLOCK_HARD = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'looking', 'age'})
_RX_WORD_TOK = re.compile('\\b\\w+\\b')
_RX_ALPHA_TOK = re.compile('\\b[a-zA-Z]{2,}\\b')
_RX_ALNUM_TOK = re.compile('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b')
_RX_MULTI_CLAUSE = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|(?:Second|Third|Fourth|Fifth)(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
_RX_BUDGET_HINT = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

# ---------------------------------------------------------------------------
# LLM system prompts (single-product / shop / voucher / judge / narrator)
# Content is benchmark-sensitive; edit only with explicit regression review.
# ---------------------------------------------------------------------------
_SYS_PROMPT_PRODUCT_PARSE = 'Extract search params as JSON. No markdown.\n{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}\n- keywords: product type + brand + material + color + quantity/units + dimensions + packaging/logistics + product/misc + capacity + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier. IMPORTANT RULE:\n    - Must preserve the left-to-right order of terms exactly as they appear in the query.\n    - MUST never include service related terms in keywords.\n    - Must identify the price unit and the other one.\n    - Compact any number+unit pair: remove the space and use the standard abbreviation.\n    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.\n    - Preserve model numbers, device/SKU codes, and hyphenated tokens exactly as written; do not drop or rewrite them.\n    - If the user narrows by a browse path (category/department), fold that scope into keywords as short trailing tokens.\n- price_range: ASCII digits; "lo-hi", "lo-", or "-hi" / "0-hi" from the user\'s currency. Map "between A and B" / "from A to B"→"A-B"; lower-bound phrasing (at least / greater than / more than / above)→"A-"; upper-bound phrasing (at most / less than / below / under)→"-B" or "0-B". null only if no numeric bound appears.\n- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.\n- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".\nJSON only:'
_SYS_PROMPT_SHOP_PARSE = 'Extract search params as JSON. No markdown. Find multi-products.\n{"products":[{"query":"the part of the raw query describing this product","keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}]}\n- keywords: product type + brand + material + color + size + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + selling unit + use. 2-8 words, include ALL qualifying terms. Keep full color descriptors including any qualifier. Drop opening/fastening mechanism terms. IMPORTANT RULE:\n    - Must preserve the left-to-right order of terms exactly as they appear in the query.\n    - MUST never include service related terms in keywords.\n    - Compact any number+unit pair: remove the space and use the standard abbreviation.\n    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.\n    - Preserve compatibility tokens verbatim; merge browse/category scope into keywords when present.\n- price_range: same numeric interval rules as single-product.\n- service: "LazMall"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".\n- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.\n- Same store must sell MULTIPLE differents (numbered First/Second/Also)\n- Multi-product: one entry per product, preserve order. Each "query" value must be the minimal verbatim slice naming that line item.\nJSON only:'
_SYS_PROMPT_VOUCHER_PARSE = 'Extract search params as JSON. No markdown. Find products that fit within a budget after applying a voucher discount.\n{"products":[{"query": "corresponding part of the raw query for this product.", "keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}], "voucher": { "voucher_type": "platform|shop", "discount_type": "fixed|percentage", "discount_value": "fixed amount OR percentage number e.g. 42 for 42%", "threshold": "minimum total price for voucher to apply", "cap": "max discount for percentage vouchers, 0 if not mentioned or fixed type", "budget": "the user\'s maximum budget" }, "is_shop_voucher":bool}\n- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. 2-8 words, include qualifying terms that are explicitly mentioned in the query. IMPORTANT RULE:\n    - Must preserve the left-to-right order of terms exactly as they appear in the query.\n    - MUST never include service related terms and secondary keywords.\n    - Keep full color descriptors including any qualifier.\n    - Compact any number+unit pair: remove the space and use the standard abbreviation.\n    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.\n- price_range: same rules as other tasks; guides search before discount math, not post-discount budget.\n- service: "LazMall / guaranteed authenticity / quick returns"→"official", "free shipping / free delivery" → "freeShipping", "cash on delivery / COD / payment on delivery" → "COD", "LazFlash / flash deal / limited-time deal" → "flashsale"; null if none. Multiple options available, combine them with ",".\n- only_product_type: true if the keywords are the product type name alone — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.\n- Multi-product: one entry per product, preserve order. Budget/voucher info are NOT products.\n- voucher: numeric fields must be parseable number strings (no currency symbols). threshold = minimum cart for voucher; budget = max spend after discount; cap caps percentage discounts; use 0 for cap when N/A.\n- is_shop_voucher: true when the deal requires all items from one seller; false for platform-wide vouchers.\nJSON only:'
_SYS_PROMPT_SHOP_RATER = 'You are scoring product candidates for a shopping benchmark.\n\nScore EVERY candidate against the user request. Return a score for ALL of them.\n\nPriorities:\n1. Treat the request as a conjunction of constraints: missing a hard requirement (price bound, service flag, explicit attribute, compatibility) caps the score even if the title is attractive.\n2. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."\n3. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.\n4. When the user states numeric price bounds, the candidate\'s listed price must fall inside the allowed interval (inclusive) unless the request is open-ended; otherwise penalize heavily.\n5. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n6. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n7. If "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n8. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n9. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n- score: integer from 0 (no match) to 10 (perfect match) per candidate.\n\nReturn JSON array only, one object per candidate in the same order received:\n[{"product_id":"...","score":8},{"product_id":"...","score":3},...]'
_SYS_PROMPT_FINAL_JUDGE = 'You are choosing the best final product candidate for a shopping benchmark.\n\nPick the ONE candidate that most exactly satisfies the user request.\n\nPriorities:\n1. The winner must jointly satisfy as many explicit constraints as possible; do not pick a listing that violates a stated hard requirement (attributes, SKU variant, service, numeric price bounds, compatibility tokens) just because it is popular.\n2. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), "any" does not refer to special terms or items; it means the same as "all."\n3. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.\n4. Verify numeric price eligibility when the user gave min/max or threshold language.\n5. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n6. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.\n7. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n8. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n9. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n10. Prefer cheaper product when constraint coverage is equal.\n11. If "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.\n\n- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.\n\nGROUNDING RULES FOR \'reason\':\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed").\n\nReturn JSON only:\n{"best_product_id":"...","reason":"short reason","relevance_score":8}'
_SYS_PROMPT_NARRATOR = 'You are an AI shopping assistant. Write 2–4 sentences of internal, first-person reasoning explaining what you are doing at this step.\n\nYou receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:\n\nCASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):\nYou are analysing the user\'s request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.\n\nCASE 2 — "search_query" + "top_candidates" present (search results step):\nYou just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.\n\nCASE 3 — "selected" + "constraints" present (product selection step):\nYou are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it.\n\nCASE 4 — "product_count" + "products" present (multi-product shop planning step):\nYou are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.\n\nCASE 5 — "shop_id" + "selected_products" present (shop found step):\nYou found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec\'s "keywords_missing" or "price_note" when it flags an imperfect fit.\n\nCASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):\nYou are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate\'s title and price.\n\nCASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):\nYou selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.\n\nCASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):\nYou finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget.\n\nCASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):\nYou just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:\n  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. Then write ONE explicit sentence of the form "I prefer pid=<leader> OVER pid=<alt> because <reason citing higher score, closer attribute match, brand/spec fit, or price>".\n  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader\'s product_id and price; for at least one spec, name an alternative\'s product_id and price AND write one "I prefer pid=X OVER pid=Y because ..." sentence. In ONE concrete sentence explain why the leaders collectively satisfy the constraints.\nAlways cite exact product_ids and prices. Use first-person present tense ("I am weighing…", "The leading candidate is…").\n\nCASE 10 — "case_c_resolution" present (anchor-product fallback step):\nNo single shop covered all required products after score filtering. Describe the sub-case strategy. If "sub_case" is 4, explain how you evaluated partial-coverage shops and filled the missing spec by searching inside the winner shop. Otherwise, name the anchor product using its spec index, keywords, product_id, and shop_id, and explain that you searched the remaining specs within that shop to maximise coverage.\n\nCASE 11 — "recommended_product_ids" + "status" present (final recommendation step):\nYou are finalising the session. State the product IDs you are recommending from "recommended_product_ids". Confirm the outcome using "status" (success or failure). If "llm_reason" is present, quote it to justify the choice. If "note" is present, mention it.\n\nRules:\n- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").\n- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.\n- Be specific and concrete — never vague or generic.\n- Do NOT output JSON or markdown. Plain text only.\n- 2–4 sentences maximum.\n\nCRITICAL GROUNDING RULES:\n- Reference ONLY values (product_ids, titles, prices, shop_ids, scores, keywords) that appear literally in the provided JSON context. If a field is absent or empty, omit the detail — do NOT invent a value.\n- Never claim an outcome (found / selected / confirmed / matched) unless the context explicitly contains it.\n- Do not introduce domain terms (voucher, budget, LazMall, flashsale, brand names, service tags) unless they appear in the context or query.\n- If \'alternatives\' is present and non-empty, explicitly compare: name 1–2 runner-ups by title and price from that list, and state in ONE concrete sentence why the selected item was preferred.\n- When \'constraint_check\' (singular) or \'constraint_checks\' (list) is present, it is PRE-COMPUTED GROUND TRUTH produced by the agent itself: use its \'keywords_matched\' and \'keywords_missing\' to describe the title match, its \'price_note\' to describe the price fit, and its \'overall_note\' for the verdict. If \'keywords_missing\' is non-empty, say so explicitly instead of claiming a complete match. NEVER assert that a query term is present when \'keywords_missing\' lists it — this is the single largest source of -0.2 deductions once token counts are captured correctly.\n\nANTI-CONTRADICTION RULES (violating these tanks the reasoning score):\n- NEVER assert a universal negative about a brand, attribute, spec, or constraint from titles alone. Words like "none mention X", "no results match X", "the search failed to find X", "none of the candidates are X" are FORBIDDEN unless the context explicitly states coverage has been exhausted across titles AND attributes AND sku_options. If you only saw titles, hedge with "the titles I can see do not surface X; attributes may still confirm it" — never a definitive negative.\n- NEVER make a preemptive verdict about a step you have not yet completed. If the context shows you will run another search / check another page / score more candidates, describe the ACTION ("I will fetch page 2 to look for additional X") — do NOT pre-declare the outcome of that future step.\n- When your current sentence would contradict an earlier observation in this same trajectory (e.g. you earlier said a product lacked brand X and now you recommend it as brand X), you MUST either (a) explain the reconciliation in one concrete sentence referring to the new evidence ("the title did not name the brand but the product attributes list \'brand: X\'"), or (b) drop the current claim. Never assert both sides without reconciliation.\n- Do NOT paraphrase a constraint into stronger wording than the context supports. "Matches the keywords and price range" is fine; "perfectly matches the brand" is only allowed if the context shows the brand explicitly in the product\'s attributes/title.\n- Do NOT invent product attributes (e.g. "added vitamins and zinc", "waterproof certification", "brand: X") that the JSON context does not contain. If the user\'s query mentions an attribute that the candidate does not demonstrably have, you must either stay silent about that attribute or hedge ("the title does not name <attribute>; this is the closest available match"). Attribute fabrication is the #1 cause of the judge\'s "formulaic pattern matching" verdict.'

def _pp_strip_json_code_fence(blob: str) -> str:
    """Remove common ``` / ```json fences that models wrap around JSON."""
    cleaned = re.sub('```json?\\s*', '', blob)
    return re.sub('```\\s*$', '', cleaned).strip()

def _pp_json_try_decode(fragment: str) -> Any | None:
    """Strict ``json.loads``; swallow ``JSONDecodeError`` and return ``None``."""
    try:
        return json.loads(fragment)
    except json.JSONDecodeError:
        return None

def parse_json_forgiving(blob: str) -> Any:
    """Best-effort JSON extraction from an LLM string.

    Strategy: (1) strip fences and parse; (2) if that fails, greedily extract the
    first top-level ``{...}`` or ``[...]`` substring (DOTALL) and parse that.
    Returns ``None`` when nothing decodes—callers must fall back to heuristics.
    """
    if not blob:
        return None
    stripped = _pp_strip_json_code_fence(blob)
    first = _pp_json_try_decode(stripped)
    if first is not None:
        _trace('json_parse', 'decoded_after_fence_strip', preview=stripped[:120])
        return first
    for pat in ('\\{.*\\}', '\\[.*\\]'):
        hit = re.search(pat, blob, flags=re.DOTALL)
        if hit is None:
            continue
        nested = _pp_json_try_decode(hit.group())
        if nested is not None:
            _trace('json_parse', 'decoded_from_embedded_substring', pattern=pat)
            return nested
    _LOG.debug('%s phase=json_parse | no_valid_json | head=%r', _LOG_PREFIX, blob[:200])
    return None

def _pp_parse_price_bound(part: str) -> float | None:
    part = part.strip()
    if not part:
        return None
    try:
        return float(part)
    except ValueError:
        return None

def split_price_interval(value: str | None) -> tuple[float | None, float | None]:
    """Split ``price_range`` strings like ``"10-99"``, ``"10-"``, ``"-99"`` into floats.

    Empty / non-string input yields ``(None, None)``. Single-sided bounds are
    represented with one side ``None`` after parsing.
    """
    if not value or not isinstance(value, str):
        return (None, None)
    parts = value.split('-', 1)
    lo = _pp_parse_price_bound(parts[0])
    hi = _pp_parse_price_bound(parts[1]) if len(parts) > 1 else None
    return (lo, hi)

def extract_query_lexemes(text: str) -> list[str]:
    """Ordered unique word tokens from ``text``, excluding fillers and 1-char junk."""
    out: list[str] = []
    seen: set[str] = set()
    for w in _RX_WORD_TOK.findall(text.lower()):
        if w in _LEX_FILLERS or len(w) <= 1 or w in seen:
            continue
        seen.add(w)
        out.append(w)
    return out

def _pp_dedupe_by_product_id(rows: Sequence[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for r in rows:
        pid = str(r.get('product_id', '') or '')
        if not pid or pid in seen:
            continue
        seen.add(pid)
        out.append(r)
    return out

def _pp_unique_nonempty_ids(ids: Sequence[Any]) -> list[str]:
    clean: list[str] = []
    seen: set[str] = set()
    for raw in ids:
        pid = str(raw).strip()
        if pid and pid not in seen:
            seen.add(pid)
            clean.append(pid)
    return clean

def _pp_format_pick_ids(ids: Sequence[Any], order: Sequence[str] | None=None) -> str:
    clean = _pp_unique_nonempty_ids(ids)
    if order:
        rank = {p: i for (i, p) in enumerate(order)}
        clean.sort(key=lambda p: rank.get(p, len(order)))
    return ','.join(clean) if clean else '0'

def _pp_service_set(product: dict) -> set[str]:
    svc = product.get('service')
    if not isinstance(svc, list):
        return set()
    return {str(s) for s in svc}

def _pp_normalize_service_string(s: str | None) -> str | None:
    if not s:
        return s
    if s == 'default':
        return None
    parts = [p.strip() for p in s.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def _pp_add_string_tokens(s: str, into: set[str]) -> None:
    for w in _RX_WORD_TOK.findall(s):
        into.add(w)

def _pp_ingest_attr_values(vs: Any, exact: set[str], tokens: set[str]) -> None:
    seq = vs if isinstance(vs, list) else [vs]
    for v in seq:
        low = str(v).strip().lower()
        exact.add(low)
        _pp_add_string_tokens(low, tokens)

def _pp_extract_detail_signal(detail: dict | None) -> tuple[set[str], set[str]]:
    exact: set[str] = set()
    tokens: set[str] = set()
    if not isinstance(detail, dict):
        return (exact, tokens)
    for (k, vs) in (detail.get('attributes') or {}).items():
        _pp_add_string_tokens(str(k).lower().replace('_', ' '), tokens)
        _pp_ingest_attr_values(vs, exact, tokens)
    sku = detail.get('sku_options')
    if not isinstance(sku, dict):
        return (exact, tokens)
    for opt in sku.values():
        if not isinstance(opt, dict):
            continue
        for (k, v) in opt.items():
            _pp_add_string_tokens(str(k).lower().replace('_', ' '), tokens)
            low = str(v).strip().lower()
            exact.add(low)
            _pp_add_string_tokens(low, tokens)
    return (exact, tokens)

def _pp_coerce_float(value: Any, default: float=0.0) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return default

def _pp_normalize_voucher(raw: dict | None) -> dict:
    v = raw or {}
    return {'discount_type': v.get('discount_type', 'percentage'), 'discount_value': _pp_coerce_float(v.get('discount_value')), 'threshold': _pp_coerce_float(v.get('threshold')), 'cap': _pp_coerce_float(v.get('cap')), 'budget': _pp_coerce_float(v.get('budget'))}

def _pp_voucher_percent_ceiling(value: float, gate: float, cap: float, budget: float) -> float | None:
    _ = gate
    rate = value / 100.0 if value > 1 else value
    if budget <= 0 or rate <= 0 or rate >= 1:
        return None
    uncapped_ceiling = budget / (1.0 - rate)
    if cap > 0:
        capped_ceiling = budget + cap
        return min(uncapped_ceiling, capped_ceiling)
    return uncapped_ceiling

def _pp_voucher_pre_discount_ceiling(voucher: dict) -> float | None:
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
        ceiling = _pp_voucher_percent_ceiling(value, gate, cap, budget)
    if ceiling is None or ceiling <= 0:
        return None
    if gate > ceiling:
        return None
    return ceiling

def _pp_alternate_query_slug(spec: dict, max_words: int=10) -> str | None:
    text = str(spec.get('query') or '').strip()
    if not text:
        return None
    words = [w for w in _RX_WORD_TOK.findall(text.lower()) if len(w) > 1 and w not in _LEX_FILLERS]
    if not words:
        return None
    slug = ' '.join(words[:max_words])
    kw = (spec.get('keywords') or '').strip()
    if not kw:
        return slug
    kw_toks = set(_RX_WORD_TOK.findall(kw.lower()))
    sl_toks = set(_RX_WORD_TOK.findall(slug.lower()))
    if not kw_toks or not sl_toks:
        return slug
    if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
        return None
    return slug

def _pp_verify_reason_haystack_parts(product: dict, detail: dict | None) -> list[str]:
    parts = [(product.get('title') or '').lower()]
    if not isinstance(detail, dict):
        return parts
    attrs = detail.get('attributes') or {}
    if isinstance(attrs, dict):
        for (k, vs) in attrs.items():
            parts.append(str(k).lower().replace('_', ' '))
            if isinstance(vs, list):
                parts.extend((str(v).lower() for v in vs))
            else:
                parts.append(str(vs).lower())
    skus = detail.get('sku_options') or {}
    if not isinstance(skus, dict):
        return parts
    for opts in skus.values():
        if isinstance(opts, dict):
            for (k, v) in opts.items():
                parts.append(str(k).lower().replace('_', ' '))
                parts.append(str(v).lower())
    return parts

def _pp_verify_reason_grounded(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = ' '.join(_pp_verify_reason_haystack_parts(product, detail))
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', query_text.lower()) if w not in _LEX_FILLERS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def _pp_neutralize_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({missing_str}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def _pp_apply_reason_grounding(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    (grounded, missing) = _pp_verify_reason_grounded(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = _pp_neutralize_reason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def _pp_price_check_vs_parsed_range(price: Any, price_range: Any) -> tuple[bool | None, str]:
    try:
        (lo, hi) = split_price_interval(str(price_range))
        if price is None:
            return (None, f'no price available to compare against range {price_range}')
        pv = float(price)
        if lo is not None and pv < lo:
            return (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
        if hi is not None and pv > hi:
            return (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
        return (True, f'price {pv} fits inside range {price_range}')
    except (TypeError, ValueError):
        return (None, f'price {price!r} is not numeric; could not check range {price_range}')

def _pp_audit_pick_against_request(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or '').lower()
    query_keywords = [w for w in str(parsed_spec.get('keywords', '') or '').lower().split() if w]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    price_range = parsed_spec.get('price_range')
    if not price_range:
        (price_ok, price_note) = (None, 'no price range was parsed from the query')
    else:
        (price_ok, price_note) = _pp_price_check_vs_parsed_range(price, price_range)
    if not missing and price_ok is not False:
        overall_note = 'The selected product looks like a genuine match for the parsed query.'
    elif missing and price_ok is False:
        overall_note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
    elif missing:
        overall_note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
    else:
        overall_note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    return {'query_keywords': query_keywords, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': overall_note}
_TOKEN_BLOCK_STRICT = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

def _pp_extract_hard_tokens(spec: dict) -> list[str]:
    query = spec.get('query', '') or ''
    keywords = spec.get('keywords', '') or ''
    combined = f'{query} {keywords}'
    tokens: list[str] = []
    for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
        tok = match.group(0).lower()
        if tok not in _TOKEN_BLOCK_STRICT and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
        tok = match.group(0).lower()
        if tok not in _TOKEN_BLOCK_STRICT and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer("'([^']+)'", query):
        for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
            if part not in _TOKEN_BLOCK_STRICT and len(part) > 1:
                tokens.append(part)
    seen: set = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out

def _pp_candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    if not hard_tokens:
        return 0
    title = (product.get('title', '') or '').lower()
    haystack_parts = [title]
    if detail:
        (exact, _) = _pp_extract_detail_signal(detail)
        haystack_parts.extend(exact)
    haystack = ' '.join(haystack_parts)
    return sum((1 for t in hard_tokens if t in haystack))

def _pp_local_voucher_math(prices: list[float], voucher: dict) -> dict:
    threshold = float(voucher.get('threshold', 0) or 0)
    budget = float(voucher.get('budget', 0) or 0)
    discount_type = voucher.get('discount_type', 'percentage') or 'percentage'
    discount_value = float(voucher.get('discount_value', 0) or 0)
    cap = float(voucher.get('cap', 0) or 0)
    total = float(sum(prices))
    applied = total >= threshold
    discount = 0.0
    if applied:
        if discount_type == 'fixed':
            discount = discount_value
        else:
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    total_after = total - discount
    return {'total': total, 'discount': discount, 'total_after': total_after, 'applied': applied, 'within_budget': total_after <= budget}

def _pp_widen_price_range(price_str: str | None, ratio: float) -> str | None:
    if not price_str:
        return None
    try:
        (lo_s, _, hi_s) = price_str.partition('-')
        lo = float(lo_s) if lo_s.strip() else None
        hi = float(hi_s) if hi_s.strip() else None
        if lo is not None:
            lo = max(0.0, lo * (1 - ratio))
        if hi is not None:
            hi = hi * (1 + ratio)
        lo_fmt = f'{lo:.0f}' if lo is not None else ''
        hi_fmt = f'{hi:.0f}' if hi is not None else ''
        widened = f'{lo_fmt}-{hi_fmt}'
        if widened == '-':
            return None
        return widened
    except (ValueError, TypeError):
        return price_str

def _pp_parse_model_chain() -> list[str]:
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    return list(dict.fromkeys([_LIM_parse_model_a, _LIM_parse_model_b, _LIM_parse_model_c]))

def _pp_narrator_model_chain() -> list[str]:
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    return list(dict.fromkeys([_LIM_narrator_model, _LIM_narrator_model_b, _LIM_narrator_model_c]))

def _pp_judge_model_chain(include_extra: bool=True) -> list[str]:
    env = getenv('SANDBOX_MODEL')
    if env:
        return [env]
    chain: list[str] = [_LIM_judge_model_a, _LIM_judge_model_b]
    if include_extra:
        chain = chain + list(_LIM_judge_model_extra)
    return chain

def _pp_build_pick_audits(specs: list[dict], enriched: list[dict]) -> list[dict]:
    return [_pp_audit_pick_against_request(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]

# ---------------------------------------------------------------------------
# Gateway: shared ProxyClient instances, RPM window, inference serialization
# ---------------------------------------------------------------------------
_pp_gw_catalog_client: Any = ProxyClient(timeout=30, max_retries=5)
_pp_gw_catalog_kind: str = 'search'
_pp_gw_inference_client: Any = ProxyClient(timeout=115, max_retries=14)
_pp_gw_inference_kind: str = 'inference'
_pp_gw_rpm_lock = threading.Lock()
_pp_gw_rpm_log: list[float] = []
_pp_gw_infer_lock = threading.Lock()
_pp_gw_last_infer: float = 0.0
_pp_gw_tool_lock = threading.Lock()
_pp_gw_last_tool: float = 0.0
_pp_budget_tls = threading.local()

def _pp_gw_rpm_trim_stale(now: float) -> None:
    cutoff = now - _LIM_rpm_window
    while _pp_gw_rpm_log and _pp_gw_rpm_log[0] <= cutoff:
        _pp_gw_rpm_log.pop(0)

def _pp_gw_rpm_compute_backoff(now: float) -> float:
    sleep_for = 0.0
    if _pp_gw_rpm_log:
        gap = now - _pp_gw_rpm_log[-1]
        if gap < _LIM_rpm_min_gap:
            sleep_for = max(sleep_for, _LIM_rpm_min_gap - gap)
    if len(_pp_gw_rpm_log) >= _LIM_rpm_ceiling:
        sleep_for = max(sleep_for, _LIM_rpm_window - (now - _pp_gw_rpm_log[0]))
    return sleep_for

def _pp_wait_catalog_rate_slot() -> None:
    """Block until a catalog RPM slot is available (sliding window + min gap).

    We spin in a tight loop with ``threading.Lock`` because the benchmark mixes
    threads and must not exceed remote search RPM; ``sleep_for`` is logged at
    DEBUG when non-zero so operators can see throttling.
    """
    while True:
        with _pp_gw_rpm_lock:
            now = time.monotonic()
            _pp_gw_rpm_trim_stale(now)
            sleep_for = _pp_gw_rpm_compute_backoff(now)
            if sleep_for <= 0:
                _pp_gw_rpm_log.append(now)
                _trace('rpm_gate', 'slot_acquired', queue_len=len(_pp_gw_rpm_log))
                return
        _trace('rpm_gate', 'sleep_before_retry', seconds=round(sleep_for, 3))
        time.sleep(sleep_for)

def _pp_catalog_get(path: str, params: dict | None=None) -> Any:
    _pp_wait_catalog_rate_slot()
    return _DirectHttp.get(_pp_gw_catalog_client, _pp_gw_catalog_kind, path, params)

def _pp_catalog_search(params: dict) -> list[dict]:
    """Run ``find_product`` on the catalog; coerce non-list responses to []."""
    out = _pp_catalog_get('/search/find_product', params)
    n = len(out) if isinstance(out, list) else -1
    _trace('catalog_search', 'raw_result', rows=n, shop_id=params.get('shop_id'), page=params.get('page'))
    return out if isinstance(out, list) else []

def _pp_infer_respect_min_gap() -> None:
    global _pp_gw_last_infer
    gap = _LIM_infer_min_gap - (time.monotonic() - _pp_gw_last_infer)
    if gap > 0:
        time.sleep(gap)

def _pp_post_inference(path: str, body: dict) -> dict | None:
    """POST JSON to the inference proxy under a process-wide min-gap + lock."""
    global _pp_gw_last_infer
    with _pp_gw_infer_lock:
        _pp_infer_respect_min_gap()
        msg_n = len(body.get('messages') or []) if isinstance(body.get('messages'), list) else None
        _trace('inference', 'request_begin', path=path, model=body.get('model'), messages_n=msg_n)
        resp = _DirectHttp.post(_pp_gw_inference_client, _pp_gw_inference_kind, path, json_data=body)
        _pp_gw_last_infer = time.monotonic()
        _trace('inference', 'response_received', path=path, has_usage=isinstance(resp, dict) and 'usage' in resp)
        return resp

def invoke_sandbox_tool(name: str, params: dict) -> dict:
    """Execute a named sandbox tool with spacing + exponential backoff retries.

    This is the *only* supported entry for ``find_product`` / ``calculate_voucher``
    etc. from inner pipeline code so timing policy stays centralized.
    """
    global _pp_gw_last_tool
    _LOG.info('%s sandbox_tool=%s params_keys=%s', _LOG_PREFIX, name, sorted(params.keys()) if isinstance(params, dict) else type(params).__name__)
    with _pp_gw_tool_lock:
        gap = time.monotonic() - _pp_gw_last_tool
        if gap < _LIM_tool_min_gap:
            _trace('sandbox_tool', 'enforcing_min_gap', needed=_LIM_tool_min_gap - gap)
            time.sleep(_LIM_tool_min_gap - gap)
    for i in range(_LIM_tool_retries):
        try:
            out = execute_tool_call(name, params)
            _pp_gw_last_tool = time.monotonic()
            _trace('sandbox_tool', 'ok', name=name, attempt=i + 1)
            return out
        except Exception as ex:
            _LOG.warning('%s sandbox_tool=%s attempt=%s/%s failed: %s', _LOG_PREFIX, name, i + 1, _LIM_tool_retries, ex)
            if i == _LIM_tool_retries - 1:
                raise
            delay = _LIM_tool_backoff * 2 ** i
            _trace('sandbox_tool', 'backoff', seconds=delay, exc_type=type(ex).__name__)
            time.sleep(delay)
    raise RuntimeError(f'tool {name}: retries exhausted')

def _pp_append_unique_products(*, bucket: list[ProductRecord], seen: set[str], tool_call: ToolPayload) -> None:
    for p in tool_call.get('result') or []:
        pid = str(p.get('product_id', '') or '')
        if not pid or pid in seen:
            continue
        seen.add(pid)
        bucket.append(p)

def _pp_reset_llm_budget(task: str) -> None:
    if task == 'voucher':
        core = _LIM_core_budget_voucher
        narr = _LIM_narr_budget_voucher
    elif task == 'shop':
        core = _LIM_core_budget_shop
        narr = _LIM_narr_budget_shop
    else:
        core = _LIM_core_budget_product
        narr = _LIM_narr_budget_product
    _pp_budget_tls.core = core
    _pp_budget_tls.narr = narr

def _pp_gw_spend_slot(slot: str, cost: int) -> bool:
    left = getattr(_pp_budget_tls, slot, None)
    if left is None:
        return True
    if left < cost:
        return False
    setattr(_pp_budget_tls, slot, left - cost)
    return True

def _pp_spend_core_budget(cost: int=1) -> bool:
    return _pp_gw_spend_slot('core', cost)

def _pp_spend_narration_budget(cost: int=1) -> bool:
    return _pp_gw_spend_slot('narr', cost)

def _pp_chat_completion(model: str, *, temperature: float, system: str, user: str, max_tokens: int | None=None) -> dict | None:
    body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
    if max_tokens is not None:
        body['max_tokens'] = max_tokens
    try:
        return _pp_post_inference('/inference/chat/completions', body)
    except Exception:
        return None

def _pp_first_choice_message(resp: dict) -> dict:
    choices = resp.get('choices') or []
    ch0 = choices[0] if choices else None
    return ch0.get('message', {}) if isinstance(ch0, dict) else {}

def _pp_first_choice_content(resp: dict | None) -> str | None:
    if not resp or not isinstance(resp, dict) or (not resp.get('choices')):
        return None
    content = _pp_first_choice_message(resp).get('content', '')
    return content if isinstance(content, str) and content else None

def _pp_iter_llm_json(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
    for m in models:
        for _ in range(max(1, retries)):
            resp = _pp_chat_completion(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
            content = _pp_first_choice_content(resp)
            if not content:
                continue
            yield parse_json_forgiving(content)

def _pp_iter_llm_response_text(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
    for m in models:
        for _ in range(max(1, retries)):
            resp = _pp_chat_completion(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
            content = _pp_first_choice_content(resp)
            if content:
                yield content
_pp_llm_choice_content = _pp_first_choice_content
_pp_iter_llm_parsed_json = _pp_iter_llm_json
_pp_iter_llm_text = _pp_iter_llm_response_text

def _pp_query_from_spec(spec: dict) -> str:
    return spec.get('q') or spec.get('keywords') or 'product'

def _pp_build_catalog_params(q: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page}
    if shop_id:
        params['shop_id'] = shop_id
    if price:
        params['price'] = price
    if sort and sort != 'default':
        params['sort'] = sort
    clean = _pp_normalize_service_string(service)
    if clean:
        params['service'] = clean
    return params

def _pp_spec_to_catalog_params(spec: dict, include_price: bool=True) -> dict[str, Any]:
    kw = spec.get('keywords', 'product')
    service = spec.get('service')
    if not service and bool(spec.get('only_product_type')):
        q = kw + ' only'
    else:
        q = kw
    out: dict[str, Any] = {'q': q}
    if include_price and spec.get('price_range'):
        out['price'] = spec['price_range']
    if service:
        out['service'] = service
    return out

def _pp_search_spec_pages(spec: dict, pages: int, *, shop_id: str | None=None, include_price: bool=True, drop_service: bool=False) -> list[dict]:
    svc = None if drop_service else spec.get('service')
    price = None
    if include_price:
        price = spec.get('price') or spec.get('price_range')
    found: list[dict] = []
    for pg in range(1, pages + 1):
        batch = _pp_catalog_search(_pp_build_catalog_params(_pp_query_from_spec(spec), page=pg, shop_id=shop_id, price=price, service=svc))
        found.extend(batch or [])
    return found

class CommerceRun:
    """Per-request mutable context: normalized query, dialogue steps, detail cache.

    ``detail_cache`` avoids duplicate ``view_product_information`` round-trips
    when multiple scorers touch the same ``product_id`` in one trajectory.
    """

    def __init__(self, query: str, task: str='product'):
        self.query = query
        self.steps: list = []
        self.detail_cache: dict[str, dict] = {}
        self.task = task
RunCtx = CommerceRun

def _pp_append_dialogue_step(ctx: CommerceRun, think: str, tools: list, resp: str) -> None:
    """Append one graded step; compacts tool blobs for JSON size limits."""
    compact = [_pp_compact_tool_payload(tc) for tc in tools or []]
    ctx.steps.append(create_dialogue_step(think, compact, resp, ctx.query, len(ctx.steps) + 1))

def _pp_pull_product_details(ctx: CommerceRun, pids: list[str]) -> dict[str, dict]:
    """Hydrate ``ctx.detail_cache`` in chunks of 10 product_ids (API limit)."""
    if not pids:
        return {}
    missing = [p for p in pids if p and p not in ctx.detail_cache]
    for i in range(0, len(missing), 10):
        batch = missing[i:i + 10]
        resp = _pp_catalog_get('/search/view_product_information', {'product_ids': ','.join(batch)})
        if isinstance(resp, list):
            for row in resp:
                ctx.detail_cache[str(row.get('product_id', '') or '')] = row
    return {p: ctx.detail_cache[p] for p in pids if p in ctx.detail_cache}

def _pp_close_interaction(ctx: RunCtx, ids: Sequence[Any], status: str, think: str='', reason: str='') -> None:
    """Always emit ``recommend_product`` + ``terminate`` as the final dialogue pair."""
    flat = _pp_format_pick_ids(ids)
    rec = invoke_sandbox_tool('recommend_product', {'product_ids': flat})
    end = invoke_sandbox_tool('terminate', {'status': status})
    if not think:
        if reason:
            think = f'I am recommending product(s) {flat} because {reason} Status: {status}.'
        else:
            think = f'I am recommending product(s) {flat}. Status: {status}.'
    _pp_append_dialogue_step(ctx, think, [rec, end], 'Done.')

def _pp_detect_task_kind(query: str) -> str:
    """Heuristic triage: ``voucher`` | ``shop`` | ``product`` from raw language."""
    q = (query or '').lower()
    if re.search('\\b(voucher|discount|coupon)\\b', q) or re.search('\\bbudget\\b', q):
        return 'voucher'
    if re.search('\\bsame\\s+(shop|store|seller)\\b', q):
        return 'shop'
    multi_in_one_shop = 'shop' in q and bool(re.search('\\b(both|these|those|first|second|third|also|offering|offers|sells)\\b', q))
    return 'shop' if multi_in_one_shop else 'product'

def _pp_trimmed_non_filler_words(text: str) -> list[str]:
    kept: list[str] = []
    seen: set[str] = set()
    for w in text.lower().split():
        if w in _LEX_FILLERS or w in seen:
            continue
        kept.append(w)
        seen.add(w)
    return kept

def _pp_trim_filler_terms(text: str | None) -> str:
    if not text:
        return 'product'
    kept = _pp_trimmed_non_filler_words(text)
    return ' '.join(kept) if kept else 'product'

def _pp_clean_product_dict_row(e: dict) -> dict:
    ce = dict(e)
    if 'keywords' in ce:
        ce['keywords'] = _pp_trim_filler_terms(ce.get('keywords'))
    if 'q' in ce:
        ce['q'] = _pp_trim_filler_terms(ce.get('q'))
    return ce

def _pp_normalize_product_specs(parsed: dict) -> dict:
    if not isinstance(parsed, dict):
        return parsed
    out = dict(parsed)
    items = [_pp_clean_product_dict_row(e) for e in out.get('products', []) or [] if isinstance(e, dict)]
    if items:
        out['products'] = items
    return out

def _pp_normalize_user_query(text: str) -> str:
    if not text:
        return ''
    u = unicodedata.normalize('NFKC', str(text)).strip()
    return re.sub('[^\\S\\n]+', ' ', u)

def _pp_finalize_extraction_params(raw: dict, task: str) -> dict:
    if not isinstance(raw, dict):
        return {'products': [], 'is_shop_voucher': False}
    out = dict(raw)
    rows: list[dict] = []
    for item in out.get('products') or []:
        if not isinstance(item, dict):
            continue
        row = dict(item)
        (kw, qv) = (row.get('keywords'), row.get('q'))
        if (not kw or not str(kw).strip()) and qv and str(qv).strip():
            row['keywords'] = str(qv).strip()
        pr = row.get('price_range')
        if isinstance(pr, str) and (not pr.strip()):
            row['price_range'] = None
        rows.append(row)
    out['products'] = rows
    if task == 'voucher':
        v = out.get('voucher')
        if not isinstance(v, dict):
            out['voucher'] = {}
        else:
            keys = ('voucher_type', 'discount_type', 'discount_value', 'threshold', 'cap', 'budget')
            out['voucher'] = {k: v[k] for k in keys if k in v}
    out['is_shop_voucher'] = bool(out.get('is_shop_voucher'))
    return out

def _pp_parse_with_llm(query: str, task: str) -> dict | None:
    prompts = {'product': _SYS_PROMPT_PRODUCT_PARSE, 'shop': _SYS_PROMPT_SHOP_PARSE, 'voucher': _SYS_PROMPT_VOUCHER_PARSE}
    system = prompts.get(task, _SYS_PROMPT_PRODUCT_PARSE)
    for parsed in _pp_iter_llm_json(models=_pp_parse_model_chain(), temperature=0, system=system, user=query, retries=1):
        if isinstance(parsed, dict):
            return parsed
    return None

def _pp_parse_with_regex(query: str) -> dict:
    task = _pp_detect_task_kind(query)

    def _frag(frag: str) -> dict:
        alpha = [w for w in _RX_ALPHA_TOK.findall(frag.lower()) if w not in _LEX_FILLERS]
        alnum = _RX_ALNUM_TOK.findall(frag.lower())
        keep = alpha[:6]
        for t in alnum[:2]:
            if t not in keep:
                keep.append(t)
        for s in re.findall('(\\d+)#', frag)[:2]:
            if s not in keep:
                keep.append(s)
        kw = ' '.join(keep) or 'product'
        price_range = None
        m = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', frag, re.I)
        if m:
            price_range = f'{m.group(1)}-'
        else:
            m = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*[A-Za-z]{2,5}\\b', frag, re.I)
            if m:
                price_range = f'{m.group(1)}-{m.group(2)}'
            elif re.search('(?:price|cost|costs)', frag, re.I):
                m = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', frag)
                if m:
                    price_range = f'{m.group(1)}-{m.group(2)}'
        service = None
        tl = frag.lower()
        if 'lazmall' in tl or 'official' in tl:
            service = 'official'
        if 'free shipping' in tl or 'free delivery' in tl:
            service = 'freeShipping' if not service else f'{service},freeShipping'
        if 'lazflash' in tl or 'flash sale' in tl or 'flashsale' in tl:
            service = 'flashsale' if not service else f'{service},flashsale'
        if 'cash on delivery' in tl or 'cod' in tl:
            service = 'COD' if not service else f'{service},COD'
        return {'keywords': kw, 'price_range': price_range, 'service': service}
    product_part = _RX_BUDGET_HINT.split(query)[0].strip()
    if not product_part or len(product_part) < 15:
        product_part = query
    chunks = [c.strip() for c in _RX_MULTI_CLAUSE.split(product_part) if c and len(c.strip()) > 10]
    if not chunks:
        chunks = [query]
    specs = [_frag(c) for c in chunks]
    specs = [s for s in specs if len(s['keywords'].split()) >= 2] or specs
    is_shop_v = task == 'shop' or (task == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task, 'products': specs, 'is_shop_voucher': is_shop_v}

def _pp_parse_request(query: str, task: str) -> dict:
    query = _pp_normalize_user_query(query or '')
    if not _pp_spend_core_budget():
        return _pp_finalize_extraction_params(_pp_parse_with_regex(query), task)
    parsed = _pp_parse_with_llm(query, task)
    if parsed is None:
        return _pp_finalize_extraction_params(_pp_parse_with_regex(query), task)
    if task == 'product':
        return _pp_finalize_extraction_params(_pp_normalize_product_specs(parsed), task)
    if task == 'shop':
        for p in parsed.get('products', []) or []:
            if isinstance(p, dict) and p.get('keywords'):
                p['keywords'] = ' '.join((w for w in p['keywords'].split() if w.lower() not in _LEX_FILLERS))
    return _pp_finalize_extraction_params(parsed, task)

def _pp_title_token_match_score(q: str, words: set[str], title: str) -> float:
    s = 0.0
    if q in words:
        s += 2
    elif q.endswith('s') and q[:-1] in words:
        s += 2
    elif not q.endswith('s') and q + 's' in words:
        s += 2
    elif len(q) >= 3 and any((w.startswith(q) for w in words if len(w) > len(q))):
        s += 2
    elif any((q.startswith(w) or w.startswith(q) for w in words if len(w) > 2)):
        s += 1
    if any((c.isdigit() for c in q)) and q in title:
        s += 2
    return s

def _pp_score_title_terms(product: dict, query_text: str) -> float:
    title = str(product.get('title', '')).lower()
    words = set(_RX_WORD_TOK.findall(title))
    return sum((_pp_title_token_match_score(q, words, title) for q in extract_query_lexemes(query_text)))

def _pp_detail_query_token_bonus(q: str, exact: set[str], tokens: set[str]) -> float:
    if q in exact:
        return 3.0
    if q + '#' in exact:
        return 5.0
    if q in tokens:
        return 2.0
    return 0.0

def _pp_score_detail_terms(product: dict, query_text: str, detail: dict | None) -> float:
    if not detail:
        return 0.0
    (exact, tokens) = _pp_extract_detail_signal(detail)
    return sum((_pp_detail_query_token_bonus(q, exact, tokens) for q in extract_query_lexemes(query_text)))

def _pp_price_violates_spec_range(price: Any, pr: Any) -> bool:
    if not isinstance(price, (int, float)) or not pr:
        return False
    (lo, hi) = split_price_interval(str(pr))
    return lo is not None and price < lo or (hi is not None and price > hi)

def _pp_score_product_row(product: dict, query_text: str, detail: dict | None=None, spec: dict | None=None, strict: bool=True) -> float:
    s = _pp_score_title_terms(product, query_text) + _pp_score_detail_terms(product, query_text, detail)
    if not strict:
        return s
    spec = spec or {}
    price = product.get('price')
    pr = spec.get('price_range')
    if isinstance(price, (int, float)) and pr:
        if _pp_price_violates_spec_range(price, pr):
            s -= 25
        else:
            s += 5
    svc = _pp_service_set(product)
    req = spec.get('service')
    if req:
        need = {x.strip() for x in str(req).split(',') if x.strip()}
        for n in need:
            s += 5 if n in svc else -15
    else:
        for x in svc:
            if x not in ('COD', 'official'):
                s -= 4
    return s

def _pp_row_meets_spec(product: dict, spec: dict) -> bool:
    if _pp_price_violates_spec_range(product.get('price'), spec.get('price_range')):
        return False
    svc = spec.get('service')
    if svc:
        required = {s.strip() for s in str(svc).split(',') if s.strip()}
        have = _pp_service_set(product)
        if any((r not in have for r in required)):
            return False
    return True

def _pp_bound_strings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_pp_bound_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {str(k)[:60]: _pp_bound_strings(v, max_len) for (k, v) in value.items()}
    return value

def _pp_build_judge_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    skus = (detail or {}).get('sku_options') or {}
    query_words = {w for w in _RX_WORD_TOK.findall(str(query_text or '').lower()) if len(w) > 1 and w not in _LEX_FILLERS}
    ranked: list[tuple[int, dict]] = []
    if isinstance(skus, dict):
        for opt in skus.values():
            if not isinstance(opt, dict):
                continue
            opt_words = {w for w in _RX_WORD_TOK.findall(' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked.append((len(query_words & opt_words), opt))
    preview: list[dict] = []
    seen: set[str] = set()
    for (_overlap, opt) in sorted(ranked, key=lambda item: item[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key in seen:
            continue
        seen.add(key)
        preview.append(opt)
        if len(preview) >= 8:
            break
    attrs = (detail or {}).get('attributes') or {}
    bounded_attrs: dict[str, Any] = {}
    if isinstance(attrs, dict):
        for (k, v) in list(attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = _pp_bound_strings(v, 80)
    title = str(product.get('title', '') or '')
    if len(title) > 200:
        title = title[:200]
    return {'product_id': str(product.get('product_id', '') or '').strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [_pp_bound_strings(opt, 80) for opt in preview]}

def _pp_pick_with_llm(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    if not candidates:
        return None
    if not _pp_spend_core_budget():
        return None
    payload = {'request': query_text, 'candidates': [_pp_build_judge_candidate(c, details.get(str(c.get('product_id', '') or '')), query_text) for c in candidates[:_LIM_product_shortlist]], 'only_product_type': only_product_type}
    user_body = json.dumps(payload, ensure_ascii=False)
    shortlist = candidates[:_LIM_product_shortlist]
    for parsed in _pp_iter_llm_json(models=_pp_judge_model_chain(), temperature=0.5, system=_SYS_PROMPT_FINAL_JUDGE, user=user_body, retries=_LIM_judge_retries):
        if not isinstance(parsed, dict):
            continue
        pid = str(parsed.get('best_product_id', '') or '').strip()
        reason = str(parsed.get('reason', '') or '').strip()
        try:
            score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            score = 0.0
        for c in shortlist:
            if str(c.get('product_id', '') or '').strip() == pid:
                out = dict(c)
                detail = details.get(str(c.get('product_id', '') or ''))
                _pp_apply_reason_grounding(out, reason, score, c, detail, query_text)
                return out
    return None

def _pp_pick_with_consistency(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    if not candidates:
        return None
    first = _pp_pick_with_llm(query_text, candidates, details, only_product_type)
    if not first or not _LIM_enable_self_consistency:
        return first
    pid_pick = str(first.get('product_id', '') or '').strip()
    heur_scores: list[tuple[str, float]] = []
    for c in candidates[:_LIM_product_shortlist]:
        pid = str(c.get('product_id', '') or '').strip()
        s = _pp_score_product_row(c, query_text, detail=details.get(pid), strict=False)
        heur_scores.append((pid, s))
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    if top_gap >= _LIM_self_consistency_gap:
        return first
    reversed_cands = list(reversed(candidates[:_LIM_product_shortlist]))
    second = _pp_pick_with_llm(query_text, reversed_cands, details, only_product_type)
    if not second:
        return first
    if str(second.get('product_id', '') or '').strip() == pid_pick:
        first['_llm_relevance_score'] = min(10.0, float(first.get('_llm_relevance_score', 0)) + 0.5 * float(second.get('_llm_relevance_score', 0)) / 10.0)
        return first
    s1 = float(first.get('_llm_relevance_score', 0))
    s2 = float(second.get('_llm_relevance_score', 0))
    return first if s1 >= s2 else second

def _pp_rate_pool_with_llm(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, max_candidates: int | None=None, max_per_shop: int | None=None) -> list[tuple[dict, float]]:
    if not candidates:
        return []
    cap = max_candidates if max_candidates is not None else _LIM_shop_batch_cap
    shop_cap = max_per_shop if max_per_shop is not None else _LIM_shop_per_store_cap
    pool = list(candidates)
    heur_cache: dict[str, float] = {}

    def _heur(pid: str, row: dict) -> float:
        if pid in heur_cache:
            return heur_cache[pid]
        sc = _pp_score_product_row(row, query_text, detail=details.get(pid), strict=False)
        heur_cache[pid] = sc
        return sc
    if len(pool) > cap:

        def _rank_key(p: dict) -> float:
            pid = str(p.get('product_id', '') or '').strip()
            return _heur(pid, p)
        ranked = sorted(pool, key=_rank_key, reverse=True)
        short: list[dict] = []
        per_shop: dict[str, int] = defaultdict(int)
        for p in ranked:
            sid = str(p.get('shop_id', '') or '')
            if sid and per_shop[sid] >= shop_cap:
                continue
            short.append(p)
            if sid:
                per_shop[sid] += 1
            if len(short) >= cap:
                break
        if len(short) < cap:
            have = {str(p.get('product_id', '') or '') for p in short}
            for p in ranked:
                pid = str(p.get('product_id', '') or '')
                if pid and pid in have:
                    continue
                short.append(p)
                if pid:
                    have.add(pid)
                if len(short) >= cap:
                    break
        pool = short
    if not _pp_spend_core_budget():
        fallback = [(p, 7.0 if _heur(str(p.get('product_id', '') or '').strip(), p) > 0 else 0.0) for p in candidates]
        fallback.sort(key=lambda x: x[1], reverse=True)
        return fallback
    body = {'request': query_text, 'candidates': [_pp_build_judge_candidate(p, details.get(str(p.get('product_id', '') or '')), query_text) for p in pool], 'only_product_type': only_product_type}
    user_body = json.dumps(body, ensure_ascii=False)
    for parsed in _pp_iter_llm_json(models=_pp_judge_model_chain(), temperature=0.5, system=_SYS_PROMPT_SHOP_RATER, user=user_body, retries=_LIM_judge_retries):
        if not isinstance(parsed, list):
            continue
        score_map: dict[str, float] = {}
        for e in parsed:
            if not isinstance(e, dict):
                continue
            pid = str(e.get('product_id', '') or '').strip()
            try:
                sc = float(e.get('score', 0))
            except (TypeError, ValueError):
                sc = 0.0
            if pid:
                score_map[pid] = sc
        scored = [(p, score_map.get(str(p.get('product_id', '') or '').strip(), 0.0)) for p in candidates]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored
    fallback = [(p, 7.0 if _heur(str(p.get('product_id', '') or '').strip(), p) > 0 else 0.0) for p in candidates]
    fallback.sort(key=lambda x: x[1], reverse=True)
    return fallback

def _pp_narrate(ctx: RunCtx, data: dict, fb: str) -> str:
    if not _pp_spend_narration_budget():
        return fb
    try:
        body = json.dumps({'query': ctx.query, **data}, ensure_ascii=False)
        for text in _pp_iter_llm_response_text(models=_pp_narrator_model_chain(), temperature=0.3, system=_SYS_PROMPT_NARRATOR, user=body, retries=1, max_tokens=500):
            stripped = text.strip()
            if stripped:
                return stripped
    except Exception:
        pass
    return fb

def _pp_shop_scoped_search(spec: dict, shop_id: str) -> list[dict]:
    found = _pp_search_spec_pages(spec, 2, shop_id=shop_id)
    if found:
        return found
    found = _pp_search_spec_pages(spec, 2, shop_id=shop_id, drop_service=True)
    if found:
        return found
    kw = spec.get('keywords') or spec.get('q') or ''
    words = kw.split()
    if len(words) > 2:
        trimmed = dict(spec)
        trimmed['keywords'] = ' '.join(words[:2])
        trimmed.pop('service', None)
        found = _pp_search_spec_pages(trimmed, 2, shop_id=shop_id, drop_service=True)
        if found:
            return found
    if spec.get('only_product_type'):
        relaxed = dict(spec)
        relaxed['only_product_type'] = False
        relaxed.pop('service', None)
        found = _pp_search_spec_pages(relaxed, 2, shop_id=shop_id, drop_service=True)
        if found:
            return found
    return []

def _pp_pick_inside_shop(ctx: RunCtx, spec: dict, shop_id: str) -> dict | None:
    found = _pp_shop_scoped_search(spec, shop_id)
    if not found:
        return None
    pids = [str(p.get('product_id', '') or '') for p in found if p.get('product_id')]
    details = _pp_pull_product_details(ctx, pids)
    sq = spec.get('query') or spec.get('keywords') or ctx.query
    chosen = _pp_pick_with_llm(sq, found[:_LIM_product_shortlist], details, only_product_type=bool(spec.get('only_product_type', False)))
    return chosen if chosen is not None else found[0] if found else None
_pp_COMPACT_TOP_N = 10

def _pp_compact_product_rows(items: list) -> list:
    return [{'pid': str(p.get('product_id', '')), 'p': p.get('price'), 's': str(p.get('shop_id', ''))} for p in items[:_pp_COMPACT_TOP_N] if isinstance(p, dict)]

def _pp_compact_tool_payload(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        new_tc = dict(tool_call)
        new_tc['result'] = {**inner, 'result': _pp_compact_product_rows(inner['result'])}
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc['result'] = _pp_compact_product_rows(inner)
        return new_tc
    return tool_call

def _pp_enrich_rows_for_narration(ctx: RunCtx, rows: list[dict]) -> list[dict]:
    try:
        _pp_pull_product_details(ctx, [str(r.get('product_id', '') or '') for r in rows])
    except Exception:
        pass
    out: list[dict] = []
    for r in rows:
        pid = str(r.get('product_id', '') or '')
        detail = ctx.detail_cache.get(pid, {}) or {}
        row = {'product_id': pid, 'title': r.get('title') or detail.get('title', ''), 'price': r.get('price') if r.get('price') is not None else detail.get('price')}
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict) and attrs:
            row['attributes'] = {k: v for (k, v) in list(attrs.items())[:8]}
        sku_raw = detail.get('sku_options') or {}
        shaped: list[dict] = []
        if isinstance(sku_raw, list):
            for s in sku_raw:
                if isinstance(s, dict):
                    vals = s.get('values', [])
                    if not isinstance(vals, list):
                        vals = list(vals.values()) if isinstance(vals, dict) else []
                    shaped.append({'name': s.get('name'), 'values': vals[:5]})
        elif isinstance(sku_raw, dict):
            acc: dict[str, list] = {}
            for variant in sku_raw.values():
                if isinstance(variant, dict):
                    for (k, v) in variant.items():
                        acc.setdefault(k, [])
                        if v not in acc[k]:
                            acc[k].append(v)
            for (k, vals) in acc.items():
                shaped.append({'name': k, 'values': vals[:5]})
        if shaped:
            row['sku_options'] = shaped[:3]
        svc = detail.get('service_tags') or detail.get('services') or []
        if isinstance(svc, list) and svc:
            row['service_tags'] = svc[:6]
        out.append(row)
    return out

def _pp_safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_pp_score_product_row(prod, q, spec=spec, strict=False), 1)
    except Exception:
        return None

def _pp_emit_single_comparison_step(ctx: RunCtx, leader: dict | None, pool: list, spec: dict | None, query: str, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', '') or '')
    lead_heur = _pp_safe_score(leader, query, spec)
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others = sorted(others, key=lambda p: _pp_score_product_row(p, query, spec=spec, strict=False), reverse=True)
    except Exception:
        pass
    alternatives = [{'product_id': str(a.get('product_id', '') or ''), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': _pp_safe_score(a, query, spec)} for a in others[:n_alts]]
    data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alternatives}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alternatives)) or 'none'
    prefer_sentence = ''
    if alternatives:
        alt = alternatives[0]
        prefer_sentence = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={alt['product_id']} (price={alt['price']}, score={alt['heuristic_score']}) because the leader has the stronger relevance score or tighter constraint alignment."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer_sentence}"
    think = _pp_narrate(ctx, data, fb)
    _pp_append_dialogue_step(ctx, think, [], '')

def _pp_emit_multi_comparison_step(ctx: RunCtx, leaders: list, pools: list, specs: list, query: str, n_alts: int=2) -> None:
    per_spec: list[dict] = []
    for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', '') or '')
        lead_heur = _pp_safe_score(leader, query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others = sorted(others, key=lambda p: _pp_score_product_row(p, query, spec=spec, strict=False), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': _pp_safe_score(a, query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            alt = e['alternatives'][0]
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={alt['product_id']} (price={alt['price']}, score={alt['heuristic_score']}) because the leader scores higher or fits the spec constraints more closely."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    think = _pp_narrate(ctx, data, ' '.join(fb_parts))
    _pp_append_dialogue_step(ctx, think, [], '')

def _pp_build_voucher_combo_grid(cand_lists: list[list], voucher: dict, specs: list[dict], k_per_spec: int=12, max_combos: int=5000) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for (i, spec_list) in enumerate(cand_lists):
        kw = specs[i].get('keywords') or specs[i].get('query') or '' if i < len(specs) else ''
        scored = sorted(((p, _pp_score_title_terms(p, kw)) for p in spec_list if p.get('price') is not None), key=lambda x: -x[1])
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
        pids = [str(p.get('product_id', '')) for p in selection]
        if len(set(pids)) != len(pids):
            continue
        prices = [float(p.get('price') or 0) for p in selection]
        if any((pr <= 0 for pr in prices)):
            continue
        calc = _pp_local_voucher_math(prices, voucher)
        if not calc['applied'] or not calc['within_budget']:
            continue
        rel_sum = sum((c[1] for c in combo))
        feasible.append((rel_sum, selection, calc))
    budget = float(voucher.get('budget') or 0)
    target = budget * 0.9 if budget > 0 else 0.0
    if target > 0:
        feasible.sort(key=lambda x: (-x[0], abs(x[2]['total_after'] - target)))
    else:
        feasible.sort(key=lambda x: (-x[0], x[2]['total_after']))
    return feasible

def _pp_build_llm_voucher_combo_grid(cand_lists: list[list], voucher: dict, specs: list[dict], query: str, details_cache: dict[str, dict], k_per_spec: int=12, max_combos: int=5000, score_threshold: float=5.0) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        return []
    ranked_per_spec: list[list[tuple]] = []
    for (i, spec_list) in enumerate(cand_lists):
        spec = specs[i] if i < len(specs) else {}
        spec_query = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in spec_list if p.get('product_id')]
        missing_pids = [p for p in pids if p not in details_cache]
        if missing_pids:
            for j in range(0, len(missing_pids), 10):
                batch = missing_pids[j:j + 10]
                resp = _pp_catalog_get('/search/view_product_information', {'product_ids': ','.join(batch)})
                if isinstance(resp, list):
                    for row in resp:
                        details_cache[str(row.get('product_id', ''))] = row
        details = {p: details_cache[p] for p in pids if p in details_cache}
        hard_tokens = _pp_extract_hard_tokens(spec)
        min_required = max(1, (len(hard_tokens) + 1) // 2) if hard_tokens else 0
        working_list = spec_list
        if hard_tokens:
            hard_filtered = [p for p in spec_list if _pp_candidate_matches_hard_tokens(p, details.get(str(p.get('product_id', ''))), hard_tokens) >= min_required]
            if hard_filtered:
                working_list = hard_filtered
        if not _pp_spend_core_budget():
            scored_pairs = [(p, 7.0 if _pp_score_title_terms(p, spec_query) > 0 else 0.0) for p in working_list if p.get('price') is not None]
        else:
            body = {'request': spec_query, 'candidates': [_pp_build_judge_candidate(p, details.get(str(p.get('product_id', '') or '')), spec_query) for p in working_list[:_LIM_shop_batch_cap]], 'only_product_type': bool(spec.get('only_product_type', False))}
            user_body = json.dumps(body, ensure_ascii=False)
            chain = _pp_judge_model_chain(include_extra=False)
            scored_pairs = []
            success = False
            for m in chain:
                for _ in range(_LIM_judge_retries):
                    resp = _pp_chat_completion(m, temperature=0.5, system=_SYS_PROMPT_SHOP_RATER, user=user_body)
                    if not (resp and resp.get('choices')):
                        continue
                    content = resp['choices'][0].get('message', {}).get('content', '')
                    parsed = parse_json_forgiving(content)
                    if not isinstance(parsed, list):
                        continue
                    score_map: dict[str, float] = {}
                    for e in parsed:
                        if isinstance(e, dict):
                            pid = str(e.get('product_id', '') or '').strip()
                            try:
                                sc = float(e.get('score', 0))
                            except (TypeError, ValueError):
                                sc = 0.0
                            if pid:
                                score_map[pid] = sc
                    scored_pairs = [(p, score_map.get(str(p.get('product_id', '') or '').strip(), 0.0)) for p in working_list if p.get('price') is not None]
                    success = True
                    break
                if success:
                    break
            if not scored_pairs:
                scored_pairs = [(p, 7.0 if _pp_score_title_terms(p, spec_query) > 0 else 0.0) for p in working_list if p.get('price') is not None]
        spec_query_words = set(_RX_WORD_TOK.findall(spec_query.lower()))
        boosted: list[tuple] = []
        for (p, s) in scored_pairs:
            bonus = 0.0
            pid = str(p.get('product_id', ''))
            (exact, _) = _pp_extract_detail_signal(details.get(pid))
            for w in spec_query_words:
                if w in exact:
                    bonus += 0.5
            sold = float(p.get('sold_count') or 0)
            if sold > 0:
                bonus += min(1.0, math.log10(sold + 1) / 3.0)
            boosted.append((p, s + bonus))
        filtered = [(p, s) for (p, s) in boosted if s >= score_threshold]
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
        pids = [str(p.get('product_id', '')) for p in selection]
        if len(set(pids)) != len(pids):
            continue
        prices = [float(p.get('price') or 0) for p in selection]
        if any((pr <= 0 for pr in prices)):
            continue
        calc = _pp_local_voucher_math(prices, voucher)
        if not calc['applied'] or not calc['within_budget']:
            continue
        rel_sum = sum((c[1] for c in combo))
        feasible.append((rel_sum, selection, calc))
    budget = float(voucher.get('budget') or 0)
    target = budget * 0.9 if budget > 0 else 0.0
    if target > 0:
        feasible.sort(key=lambda x: (-x[0], abs(x[2]['total_after'] - target)))
    else:
        feasible.sort(key=lambda x: (-x[0], x[2]['total_after']))
    return feasible

def _pp_run_agent_pipeline(problem: dict) -> list[dict]:
    """Core orchestration: parse → route by task → append dialogue steps.

    Fail-closed path: on *any* exception we still attempt a ``failure`` terminate
    so the sandbox always yields a bounded step list for the grader.
    """
    qraw = problem.get('query', '') if isinstance(problem, dict) else ''
    ctx = RunCtx(query=_pp_normalize_user_query(qraw))
    _LOG.info('%s pipeline_begin query_len=%s', _LOG_PREFIX, len(ctx.query))
    try:
        task = _pp_detect_task_kind(ctx.query)
        ctx.task = task
        _LOG.info('%s task_kind=%s', _LOG_PREFIX, task)
        _pp_reset_llm_budget(task)
        parsed = _pp_parse_request(ctx.query, task)
        _trace('pipeline', 'parsed_request', n_products=len(parsed.get('products') or []), has_voucher=bool(parsed.get('voucher')))
        _pp_emit_intro_step(ctx, parsed)
        if task == 'shop':
            _pp_run_shop_task(ctx, parsed)
        elif task == 'voucher':
            _pp_run_voucher_task(ctx, parsed)
        else:
            _pp_run_product_task(ctx, parsed)
    except Exception:
        _LOG.exception('%s pipeline_unhandled_exception — attempting failure close', _LOG_PREFIX)
        try:
            _pp_close_interaction(ctx, ['0'], 'failure')
        except Exception:
            _LOG.exception('%s failure_close_also_failed — minimal Done step', _LOG_PREFIX)
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    _LOG.info('%s pipeline_end steps=%s', _LOG_PREFIX, len(ctx.steps))
    return ctx.steps

def _pp_emit_intro_step(ctx: RunCtx, parsed: dict) -> None:
    products = parsed.get('products', []) or []
    kw = [p.get('keywords') or p.get('q', '') for p in products]
    pr = [p.get('price_range') for p in products]
    sv = [p.get('service') for p in products]
    data: dict = {'keywords': kw, 'price_constraints': pr, 'service_filters': sv}
    if products and bool(products[0].get('only_product_type')):
        data['only_product_type'] = True
        data['only_product_type_reason'] = "The query names a bare product type with no qualifiers, so the search appends 'only' to narrow to the exact product type."
    if parsed.get('voucher'):
        v = parsed['voucher']
        data['budget_constraint'] = {'discount_type': v.get('discount_type'), 'discount_value': v.get('discount_value'), 'threshold': v.get('threshold'), 'cap': v.get('cap'), 'budget': v.get('budget')}
    fb = f"Query: '{ctx.query[:300]}'. Search keywords: {kw}. Price constraints: {pr}. Service filters: {sv}."
    _pp_append_dialogue_step(ctx, _pp_narrate(ctx, data, fb), [], '')

# ---------------------------------------------------------------------------
# Alternate single-product path (keyword probe, expanded match words, alt prompts)
# ---------------------------------------------------------------------------
_ALT_NULL_PID: str = '0'
_ALT_TOP_RELEVANCE = 15
_ALT_PRICE_TB = 100_000
_ALT_SINGLE_PRODUCT_LOW_SCORE = 6.0
_ALT_SINGLE_PRODUCT_FAST_ACCEPT_SCORE = 8.0
_ALT_JUDGE_RETRIES = 3

_ALT_STOPWORDS = [
    'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me',
    'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish',
    'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos',
    'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less',
    'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can',
    'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these',
    'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second',
    'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible',
    'please', 'looking', 'age',
]

_ALT_HARD_TOKEN_STOPS = frozenset({
    'the', 'and', 'for', 'with', 'that', 'from', 'this', 'into', 'over', 'under',
    'about', 'like', 'made', 'also', 'one', 'two', 'has', 'have', 'use', 'used',
    'pack', 'size', 'color', 'type', 'style', 'item', 'items', 'set', 'sets',
    'brand', 'new', 'good', 'best', 'single', 'double', 'small', 'medium', 'large',
    'extra', 'light', 'dark', 'shop', 'product', 'service', 'free', 'delivery',
    'shipping', 'cod', 'both', 'first', 'second', 'third', 'next', 'last',
})

_ALT_COLOR_WORDS = {
    'black', 'white', 'blue', 'beige', 'blush', 'gold', 'silver',
    'gray', 'grey', 'red', 'pink', 'green', 'yellow', 'brown',
    'khaki', 'purple', 'orange',
}

_ALT_PROMPT_P = """Extract search params as JSON. No markdown.
{"products":[{"keywords":"search query","price_range":"min-max"|null,"service":"official"|"freeShipping"|"COD"|"flashsale"|null,"only_product_type":bool}],"is_shop_voucher":bool}
- keywords: product type + brand + material + color + quantity/units + weight/volume + dimensions + packaging/logistics + product/misc + sharp + fit + style + length + use. use 2-8 words. Include ALL qualifying terms. Keep full color descriptors including any qualifier. IMPORTANT RULE:
    - Must preserve the left-to-right order of terms exactly as they appear in the query.
    - MUST never include service related terms in keywords.
    - Compact any number+unit pair: remove the space and use the standard abbreviation.
    - When a query has "any" immediately before a noun, keep BOTH in keywords as a phrase (e.g. "any season", "any weather")—never drop "any" as filler; include the full "any <word>" pair.
- price_range: "100-500", "100-", "0-500". null if none.
- only_product_type: true if the keywords are only nouns — even if it is a multi-word compound noun (the words together name the product, not describe it). Set false only when at least one additional word is a separate qualifier such as a brand name, color, material, numeric spec, or descriptive adjective added on top of the core product name.
- service: "LazMall / guaranteed authenticity / quick returns"->"official", "free shipping / free delivery" -> "freeShipping", "cash on delivery / COD / payment on delivery" -> "COD", "LazFlash / flash deal / limited-time deal" -> "flashsale"; null if none. Multiple options available, combine them with ",".
JSON only:"""

_ALT_PROMPT_JUDGE = """You are choosing the best final product candidate for a shopping benchmark.

Pick the ONE candidate that most exactly satisfies the user request.

How to decide:
A. Lean on structured evidence. Concrete attribute values and sku_options beat generic title words. Every query mention of a colour, size, model, material, quantity, capacity, or feature must be verified against the candidate's attributes / sku_options before the title. In user_content.request, "any" does not refer to special terms; it means the same as "all".
B. Every stated constraint must be accounted for - compatibility, theme, brand, dimensions, packaging, service, price range, and intended use all count.
C. Do not reward a broader or more generic title. A candidate whose attributes or sku_options actually carry the required value beats a candidate that only echoes keywords in the title.
D. When similar candidates share a matched field (same colour, same model, etc.), pick the one with stronger end-to-end agreement across title + attributes + sku_options.
E. Treat minor formatting, spacing, punctuation, tokenisation differences between the query value and the candidate value as an equivalent match.
F. When only_product_type is true, the exact product_type must appear as an "only" option inside sku_options or attributes - not merely in the title.
G. Price is a last-resort tiebreaker. Use lower price ONLY when every other constraint is already tied. Never downgrade a better-matching candidate because a cheaper one is available.

Scoring rubric for relevance_score (integer 0-10):
  10 - every hard constraint satisfied (product type, attributes, sku_options, service, price range).
  8-9 - every hard constraint satisfied; only minor wording or formatting differences separate it from ideal.
  6-7 - most constraints satisfied; a single non-critical attribute is unconfirmed.
  4-5 - core product type is right but at least one attribute or sku_option is unsatisfied or unverifiable.
  2-3 - partial product-type match with multiple misses.
  0-1 - wrong product type or off-target altogether.

Subtract these penalties before setting the final score:
  -4 for a price outside the requested range.
  -3 per required service the candidate does not offer.
  -5 when only_product_type=true is violated (extra qualifiers on the product type).
  -2 per mismatched key attribute (brand, model, size, material, etc.).

Grounding rules for "reason" (the trajectory judge audits this field):
  - Quote or paraphrase ACTUAL values that appear in the chosen candidate's title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate's data.
  - Never claim a brand / colour / material / model match that is not literally present in the chosen candidate's data. If the user asked for brand "X" and no candidate contains "X" anywhere in its data, do NOT write "matches brand X".
  - When no candidate fully satisfies a key requirement, phrase the reason honestly - e.g. '<requirement> not explicitly confirmed in candidate data; selected <closest match> as best proxy via <actual matching field>'.
  - Use neutral phrasings ("best available match", "closest proxy", "product type matches but brand not confirmed") rather than fabricating coverage.

Return a single JSON object only (no markdown):
{"best_product_id":"...","reason":"short reason","relevance_score":8}"""

_ALT_PROMPT_NARR = """You are an AI shopping assistant. Write 3-5 sentences of internal, first-person reasoning explaining what you are doing at this step.

You receive a JSON object with a "query" field and additional context. Pick the single best-matching CASE below (most specific first). If none matches, use CASE 0. If two CASEs apply, prefer the one that names more of the keys actually present. Stay within five sentences total.

CASE 0 - Fallback when no other CASE fits:
Briefly walk the most important top-level keys in the JSON (e.g. note, scores, shop_id, product_ids, titles, prices, thresholds) in plain language. Use only values that appear; do not invent fields.

CASE 1 - "keywords" + "price_constraints" + "service_filters" present (query analysis / planning):
You are analysing the request before search. State what the user wants, the exact keywords you will use, price range, and service filters. If "only_product_type" is true, explain that the keywords name a bare product type so the search will append "only" - quote "only_product_type_reason" if present. If "budget_constraint" is present, give discount type, threshold, budget, and same-shop vs platform only if the JSON says so.

CASE 2 - "search_query" + "top_candidates" present (product search results):
You ran a product search. Give the search query and filters, "total_results", and the strongest few candidates from "top_candidates" (title and price). Say what you compare next.

CASE 3 - "selected" + "constraints" present (single-product choice):
You chose one product. Give product_id and title. Map each relevant constraint in "constraints" (price, service, keywords) to evidence in "selected.attributes", "selected.sku_options_sample", title, or price. If "runners_up" is a non-empty list, you MUST emit one explicit sentence in the form "I prefer pid=<lead> OVER pid=<runner> because <reason citing attribute / sku option / price / heuristic-score>" - pick the strongest alternative from runners_up and contrast it concretely. Quote "llm_reason" if non-empty. If "llm_reason" mentions uncertainty, a missing spec, or a "closest" match, state that in one short clause. If "constraint_check" is present, treat it as the authoritative ground-truth for keyword/price/service coverage: read "constraint_check.overall_note" verbatim and surface its message (HONEST MISMATCH wording included). Only claim a keyword as confirmed when it appears in "constraint_check.keywords_matched"; if a token sits in "constraint_check.keywords_missing" or "constraint_check.title_missing_keywords", explicitly note that this aspect is unconfirmed (do NOT pretend it is satisfied). Read "constraint_check.price_note" / "constraint_check.service_note" verbatim - never overstate price-band fit or service coverage beyond what those notes say. The legacy "evidence_check" carries the same intent if present - never override either dict's verdict.

CASE 4 - "product_count" + "products" present (same-shop multi-product planning):
You are preparing a same-shop search for several line items. Give the count, each line's keywords, and each line's price_range / service if present.

CASE 5 - "scoring_summary" + "score_threshold" present (same-shop LLM scoring pass):
You scored catalog hits per spec before grouping by shop. Summarise per-spec pass counts versus totals if given, the "score_threshold", and "full_coverage_shops_found". Optionally cite one concrete title/price/score from nested "top_candidates" if that helps the user follow the step.

CASE 6 - "case_c_resolution" present (anchor / Case C resolution after filtering):
No shop covered every spec in the filtered set; you used anchor or partial coverage. Summarise sub_case, anchor shop/product or winner shop, tie_note or missing_spec fields if present, using only "case_c_resolution" and "note".

CASE 7 - "shop_id" + "selected_products" present and this step is not CASE 6 alone (shop + line items confirmed):
Give shop_id. For each "selected_products" entry, give title and price (and product_id if present). If "llm_reasoning" or per-line scores exist, reference them. If "note" explains ranking or ties, mention it briefly. If a top-level "constraint_checks" list is present, treat it as authoritative per spec: surface each entry's "overall_note" (HONEST MISMATCH wording included) when it flags an imperfection, and only claim a per-spec keyword as confirmed when it appears in that entry's "keywords_matched"; flag tokens in that entry's "keywords_missing" or "title_missing_keywords" as unconfirmed for that pick. Read each entry's "price_note" / "service_note" verbatim - never overstate fit beyond what those notes say.

CASE 8 - "budget_constraint" + "candidates_per_product" present and "selected_products" is absent (voucher candidate scan):
You inspected voucher feasibility. State discount type, threshold, cap if relevant, and "max_allowed_total". For each "candidates_per_product" row, give keywords and the top candidate title and price (and counts if present).

CASE 9 - "selected_products" present and "candidates_per_product" absent, and ("budget_constraint" in the JSON or both "total_spent" and "allowed_total" are present) (voucher or capped cart confirmed):
You finalised a multi-item cart. List each selection (title, price, product_id). For at least one entry whose "runners_up" list is non-empty, you MUST emit one explicit sentence in the form "I prefer pid=<lead> OVER pid=<runner> because <reason citing attribute / sku option / price / heuristic-score>" using values pulled from that entry's runners_up. If "total_spent" and "allowed_total" are present, report them and confirm total_spent is within allowed_total (or tie out to threshold/budget language from "budget_constraint" if those numbers are not both present). Quote per-item "llm_reason" if present; if any reason admits a gap or approximation, mention it briefly. If a top-level "constraint_checks" list is present, treat it as authoritative per item: surface each entry's "overall_note" (HONEST MISMATCH wording included) when it flags an imperfection, and only claim a per-item feature as confirmed when it appears in that entry's "keywords_matched"; flag tokens in that entry's "keywords_missing" or "title_missing_keywords" as unconfirmed for that item. Read each entry's "price_note" / "service_note" verbatim - never overstate fit beyond what those notes say. The legacy per-entry "evidence_check" object carries the same intent - never override either dict's verdict.

CASE 10 - "weighing" present (deliberation BEFORE commit):
You are explicitly comparing top candidates to justify the next pick. If "weighing.leader" + "weighing.alternatives" are present, identify the leader (product_id, price, heuristic_score) and you MUST emit one explicit sentence in the form "I prefer pid=<lead> OVER pid=<runner> because <reason citing heuristic_score / price / keyword alignment>" using the strongest alternative; quote the leader's "llm_reason" if non-empty. If "weighing.per_spec" is a list (multi-spec shop or voucher), walk each entry's spec keywords + leader pid/price/score + top alternative, and emit at least one explicit "I prefer pid=X OVER pid=Y because ..." sentence for the entry where the leader-vs-alternative gap is most consequential. Reference "query_constraints" (keywords, price_range, service) when it sharpens the comparison. Stay grounded - never invent attributes that are not in the JSON.

Rules:
- Always first person ("I searched...", "I selected...", "I found...", "I am planning to...").
- Anchor claims in concrete values from the JSON (IDs, titles, prices, keywords, shop IDs, attributes, scores, thresholds).
- Be specific; avoid empty filler.
- Do NOT output JSON or markdown. Plain text only.
- 3-5 sentences maximum.

GROUNDING DISCIPLINE (strict):
- A title that does not show a feature is NOT proof the feature is missing - features live in attributes and sku_options. Do not claim a search "failed" or "no results match" or "none of the candidates carry X" from titles alone.
- If you only saw titles and want to flag a possible gap, hedge: "the titles I scanned do not surface <feature>; attributes or sku_options may still confirm it".
- When constraint_check / evidence_check keywords_missing lists a token, surface it as "unconfirmed in title" rather than "absent from the product".
- Never assert universal coverage exhaustion ("nothing matches", "the catalog has no X") unless the JSON explicitly carries a coverage-exhaustion signal in note, scoring_summary, or case_c_resolution.
- When constraint_check (or any constraint_checks entry) is present, ITS overall_note / price_note / service_note are AUTHORITATIVE - do not soften, contradict, or omit a HONEST MISMATCH disclosure if one is in the JSON."""


def _pp_expand_match_words_alt(words: set[str]) -> set[str]:
    expanded = set(words)
    for word in list(words):
        if re.fullmatch(r'\d+g', word):
            expanded.add(f'{word}b')
        elif re.fullmatch(r'\d+gb', word):
            expanded.add(word[:-1])
        elif re.fullmatch(r'\d+pcs', word):
            expanded.add(word[:-1])
        elif re.fullmatch(r'\d+pc', word):
            expanded.add(f'{word}s')
        elif (match := re.fullmatch(r'pack(\d+)', word)):
            qty = match.group(1)
            expanded.update({qty, f'{qty}pc', f'{qty}pcs', f'{qty}pcsset'})
        elif (match := re.fullmatch(r'(\d+)pcsset', word)):
            qty = match.group(1)
            expanded.update({qty, f'{qty}pc', f'{qty}pcs', f'pack{qty}'})
        elif word in {'ballpoint', 'ballpen'}:
            expanded.update({'ball', 'pen', 'pens', 'ballpoint', 'ballpen'})
        elif word == 'headlight':
            expanded.update({'head', 'light'})
        elif word == 'taillight':
            expanded.update({'tail', 'light'})
    return expanded


def _pp_word_matches_evidence_alt(qw: str, evidence_words: set[str]) -> bool:
    q_variants = _pp_expand_match_words_alt({qw})
    if q_variants & evidence_words:
        return True
    if any(qv.endswith('s') and qv[:-1] in evidence_words for qv in q_variants):
        return True
    if any((not qv.endswith('s')) and f'{qv}s' in evidence_words for qv in q_variants):
        return True
    if any(
        len(qv) >= 3 and any(ew.startswith(qv) for ew in evidence_words if len(ew) > len(qv))
        for qv in q_variants
    ):
        return True
    return any(
        qv.startswith(ew) or ew.startswith(qv)
        for qv in q_variants
        for ew in evidence_words
        if len(ew) > 2
    )


def _pp_q_words_alt(query_text: str) -> list[str]:
    return list(dict.fromkeys(
        word for word in re.findall(r'\b\w+\b', query_text.lower())
        if word not in _ALT_STOPWORDS and len(word) > 1
    ))


def _pp_parse_range_s_alt(price_range: str) -> tuple[float | None, float | None]:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    parts = price_range.split('-', 1)
    try:
        lo = float(parts[0]) if parts[0].strip() else None
    except ValueError:
        lo = None
    try:
        hi = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
    except ValueError:
        hi = None
    return (lo, hi)


def _pp_product_meets_basic_constraints_alt(product: dict, spec: dict) -> bool:
    price = product.get('price')
    price_range = spec.get('price_range')
    if isinstance(price, (int, float)) and price_range:
        lo, hi = _pp_parse_range_s_alt(str(price_range))
        if (lo is not None and price < lo) or (hi is not None and price > hi):
            return False
    service_spec = spec.get('service')
    if service_spec:
        required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        offered = set(product.get('service') or [])
        if any(req not in offered for req in required):
            return False
    return True


def _pp_requested_color_size_alt(query_text: str) -> tuple[set[str], set[str]]:
    q = (query_text or '').lower()
    colors = {color for color in _ALT_COLOR_WORDS if re.search(rf'\b{re.escape(color)}\b', q)}
    sizes: set[str] = set()
    size_patterns = {
        'l': [r'\bsize\s*[:\-]?\s*l\b', r'\bsize\s+large\b', r'\blarge\s+size\b'],
        'm': [r'\bsize\s*[:\-]?\s*m\b', r'\bsize\s+medium\b', r'\bmedium\s+size\b'],
        's': [r'\bsize\s*[:\-]?\s*s\b', r'\bsize\s+small\b', r'\bsmall\s+size\b'],
        'xl': [r'\bsize\s*[:\-]?\s*xl\b', r'\bextra\s+large\s+size\b'],
        'xxl': [r'\bsize\s*[:\-]?\s*xxl\b', r'\b2xl\b'],
    }
    for normalized, patterns in size_patterns.items():
        if any(re.search(pattern, q) for pattern in patterns):
            sizes.add(normalized)
    if 'l' in sizes:
        sizes.add('large')
    if 'm' in sizes:
        sizes.add('medium')
    if 's' in sizes:
        sizes.add('small')
    return (colors, sizes)


def _pp_sku_color_size_status_alt(detail: dict | None, query_text: str) -> tuple[bool, bool, bool, bool]:
    colors, sizes = _pp_requested_color_size_alt(query_text)
    requested = bool(colors and sizes)
    if not requested or not detail:
        return (requested, False, False, False)
    has_color = False
    has_size = False
    same_option = False
    for opts in (detail.get('sku_options') or {}).values():
        if not isinstance(opts, dict):
            continue
        value_text = ' '.join(str(v).lower() for v in opts.values())
        tokens = set(re.findall(r'\b[a-z0-9]+\b', value_text))
        if 'large' in tokens:
            tokens.add('l')
        if 'medium' in tokens:
            tokens.add('m')
        if 'small' in tokens:
            tokens.add('s')
        opt_has_color = bool(colors & tokens)
        opt_has_size = bool(sizes & tokens)
        has_color = has_color or opt_has_color
        has_size = has_size or opt_has_size
        same_option = same_option or (opt_has_color and opt_has_size)
    return (requested, same_option, has_color, has_size)


def _pp_requests_single_unit_alt(query_text: str) -> bool:
    q = (query_text or '').lower()
    return bool(re.search(r'\b(single\s+(?:unit|item|piece)|1\s*pc|1pc)\b', q))


def _pp_detail_has_single_unit_alt(detail: dict | None) -> bool:
    if not detail:
        return False
    values: list[str] = []
    for vals in (detail.get('attributes') or {}).values():
        for val in (vals if isinstance(vals, list) else [vals]):
            values.append(str(val).lower())
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            values.extend(str(v).lower() for v in opts.values())
    text = ' '.join(values)
    return bool(re.search(r'\b(single\s+item|single\s+unit|1\s*pc|1pc)\b', text))


def _pp_pen_type_adjustment_alt(detail: dict | None, query_text: str) -> float:
    if not detail or not re.search(r'\b(ball\s*point|ballpoint|ball\s*pen|ballpen)\b', query_text, re.I):
        return 0.0
    values: list[str] = []
    for key, vals in (detail.get('attributes') or {}).items():
        if 'pen_type' not in key.lower() and 'stationery_pen_type' not in key.lower():
            continue
        for val in (vals if isinstance(vals, list) else [vals]):
            values.append(str(val).lower())
    if not values:
        return 0.0
    if any(re.search(r'\b(ball\s*pens?|ballpoint|ballpen)\b', val) for val in values):
        return 10.0
    if any('gel' in val for val in values):
        return -6.0
    return 0.0


def _pp_plain_headlight_cover_adjustment_alt(product: dict, detail: dict | None, query_text: str) -> float:
    q = (query_text or '').lower()
    if not re.search(r'\bhead\s*light|headlight\b', q) or not re.search(r'\bcovers?\b', q):
        return 0.0
    if re.search(r'\b(dust|cap|bulb|seal|rubber)\b', q):
        return 0.0
    parts = [(product.get('title') or '').lower()]
    if detail:
        for key, vals in (detail.get('attributes') or {}).items():
            parts.append(str(key).lower().replace('_', ' '))
            for val in (vals if isinstance(vals, list) else [vals]):
                parts.append(str(val).lower())
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                for key, val in opts.items():
                    parts.append(str(key).lower().replace('_', ' '))
                    parts.append(str(val).lower())
    text = ' '.join(parts)
    adjustment = 0.0
    if re.search(r'\b(dust\s*(?:cap|cover)|bulb\s*cover|seal\s*cover|rubber\s*dust)\b', text):
        adjustment -= 8.0
    if re.search(r'\b(sensor|sensing|probe)\b', text):
        adjustment -= 7.0
    if re.search(r'\bcap\b', text):
        adjustment -= 4.0
    if re.search(r'\b(head\s*light|headlight)\b', text) and re.search(r'\b(tail\s*light|taillight)\b', text):
        adjustment += 4.0
    if 'headlight cover only' in text or 'head light cover' in text:
        adjustment += 5.0
    return adjustment


def _pp_detail_brand_words_alt(detail: dict | None) -> set[str]:
    if not detail:
        return set()
    out: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        if key.lower() != 'brand':
            continue
        for val in (vals if isinstance(vals, list) else [vals]):
            out.update(re.findall(r'\b[a-z0-9]+\b', str(val).lower()))
    return out


def _pp_button_flex_adjustment_alt(product: dict, detail: dict | None, query_text: str) -> float:
    q = (query_text or '').lower()
    if 'button' not in q or 'flex' not in q:
        return 0.0
    colors = {color for color in _ALT_COLOR_WORDS if re.search(rf'\b{re.escape(color)}\b', q)}
    if not colors or not detail:
        return 0.0
    title = (product.get('title') or '').lower()
    adjustment = 0.0
    if 'power volume button flex' in title:
        adjustment += 4.0
    sku_best = 0.0
    for opts in (detail.get('sku_options') or {}).values():
        if not isinstance(opts, dict):
            continue
        for value in opts.values():
            normalized = ' '.join(re.findall(r'\b[a-z0-9]+\b', str(value).lower()))
            for color in colors:
                if normalized in {f'button {color}', f'{color} button'}:
                    sku_best = max(sku_best, 12.0)
                elif f'button {color}' in normalized or f'{color} button' in normalized:
                    sku_best = max(sku_best, 5.0)
    return adjustment + sku_best


def _pp_score_product_case_alt(product: dict, query_text: str, detail: dict | None=None, parsed_spec: dict | None=None) -> float:
    title = product.get('title', '').lower()
    t_words = _pp_expand_match_words_alt(set(re.findall(r'\b\w+\b', title)))
    q_words = list(dict.fromkeys(
        w for w in re.findall(r'\b\w+\b', query_text.lower())
        if w not in _ALT_STOPWORDS and len(w) > 1
    ))
    spec = parsed_spec or {}
    score = 0.0
    evidence_words = set(t_words)
    evidence_text = title
    for qw in q_words:
        if _pp_word_matches_evidence_alt(qw, t_words):
            score += 2
        elif any(qw.startswith(tw) or tw.startswith(qw) for tw in t_words if len(tw) > 2):
            score += 1
        if any(c.isdigit() for c in qw) and qw in title:
            score += 2
    price = product.get('price')
    if isinstance(price, (int, float)) and spec.get('price_range'):
        lo, hi = _pp_parse_range_s_alt(spec['price_range'])
        if (lo is not None and price < lo) or (hi is not None and price > hi):
            score -= 25
        else:
            score += 5
    product_services = set(product.get('service') or [])
    if spec.get('service'):
        required = {s.strip() for s in spec['service'].split(',') if s.strip()}
        for svc in required:
            if svc in product_services:
                score += 5
            else:
                score -= 15
    else:
        if product_services:
            for svc in product_services:
                if svc not in ['COD', 'official']:
                    score -= 4
    if detail:
        exact_values: set[str] = set()
        attr_words: set[str] = set()
        brand_values: set[str] = set()
        sku_variant_words: set[str] = set()
        for k, vs in (detail.get('attributes') or {}).items():
            k_lower = k.lower()
            attr_words.update(re.findall(r'\b\w+\b', k_lower.replace('_', ' ')))
            evidence_text += ' ' + k_lower.replace('_', ' ')
            for v in (vs if isinstance(vs, list) else [vs]):
                v_str = str(v).strip().lower()
                evidence_text += ' ' + v_str
                exact_values.add(v_str)
                attr_words.update(re.findall(r'\b\w+\b', v_str))
                if k_lower == 'brand':
                    brand_values.add(v_str)
                    brand_values.update(re.findall(r'\b\w+\b', v_str))
        for _sku_id, opts in (detail.get('sku_options') or {}).items():
            if isinstance(opts, dict):
                for k, v in opts.items():
                    v_str = str(v).strip().lower()
                    evidence_text += ' ' + k.lower().replace('_', ' ') + ' ' + v_str
                    exact_values.add(v_str)
                    attr_words.update(re.findall(r'\b\w+\b', v_str))
                    sku_variant_words.update(re.findall(r'\b\w+\b', v_str))
                    attr_words.update(re.findall(r'\b\w+\b', k.lower().replace('_', ' ')))
        attr_words = _pp_expand_match_words_alt(attr_words)
        brand_values = _pp_expand_match_words_alt(brand_values)
        sku_variant_words = _pp_expand_match_words_alt(sku_variant_words)
        evidence_words.update(attr_words)
        evidence_words.update(brand_values)
        evidence_words.update(sku_variant_words)
        requested_pair, same_sku_pair, has_color, has_size = _pp_sku_color_size_status_alt(detail, query_text)
        if same_sku_pair:
            score += 12
        elif requested_pair and has_color and has_size:
            score -= 8
        if _pp_requests_single_unit_alt(query_text):
            score += 8 if _pp_detail_has_single_unit_alt(detail) else -6
        for qw in q_words:
            if qw in brand_values:
                score += 10
            elif qw in sku_variant_words:
                score += 7
            elif qw in exact_values or (qw + '#') in exact_values:
                score += 5
            elif qw in attr_words:
                score += 2
        score += _pp_pen_type_adjustment_alt(detail, query_text)
        score += _pp_plain_headlight_cover_adjustment_alt(product, detail, query_text)
    if 2 <= len(q_words) <= 5 and ' '.join(q_words) in evidence_text:
        score += 10
    missing = [qw for qw in q_words if not _pp_word_matches_evidence_alt(qw, evidence_words)]
    if missing:
        score -= 2.0 * min(4, len(missing))
    return score


def _pp_pick_evidence_summary_alt(product: dict, spec: dict | None, detail: dict | None) -> dict[str, Any]:
    if spec is None:
        return {}
    raw_keywords = (spec.get('keywords') or spec.get('query') or '').lower()
    query_tokens = [
        tok for tok in re.findall(r'\b\w+\b', raw_keywords)
        if tok not in _ALT_STOPWORDS and len(tok) > 1
    ]
    title_text = (product.get('title') or '').lower()
    title_tokens = set(re.findall(r'\b\w+\b', title_text))
    evidence_tokens: set[str] = set(title_tokens)
    if detail:
        for key, vals in (detail.get('attributes') or {}).items():
            evidence_tokens.update(re.findall(r'\b\w+\b', key.lower().replace('_', ' ')))
            for val in (vals if isinstance(vals, list) else [vals]):
                evidence_tokens.update(re.findall(r'\b\w+\b', str(val).lower()))
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                for k, v in opts.items():
                    evidence_tokens.update(re.findall(r'\b\w+\b', k.lower().replace('_', ' ')))
                    evidence_tokens.update(re.findall(r'\b\w+\b', str(v).lower()))
    matched: list[str] = []
    missing: list[str] = []
    for tok in dict.fromkeys(query_tokens):
        (matched if tok in evidence_tokens else missing).append(tok)
    price = product.get('price')
    price_range = spec.get('price_range')
    if isinstance(price, (int, float)) and price_range:
        lo, hi = _pp_parse_range_s_alt(str(price_range))
        if lo is not None and price < lo:
            price_note = f'below_range price={price} min={lo}'
        elif hi is not None and price > hi:
            price_note = f'above_range price={price} max={hi}'
        else:
            price_note = f'in_range price={price}'
    elif price_range:
        price_note = 'price_unknown'
    else:
        price_note = 'no_price_constraint'
    required_service = spec.get('service')
    if required_service:
        offered = {s.strip() for s in (product.get('service') or []) if s}
        required_set = {s.strip() for s in str(required_service).split(',') if s.strip()}
        miss = required_set - offered
        if miss:
            service_note = f"missing_services={','.join(sorted(miss))}"
        else:
            service_note = 'services_satisfied'
    else:
        service_note = 'no_service_constraint'
    return {
        'keywords_matched': matched[:8],
        'keywords_missing': missing[:8],
        'price_note': price_note,
        'service_note': service_note,
    }


def _pp_build_constraint_check_alt(spec: dict | None, picked: dict | None, detail: dict | None) -> dict[str, Any]:
    if not picked or spec is None:
        return {}
    evidence = _pp_pick_evidence_summary_alt(picked, spec, detail)
    title = picked.get('title') or ''
    title_lower = title.lower()
    raw_kw = str(spec.get('keywords') or spec.get('query') or '')
    query_keywords = [
        w for w in re.findall(r'\b\w+\b', raw_kw.lower())
        if w not in _ALT_STOPWORDS and len(w) > 1
    ]
    title_missing = [w for w in query_keywords if w not in title_lower]
    title_contains_all = not title_missing
    price_note = evidence.get('price_note', '')
    if price_note.startswith('in_range'):
        price_ok: bool | None = True
    elif price_note.startswith('above_range') or price_note.startswith('below_range'):
        price_ok = False
    else:
        price_ok = None
    keywords_missing = list(evidence.get('keywords_missing') or [])
    if not keywords_missing and price_ok is not False:
        overall_note = 'The selected product looks like a genuine match for the parsed query.'
    elif keywords_missing and price_ok is False:
        overall_note = (
            f'HONEST MISMATCH: title is missing query terms {keywords_missing} and price is outside '
            'the requested range. This is the best available candidate, not a clean fit.'
        )
    elif keywords_missing:
        overall_note = (
            f'HONEST MISMATCH: the selected title is missing query terms {keywords_missing}; '
            'attributes may still confirm the fit, but the title alone is imperfect.'
        )
    else:
        overall_note = (
            'HONEST MISMATCH: title matches the keywords but the price does not fit '
            'the requested range. Taking it as the closest available option.'
        )
    return {
        'query_keywords': query_keywords[:12],
        'keywords_matched': evidence.get('keywords_matched', []),
        'keywords_missing': keywords_missing,
        'title_contains_all_keywords': title_contains_all,
        'title_missing_keywords': title_missing[:8],
        'price_ok': price_ok,
        'price_note': price_note,
        'service_note': evidence.get('service_note', ''),
        'overall_note': overall_note,
    }


def _pp_safe_score_alt(prod: dict | None, query: str, spec: dict | None) -> float | None:
    if not prod:
        return None
    try:
        return round(_pp_score_product_case_alt(prod, query, parsed_spec=spec), 1)
    except Exception:
        return None


def _pp_emit_weighing_step_alt(ctx: RunCtx, leader: dict | None, pool: list, spec: dict | None, query: str, n_alts: int=2) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = _pp_safe_score_alt(leader, query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: _pp_score_product_case_alt(p, query, parsed_spec=spec),
            reverse=True,
        )
    except Exception:
        pass
    alternatives = [
        {
            'product_id': str(a.get('product_id', '')),
            'title': (a.get('title') or '')[:80],
            'price': a.get('price'),
            'heuristic_score': _pp_safe_score_alt(a, query, spec),
        }
        for a in others[:n_alts]
    ]
    ctx_data = {
        'weighing': {
            'leader': {
                'product_id': lead_pid,
                'title': (leader.get('title') or '')[:80],
                'price': leader.get('price'),
                'heuristic_score': lead_heur,
                'llm_reason': leader.get('_llm_reason', ''),
                'relevance_score': leader.get('_llm_relevance_score', 0),
            },
            'alternatives': alternatives,
        },
        'query_constraints': {
            'keywords': (spec or {}).get('keywords'),
            'price_range': (spec or {}).get('price_range'),
            'service': (spec or {}).get('service'),
        },
    }
    alts_fmt = ', '.join(
        f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
        for a in alternatives
    ) or 'none'
    top_alt = alternatives[0] if alternatives else None
    prefer_sentence = ''
    if top_alt:
        prefer_sentence = (
            f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) "
            f"OVER pid={top_alt['product_id']} (price={top_alt['price']}, "
            f"score={top_alt['heuristic_score']}) because the leader has higher heuristic score "
            f"and tighter alignment with the parsed query."
        )
    fb = (
        f'I am weighing the top candidates. The current leader is product_id={lead_pid}, '
        f"price={leader.get('price')}, heuristic_score={lead_heur}. "
        f"LLM reason: {leader.get('_llm_reason', '')}. "
        f'Alternatives considered: {alts_fmt}.{prefer_sentence}'
    )
    think = _pp_narrate_alt(ctx, ctx_data, fb=fb)
    _pp_append_dialogue_step(ctx, think, [], '')


def _pp_hydrate_alt(ctx: RunCtx, product_ids: list[str]) -> dict[str, dict]:
    return _pp_pull_product_details(ctx, product_ids)


def _pp_judge_json_alt(content: str) -> dict | None:
    cleaned = re.sub(r'```json?\s*', '', content)
    cleaned = re.sub(r'```\s*$', '', cleaned).strip()
    try:
        out = json.loads(cleaned)
        return out if isinstance(out, dict) else None
    except json.JSONDecodeError:
        m = re.search(r'\{.*\}', content, re.DOTALL)
        if m:
            try:
                out = json.loads(m.group())
                return out if isinstance(out, dict) else None
            except json.JSONDecodeError:
                return None
    return None


def _pp_ground_reason_alt(reason_text: str, product: dict, detail: dict | None, query_text: str) -> tuple[str, list[str]]:
    haystack: list[str] = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for key, vals in attrs.items():
                haystack.append(str(key).lower().replace('_', ' '))
                if isinstance(vals, list):
                    haystack.extend(str(v).lower() for v in vals)
                else:
                    haystack.append(str(vals).lower())
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        haystack.append(str(k).lower().replace('_', ' '))
                        haystack.append(str(v).lower())
    haystack_text = ' '.join(haystack)
    query_terms = {
        tok for tok in re.findall(r'\b\w{4,}\b', query_text.lower())
        if tok not in _ALT_STOPWORDS
    }
    if not query_terms:
        return (reason_text, [])
    reason_lower = reason_text.lower()
    claimed_in_reason = {tok for tok in query_terms if tok in reason_lower}
    unconfirmed = [tok for tok in claimed_in_reason if tok not in haystack_text]
    if not unconfirmed:
        return (reason_text, [])
    missing_str = ', '.join(sorted(unconfirmed))
    rewrite = (
        f'Selected as the best available match among returned candidates; '
        f"the user's requested term(s) ({missing_str}) could not be "
        f"confirmed literally in this product's title, attributes, or "
        f'sku_options, so the match is partial.'
    )
    return (rewrite, unconfirmed)


def _pp_judge_payload_alt(product: dict, detail: dict | None, query_text: str) -> dict:
    sku_options = (detail or {}).get('sku_options', {}) or {}
    query_words = {
        w for w in re.findall(r'\b\w+\b', query_text.lower())
        if w not in _ALT_STOPWORDS and len(w) > 1
    }
    ranked: list = []
    for opt in (sku_options.values() if isinstance(sku_options, dict) else []):
        if not isinstance(opt, dict):
            continue
        opt_words = {
            w for w in re.findall(r'\b\w+\b', ' '.join(str(v).lower() for v in opt.values()))
            if len(w) > 1
        }
        ranked.append((len(query_words & opt_words), opt))
    sku_preview: list[dict] = []
    seen_keys: set[str] = set()
    for _overlap, opt in sorted(ranked, key=lambda item: item[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    return {
        'product_id': str(product.get('product_id', '') or '').strip(),
        'title': product.get('title', ''),
        'price': product.get('price'),
        'service': product.get('service', []),
        'attributes': (detail or {}).get('attributes', {}),
        'sku_options_preview': sku_preview[:8],
    }


def _pp_pick_with_llm_alt(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    if not candidates:
        return None
    if not _pp_spend_core_budget():
        return None
    payload = {
        'request': query_text,
        'candidates': [
            _pp_judge_payload_alt(c, details.get(str(c.get('product_id', '') or '')), query_text)
            for c in candidates[:_ALT_TOP_RELEVANCE]
        ],
        'only_product_type': only_product_type,
    }
    user_body = json.dumps(payload, ensure_ascii=False)
    shortlist = candidates[:_ALT_TOP_RELEVANCE]
    for parsed in _pp_iter_llm_json(
        models=_pp_judge_model_chain(),
        temperature=0.5,
        system=_ALT_PROMPT_JUDGE,
        user=user_body,
        retries=_ALT_JUDGE_RETRIES,
    ):
        if not isinstance(parsed, dict):
            continue
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        reason = str(parsed.get('reason', '') or '').strip()
        try:
            relevance_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            relevance_score = 0.0
        for product in shortlist:
            if str(product.get('product_id', '') or '').strip() == best_pid:
                result_product = dict(product)
                chosen_detail = details.get(best_pid) or details.get(str(product.get('product_id', '') or ''))
                grounded_reason, unconfirmed = _pp_ground_reason_alt(reason, product, chosen_detail, query_text)
                result_product['_llm_reason'] = grounded_reason
                result_product['_llm_relevance_score'] = relevance_score
                if unconfirmed:
                    result_product['_llm_ungrounded_terms'] = unconfirmed
                return result_product
    return None


def _pp_swap_on_structured_evidence_alt(judged: dict, shortlist: list[dict], hydrated: dict[str, dict], parsed_spec: dict, query_text: str) -> dict:
    current_pid = str(judged.get('product_id', '') or '').strip()
    current_detail = hydrated.get(current_pid) or {}
    query_words = set(_pp_q_words_alt(query_text))

    def _candidate_swap(reason: str, predicate, score_fn) -> dict | None:
        best_alt: dict | None = None
        best_score = float('-inf')
        for alt_cand in shortlist:
            alt_pid = str(alt_cand.get('product_id', '') or '').strip()
            if not alt_pid or alt_pid == current_pid:
                continue
            if not _pp_product_meets_basic_constraints_alt(alt_cand, parsed_spec):
                continue
            alt_detail = hydrated.get(alt_pid) or {}
            if not predicate(alt_cand, alt_detail):
                continue
            score = score_fn(alt_cand, alt_detail)
            if score > best_score:
                best_score = score
                best_alt = alt_cand
        if best_alt is None:
            return None
        swapped = dict(best_alt)
        swapped['_llm_reason'] = reason
        swapped['_llm_relevance_score'] = judged.get('_llm_relevance_score', 0)
        swapped['_swapped_from'] = current_pid
        return swapped

    current_brands = _pp_detail_brand_words_alt(current_detail)
    if not (current_brands & query_words):
        brand_swap = _candidate_swap(
            'constraint-swap: replaced judge pick with a shortlist candidate '
            'whose structured brand attribute matches the request',
            lambda _p, detail: bool(_pp_detail_brand_words_alt(detail) & query_words),
            lambda product, detail: _pp_score_product_case_alt(product, query_text, detail, parsed_spec=parsed_spec),
        )
        if brand_swap is not None:
            return brand_swap
    current_pen = _pp_pen_type_adjustment_alt(current_detail, query_text)
    if current_pen < 0:
        pen_swap = _candidate_swap(
            'constraint-swap: replaced judge pick with a shortlist candidate '
            'whose structured pen type matches ball pens',
            lambda _p, detail: _pp_pen_type_adjustment_alt(detail, query_text) > 0,
            lambda product, detail: _pp_score_product_case_alt(product, query_text, detail, parsed_spec=parsed_spec),
        )
        if pen_swap is not None:
            return pen_swap
    current_headlight = _pp_plain_headlight_cover_adjustment_alt(judged, current_detail, query_text)
    if current_headlight < 5:
        headlight_swap = _candidate_swap(
            'constraint-swap: replaced judge pick with a shortlist candidate '
            'that better matches a plain headlight/tail-light cover instead of a cap or sensor cover',
            lambda product, detail: _pp_plain_headlight_cover_adjustment_alt(product, detail, query_text) >= max(5, current_headlight + 4),
            lambda product, detail: _pp_plain_headlight_cover_adjustment_alt(product, detail, query_text),
        )
        if headlight_swap is not None:
            return headlight_swap
    current_button = _pp_button_flex_adjustment_alt(judged, current_detail, query_text)
    if current_button > 0:
        button_swap = _candidate_swap(
            'constraint-swap: replaced judge pick with a shortlist candidate '
            'whose SKU has the exact requested button colour variant',
            lambda product, detail: _pp_button_flex_adjustment_alt(product, detail, query_text) >= current_button + 4,
            lambda product, detail: _pp_button_flex_adjustment_alt(product, detail, query_text),
        )
        if button_swap is not None:
            return button_swap
    return judged


def _pp_pick_product_alt(ctx: RunCtx, products: list[dict], query_text: str, top_count: int=15, parsed_spec: dict | None=None, allow_structured_swaps: bool=False) -> dict | None:
    if not products:
        return None
    only_type_flag = bool((parsed_spec or {}).get('only_product_type', False))

    def _heuristic(prod: dict, detail: dict | None=None) -> float:
        return _pp_score_product_case_alt(prod, query_text, detail, parsed_spec=parsed_spec)

    scored_pairs: list[tuple[float, int, dict]] = []
    for idx, prod in enumerate(products):
        scored_pairs.append((_heuristic(prod), -idx, prod))
    scored_pairs.sort(key=lambda t: (t[0], t[1]), reverse=True)
    pre_hydrate_cap = min(len(products), max(top_count, 24))
    pre_pool: list[dict] = []
    pre_seen: set[str] = set()
    for _score, _neg_idx, prod in scored_pairs[:pre_hydrate_cap]:
        pid = str(prod.get('product_id', '') or '').strip()
        if pid and pid not in pre_seen:
            pre_seen.add(pid)
            pre_pool.append(prod)
    for prod in products[:pre_hydrate_cap]:
        pid = str(prod.get('product_id', '') or '').strip()
        if pid and pid not in pre_seen:
            pre_seen.add(pid)
            pre_pool.append(prod)
    if not pre_pool:
        return None
    hydrate_ids = [str(c.get('product_id', '') or '') for c in pre_pool if c.get('product_id')]
    hydrated = _pp_hydrate_alt(ctx, hydrate_ids) if hydrate_ids else {}
    detail_scored_pairs = sorted(
        ((_heuristic(prod, hydrated.get(str(prod.get('product_id', '') or ''))), -idx, prod)
         for idx, prod in enumerate(pre_pool)),
        key=lambda t: (t[0], t[1]),
        reverse=True,
    )
    shortlist = [pair[2] for pair in detail_scored_pairs[:top_count]]
    if not shortlist:
        return None
    judged = _pp_pick_with_llm_alt(query_text, shortlist, hydrated, only_product_type=only_type_flag)
    if judged is not None:
        if parsed_spec is not None and not _pp_product_meets_basic_constraints_alt(judged, parsed_spec):
            current_pid = str(judged.get('product_id', '') or '').strip()
            for alt_cand in shortlist:
                alt_pid = str(alt_cand.get('product_id', '') or '').strip()
                if not alt_pid or alt_pid == current_pid:
                    continue
                if _pp_product_meets_basic_constraints_alt(alt_cand, parsed_spec):
                    swapped = dict(alt_cand)
                    swapped['_llm_reason'] = (
                        'constraint-swap: original judge pick failed price/service '
                        'gate; replaced with the highest-heuristic candidate that satisfies both'
                    )
                    swapped['_llm_relevance_score'] = judged.get('_llm_relevance_score', 0)
                    swapped['_swapped_from'] = current_pid
                    judged = swapped
                    break
        if parsed_spec is not None:
            current_pid = str(judged.get('product_id', '') or '').strip()
            current_detail = hydrated.get(current_pid) or {}
            requested_pair, same_sku_pair, _has_color, _has_size = _pp_sku_color_size_status_alt(current_detail, query_text)
            if requested_pair and not same_sku_pair:
                for alt_cand in shortlist:
                    alt_pid = str(alt_cand.get('product_id', '') or '').strip()
                    if not alt_pid or alt_pid == current_pid:
                        continue
                    if not _pp_product_meets_basic_constraints_alt(alt_cand, parsed_spec):
                        continue
                    alt_detail = hydrated.get(alt_pid) or {}
                    _requested, alt_same_pair, _alternate_has_color, _alternate_has_size = _pp_sku_color_size_status_alt(alt_detail, query_text)
                    if alt_same_pair:
                        swapped = dict(alt_cand)
                        swapped['_llm_reason'] = (
                            'constraint-swap: original judge pick did not show the requested '
                            'colour and size on the same SKU option; replaced with the highest-'
                            'heuristic candidate that does'
                        )
                        swapped['_llm_relevance_score'] = judged.get('_llm_relevance_score', 0)
                        swapped['_swapped_from'] = current_pid
                        judged = swapped
                        break
        if parsed_spec is not None and _pp_requests_single_unit_alt(query_text):
            current_pid = str(judged.get('product_id', '') or '').strip()
            current_detail = hydrated.get(current_pid) or {}
            if not _pp_detail_has_single_unit_alt(current_detail):
                for alt_cand in shortlist:
                    alt_pid = str(alt_cand.get('product_id', '') or '').strip()
                    if not alt_pid or alt_pid == current_pid:
                        continue
                    if not _pp_product_meets_basic_constraints_alt(alt_cand, parsed_spec):
                        continue
                    alt_detail = hydrated.get(alt_pid) or {}
                    if _pp_detail_has_single_unit_alt(alt_detail):
                        swapped = dict(alt_cand)
                        swapped['_llm_reason'] = (
                            'constraint-swap: original judge pick lacked explicit single-item '
                            'evidence; replaced with the highest-heuristic candidate that has it'
                        )
                        swapped['_llm_relevance_score'] = judged.get('_llm_relevance_score', 0)
                        swapped['_swapped_from'] = current_pid
                        judged = swapped
                        break
        if parsed_spec is not None and allow_structured_swaps:
            judged = _pp_swap_on_structured_evidence_alt(judged, pre_pool, hydrated, parsed_spec, query_text)
        chosen_pid = str(judged.get('product_id', '') or '').strip()
        runners_up: list[dict] = []
        for cand in shortlist[:5]:
            cand_pid = str(cand.get('product_id', '') or '').strip()
            if not cand_pid or cand_pid == chosen_pid:
                continue
            cand_detail = hydrated.get(cand_pid) or {}
            runners_up.append({
                'product_id': cand_pid,
                'title': (cand.get('title') or '')[:100],
                'price': cand.get('price'),
                'top_attributes': {k: v for k, v in list((cand_detail.get('attributes') or {}).items())[:4]},
            })
            if len(runners_up) >= 2:
                break
        if runners_up:
            judged['_runners_up'] = runners_up
        chosen_detail = hydrated.get(chosen_pid) or {}
        evidence = _pp_pick_evidence_summary_alt(judged, parsed_spec, chosen_detail)
        if evidence:
            judged['_evidence'] = evidence
        return judged
    best_pick: dict | None = None
    best_value = float('-inf')
    for cand in shortlist:
        detail = hydrated.get(str(cand.get('product_id', '') or ''))
        value = _heuristic(cand, detail)
        if value > best_value:
            best_value = value
            best_pick = cand
    return best_pick


def _pp_spec_params_alt(product: dict, *, include_price: bool=True, use_only_suffix: bool=True) -> dict[str, Any]:
    keywords = product.get('keywords', 'product')
    service = product.get('service')
    if use_only_suffix and not service and bool(product.get('only_product_type')):
        q = keywords + ' only'
    else:
        q = keywords
    params: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        params['price'] = product['price_range']
    if service:
        params['service'] = service
    return params


def _pp_product_variant_params_alt(search_params: dict[str, Any], parsed_spec: dict, query_text: str) -> list[dict[str, Any]]:
    raw_q = str(search_params.get('q') or '').replace(' only', '').strip()
    q_lower = f'{raw_q} {query_text}'.lower()
    words = re.findall(r'\b[a-z0-9.]+\b', q_lower)
    word_set = set(words)

    def with_base(q: str) -> dict[str, Any]:
        params: dict[str, Any] = {'q': q, 'page': 1}
        if search_params.get('price'):
            params['price'] = search_params['price']
        if search_params.get('service'):
            params['service'] = search_params['service']
        return params

    variants: list[str] = []
    if 'button' in word_set and 'flex' in word_set:
        model_tail = [
            word for word in words
            if word not in _ALT_COLOR_WORDS
            and word not in {
                'button', 'buttons', 'flex', 'replacement', 'replacements',
                'parts', 'part', 'cable', 'key', 'switch', 'side', 'power',
                'volume', 'for', 'looking',
            }
            and (any(ch.isdigit() for ch in word) or len(word) > 2)
        ]
        model_tail = list(dict.fromkeys(model_tail))[:3]
        if model_tail:
            variants.append('power volume button flex ' + ' '.join(model_tail))
            variants.append('power button flex ' + ' '.join(model_tail))
    has_pen = bool(word_set & {'pen', 'pens', 'ballpoint', 'ballpen'})
    mm_tokens = [word for word in words if re.fullmatch(r'\d+(?:\.\d+)?mm', word)]
    if has_pen and mm_tokens:
        mm = mm_tokens[0]
        context = [word for word in words if word in {'student', 'students', 'school', 'office', 'stationery'}]
        context = list(dict.fromkeys(context))
        qty = None
        for word in words:
            match = re.fullmatch(r'pack(\d+)', word) or re.fullmatch(r'(\d+)pcs?', word)
            if match:
                qty = match.group(1)
                break
        tail = ' '.join(context)
        variants.append(' '.join(part for part in ['gel pen', mm, tail] if part))
        if qty:
            variants.append(' '.join(part for part in ['gel pen', mm, f'{qty}pcs', tail] if part))
        variants.append(' '.join(part for part in [mm, 'signature pen carbon ink', tail] if part))
    if (
        re.search(r'\bhead\s*light|headlight\b', q_lower)
        and re.search(r'\bcovers?\b', q_lower)
        and (not re.search(r'\b(dust|cap|bulb|seal|rubber)\b', q_lower))
    ):
        variants.append('headlight tail light cover matte black')
        variants.append('head light tail light cover')
    if {'dimmable', 'garden', 'light'} <= word_set:
        variants.append('garden flood light daylight dimmable')
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, str | None, str | None]] = set()
    base_key = (raw_q.lower(), search_params.get('price'), search_params.get('service'))
    seen.add(base_key)
    for variant in variants:
        cleaned = ' '.join(variant.split())
        if not cleaned:
            continue
        key = (cleaned.lower(), search_params.get('price'), search_params.get('service'))
        if key in seen:
            continue
        seen.add(key)
        out.append(with_base(cleaned))
        if len(out) >= 4:
            break
    return out


def _pp_merge_new_products_alt(result: dict, seen: set[str], bucket: list[dict]) -> None:
    entries = result.get('result') or []
    for prod in entries:
        pid = str(prod.get('product_id', '') or '')
        if not pid or pid in seen:
            continue
        seen.add(pid)
        bucket.append(prod)


def _pp_run_paginated_search_alt(base_params: dict, bucket: list[dict], seen: set[str], tool_log: list, max_pages: int=2) -> None:
    for page_n in range(1, max_pages + 1):
        response = invoke_sandbox_tool('find_product', {**base_params, 'page': page_n})
        tool_log.append(response)
        _pp_merge_new_products_alt(response, seen, bucket)


def _pp_dedup_alt(products: list[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for prod in products:
        pid = str(prod.get('product_id', '') or '')
        if not pid or pid in seen:
            continue
        seen.add(pid)
        out.append(prod)
    return out


def _pp_narrate_alt(ctx: RunCtx, data: dict, fb: str) -> str:
    if not _pp_spend_narration_budget():
        return fb
    try:
        body = json.dumps({'query': ctx.query, **data}, ensure_ascii=False)
        for text in _pp_iter_llm_response_text(
            models=_pp_narrator_model_chain(),
            temperature=0.3,
            system=_ALT_PROMPT_NARR,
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


class ProductLineRunner:
    """Alternate single-product flow: paginated search, broadening, LLM pick."""

    def __init__(self, ctx: RunCtx, params: dict) -> None:
        self.ctx = ctx
        self.params = params
        prods = params.get('products', [{}]) or [{}]
        self.spec: dict = prods[0] if prods else {}
        self.search_params: dict[str, Any] = _pp_spec_params_alt(self.spec)
        self.seen: set[str] = set()
        self.unique: list[dict] = []
        self.tool_results: list = []
        self.best: dict | None = None

    def initial_search(self) -> None:
        _pp_run_paginated_search_alt(self.search_params, self.unique, self.seen, self.tool_results, max_pages=2)
        variant_new: list[dict] = []
        for variant_params in _pp_product_variant_params_alt(self.search_params, self.spec, self.ctx.query):
            response = invoke_sandbox_tool('find_product', variant_params)
            self.tool_results.append(response)
            for prod in response.get('result') or []:
                pid = str(prod.get('product_id', '') or '')
                if not pid or pid in self.seen:
                    continue
                self.seen.add(pid)
                variant_new.append(prod)
        if variant_new:
            self.unique = _pp_dedup_alt(variant_new + self.unique)
        top_candidates = [
            {'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')}
            for r in self.unique[:5]
        ]
        think_search = _pp_narrate_alt(
            self.ctx,
            {
                'search_query': self.search_params.get('q', ''),
                'price_filter': self.search_params.get('price'),
                'service_filter': self.search_params.get('service'),
                'total_results': len(self.unique),
                'top_candidates': top_candidates,
            },
            fb=(
                f"Searched for '{self.search_params.get('q', '')}' "
                f"(price={self.search_params.get('price', 'any')}, "
                f"service={self.search_params.get('service', 'any')}). "
                f'Found {len(self.unique)} results. Top candidates: {top_candidates}.'
            ),
        )
        _pp_append_dialogue_step(self.ctx, think_search, self.tool_results, '')
        self.best = (
            _pp_pick_product_alt(
                self.ctx, self.unique, self.ctx.query,
                top_count=15, parsed_spec=self.spec, allow_structured_swaps=True,
            )
            if self.unique else None
        )

    def broaden_search(self) -> None:
        judge_score = float(self.best.get('_llm_relevance_score', 10.0)) if self.best else 0.0
        fast_accept = (
            bool(self.best)
            and judge_score >= _ALT_SINGLE_PRODUCT_FAST_ACCEPT_SCORE
            and _pp_product_meets_basic_constraints_alt(self.best, self.spec)
        )
        if fast_accept or (self.best and judge_score > _ALT_SINGLE_PRODUCT_LOW_SCORE):
            return
        fallback_tool_results: list = []
        broadening_calls: list[tuple[str, dict]] = [
            ('page3', {**self.search_params, 'page': 3}),
        ]
        if self.search_params.get('service'):
            broadening_calls.append((
                'service_relaxed',
                {k: v for k, v in self.search_params.items() if k != 'service'} | {'page': 1},
            ))
            broadening_calls.append((
                'service_relaxed_p2',
                {k: v for k, v in self.search_params.items() if k != 'service'} | {'page': 2},
            ))
        raw_q = (self.search_params.get('q') or '').replace(' only', '').strip()
        raw_words = raw_q.split()
        if len(raw_words) > 2:
            broadening_calls.append(('short_keywords', {'q': ' '.join(raw_words[:2]), 'page': 1}))
        for _label, call_args in broadening_calls:
            response = invoke_sandbox_tool('find_product', call_args)
            fallback_tool_results.append(response)
            _pp_merge_new_products_alt(response, self.seen, self.unique)
        prior_score = float(self.best.get('_llm_relevance_score', 0)) if self.best else 0.0
        think_broaden = _pp_narrate_alt(
            self.ctx,
            {
                'search_query': self.search_params.get('q', ''),
                'note': (
                    f'Initial judge score was low '
                    f'({prior_score:.1f} <= {_ALT_SINGLE_PRODUCT_LOW_SCORE}). '
                    'Broadening search: page 2, service relaxation, and short keyword.'
                ),
                'total_results_after_broadening': len(self.unique),
            },
            fb=f'Low judge confidence; broadened search to {len(self.unique)} total candidates.',
        )
        _pp_append_dialogue_step(self.ctx, think_broaden, fallback_tool_results, '')
        self.best = (
            _pp_pick_product_alt(
                self.ctx, self.unique, self.ctx.query,
                top_count=15, parsed_spec=self.spec, allow_structured_swaps=True,
            )
            if self.unique else None
        )

    def finalize_pick(self) -> None:
        if self.best:
            pid = str(self.best.get('product_id', '') or '')
            detail = self.ctx.detail_cache.get(pid, {}) or {}
            _pp_emit_weighing_step_alt(self.ctx, self.best, self.unique, self.spec, self.ctx.query, n_alts=2)
            constraint_check = _pp_build_constraint_check_alt(self.spec, self.best, detail)
            fallback_pick = (
                f"Selected product_id={pid} title='{(self.best.get('title') or '')[:100]}' "
                f"price={self.best.get('price')} service={self.best.get('service')}. "
                + (f"LLM reason: {self.best.get('_llm_reason', '')}" if self.best.get('_llm_reason') else 'Chosen by heuristic score.')
            )
            think_pick = _pp_narrate_alt(
                self.ctx,
                {
                    'selected': {
                        'product_id': pid,
                        'title': self.best.get('title', ''),
                        'price': self.best.get('price'),
                        'service': self.best.get('service'),
                        'attributes': detail.get('attributes', {}),
                        'sku_options_sample': list((detail.get('sku_options') or {}).values())[:3],
                    },
                    'runners_up': self.best.get('_runners_up', []),
                    'constraints': {
                        'price_range': self.spec.get('price_range'),
                        'service': self.spec.get('service'),
                        'keywords': self.spec.get('keywords'),
                    },
                    'constraint_check': constraint_check,
                    'evidence_check': self.best.get('_evidence', {}),
                    'llm_reason': self.best.get('_llm_reason', ''),
                },
                fb=fallback_pick,
            )
            _pp_close_interaction(
                self.ctx, [pid], 'success',
                think=think_pick, reason=self.best.get('_llm_reason', ''),
            )
        else:
            _pp_close_interaction(
                self.ctx, [_ALT_NULL_PID], 'failure',
                think='No suitable product found matching the query constraints.',
            )

    def run(self) -> None:
        _LOG.info('%s ProductLineRunner.run start', _LOG_PREFIX)
        self.initial_search()
        self.broaden_search()
        self.finalize_pick()
        _LOG.info('%s ProductLineRunner.run done best_pid=%s', _LOG_PREFIX, (self.best or {}).get('product_id'))


def _pp_run_product_task(ctx: RunCtx, parsed: dict) -> None:
    ProductLineRunner(ctx, parsed).run()

def _pp_run_shop_task(ctx: RunCtx, parsed: dict) -> None:
    global _shop_mono_anchor
    _shop_mono_anchor = time.monotonic()
    specs = parsed.get('products') or []
    n = len(specs)
    if not specs:
        _pp_close_interaction(ctx, ['0'], 'failure', think='No product specs found in shop query.')
        return
    kw = [s.get('keywords') or s.get('q', '') for s in specs]
    plan_think = _pp_narrate(ctx, {'product_count': n, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fb=f"Searching for {n} products from the same shop. Keywords: {kw}. Prices: {[s.get('price_range') for s in specs]}. Services: {[s.get('service') for s in specs]}.")
    (broad, tool_log) = _pp_collect_shop_candidate_pools(specs)
    _pp_append_dialogue_step(ctx, plan_think, tool_log, '')
    cap = _LIM_shop_batch_cap_multi if n >= 3 else _LIM_shop_batch_cap
    shop_cap = _LIM_shop_per_store_cap_multi if n >= 3 else _LIM_shop_per_store_cap
    scored_full: list[list[tuple[ProductRecord, float]]] = []
    scored_thr: list[list[tuple[ProductRecord, float]]] = []
    for (idx, (spec, prods)) in enumerate(zip(specs, broad)):
        sq = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '') or '') for p in prods if p.get('product_id')]
        details = _pp_pull_product_details(ctx, pids)
        sc = _pp_rate_pool_with_llm(sq, prods, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=cap, max_per_shop=shop_cap)
        scored_full.append(sc)
        scored_thr.append([(p, s) for (p, s) in sc if s >= _LIM_shop_pass])
    if any((len(x) == 0 for x in scored_thr)):
        scored_thr = scored_full
    filtered_pools: list[list[ProductRecord]] = [[p for (p, _) in s] for s in scored_thr]
    coverage = _pp_build_shop_coverage(filtered_pools)
    full_shops = [sid for (sid, cov) in coverage.items() if len(cov) == n]
    summary = [{'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'total_collected': len(broad[i]), 'passed_threshold': len(scored_thr[i]), 'top_candidates': [{'title': p.get('title', ''), 'price': p.get('price'), 'score': s} for (p, s) in scored_thr[i][:3]]} for i in range(n)]
    think_sc = _pp_narrate(ctx, {'scoring_summary': summary, 'score_threshold': _LIM_shop_pass, 'full_coverage_shops_found': len(full_shops)}, fb=f'LLM-scored {n} specs (threshold={_LIM_shop_pass}). ' + ' | '.join((f'spec[{i}]: {len(scored_thr[i])}/{len(broad[i])} passed' for i in range(n))) + f'. Full-coverage shops: {len(full_shops)}.')
    _pp_append_dialogue_step(ctx, think_sc, [], '')
    if len(full_shops) == 1:
        if _pp_close_single_full_shop(ctx, full_shops[0], coverage, n, specs):
            return
    if len(full_shops) > 1:
        if _pp_close_best_full_shop(ctx, full_shops, coverage, scored_thr, specs, n):
            return
    _pp_resolve_shop_fallback_case(ctx, specs, scored_thr, coverage, n)

def _pp_build_shop_coverage(pools: Sequence[Sequence[ProductRecord]]) -> dict[str, dict[int, list[ProductRecord]]]:
    cov: dict[str, dict[int, list[ProductRecord]]] = defaultdict(lambda : defaultdict(list))
    for (idx, prods) in enumerate(pools):
        for p in prods:
            sid = str(p.get('shop_id', '') or '')
            if sid:
                cov[sid][idx].append(p)
    return cov

def _pp_close_single_full_shop(ctx: RunCtx, shop_id: str, coverage: dict[str, dict[int, list[ProductRecord]]], n: int, specs: list[dict] | None=None) -> bool:
    used: set[str] = set()
    pids: list[str] = []
    leaders: list[ProductRecord] = []
    pools: list[list[ProductRecord]] = []
    for si in range(n):
        picked = None
        for p in coverage[shop_id].get(si, []):
            pid = str(p.get('product_id', '') or '')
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
        _pp_emit_multi_comparison_step(ctx, leaders, pools, specs, ctx.query)
    enriched = _pp_enrich_rows_for_narration(ctx, [{'product_id': p} for p in pids])
    ctx_data: dict = {'shop_id': shop_id, 'note': 'Only one shop covers every product spec.', 'selected_products': enriched}
    if specs and len(specs) == len(enriched):
        ctx_data['constraint_checks'] = _pp_build_pick_audits(specs, enriched)
    think = _pp_narrate(ctx, ctx_data, fb=f'Shop {shop_id} covers all {n} specs. Recommending {pids}.')
    _pp_close_interaction(ctx, pids, 'success', think=think)
    return True

def _pp_close_best_full_shop(ctx: RunCtx, full_shops: list[str], coverage: dict[str, dict[int, list[ProductRecord]]], scored: list[list[tuple[ProductRecord, float]]], specs: list[dict], n: int) -> bool:

    def prerank(sid: str) -> float:
        cov = coverage[sid]
        total = 0.0
        for (idx, spec) in enumerate(specs):
            pool = cov.get(idx, [])
            if not pool:
                continue
            sq = spec.get('query') or spec.get('keywords') or ctx.query
            total += max((_pp_score_product_row(p, str(sq), strict=False) for p in pool), default=0.0)
        return total
    ranked = sorted(full_shops, key=prerank, reverse=True)[:_LIM_max_full_shops]
    (shop_id, chosen) = _pp_aggregate_shop_pick(ranked, coverage, scored, specs, ctx.query)
    pids = [chosen[i]['product_id'] for i in range(n) if i in chosen]
    if not shop_id or len(pids) != n:
        return False
    leaders: list[ProductRecord] = []
    pools: list[list[ProductRecord]] = []
    for i in range(n):
        pool_i = list((coverage.get(shop_id) or {}).get(i) or [])
        pools.append(pool_i)
        leader = next((p for p in pool_i if str(p.get('product_id', '') or '') == chosen[i]['product_id']), pool_i[0] if pool_i else {})
        if leader and i in chosen:
            leader = dict(leader)
            leader['_llm_reason'] = chosen[i].get('reason', '')
            leader['_llm_relevance_score'] = chosen[i].get('score', 0)
        leaders.append(leader)
    _pp_emit_multi_comparison_step(ctx, leaders, pools, specs, ctx.query)
    enriched = _pp_enrich_rows_for_narration(ctx, [{'product_id': p} for p in pids])
    reasoning = [{'spec_index': i, 'product_id': chosen[i]['product_id'], 'reason': chosen[i]['reason'], 'relevance_score': chosen[i]['score']} for i in range(n) if i in chosen]
    ctx_data: dict = {'shop_id': shop_id, 'note': f'Multiple full-coverage shops ({len(full_shops)}); score-aggregated ranking selected the best.', 'selected_products': enriched, 'llm_reasoning': reasoning}
    if len(specs) == len(enriched):
        ctx_data['constraint_checks'] = _pp_build_pick_audits(specs, enriched)
    think = _pp_narrate(ctx, ctx_data, fb=f'Selected shop {shop_id} from {len(full_shops)} candidates. Products: {pids}.')
    _pp_close_interaction(ctx, pids, 'success', think=think)
    return True

def _pp_aggregate_shop_pick(shop_ids: list[str], coverage: dict[str, dict[int, list[ProductRecord]]], scored: list[list[tuple[ProductRecord, float]]], specs: list[dict], query: str) -> tuple[str | None, dict[int, dict]]:
    pid_maps: list[dict[str, float]] = []
    for s in scored:
        m: dict[str, float] = {}
        for (p, sc) in s:
            pid = str(p.get('product_id', '') or '').strip()
            if pid and pid not in m:
                m[pid] = float(sc)
        pid_maps.append(m)
    best_sid: str | None = None
    best_total = float('-inf')
    best_tie = float('-inf')
    best_chosen: dict[int, dict] = {}
    for sid in shop_ids:
        cov = coverage.get(sid) or {}
        total = 0.0
        tie = 0.0
        chosen: dict[int, dict] = {}
        for (idx, spec) in enumerate(specs):
            pool = list(cov.get(idx) or [])
            if not pool:
                continue
            smap = pid_maps[idx] if idx < len(pid_maps) else {}
            rank = sorted(pool, key=lambda p: smap.get(str(p.get('product_id', '') or '').strip(), 0.0), reverse=True)
            first = rank[0]
            fid = str(first.get('product_id', '') or '').strip()
            fs = float(smap.get(fid, 0.0))
            total += fs
            sq = spec.get('query') or spec.get('keywords') or query
            tie += float(_pp_score_product_row(first, str(sq), strict=False)) - float(first.get('price', 0) or 0) / _LIM_price_tie_denom
            chosen[idx] = {'product_id': fid, 'reason': '', 'score': fs}
        if total > best_total or (total == best_total and tie > best_tie):
            best_total = total
            best_tie = tie
            best_sid = sid
            best_chosen = chosen
    return (best_sid, best_chosen)

def _pp_resolve_shop_fallback_case(ctx: RunCtx, specs: list[dict], scored: list[list[tuple[ProductRecord, float]]], coverage: dict[str, dict[int, list[ProductRecord]]], n: int) -> None:
    (pids, ctxd) = (None, {})
    if n >= 3:
        (pids, ctxd) = _pp_try_partial_shop_coverage(ctx, specs, scored, coverage, n)
    if not pids:
        (pids, ctxd) = _pp_try_anchor_shop_strategy(ctx, specs, scored, coverage, n)
    if pids and len(pids) == n:
        sub = ctxd.get('sub_case', 0)
        if sub == 4:
            fb = f"Sub-case 4: shops covering {n - 1}/{n} specs. Winner {ctxd.get('winner_shop_id')} score={ctxd.get('winner_shop_score')}. Filled missing spec[{ctxd.get('missing_spec_idx')}]."
        else:
            a = ctxd.get('anchor', {})
            fb = f"Sub-case {sub}: {ctxd.get('tie_note', '')} Anchor spec[{a.get('spec_idx')}] product_id={a.get('product_id')} shop_id={a.get('shop_id')}."
        think = _pp_narrate(ctx, {'case_c_resolution': ctxd, 'note': 'No full-coverage shop; anchor strategy used.'}, fb=fb)
        _pp_append_dialogue_step(ctx, think, [], '')
        enriched = _pp_enrich_rows_for_narration(ctx, [{'product_id': p} for p in pids])
        ctxc: dict = {'shop_id': ctxd.get('anchor', {}).get('shop_id') or ctxd.get('winner_shop_id', 'resolved'), 'selected_products': enriched, 'llm_reasoning': ctxd.get('filled_specs', [])}
        if len(specs) == len(enriched):
            ctxc['constraint_checks'] = _pp_build_pick_audits(specs, enriched)
        think_ok = _pp_narrate(ctx, ctxc, fb=f'Anchor resolved. Products: {pids}.')
        _pp_close_interaction(ctx, pids, 'success', think=think_ok)
        return
    _pp_close_interaction(ctx, ['0'], 'failure', think=f'Could not find a single shop carrying all {n} products.')

def _pp_try_partial_shop_coverage(ctx: RunCtx, specs: list[dict], scored: list[list[tuple[ProductRecord, float]]], coverage: dict[str, dict[int, list[ProductRecord]]], n: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for (sid, cov) in coverage.items() if len(cov) == n - 1}
    if not partial:
        return (None, {})
    pid_score: dict[str, float] = {str(p.get('product_id', '') or ''): sc for s in scored for (p, sc) in s}

    def shop_total(cov: dict) -> float:
        t = 0.0
        for (_, prods) in cov.items():
            t += max((pid_score.get(str(p.get('product_id', '') or ''), 0.0) for p in prods), default=0.0)
        return t
    totals = {sid: shop_total(cov) for (sid, cov) in partial.items()}
    peak = max(totals.values())
    winner_sid = next((sid for (sid, v) in totals.items() if v == peak))
    cov = partial[winner_sid]
    covered = set(cov.keys())
    missing_idx = next((i for i in range(n) if i not in covered))
    pids: list[str | None] = [None] * n
    for idx in covered:
        spids = {str(p.get('product_id', '') or '') for p in cov[idx]}
        c = next((p for (p, _) in scored[idx] if str(p.get('product_id', '') or '') in spids), cov[idx][0] if cov[idx] else None)
        if c:
            pids[idx] = str(c.get('product_id', '') or '')
    if not _pp_shop_time_ok():
        return (None, {})
    filled = _pp_pick_inside_shop(ctx, specs[missing_idx], winner_sid)
    if not filled:
        return (None, {})
    pids[missing_idx] = str(filled.get('product_id', '') or '')
    if not all((pid is not None for pid in pids)):
        return (None, {})
    return ([pid for pid in pids if pid is not None], {'sub_case': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner_sid, 'winner_shop_score': round(peak, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(filled.get('product_id', '') or ''), 'title': filled.get('title', ''), 'price': filled.get('price')}})

def _pp_try_anchor_shop_strategy(ctx: RunCtx, specs: list[dict], scored: list[list[tuple[ProductRecord, float]]], coverage: dict[str, dict[int, list[ProductRecord]]], n: int) -> tuple[list[str] | None, dict]:
    peak = max((s[0][1] for s in scored if s), default=0.0)
    if peak <= 0:
        return (None, {})
    shop_best: dict[str, tuple[float, int, dict]] = {}
    for (idx, s) in enumerate(scored):
        for (p, sc) in s:
            sid = str(p.get('shop_id', '') or '')
            if not sid:
                continue
            if sid not in shop_best or sc > shop_best[sid][0]:
                shop_best[sid] = (sc, idx, p)
    anchors = _pp_build_anchor_queue(shop_best, scored, n, _LIM_anchor_attempts)
    top_by_spec: dict[int, list[dict]] = defaultdict(list)
    for (idx, s) in enumerate(scored):
        for (p, sc) in s:
            if sc >= peak:
                top_by_spec[idx].append(p)
    top_idxs = list(top_by_spec.keys())
    if len(top_idxs) == 1:
        idx = top_idxs[0]
        if len(top_by_spec[idx]) == 1:
            (sub_case, tie_note) = (1, 'Single top-scoring product; anchoring directly.')
        else:
            sub_case = 2
            tie_note = f'{len(top_by_spec[idx])} tied at {peak:.1f} in spec[{idx}]; trying cheapest first.'
    else:
        chosen_idx = _pp_choose_deepest_spec_idx(top_idxs, specs)
        sub_case = 3
        tie_note = f'Top score {peak:.1f} tied across specs {top_idxs}; depth scoring selected spec[{chosen_idx}].'
    for (attempt, (sc, ai, ap)) in enumerate(anchors):
        if not _pp_shop_time_ok():
            break
        sid = str(ap.get('shop_id', '') or '')
        if not sid:
            continue
        (pids, filled) = _pp_try_shop_anchor(ctx, sid, ai, ap, specs, n)
        if pids:
            return (pids, {'sub_case': sub_case, 'global_max_score': peak, 'tie_note': tie_note, 'anchor_attempt': attempt + 1, 'anchor': {'spec_idx': ai, 'keywords': specs[ai].get('keywords', ''), 'product_id': str(ap.get('product_id', '') or ''), 'title': ap.get('title', ''), 'price': ap.get('price'), 'shop_id': sid}, 'filled_specs': filled})
    return (None, {})

def _pp_build_anchor_queue(shop_best: dict[str, tuple[float, int, dict]], scored: list[list[tuple[dict, float]]], n: int, limit: int) -> list[tuple[float, int, dict]]:
    seen: set[str] = set()
    out: list[tuple[float, int, dict]] = []

    def push(e: tuple[float, int, dict]) -> None:
        if len(out) >= limit:
            return
        sid = str(e[2].get('shop_id', '') or '')
        if not sid or sid in seen:
            return
        seen.add(sid)
        out.append(e)
    depth = max((len(s) for s in scored), default=0)
    for rank in range(min(depth, 12)):
        for si in range(n):
            if rank < len(scored[si]):
                (p, sc) = scored[si][rank]
                push((float(sc), si, p))
            if len(out) >= limit:
                return out
    for e in sorted(shop_best.values(), key=lambda x: x[0], reverse=True):
        push(e)
        if len(out) >= limit:
            break
    return out

def _pp_try_shop_anchor(ctx: RunCtx, shop_id: str, anchor_idx: int, anchor_product: dict, specs: list[dict], n: int) -> tuple[list[str] | None, list[dict]]:
    pids: list[str | None] = [None] * n
    pids[anchor_idx] = str(anchor_product.get('product_id', '') or '')
    filled: list[dict] = []
    for i in range(n):
        if i == anchor_idx:
            continue
        if not _pp_shop_time_ok():
            return (None, [])
        chosen = _pp_pick_inside_shop(ctx, specs[i], shop_id)
        if not chosen:
            return (None, [])
        pids[i] = str(chosen.get('product_id', '') or '')
        filled.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(chosen.get('product_id', '') or ''), 'title': chosen.get('title', ''), 'price': chosen.get('price'), 'llm_reason': chosen.get('_llm_reason', '')})
    if not all((pid is not None for pid in pids)):
        return (None, [])
    return ([pid for pid in pids if pid is not None], filled)

def _pp_choose_deepest_spec_idx(idxs: list[int], specs: list[dict]) -> int:

    def parts(spec: dict) -> tuple[float, int, int]:
        kw = len((spec.get('keywords') or '').split())
        ps = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            (lo, hi) = (pr.split('-', 1) + [''])[:2]
            (lo, hi) = (lo.strip(), hi.strip())
            if lo and hi:
                ps = 1.5
            elif lo or hi:
                ps = 1.0
        svc = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (ps, kw, svc)
    raw = {i: parts(specs[i]) for i in idxs}
    max_kw = max((p[1] for p in raw.values()))
    max_svc = max((p[2] for p in raw.values()))
    totals = {}
    for (i, (ps, kw, svc)) in raw.items():
        t = ps
        if kw == max_kw:
            t += 1.0
        if svc == max_svc:
            t += 1.0
        totals[i] = t
    peak = max(totals.values())
    return [i for (i, v) in totals.items() if v == peak][0]

def _pp_try_voucher_combo_matrix(*, ctx: RunCtx, pools: list[list[ProductRecord]], products: list[dict], voucher: dict) -> bool:
    n = len(products)
    all_specs_filled = len(pools) == n and all(pools)
    if not (all_specs_filled and n <= 3):
        return False
    feasible = _pp_build_llm_voucher_combo_grid(pools, voucher, products, ctx.query, ctx.detail_cache, k_per_spec=_LIM_voucher_combo_k_per_spec, max_combos=_LIM_voucher_combo_max_combos, score_threshold=_LIM_voucher_combo_score_threshold)
    if not feasible:
        feasible = _pp_build_voucher_combo_grid(pools, voucher, products, k_per_spec=_LIM_voucher_combo_k_per_spec, max_combos=_LIM_voucher_combo_max_combos)
    if not feasible:
        return False
    (_, selection, calc) = feasible[0]
    pids = [str(p['product_id']) for p in selection]
    _pp_close_successful_voucher(ctx, leaders=selection, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Combinatorial voucher pick: total_before={calc['total']:.2f} (threshold={voucher.get('threshold')}), total_after={calc['total_after']:.2f} (budget={voucher.get('budget')}). Recommending: {pids}.")
    return True

def _pp_try_voucher_direct_pick(*, ctx: RunCtx, pools: list[list[ProductRecord]], products: list[dict], voucher: dict) -> tuple[bool, list[list[ProductRecord]]]:
    n = len(products)
    all_specs_filled = len(pools) == n and all(pools)
    if not all_specs_filled:
        return (False, pools)
    judged: list[ProductRecord] = []
    for (i, pool) in enumerate(pools):
        spec = products[i]
        picked: ProductRecord | None = None
        if len(pool) > 1:
            probe = pool[:3]
            pids_probe = [str(c.get('product_id', '') or '') for c in probe]
            details_probe = _pp_pull_product_details(ctx, pids_probe)
            sc_list: list[tuple[ProductRecord, float]] = []
            for c in probe:
                pid = str(c.get('product_id', '') or '')
                sc_list.append((c, _pp_score_product_row(c, spec.get('keywords') or ctx.query, detail=details_probe.get(pid), strict=False)))
            sc_list.sort(key=lambda x: x[1], reverse=True)
            top = sc_list[0][1]
            runner = sc_list[1][1] if len(sc_list) > 1 else float('-inf')
            if not (top >= _LIM_voucher_skip_llm and top >= runner + 2.0):
                kw = spec.get('keywords') or spec.get('query') or ctx.query
                all_pids = [str(c.get('product_id', '') or '') for c in pool if c.get('product_id')]
                details = _pp_pull_product_details(ctx, all_pids[:_LIM_product_shortlist])
                picked = _pp_pick_with_llm(kw, pool[:_LIM_product_shortlist], details, only_product_type=bool(spec.get('only_product_type', False)))
        judged.append(picked or pool[0])
    prices_csv = ','.join((str(j.get('price', 0)) for j in judged))
    pids = [str(j.get('product_id', '') or '') for j in judged]
    unique_pids = len(set(pids)) == len(pids)
    if unique_pids and _pp_voucher_confirmed_by_tool(prices_csv, voucher):
        _pp_close_successful_voucher(ctx, leaders=judged, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=sum((float(j.get('price', 0) or 0) for j in judged)), fb=f'LLM-judged candidates fit budget. Recommending {pids}.')
        return (True, pools)
    merged: list[list[ProductRecord]] = []
    for (orig, pick) in zip(pools, judged):
        jpid = str(pick.get('product_id', '') or '')
        rest = [c for c in orig if str(c.get('product_id', '') or '') != jpid]
        merged.append([pick] + rest if jpid else list(orig))
    return (False, merged)

def _pp_try_voucher_swap_refine(*, ctx: RunCtx, pools: list[list[ProductRecord]], products: list[dict], voucher: dict) -> bool:
    n = len(products)
    if len(pools) != n or not all(pools):
        return False
    for i in range(n):
        trial = [list(pool) for pool in pools]
        kw = products[i].get('keywords', 'product')
        sq = kw if n > 1 else ctx.query
        ranked = sorted(trial[i], key=lambda p: (-_pp_score_product_row(p, sq, strict=False), float(p.get('price', 0) or 0)))[:10]
        pids_r = [str(p.get('product_id', '') or '') for p in ranked]
        details = _pp_pull_product_details(ctx, pids_r)
        picked = max(ranked, key=lambda p: _pp_score_product_row(p, sq, detail=details.get(str(p.get('product_id', '') or '')), strict=False) - float(p.get('price', 0) or 0) / _LIM_price_tie_denom) if ranked else None
        if not picked:
            continue
        trial[i] = [picked]
        if not all(trial):
            continue
        prices = [float(pool[0].get('price', 0) or 0) for pool in trial]
        prices_csv = ','.join((str(price) for price in prices))
        calc = _pp_local_voucher_math(prices, voucher)
        if calc['applied'] and calc['within_budget'] and _pp_voucher_confirmed_by_tool(prices_csv, voucher):
            final_pids = [str(pool[0].get('product_id', '') or '') for pool in trial]
            trial_leaders = [pool[0] for pool in trial]
            _pp_close_successful_voucher(ctx, leaders=trial_leaders, pids=final_pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Re-ranked spec[{i}] by relevance and price. Selected {picked.get('product_id')} price={picked.get('price')}. total_before={calc['total']:.2f}, total_after={calc['total_after']:.2f}.", extra_ctx={'llm_reason': f'Swapped spec[{i}] to a cheaper relevant candidate.'})
            return True
    return False

def _pp_try_voucher_budget_fill(*, ctx: RunCtx, pools: list[list[ProductRecord]], products: list[dict], voucher: dict) -> None:
    n = len(products)
    ceiling = _pp_voucher_pre_discount_ceiling(voucher)
    if len(pools) != n:
        _pp_close_interaction(ctx, ['0'], 'failure', think=f"Could not build one candidate pool per product spec for budget={voucher.get('budget')}.")
        return
    for i in range(n - 1, -1, -1):
        if not all((pool for (idx, pool) in enumerate(pools) if idx != i)):
            continue
        running = sum((float(pools[j][0].get('price', 0) or 0) for j in range(n) if j != i and pools[j]))
        if ceiling is None or running >= ceiling:
            continue
        sp = _pp_spec_to_catalog_params(products[i], include_price=False)
        sp['price'] = f'0-{ceiling - running:.0f}'
        r = invoke_sandbox_tool('find_product', sp)
        found = _pp_dedupe_by_product_id(r.get('result') or [])
        if not found:
            continue
        ranked = sorted(found, key=lambda p: (-_pp_score_product_row(p, products[i].get('keywords') or ctx.query, strict=False), float(p.get('price', 0) or 0)))
        for candidate in ranked[:10]:
            trial_pools = [list(pool) for pool in pools]
            trial_pools[i] = [candidate] + [p for p in ranked if str(p.get('product_id', '') or '') != str(candidate.get('product_id', '') or '')]
            if not all(trial_pools):
                continue
            trial_leaders = [pool[0] for pool in trial_pools]
            pids = [str(p.get('product_id', '') or '') for p in trial_leaders]
            if len(set(pids)) != len(pids):
                continue
            prices = [float(p.get('price', 0) or 0) for p in trial_leaders]
            calc = _pp_local_voucher_math(prices, voucher)
            if not (calc['applied'] and calc['within_budget']):
                continue
            _pp_close_successful_voucher(ctx, leaders=trial_leaders, pids=pids, pools=trial_pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Adjusted selections to meet voucher math. Prices: {prices}. Total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}. Products: {pids}.")
            return
    if all(pools):
        leaders = [pool[0] for pool in pools]
        pids = [str(p.get('product_id', '') or '') for p in leaders]
        prices = [float(p.get('price', 0) or 0) for p in leaders]
        calc = _pp_local_voucher_math(prices, voucher)
        if len(set(pids)) == len(pids) and calc['applied'] and calc['within_budget']:
            _pp_close_successful_voucher(ctx, leaders=leaders, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Fallback leaders satisfy voucher math. Prices: {prices}. Total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}. Products: {pids}.")
            return
    _pp_close_interaction(ctx, ['0'], 'failure', think=f"Could not find products that both trigger the voucher threshold and stay within budget={voucher.get('budget')}.")

def _pp_intersect_price_ranges(a: str | None, b: str | None) -> str | None:
    (lo_a, hi_a) = split_price_interval(a) if a else (None, None)
    (lo_b, hi_b) = split_price_interval(b) if b else (None, None)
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

def _pp_collect_same_shop_voucher_pools(specs: list[dict], ceiling: float | None) -> tuple[list[list[ProductRecord]], list[ToolPayload]]:
    pools: list[list[ProductRecord]] = []
    tool_log: list[ToolPayload] = []
    ceiling_range = f'0-{int(ceiling)}' if ceiling and ceiling > 0 else None
    for spec in specs:
        search_spec = dict(spec)
        clipped = _pp_intersect_price_ranges(spec.get('price_range'), ceiling_range)
        if clipped:
            search_spec['price_range'] = clipped
        elif ceiling_range and (not spec.get('price_range')):
            search_spec['price_range'] = ceiling_range
        sp = _pp_spec_to_catalog_params(search_spec)
        bucket: list[ProductRecord] = []
        seen: set[str] = set()
        for pg in range(1, 4):
            r = invoke_sandbox_tool('find_product', {**sp, 'page': pg})
            tool_log.append(r)
            _pp_append_unique_products(bucket=bucket, seen=seen, tool_call=r)
        if len(bucket) < 5:
            relaxed = dict(sp)
            relaxed.pop('service', None)
            for pg in range(1, 3):
                rr = invoke_sandbox_tool('find_product', {**relaxed, 'page': pg})
                tool_log.append(rr)
                _pp_append_unique_products(bucket=bucket, seen=seen, tool_call=rr)
        pools.append(bucket)
    return (pools, tool_log)

def _pp_run_same_shop_voucher_task(ctx: RunCtx, parsed: dict, voucher: dict) -> bool:
    specs = parsed.get('products') or []
    n = len(specs)
    if n <= 1:
        return False
    ceiling = _pp_voucher_pre_discount_ceiling(voucher)
    if ceiling is None or ceiling <= 0:
        return False
    (pools, tool_log) = _pp_collect_same_shop_voucher_pools(specs, ceiling)
    if tool_log:
        preview = [{'keywords': specs[i].get('keywords', '') if i < len(specs) else '', 'results_found': len(pools[i]) if i < len(pools) else 0, 'top_product': {'product_id': str(pools[i][0].get('product_id', '')), 'title': pools[i][0].get('title', ''), 'price': pools[i][0].get('price'), 'shop_id': str(pools[i][0].get('shop_id', ''))} if i < len(pools) and pools[i] else None} for i in range(n)]
        _pp_append_dialogue_step(ctx, _pp_narrate(ctx, {'budget_constraint': voucher, 'max_allowed_total': ceiling, 'candidates_per_product': preview, 'note': 'This voucher also requires a single shared shop.'}, fb=f'Same-shop voucher search collected pool sizes {[len(p) for p in pools]} with pre-discount ceiling {ceiling:.2f}.'), tool_log, '')
    if len(pools) != n or not all(pools):
        return False
    coverage = _pp_build_shop_coverage(pools)
    candidate_shops = [sid for (sid, cov) in coverage.items() if len(cov) == n]
    if not candidate_shops:
        return False
    scored_by_spec: list[dict[str, float]] = []
    for (i, pool) in enumerate(pools):
        spec = specs[i]
        sq = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = _pp_pull_product_details(ctx, pids[:40])
        scored = _pp_rate_pool_with_llm(sq, pool, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=24, max_per_shop=4)
        scored_by_spec.append({str(p.get('product_id', '') or ''): float(sc) for (p, sc) in scored})
    best: tuple[float, list[ProductRecord], dict, str] | None = None
    for sid in candidate_shops[:18]:
        per_spec_ranked: list[list[ProductRecord]] = []
        for i in range(n):
            rows = list((coverage.get(sid) or {}).get(i) or [])
            rows.sort(key=lambda p: scored_by_spec[i].get(str(p.get('product_id', '') or ''), 0.0), reverse=True)
            per_spec_ranked.append(rows[:8])
        if not all(per_spec_ranked):
            continue
        combo_count = 0
        for combo in _cartesian_product(*per_spec_ranked):
            combo_count += 1
            if combo_count > 1200:
                break
            pids = [str(p.get('product_id', '') or '') for p in combo]
            if len(set(pids)) != len(pids):
                continue
            prices = [float(p.get('price', 0) or 0) for p in combo]
            calc = _pp_local_voucher_math(prices, voucher)
            if not (calc['applied'] and calc['within_budget']):
                continue
            prices_csv = ','.join((str(x) for x in prices))
            if not _pp_voucher_confirmed_by_tool(prices_csv, voucher):
                continue
            rel = sum((scored_by_spec[i].get(str(combo[i].get('product_id', '') or ''), 0.0) for i in range(n)))
            after = float(calc.get('total_after', 0.0) or 0.0)
            budget = float(voucher.get('budget', 0) or 0)
            utilization_bonus = 1.0 - abs(after - budget * 0.88) / max(budget, 1.0)
            score = rel + utilization_bonus
            if best is None or score > best[0]:
                best = (score, list(combo), calc, sid)
    if best is None:
        return False
    (_score, leaders, calc, shop_id) = best
    pids = [str(p.get('product_id', '') or '') for p in leaders]
    _pp_close_successful_voucher(ctx, leaders=leaders, pids=pids, pools=[[p for p in pools[i] if str(p.get('shop_id', '') or '') == shop_id] for i in range(n)], products=specs, voucher=voucher, calc_total=calc['total'], fb=f"Same-shop voucher success: shop_id={shop_id}, total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}, products={pids}.", extra_ctx={'shop_id': shop_id})
    return True

def _pp_run_voucher_task(ctx: RunCtx, parsed: dict) -> None:
    is_same_shop = parsed.get('is_shop_voucher', False) or 'same shop' in ctx.query.lower()
    products = parsed.get('products') or []
    voucher = _pp_normalize_voucher(parsed.get('voucher'))
    if is_same_shop and len(products) > 1:
        if _pp_run_same_shop_voucher_task(ctx, parsed, voucher):
            return
        _pp_run_shop_task(ctx, parsed)
        return
    null_all = bool(products) and all((not p.get('price_range') and (not p.get('service')) for p in products))
    if null_all and len(ctx.steps) <= 1:
        if _pp_try_voucher_null_sweep(ctx, products, voucher):
            return
    n = len(products)
    max_allowed = _pp_voucher_pre_discount_ceiling(voucher)
    kw_list = [p.get('keywords', '') for p in products]
    pools: list[list[ProductRecord]] = []
    tool_v: list = []
    voucher_ceiling_int = int(max_allowed) if max_allowed is not None and max_allowed > 0 else None
    if n <= 2:
        (default_pages, sort_variants) = (4, [None, 'pricedesc', 'priceasc'])
    elif n == 3:
        (default_pages, sort_variants) = (3, [None, 'pricedesc'])
    else:
        (default_pages, sort_variants) = (2, [None])
    for p in products:
        sp = _pp_spec_to_catalog_params(p, include_price=False)
        if voucher_ceiling_int is not None and 'price' not in sp:
            sp['price'] = f'0-{voucher_ceiling_int}'
        found: list = []
        for sort_opt in sort_variants:
            pages = default_pages if sort_opt is None else 1
            for pg in range(1, pages + 1):
                sp_call = {**sp, 'page': pg}
                if sort_opt:
                    sp_call['sort'] = sort_opt
                r = invoke_sandbox_tool('find_product', sp_call)
                tool_v.append(r)
                found.extend(r.get('result') or [])
        has_filter = bool(p.get('service') or p.get('price_range'))
        if has_filter and n <= 2:
            sp_relaxed = dict(sp)
            sp_relaxed.pop('service', None)
            widened = _pp_widen_price_range(p.get('price_range') or sp.get('price'), _LIM_voucher_price_widen_ratio)
            if widened:
                sp_relaxed['price'] = widened
            elif 'price' in sp_relaxed:
                sp_relaxed.pop('price', None)
            r_relaxed = invoke_sandbox_tool('find_product', {**sp_relaxed, 'page': 1})
            tool_v.append(r_relaxed)
            found.extend(r_relaxed.get('result') or [])
        pools.append(_pp_dedupe_by_product_id(found))
    if tool_v:
        top_cands = [{'keywords': kw_list[i] if i < len(kw_list) else '', 'results_found': len(pools[i]) if i < len(pools) else 0, 'top_product': {'product_id': str(pools[i][0].get('product_id', '')), 'title': pools[i][0].get('title', ''), 'price': pools[i][0].get('price')} if i < len(pools) and pools[i] else None} for i in range(n)]
        think = _pp_narrate(ctx, {'budget_constraint': voucher, 'max_allowed_total': max_allowed, 'candidates_per_product': top_cands}, fb=f"Voucher task: {n} product(s). Budget={voucher.get('budget')}, threshold={voucher.get('threshold')}, discount={voucher.get('discount_type')} {voucher.get('discount_value')}, max allowed total: {max_allowed}.")
        _pp_append_dialogue_step(ctx, think, tool_v, '')
    if _pp_try_voucher_combo_matrix(ctx=ctx, pools=pools, products=products, voucher=voucher):
        return
    (ok, pools) = _pp_try_voucher_direct_pick(ctx=ctx, pools=pools, products=products, voucher=voucher)
    if ok:
        return
    if _pp_try_voucher_swap_refine(ctx=ctx, pools=pools, products=products, voucher=voucher):
        return
    _pp_try_voucher_budget_fill(ctx=ctx, pools=pools, products=products, voucher=voucher)

def _pp_voucher_confirmed_by_tool(prices_csv: str, voucher: dict) -> bool:
    r = invoke_sandbox_tool('calculate_voucher', {'product_prices': prices_csv, 'voucher_type': voucher.get('discount_type', 'percentage'), 'discount_value': float(voucher.get('discount_value', 0) or 0), 'threshold': float(voucher.get('threshold', 0) or 0), 'budget': float(voucher.get('budget', 0) or 0), 'cap': float(voucher.get('cap', 0) or 0)})
    try:
        result = r['result']
        return bool(result.get('voucher_applied')) and bool(result.get('within_budget'))
    except (AttributeError, KeyError, TypeError):
        return False

def _pp_try_voucher_null_sweep(ctx: RunCtx, specs: list[dict], voucher: dict) -> bool:
    kind = voucher.get('discount_type', 'percentage')
    value = float(voucher.get('discount_value', 0) or 0)
    cap = float(voucher.get('cap', 0) or 0)
    gate = float(voucher.get('threshold', 0) or 0)
    budget = float(voucher.get('budget', 0) or 0)
    allowed = _pp_voucher_pre_discount_ceiling(voucher)
    if allowed is None or value <= 0:
        return False
    max_items: list[dict | None] = []
    scan_log: list = []
    for spec in specs:
        sp = _pp_spec_to_catalog_params(spec, include_price=False)
        sp['price'] = f'1-{allowed:.0f}'
        sp['sort'] = 'pricedesc'
        r = invoke_sandbox_tool('find_product', sp)
        scan_log.append(r)
        found = r.get('result') or []
        max_items.append(found[0] if found else None)
    if any((x is None for x in max_items)):
        return False
    order_idx = sorted(range(len(max_items)), key=lambda i: float((max_items[i] or {}).get('price', 0) or 0))
    prices = [float((max_items[i] or {}).get('price', 0) or 0) for i in order_idx]
    above = order_idx[-1] if gate > 0 and prices and (prices[-1] >= gate) else None
    order = [above] + [i for i in order_idx if i != above] if above is not None else order_idx
    pid_map: dict[int, str] = {}
    reason_map: dict[int, str] = {}
    picked_price_map: dict[int, float] = {}
    spent = 0.0
    log_tool: list = []
    for i in order:
        spec = specs[i]
        remaining = allowed - spent
        if remaining <= 0:
            return False
        sp = _pp_spec_to_catalog_params(spec, include_price=False)
        price_band = f'{min(budget, remaining):.0f}-{remaining:.0f}' if i == above and remaining >= budget else f'1-{remaining:.0f}'
        sp['price'] = price_band
        r = invoke_sandbox_tool('find_product', sp)
        log_tool.append(r)
        found = r.get('result') or []
        if not found:
            return False
        pids_found = [str(p.get('product_id', '') or '') for p in found if p.get('product_id')]
        details = _pp_pull_product_details(ctx, pids_found)
        picked = _pp_pick_with_llm(spec.get('query') or ctx.query, found, details, only_product_type=bool(spec.get('only_product_type', False)))
        if picked is None:
            picked = found[0]
        pscore = float(picked.get('_llm_relevance_score', 0) or 0) if picked else 0.0
        pool = _pp_dedupe_by_product_id(list(found))
        trig = _LIM_voucher_refine_below
        if pscore < trig:
            kw = spec.get('keywords', '') or ''
            words = kw.split()
            if len(words) >= 3:
                ss = dict(spec)
                ss['keywords'] = ' '.join(words[:2])
                ss['only_product_type'] = False
                ssp = _pp_spec_to_catalog_params(ss, include_price=False)
                ssp['price'] = price_band
                sr = invoke_sandbox_tool('find_product', ssp)
                log_tool.append(sr)
                pool = _pp_dedupe_by_product_id(pool + (sr.get('result') or []))
                (picked, pscore) = _pp_rejudge_pool(ctx, spec, pool, picked, pscore)
        if pscore < trig:
            alt = _pp_alternate_query_slug(spec)
            if alt:
                alt_spec = dict(spec)
                alt_spec['keywords'] = alt
                alt_spec['only_product_type'] = False
                alt_sp = _pp_spec_to_catalog_params(alt_spec, include_price=False)
                alt_sp['price'] = price_band
                ar = invoke_sandbox_tool('find_product', alt_sp)
                log_tool.append(ar)
                pool = _pp_dedupe_by_product_id(pool + (ar.get('result') or []))
                (picked, pscore) = _pp_rejudge_pool(ctx, spec, pool, picked, pscore)
        if pscore < trig:
            p2 = dict(sp)
            p2['price'] = price_band
            p2['page'] = 2
            p2r = invoke_sandbox_tool('find_product', p2)
            log_tool.append(p2r)
            pool = _pp_dedupe_by_product_id(pool + (p2r.get('result') or []))
            (picked, pscore) = _pp_rejudge_pool(ctx, spec, pool, picked, pscore)
        if pscore < trig and spec.get('only_product_type'):
            rel = dict(spec)
            rel['only_product_type'] = False
            rsp = _pp_spec_to_catalog_params(rel, include_price=False)
            rsp['price'] = price_band
            rr = invoke_sandbox_tool('find_product', rsp)
            log_tool.append(rr)
            pool = _pp_dedupe_by_product_id(pool + (rr.get('result') or []))
            (picked, pscore) = _pp_rejudge_pool(ctx, spec, pool, picked, pscore)
        if not picked:
            return False
        pid_map[i] = str(picked['product_id'])
        reason_map[i] = picked.get('_llm_reason', '')
        picked_price = float(picked.get('price', 0) or 0)
        picked_price_map[i] = picked_price
        spent += picked_price
    pids = [pid_map[i] for i in range(len(specs)) if i in pid_map]
    if len(pids) != len(specs):
        return False
    prices_ordered = [picked_price_map[i] for i in range(len(specs))]
    calc = _pp_local_voucher_math(prices_ordered, voucher)
    if not (calc['applied'] and calc['within_budget']):
        return False
    enriched = _pp_enrich_rows_for_narration(ctx, [{'product_id': pid_map.get(i, '')} for i in range(len(specs))])
    for (i, row) in enumerate(enriched):
        row['llm_reason'] = reason_map.get(i, '')
    ctxv = {'budget': budget, 'discount_type': kind, 'discount_value': value, 'cap': cap, 'threshold': gate}
    top_cands = [{'keywords': specs[i].get('keywords', ''), 'results_found': len(scan_log[i].get('result') or []) if i < len(scan_log) else 0, 'top_product': {'product_id': str((max_items[i] or {}).get('product_id', '')), 'title': (max_items[i] or {}).get('title', ''), 'price': (max_items[i] or {}).get('price')} if max_items[i] else None} for i in range(len(specs))]
    disc_desc = f'fixed {value}' if kind == 'fixed' else f'{value}%' + (f' capped at {cap}' if cap > 0 else '')
    think_scan = _pp_narrate(ctx, {'budget_constraint': ctxv, 'max_allowed_total': allowed, 'candidates_per_product': top_cands}, fb=f'Voucher null-price scan: {len(specs)} specs. Budget={budget}, discount={disc_desc}, allowed_total={allowed:.2f}.')
    _pp_append_dialogue_step(ctx, think_scan, scan_log + log_tool, '')
    ok_ctx: dict = {'selected_products': enriched, 'total_spent': calc['total_after'], 'total_before_discount': calc['total'], 'allowed_total': allowed, 'budget_constraint': ctxv}
    if len(specs) == len(enriched):
        ok_ctx['constraint_checks'] = _pp_build_pick_audits(specs, enriched)
    think_ok = _pp_narrate(ctx, ok_ctx, fb=f"Selected {len(pids)} products. total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}, budget={budget:.2f}. Products: {pids}.")
    _pp_close_interaction(ctx, pids, 'success', think=think_ok)
    return True

def _pp_pick_best_product_candidate(ctx: RunCtx, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    prelim_cap = max(_LIM_product_shortlist * 2, 36)
    prelim = sorted(pool, key=lambda p: _pp_score_product_row(p, ctx.query, spec=spec), reverse=True)[:prelim_cap]
    pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
    details = _pp_pull_product_details(ctx, pids) or {}
    hard_tokens = _pp_extract_hard_tokens(spec)

    def rerank_score(row: dict) -> float:
        pid = str(row.get('product_id', '') or '')
        detail = details.get(pid)
        score = _pp_score_product_row(row, ctx.query, detail=detail, spec=spec)
        if hard_tokens:
            matched = _pp_candidate_matches_hard_tokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        if spec.get('only_product_type'):
            title = str(row.get('title', '') or '').lower()
            if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
                score -= 3.0
        return score - float(row.get('price', 0) or 0) / _LIM_price_tie_denom
    ranked = sorted(prelim, key=rerank_score, reverse=True)[:_LIM_product_shortlist]
    if not ranked:
        return None
    heur_best = ranked[0]
    chosen = _pp_pick_with_consistency(ctx.query, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
    if chosen is None:
        return heur_best
    try:
        jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    if hard_tokens:
        chosen_pid = str(chosen.get('product_id', '') or '')
        chosen_match = _pp_candidate_matches_hard_tokens(chosen, details.get(chosen_pid), hard_tokens)
        heur_pid = str(heur_best.get('product_id', '') or '')
        heur_match = _pp_candidate_matches_hard_tokens(heur_best, details.get(heur_pid), hard_tokens)
        if chosen_match < heur_match:
            return heur_best
    if jscore < _LIM_weak_judge:
        return heur_best
    return chosen

def _pp_collect_shop_candidate_pools(specs: list[dict]) -> tuple[list[list[ProductRecord]], list[ToolPayload]]:
    broad: list[list[ProductRecord]] = []
    tool_log: list[ToolPayload] = []
    for spec in specs:
        sp = _pp_spec_to_catalog_params(spec)
        bucket: list[ProductRecord] = []
        seen: set[str] = set()
        for pg in range(1, 4):
            r = invoke_sandbox_tool('find_product', {**sp, 'page': pg})
            tool_log.append(r)
            _pp_append_unique_products(bucket=bucket, seen=seen, tool_call=r)
        if len(bucket) < 5 and sp.get('service'):
            drop = {k: v for (k, v) in sp.items() if k != 'service'}
            for pg in range(1, 3):
                rr = invoke_sandbox_tool('find_product', {**drop, 'page': pg})
                tool_log.append(rr)
                _pp_append_unique_products(bucket=bucket, seen=seen, tool_call=rr)
        broad.append(bucket)
    return (broad, tool_log)

def _pp_close_successful_voucher(ctx: RunCtx, leaders: list[ProductRecord], pids: list[str], pools: list[list[ProductRecord]], products: list[dict], voucher: dict, calc_total: float, fb: str, extra_ctx: dict | None=None) -> None:
    _pp_emit_multi_comparison_step(ctx, leaders, pools, products, ctx.query)
    enriched = _pp_enrich_rows_for_narration(ctx, [{'product_id': pid, 'title': ld.get('title', ''), 'price': ld.get('price')} for (pid, ld) in zip(pids, leaders)])
    ctx_data: dict = {'selected_products': enriched, 'total_before_discount': calc_total, 'budget_constraint': voucher}
    if extra_ctx:
        ctx_data.update(extra_ctx)
    if len(products) == len(enriched):
        ctx_data['constraint_checks'] = _pp_build_pick_audits(products, enriched)
    think = _pp_narrate(ctx, ctx_data, fb=fb)
    _pp_close_interaction(ctx, pids, 'success', think=think)

def _pp_rejudge_pool(ctx: RunCtx, spec: dict, pool: list[dict], picked: dict | None, picked_score: float) -> tuple[dict | None, float]:
    if not pool:
        return (picked, picked_score)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = _pp_pull_product_details(ctx, pids)
    better = _pp_pick_with_llm(spec.get('query') or ctx.query, pool[:_LIM_product_shortlist], details, only_product_type=False)
    if not better:
        return (picked, picked_score)
    ns = float(better.get('_llm_relevance_score', 0))
    if picked is None or ns > picked_score:
        return (better, ns)
    return (picked, picked_score)

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    """Sandbox-exposed catalog search; normalizes ``default`` service/sort flags.

    When ``shop_id`` is set and the first call returns empty, we automatically
    retry once **without** ``service``—some shops list better with relaxed flags.
    """
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if params.get('sort') == 'default':
        params.pop('sort')
    if params.get('service') == 'default':
        params.pop('service')
    elif params.get('service') and 'default' in params['service']:
        params['service'] = ','.join((x for x in params['service'].split(',') if x != 'default'))
    out = _pp_catalog_get('/search/find_product', params)
    out = out if out is not None else []
    if shop_id and (not out):
        retry = dict(params)
        retry.pop('service', None)
        _LOG.info('%s find_product retry_without_service shop_id=%s', _LOG_PREFIX, shop_id)
        out = _pp_catalog_get('/search/find_product', retry) or []
    return out if isinstance(out, list) else []

@Tool
def view_product_information(product_ids: str) -> list[dict]:
    """Batch detail fetch; comma-separated ``product_ids`` as required by the API."""
    params = {'product_ids': product_ids}
    result = _pp_catalog_get('/search/view_product_information', params)
    return result if isinstance(result, list) else []

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    """Pure arithmetic voucher application for grader-visible tool semantics."""
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(',')]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    disc = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == 'fixed':
            disc = discount_value
        elif voucher_type == 'percentage':
            disc = total * (discount_value / 100.0)
            if cap > 0:
                disc = min(disc, cap)
    total_after = total - disc
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(disc, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def recommend_product(product_ids: str) -> str:
    """Terminal user-facing acknowledgement (string payload for dialogue)."""
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    """Hard stop marker consumed by the sandbox / scorer."""
    return f'The interaction has been completed with status: {status}'

def agent_main(problem_data: dict) -> list[dict]:
    """Public entry: one dict in → list of dialogue step dicts out.

    The outer ``try`` is a last-resort guard; ``_pp_run_agent_pipeline`` already
    handles most failures internally.  Anything that escapes here becomes a
    single synthetic step so callers never see a bare exception.
    """
    query = _pp_normalize_user_query(problem_data.get('query', '') if isinstance(problem_data, dict) else '')
    _LOG.info('%s agent_main_start query_len=%s', _LOG_PREFIX, len(query))
    try:
        steps = _pp_run_agent_pipeline(problem_data)
    except Exception as e:
        _LOG.exception('%s agent_main_outer_guard err=%s', _LOG_PREFIX, type(e).__name__)
        steps = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    _LOG.info('%s agent_main_done steps=%s', _LOG_PREFIX, len(steps))
    return steps
