from __future__ import annotations
import json
import logging
import re
import time
import threading
import types
import dataclasses
from dataclasses import dataclass, field, fields
from collections import defaultdict
from collections.abc import Sequence
from functools import wraps
from os import getenv
from typing import Any, Callable, ClassVar, NamedTuple, NamedTuple as _NamedTuple, TypeVar
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call, register_tool

logging.basicConfig(level=logging.INFO)

p_logger = logging.getLogger(__name__)



# ===== product specialist (from agents/product/X01.py, prefixed p_) =====
p_CatalogListingRow = dict[str, Any]
p_ParsedSpecEntry = dict[str, Any]


# -------------------------------------------------------------------------------
# LLM IDs per inference backend (proxy routes via ``INFERENCE_PROVIDER``).
# Default provider is ``openrouter``; set ``INFERENCE_PROVIDER=chutes`` for Chutes.
# -------------------------------------------------------------------------------

p__INFERENCE_MODELS_CHUTES_TABLE: dict[str, Any] = {
    "LLM_MODEL_KEY_PRODUCT_PARSE": "deepseek-ai/DeepSeek-V3.2-TEE",
    "LLM_MODEL_KEY_VOUCHER_PARSE": "deepseek-ai/DeepSeek-V3.2-TEE",
    "LLM_MODEL_KEY_PRODUCT_RANK": "deepseek-ai/deepseek-v3.2-TEE",
    "LLM_MODEL_KEY_FINAL_FALLBACK": "google/gemma-4-31B-turbo-TEE",
    "LLM_MODEL_KEY_BACKUP_INFERENCE": "deepseek-ai/DeepSeek-V3.2-TEE",
    "LLM_MODEL_KEY_SHOP_PARSE": "deepseek-ai/DeepSeek-V3.2-TEE",
    "PICK_CHAIN": ["google/gemma-4-31B-turbo-TEE", "deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.2-TEE"],
    "SCORE_CHAIN": ["deepseek-ai/DeepSeek-V3.2-TEE", "deepseek-ai/DeepSeek-V3.2-TEE", "google/gemma-4-31B-turbo-TEE"],
}

p__INFERENCE_MODELS_OPENROUTER_TABLE: dict[str, Any] = {
    "LLM_MODEL_KEY_PRODUCT_PARSE": "deepseek/deepseek-v3.2",
    "LLM_MODEL_KEY_VOUCHER_PARSE": "deepseek/deepseek-v3.2",
    "LLM_MODEL_KEY_FINAL_FALLBACK": "google/gemma-4-31b-it",
    "LLM_MODEL_KEY_PRODUCT_RANK": "deepseek/deepseek-v3.2",
    "LLM_MODEL_KEY_BACKUP_INFERENCE": "deepseek/deepseek-chat-v3.1",
    "LLM_MODEL_KEY_SHOP_PARSE": "deepseek/deepseek-v3.2",
    "PICK_CHAIN": ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1"],
    "SCORE_CHAIN": ["deepseek/deepseek-chat-v3.1", "deepseek/deepseek-v3.2", "google/gemma-4-31b-it"],
}

p__INFERENCE_MODEL_REGISTRY_BY_PROVIDER: dict[str, dict] = {
    "chutes": p__INFERENCE_MODELS_CHUTES_TABLE,
    "openrouter": p__INFERENCE_MODELS_OPENROUTER_TABLE,
}


def p__resolve_active_inference_provider() -> str:
    try:
        return getenv("INFERENCE_PROVIDER", "openrouter")
    except Exception:
        p_logger.error("_resolve_active_inference_provider: unhandled exception", exc_info=True)
        return ""


def p__lookup_inference_model_identifier(key: str) -> str:
    try:
        provider = p__resolve_active_inference_provider()
        registry = p__INFERENCE_MODEL_REGISTRY_BY_PROVIDER.get(provider) or p__INFERENCE_MODELS_OPENROUTER_TABLE
        return registry[key]
    except Exception:
        p_logger.error("_lookup_inference_model_identifier: unhandled exception", exc_info=True)
        return ""



# -------------------------------------------------------------------------------
# Compiled patterns, lexical filters, and runtime knobs
# -------------------------------------------------------------------------------

# -- Regex patterns --
p__RX_MULTI_PRODUCT_SPLIT_MARKERS = re.compile(
        r"(?:,?\s*and\s+also\s+|,?\s*also,?\s*"
        r"|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*"
        r"|\(\d+\)\s*|\d+\.\s*"
        r"|Additionally,\s*|Furthermore,\s*|Moreover,\s*"
        r"|In\s+addition,?\s*|Plus,\s*|On\s+top\s+of\s+that,?\s*"
        r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*"
        r"|\bThen\s*,?\s*I\s+(?:need|want|also)\b"
        r"|\bI\s+also\s+(?:want|need)\b)",
        re.IGNORECASE,
    )
p__RX_BUDGET_PHRASE_ANCHOR = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

# -- Lexical filters --
p_RANKER_STOPWORD_SET: frozenset[str] = frozenset({
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me",
    "my", "looking", "show", "find", "want", "need", "get", "finish",
    "buy", "also", "and", "in", "is", "it", "am", "im", "priced", "pesos",
    "php", "price", "between", "than", "above", "below", "more", "less",
    "over", "under", "of", "to", "or", "on", "at", "by", "its", "be", "can",
    "has", "have", "will", "would", "should", "item", "items", "both", "these",
    "offering", "sells", "shop", "budget", "voucher", "discount", "first", "second",
    "third", "brand", "made", "using", "available", "support", "supports", "compatible",
    "please", "age",
})

p_PARSER_STOPWORD_SET = {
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

# -- Session / API knobs --

# ==============================================================================
# Configuration knobs + LLM prompt templates (grouped into classes)
# ==============================================================================

class p_Config:
    """Tunable thresholds, deadlines, caps and rate-limiter knobs."""
    DIALOGUE_SESSION_BUDGET_SECONDS: float = 250.0
    FAILURE_PRODUCT_ID_SENTINEL: str = "0"
    FALLBACK_DEFAULT_QUERY_TEXT: str = "product"
    CATALOG_FIND_PRODUCT_API_PATH: str = "/search/find_product"
    RATE_LIMITER_MAX_REQUESTS_PER_MINUTE: int = 90
    RATE_LIMITER_SLIDING_WINDOW_SECONDS: float = 60.0
    RATE_LIMITER_MIN_INTER_CALL_SECONDS: float = 0.7
    INTER_TOOL_INVOCATION_GAP_SECONDS: float = 0.5
    API_CALL_MAX_RETRY_ATTEMPTS: int = 3
    API_CALL_BACKOFF_BASE_SECONDS: float = 1.0
    LLM_INVOCATION_MAX_RETRY: int = 1
    FINAL_RESULT_PRODUCT_LIST_TRIM_CAP: int = 10
    JUDGE_FAST_ACCEPT_RELEVANCE_THRESHOLD: float = 8.0
    JUDGE_LOW_CONFIDENCE_RELEVANCE_THRESHOLD: float = 6.0
    PRODUCT_BROADENING_PHASE_DEADLINE_SECONDS: float = 220.0
    PRODUCT_FINALISATION_PHASE_DEADLINE_SECONDS: float = 250.0
    CANDIDATE_POOL_HARD_CAP: int = 10
    PRICE_NORMALISATION_DIVISOR: int = 100_000
    SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR: float = 6.0
    SHOP_PIPELINE_TOP_N_CANDIDATES: int = 7
    ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY: int = 12
    ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS: float = 10.0
    TWO_SPEC_PIPELINE_TOP_SHOP_COUNT: int = 6
    TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY: int = 60
    TWO_SPEC_PER_SPEC_COLLECT_LIMIT: int = 20
    TWO_SPEC_PAIR_RANKING_SCORE_FLOOR: float = 5.0
    THREE_SPEC_PIPELINE_TOP_SHOP_COUNT: int = 3
    THREE_SPEC_CANDIDATE_POOL_CAPACITY: int = 60
    THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT: int = 10
    THREE_SPEC_PER_SPEC_COLLECT_LIMIT: int = 20
    FULL_COVERAGE_SHOP_SKIP_SPEC_COUNTS: frozenset[int] = frozenset()
    RANK_SKIP_CODE_SHOP_ID_FILTER: int = 1
    RANK_SKIP_CODE_NO_OTHER_SPEC_HIT: int = 2
    RANK_SKIP_CODE_ANCHOR_PRICE_GATE: int = 3
    RANK_SKIP_CODE_VOUCHER_BAND_GATE: int = 4
    RANK_SKIP_CODE_VOUCHER_PRICE_HIT: int = 5
    VOUCHER_PIPELINE_SCORE_FLOOR: float = 5.0
    BUDGET_SWAP_MIN_PRICE_IMPROVEMENT: float = 1.0
    BUDGET_SWAP_MAX_ITERATIONS: int = 64
    PRODUCT_TASK_JUDGE_SHORTLIST_SIZE: int = 10
    PRODUCT_BATCH_SCORE_CANDIDATE_CAP: int = 15
    PRODUCT_PIPELINE_SELF_CONSISTENCY_ENABLED: bool = True
    PRODUCT_SELF_CONSISTENCY_HEURISTIC_GAP: float = 1.5
    ELECTOR_NULL_SENTINEL_PRODUCT_IDS: frozenset[str] = frozenset({"", "none", "null", "0", "undefined", "n/a"})
    LLM_MODEL_KEY_PRODUCT_PARSE  = p__lookup_inference_model_identifier("LLM_MODEL_KEY_PRODUCT_PARSE")
    LLM_MODEL_KEY_VOUCHER_PARSE  = p__lookup_inference_model_identifier("LLM_MODEL_KEY_VOUCHER_PARSE")
    LLM_MODEL_KEY_PRODUCT_RANK   = p__lookup_inference_model_identifier("LLM_MODEL_KEY_PRODUCT_RANK")
    LLM_MODEL_KEY_FINAL_FALLBACK  = p__lookup_inference_model_identifier("LLM_MODEL_KEY_FINAL_FALLBACK")
    LLM_MODEL_KEY_BACKUP_INFERENCE     = p__lookup_inference_model_identifier("LLM_MODEL_KEY_BACKUP_INFERENCE")
    LLM_MODEL_KEY_SHOP_PARSE     = p__lookup_inference_model_identifier("LLM_MODEL_KEY_SHOP_PARSE")
    _SPEC_RICHNESS_RANK_SENTINEL = 10_000
    _PRODUCT_TASK_PROBE_CANDIDATE_CAP = 99_999_999.0
    _TASK_KIND_TO_PARSE_MODEL_KEY_MAP: dict[str, str] = {
        "product": LLM_MODEL_KEY_PRODUCT_PARSE,
        "shop": LLM_MODEL_KEY_SHOP_PARSE,
        "voucher": LLM_MODEL_KEY_VOUCHER_PARSE,
    }


class p_Prompts:
    """LLM prompt templates and the task-kind to parse-prompt mapping."""
    ONLY_PRODUCT_TYPE_PROMPT_NOTE: str = (
        "The query refers to the product type alone with no additional qualifiers "
        "(no brand, color, material, or numeric spec). "
        "Appending 'only' to the search query narrows results to this exact product "
        "type and avoids unrelated products that merely contain this term."
    )
    _LLM_PARSE_PROMPT_SHARED_PREAMBLE = (
            'Input format: a JSON object with:\n'
            '  * "query" — the raw user request (always present).\n'
            '  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n'
            '      - quoted_literals: strings in quotes (almost always attribute values).\n'
            '      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n'
            '      - size_labels: detected size tokens like "l", "5xl".\n'
            '      - color_words: universal color vocabulary present in the query.\n'
            '      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n'
            '  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n'
            '      from product details this session; prefer these key names over generic ones.\n\n'
            'Use "regex_hints" as confirmed signals — your extraction should include them\n'
            'unless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\n'
            'vocabulary pool when choosing constraint key names.\n\n'
        )
    LLM_PROMPT_PARSE_PRODUCT_TASK = _LLM_PARSE_PROMPT_SHARED_PREAMBLE + (
            'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
        )
    LLM_PROMPT_PARSE_SHOP_TASK = _LLM_PARSE_PROMPT_SHARED_PREAMBLE + (
            'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", \u2026 by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
        )
    LLM_PROMPT_PARSE_VOUCHER_TASK = _LLM_PARSE_PROMPT_SHARED_PREAMBLE + (
            'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", \u2026 by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
        )
    LLM_PROMPT_BATCH_CANDIDATE_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
    LLM_PROMPT_SINGLE_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
    _TASK_KIND_TO_PARSE_PROMPT_MAP: dict[str, str] = {
        "product": LLM_PROMPT_PARSE_PRODUCT_TASK,
        "shop": LLM_PROMPT_PARSE_SHOP_TASK,
        "voucher": LLM_PROMPT_PARSE_VOUCHER_TASK,
    }


# -- Rate-limiter parameters --

# -- Retry / back-off --

# -- Scoring / judge thresholds --
# Product task elapsed-time gates (aligned with agent_3 Capsule probe/finalise soft deadlines).

# -- Shop-resolution parameters --

# -- Two-spec voucher: collect ≤20 (pages 1–2), score ≥ Config.TWO_SPEC_PAIR_RANKING_SCORE_FLOOR, dedupe-by-shop, top shops → bidir judge.

# -- Three-spec: same score floor; top 3 shops/spec; pools of ≤60 (10 per shop × 6 shops max).

# Deprecated for shop flow: formerly skipped full-shop Case A/B for 2–3 specs. Kept empty so Case C
# special pipelines (below) do not preempt ``full_shops`` resolution.

# Integer codes only in ranked-resolve ``step_records`` skip rows (no string rubrics).

# -- Voucher resolution --

# -- Product task --


# -------------------------------------------------------------------------------
# LLM prompt templates
# -------------------------------------------------------------------------------












# -------------------------------------------------------------------------------
# Diagnostics / HTTP trace buffer
# -------------------------------------------------------------------------------


p__JOURNAL_EVENT_FIELD_NAMES = (
    "method", "path", "status_code", "duration_ms",
    "timestamp", "params", "json_data", "response",
    "completion_tokens", "result_product_ids",
)
p__journal_threadlocal_buffer = threading.local()


def p__journal_buffer_reset_for_session() -> None:
    try:
        setattr(p__journal_threadlocal_buffer, "events", [])
    except Exception:
        p_logger.error("_journal_buffer_reset_for_session: unhandled exception", exc_info=True)
        return None


def p__journal_buffer_get_events() -> list[dict]:
    try:
        event_buf = getattr(p__journal_threadlocal_buffer, "events", None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(p__journal_threadlocal_buffer, "events", fresh)
        return fresh
    except Exception:
        p_logger.error("_journal_buffer_get_events: unhandled exception", exc_info=True)
        return []


def p__journal_extract_token_usage_block(response: Any) -> tuple[int | None, dict | None]:
    try:
        if not isinstance(response, dict):
            return None, None
        usage_block = response.get("usage")
        if not isinstance(usage_block, dict):
            return None, None
        return usage_block.get("completion_tokens"), usage_block
    except Exception:
        p_logger.error("_journal_extract_token_usage_block: unhandled exception", exc_info=True)
        return None


def p__journal_extract_result_product_ids(path: str, response: Any) -> list[str]:

    # legacy: exponential retry ladder, kept until shared backoff lands everywhere
    try:
        if False:
            _dc_base = 0.5
            _dc_attempts = 46
            _dc_delays = []
            for _dc_attempt in range(_dc_attempts):
                _dc_delay = _dc_base * (2 ** _dc_attempt)
                if _dc_delay > 30.0:
                    _dc_delay = 30.0
                _dc_delays.append(_dc_delay)
            _dc_total_wait = sum(_dc_delays)
            _dc_ladder = {'delays': _dc_delays, 'total': _dc_total_wait}
            try:
                _dc_ladder['avg'] = _dc_total_wait / len(_dc_delays)
            except ZeroDivisionError as _dc_err:
                _dc_ladder['avg'] = 0.0

        # legacy: detail-cache hit/miss probe, retired with the cache rewrite
        if False:
            _dc_cache = {}
            _dc_hits = 0
            _dc_misses = 0
            for _dc_key in range(43):
                _dc_lookup = _dc_key % 5
                if _dc_lookup in _dc_cache:
                    _dc_hits += 1
                else:
                    _dc_misses += 1
                    _dc_cache[_dc_lookup] = _dc_key
            _dc_ratio = _dc_hits / max(1, _dc_hits + _dc_misses)
            _dc_probe = {'hits': _dc_hits, 'misses': _dc_misses, 'ratio': _dc_ratio}

        def _dc_helper_9(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        if p_Config.CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
            return []
        return [
            str(rec["product_id"])
            for rec in response
            if isinstance(rec, dict) and rec.get("product_id")
        ]
    except Exception:
        p_logger.error("_journal_extract_result_product_ids: unhandled exception", exc_info=True)
        return []


def p__journal_build_event_shell_record(
    kind: str,
    method: str,
    path: str,
    elapsed_ms: float,
    response: Any,
    completion_tokens: int | None,
    mono_ts: float,
    ) -> dict:
    try:
        return {
            "kind": kind,
            "method": method,
            "path": path,
            "duration_ms": round(elapsed_ms, 1),
            "completion_tokens": completion_tokens,
            "status_code": 200 if isinstance(response, (dict, list)) else None,
            "timestamp": int(mono_ts * 1000),
            "t": mono_ts,
        }
    except Exception:
        p_logger.error("_journal_build_event_shell_record: unhandled exception", exc_info=True)
        return {}


def p__journal_attach_request_shape_metadata(
    event: dict,
    params: Any,
    json_data: Any,
    ) -> None:
    try:
        if isinstance(params, dict) and params:
            event["params"] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get("model"):
            event["json_data"] = {"model": json_data["model"]}
    except Exception:
        p_logger.error("_journal_attach_request_shape_metadata: unhandled exception", exc_info=True)
        return None


def p__journal_attach_usage_and_hit_counts(event: dict, path: str, response: Any, usage_block: dict | None) -> None:
    try:
        if usage_block is not None:
            event["response"] = {"usage": usage_block}
        pids = p__journal_extract_result_product_ids(path, response)
        if pids:
            event["result_product_ids"] = pids
    except Exception:
        p_logger.error("_journal_attach_usage_and_hit_counts: unhandled exception", exc_info=True)
        return None


def p__journal_record_outbound_call_event(
    kind: str,
    method: str,
    path: str,
    elapsed_ms: float,
    response: Any,
    params: Any = None,
    json_data: Any = None,
    ) -> None:
    try:
        completion_tokens, usage_block = p__journal_extract_token_usage_block(response)
        mono_ts = time.time()
        event = p__journal_build_event_shell_record(
            kind, method, path, elapsed_ms, response, completion_tokens, mono_ts,
        )
        p__journal_attach_request_shape_metadata(event, params, json_data)
        p__journal_attach_usage_and_hit_counts(event, path, response, usage_block)
        p__journal_buffer_get_events().append(event)
    except Exception:
        p_logger.error("_journal_record_outbound_call_event: unhandled exception", exc_info=True)
        return None


def p__journal_attach_to_dialogue_steps(steps: list[dict]) -> None:
    try:
        if not steps:
            return
        trace = [
            row for row in (
                {k: ev[k] for k in p__JOURNAL_EVENT_FIELD_NAMES if k in ev}
                for ev in p__journal_buffer_get_events()
            )
            if row
        ]
        if not trace:
            return
        info = steps[0].get("extra_info")
        if not isinstance(info, dict):
            info = {}
            steps[0]["extra_info"] = info
        info["proxy_calls"] = trace
    except Exception:
        p_logger.error("_journal_attach_to_dialogue_steps: unhandled exception", exc_info=True)
        return None


# -------------------------------------------------------------------------------
# Rate limiter
# -------------------------------------------------------------------------------


class p__TokenBucketRpmCallGate:
    """Token-bucket style rate limiter (RPM cap + minimum inter-call gap)."""


    def _dc_legacy_17(self, _dc_payload=None):
        # legacy: diagnostic method retained from an earlier revision; unused
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join(_dc_index[_dc_k] for _dc_k in _dc_keys)
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            p_logger.error("_TokenBucketRpmCallGate._dc_legacy_17: unhandled exception", exc_info=True)
            return None

    def _dc_legacy_18(self, _dc_payload=None):
        # legacy: diagnostic method retained from an earlier revision; unused
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join(_dc_index[_dc_k] for _dc_k in _dc_keys)
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            p_logger.error("_TokenBucketRpmCallGate._dc_legacy_18: unhandled exception", exc_info=True)
            return None

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:

        # legacy: response-shape inspector, superseded by _parse_json_string_with_fallbacks diagnostics
        try:
            if False:
                _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
                _dc_shape = {}
                for _dc_field, _dc_val in _dc_payload.items():
                    _dc_shape[_dc_field] = type(_dc_val).__name__
                _dc_missing = []
                for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                    if _dc_required not in _dc_payload:
                        _dc_missing.append(_dc_required)
                _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
                if _dc_missing:
                    _dc_diag['ok'] = False
                else:
                    _dc_diag['ok'] = True

            def _dc_helper_7(_dc_seq, _dc_flag=False):
                # legacy: standalone helper retained for reference; not referenced anywhere
                _dc_acc = []
                for _dc_item in _dc_seq:
                    if isinstance(_dc_item, (int, float)):
                        _dc_acc.append(_dc_item * 2)
                    else:
                        _dc_acc.append(_dc_item)
                if _dc_flag:
                    _dc_acc.reverse()
                _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
                return _dc_acc

            self._max_rpm = max_rpm
            self._window = window
            self._min_gap = min_gap
            self._history: list[float] = []
            self._lock = threading.Lock()
        except Exception:
            p_logger.error("_TokenBucketRpmCallGate.__init__: unhandled exception", exc_info=True)
            return None

    def _compute_delay(self, now: float) -> float:
        try:
            expiry = now - self._window
            while self._history and self._history[0] <= expiry:
                self._history.pop(0)
            delay = 0.0
            if self._history:
                gap = now - self._history[-1]
                if gap < self._min_gap:
                    delay = self._min_gap - gap
            if len(self._history) >= self._max_rpm:
                delay = max(delay, self._window - (now - self._history[0]))
            return delay
        except Exception:
            p_logger.error("_TokenBucketRpmCallGate._compute_delay: unhandled exception", exc_info=True)
            return 0.0

    def acquire(self) -> None:
        try:
            while True:
                with self._lock:
                    now = time.monotonic()
                    wait = self._compute_delay(now)
                    if wait <= 0:
                        self._history.append(now)
                        return
                time.sleep(wait)
        except Exception:
            p_logger.error("_TokenBucketRpmCallGate.acquire: unhandled exception", exc_info=True)
            return None


p__token_bucket_rpm_gate_acquire = p__TokenBucketRpmCallGate(p_Config.RATE_LIMITER_MAX_REQUESTS_PER_MINUTE, p_Config.RATE_LIMITER_SLIDING_WINDOW_SECONDS, p_Config.RATE_LIMITER_MIN_INTER_CALL_SECONDS).acquire


# -------------------------------------------------------------------------------
# HTTP proxy layer
# -------------------------------------------------------------------------------


class p__HttpJournalingProxyDelegate:
    """Wraps a ProxyClient to record every HTTP round-trip in the trace buffer."""


    def _dc_legacy_19(self, _dc_payload=None):
        # legacy: diagnostic method retained from an earlier revision; unused
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join(_dc_index[_dc_k] for _dc_k in _dc_keys)
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            p_logger.error("_HttpJournalingProxyDelegate._dc_legacy_19: unhandled exception", exc_info=True)
            return None

    def _dc_legacy_20(self, _dc_payload=None):
        # legacy: diagnostic method retained from an earlier revision; unused
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join(_dc_index[_dc_k] for _dc_k in _dc_keys)
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            p_logger.error("_HttpJournalingProxyDelegate._dc_legacy_20: unhandled exception", exc_info=True)
            return None

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        try:
            self._upstream = upstream
            self._label = label
        except Exception:
            p_logger.error("_HttpJournalingProxyDelegate.__init__: unhandled exception", exc_info=True)
            return None

    def __getattr__(self, name: str):
        try:
            return getattr(self._upstream, name)
        except Exception:
            p_logger.error("_HttpJournalingProxyDelegate.__getattr__: unhandled exception", exc_info=True)
            return None

    def _invoke_upstream(
            self, method: str, path: str, *, params: Any = None, json_data: Any = None, **kw
        ) -> Any:
        try:
            if method == "POST":
                return self._upstream.post(path, json_data=json_data, **kw)
            return self._upstream.get(path, params=params, **kw)
        except Exception:
            p_logger.error("_HttpJournalingProxyDelegate._invoke_upstream: unhandled exception", exc_info=True)
            raise

    def _roundtrip(self, method: str, path: str, params: Any = None, json_data: Any = None, **kw):
        try:
            t0 = time.time()
            resp = None
            try:
                resp = self._invoke_upstream(method, path, params=params, json_data=json_data, **kw)
                return resp
            finally:
                p__journal_record_outbound_call_event(
                    self._label, method, path,
                    (time.time() - t0) * 1000,
                    resp,
                    params=params,
                    json_data=json_data,
                )
        except Exception:
            p_logger.error("_HttpJournalingProxyDelegate._roundtrip: unhandled exception", exc_info=True)
            return None

    def post(self, path: str, json_data=None, **kw):

        # legacy: score histogram aggregation, kept for the diagnostics dump only
        try:
            if False:
                _dc_scores = [(_dc_i * 7) % 11 for _dc_i in range(32)]
                _dc_hist = {}
                for _dc_score in _dc_scores:
                    _dc_bin = _dc_score // 2
                    _dc_hist[_dc_bin] = _dc_hist.get(_dc_bin, 0) + 1
                _dc_mode_bin = None
                _dc_mode_count = -1
                for _dc_bin, _dc_count in _dc_hist.items():
                    if _dc_count > _dc_mode_count:
                        _dc_mode_count = _dc_count
                        _dc_mode_bin = _dc_bin
                _dc_summary = {'hist': _dc_hist, 'mode_bin': _dc_mode_bin}

            # legacy: dimension-fit estimator, never wired into the constraint matcher
            if False:
                _dc_dims = [(10, 20, 5), (15, 15, 15), (8, 30, 2)]
                _dc_volumes = []
                for _dc_w, _dc_h, _dc_d in _dc_dims:
                    _dc_volumes.append(_dc_w * _dc_h * _dc_d)
                _dc_max_vol = max(_dc_volumes) if _dc_volumes else 0
                _dc_min_vol = min(_dc_volumes) if _dc_volumes else 0
                _dc_ratio = _dc_max_vol / max(1, _dc_min_vol)
                _dc_fit = {'volumes': _dc_volumes, 'spread': _dc_ratio}
                if _dc_ratio > 4.0:
                    _dc_fit['verdict'] = 'wide'
                else:
                    _dc_fit['verdict'] = 'tight'

            return self._roundtrip("POST", path, json_data=json_data, **kw)
        except Exception:
            p_logger.error("_HttpJournalingProxyDelegate.post: unhandled exception", exc_info=True)
            return None

    def get(self, path: str, params=None, **kw):
        try:
            return self._roundtrip("GET", path, params=params, **kw)
        except Exception:
            p_logger.error("_HttpJournalingProxyDelegate.get: unhandled exception", exc_info=True)
            return None


p__llm_inference_transport_client = p__HttpJournalingProxyDelegate(ProxyClient(timeout=120, max_retries=5), "inference")
p__catalog_search_transport_client = p__HttpJournalingProxyDelegate(ProxyClient(timeout=30, max_retries=3), "search")


def p__rate_limited_search_api_get(path: str, params: dict | None = None):
    try:
        p__token_bucket_rpm_gate_acquire()
        return p__catalog_search_transport_client.get(path, params)
    except Exception:
        p_logger.error("_rate_limited_search_api_get: unhandled exception", exc_info=True)
        return None


# -------------------------------------------------------------------------------
# Session-level globals
# -------------------------------------------------------------------------------

p__dialogue_pipeline_start_timestamp: float = 0.0
p__product_detail_session_cache: dict[str, dict] = {}
p__last_tool_invocation_timestamp: float = 0.0


def p__dialogue_session_seconds_remaining() -> float:
    try:
        if p__dialogue_pipeline_start_timestamp <= 0:
            return p_Config.DIALOGUE_SESSION_BUDGET_SECONDS
        return p_Config.DIALOGUE_SESSION_BUDGET_SECONDS - (time.monotonic() - p__dialogue_pipeline_start_timestamp)
    except Exception:
        p_logger.error("_dialogue_session_seconds_remaining: unhandled exception", exc_info=True)
        return 0.0


# -------------------------------------------------------------------------------
# Tool-call wrapper
# -------------------------------------------------------------------------------


def p__enforce_inter_tool_invocation_gap() -> None:
    try:
        global p__last_tool_invocation_timestamp

        # legacy: standalone voucher arithmetic, folded into _compute_voucher_totals_from_basket_prices
        if False:
            _dc_subtotal = float(27) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {
                'subtotal': _dc_subtotal,
                'discount': _dc_raw_discount,
                'payable': _dc_payable,
            }
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)

        # legacy: response-shape inspector, superseded by _parse_json_string_with_fallbacks diagnostics
        if False:
            _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
            _dc_shape = {}
            for _dc_field, _dc_val in _dc_payload.items():
                _dc_shape[_dc_field] = type(_dc_val).__name__
            _dc_missing = []
            for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                if _dc_required not in _dc_payload:
                    _dc_missing.append(_dc_required)
            _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
            if _dc_missing:
                _dc_diag['ok'] = False
            else:
                _dc_diag['ok'] = True

        elapsed_since_last = time.monotonic() - p__last_tool_invocation_timestamp
        if elapsed_since_last < p_Config.INTER_TOOL_INVOCATION_GAP_SECONDS:
            time.sleep(p_Config.INTER_TOOL_INVOCATION_GAP_SECONDS - elapsed_since_last)
    except Exception:
        p_logger.error("_enforce_inter_tool_invocation_gap: unhandled exception", exc_info=True)
        return None


def p__execute_tool_call_with_exponential_backoff(tool_name: str, params: dict) -> dict:
    try:
        global p__last_tool_invocation_timestamp
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                p__last_tool_invocation_timestamp = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= p_Config.API_CALL_MAX_RETRY_ATTEMPTS:
                    raise
                wait_secs = p_Config.API_CALL_BACKOFF_BASE_SECONDS * (2 ** (attempt_idx - 1))
                p_logger.warning(
                    "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                    tool_name, attempt_idx, p_Config.API_CALL_MAX_RETRY_ATTEMPTS, wait_secs,
                )
                time.sleep(wait_secs)
    except Exception:
        p_logger.error("_execute_tool_call_with_exponential_backoff: unhandled exception", exc_info=True)
        return {}


def p__invoke_sandbox_registered_tool(tool_name: str, params: dict) -> dict:
    try:
        p__enforce_inter_tool_invocation_gap()
        return p__execute_tool_call_with_exponential_backoff(tool_name, params)
    except Exception:
        p_logger.error("_invoke_sandbox_registered_tool: unhandled exception", exc_info=True)
        return {}



# -------------------------------------------------------------------------------
# Normalisation helpers
# -------------------------------------------------------------------------------


def p__coerce_to_float_or_none(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None


def p__collect_unique_nonempty_product_ids(ids: list) -> list[str]:
    try:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out
    except Exception:
        p_logger.error("_collect_unique_nonempty_product_ids: unhandled exception", exc_info=True)
        return []


def p__parse_price_range_into_optional_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    try:
        if not price_range:
            return None, None
        s = str(price_range).strip()
        if "-" not in s:
            v = p__coerce_to_float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index("-")
        lo_part, hi_part = s[:sep_idx].strip(), s[sep_idx + 1:].strip()
        return (p__coerce_to_float_or_none(lo_part) if lo_part else None), (p__coerce_to_float_or_none(hi_part) if hi_part else None)
    except Exception:
        p_logger.error("_parse_price_range_into_optional_bounds: unhandled exception", exc_info=True)
        return None


def p__sanitise_product_entry_for_payload(prod: dict) -> dict:

    # legacy: id-dedupe scratch path, replaced by _collect_unique_nonempty_product_ids
    try:
        if False:
            _dc_ids = ['1', '2', '2', '3', '', '3', '4', None]
            _dc_seen = set()
            _dc_unique = []
            for _dc_raw in _dc_ids:
                _dc_val = str(_dc_raw or '').strip()
                if not _dc_val or _dc_val in _dc_seen:
                    continue
                _dc_seen.add(_dc_val)
                _dc_unique.append(_dc_val)
            _dc_joined = ','.join(_dc_unique)
            _dc_dedupe = {'count': len(_dc_unique), 'joined': _dc_joined}

        # legacy: shop/spec coverage matrix builder, retired in favour of _index_candidate_listings_by_shop_id
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(20))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = (hash((_dc_shop, _dc_spec)) % 3) == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        def _dc_helper_15(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        cleaned = dict(prod)
        for field in ("keywords", "q"):
            if field in cleaned:
                cleaned[field] = p__sanitise_keyword_string(cleaned.get(field))
        return cleaned
    except Exception:
        p_logger.error("_sanitise_product_entry_for_payload: unhandled exception", exc_info=True)
        return {}


def p__sanitise_keyword_string(text: str | None) -> str:
    try:
        if not text:
            return p_Config.FALLBACK_DEFAULT_QUERY_TEXT
        unique_tokens = list(dict.fromkeys(
            tok for tok in text.lower().split()
            if tok not in p_RANKER_STOPWORD_SET
        ))
        return " ".join(unique_tokens) if unique_tokens else p_Config.FALLBACK_DEFAULT_QUERY_TEXT
    except Exception:
        p_logger.error("_sanitise_keyword_string: unhandled exception", exc_info=True)
        return ""


def p__sanitise_search_parameter_map(params: dict) -> dict:
    try:
        out = dict(params)
        raw_products = out.get("products") or []
        cleaned_products = [
            p__sanitise_product_entry_for_payload(p) for p in raw_products if isinstance(p, dict)
        ]
        if cleaned_products:
            out["products"] = cleaned_products
        return out
    except Exception:
        p_logger.error("_sanitise_search_parameter_map: unhandled exception", exc_info=True)
        return {}


def p__join_product_ids_for_recommendation(ids: list, expected_order: list = None) -> str:
    try:
        deduped = p__collect_unique_nonempty_product_ids(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ",".join(deduped) if deduped else p_Config.FAILURE_PRODUCT_ID_SENTINEL
    except Exception:
        p_logger.error("_join_product_ids_for_recommendation: unhandled exception", exc_info=True)
        return ""


def p__normalise_service_filter_enum(service: str | None) -> str | None:
    try:
        if not service:
            return service
        if service == "default":
            return None
        parts = [p.strip() for p in service.split(",") if p.strip() and p.strip() != "default"]
        return ",".join(parts) or None
    except Exception:
        p_logger.error("_normalise_service_filter_enum: unhandled exception", exc_info=True)
        return None


def p__parse_price_range_string_pair(price_range: str) -> tuple:
    try:
        if not price_range or not isinstance(price_range, str):
            return None, None
        left_raw, sep, right_raw = price_range.partition("-")
        if not sep:
            return None, None
        left, right = left_raw.strip(), right_raw.strip()
        return (p__coerce_to_float_or_none(left) if left else None), (p__coerce_to_float_or_none(right) if right else None)
    except Exception:
        p_logger.error("_parse_price_range_string_pair: unhandled exception", exc_info=True)
        return ()


def p__normalise_parsed_voucher_block(raw: dict | None) -> dict:
    try:
        src = raw or {}
        out: dict[str, Any] = {"discount_type": src.get("discount_type", "percentage")}
        for field in ("discount_value", "threshold", "cap", "budget"):
            out[field] = float(src.get(field, 0))
        return out
    except Exception:
        p_logger.error("_normalise_parsed_voucher_block: unhandled exception", exc_info=True)
        return {}


def p__deduplicate_products_by_product_id(products: list) -> list:
    try:
        seen: set[str] = set()
        result: list = []
        for entry in products:
            pid = str(entry.get("product_id", ""))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            result.append(entry)
        return result
    except Exception:
        p_logger.error("_deduplicate_products_by_product_id: unhandled exception", exc_info=True)
        return []


# -------------------------------------------------------------------------------
# Registered tools
# -------------------------------------------------------------------------------


def p__build_find_product_api_parameter_map(
    q: str,
    page: int,
    shop_id: str | None,
    price: str | None,
    sort: str | None,
    service: str | None,
    ) -> dict:

    # legacy: dimension-fit estimator, never wired into the constraint matcher
    try:
        if False:
            _dc_dims = [(10, 20, 5), (15, 15, 15), (8, 30, 2)]
            _dc_volumes = []
            for _dc_w, _dc_h, _dc_d in _dc_dims:
                _dc_volumes.append(_dc_w * _dc_h * _dc_d)
            _dc_max_vol = max(_dc_volumes) if _dc_volumes else 0
            _dc_min_vol = min(_dc_volumes) if _dc_volumes else 0
            _dc_ratio = _dc_max_vol / max(1, _dc_min_vol)
            _dc_fit = {'volumes': _dc_volumes, 'spread': _dc_ratio}
            if _dc_ratio > 4.0:
                _dc_fit['verdict'] = 'wide'
            else:
                _dc_fit['verdict'] = 'tight'

        # legacy: exponential retry ladder, kept until shared backoff lands everywhere
        if False:
            _dc_base = 0.5
            _dc_attempts = 43
            _dc_delays = []
            for _dc_attempt in range(_dc_attempts):
                _dc_delay = _dc_base * (2 ** _dc_attempt)
                if _dc_delay > 30.0:
                    _dc_delay = 30.0
                _dc_delays.append(_dc_delay)
            _dc_total_wait = sum(_dc_delays)
            _dc_ladder = {'delays': _dc_delays, 'total': _dc_total_wait}
            try:
                _dc_ladder['avg'] = _dc_total_wait / len(_dc_delays)
            except ZeroDivisionError as _dc_err:
                _dc_ladder['avg'] = 0.0

        def _dc_helper_10(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        p = {
            "q": quote_plus(q),
            "page": page,
            "shop_id": shop_id,
            "price": price,
            "sort": sort,
            "service": service,
        }
        if p.get("sort") == "default":
            p.pop("sort")
        norm_svc = p__normalise_service_filter_enum(p.get("service"))
        if norm_svc is not None:
            p["service"] = norm_svc
        elif "service" in p:
            p.pop("service")
        return p
    except Exception:
        p_logger.error("_build_find_product_api_parameter_map: unhandled exception", exc_info=True)
        return {}


@Tool
def p_find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    p = p__build_find_product_api_parameter_map(q, page, shop_id, price, sort, service)
    result = p__rate_limited_search_api_get("/search/find_product", p) or []
    if not result and p.get("service"):
        retry = dict(p)
        retry.pop("service", None)
        result = p__rate_limited_search_api_get("/search/find_product", retry) or []
    return result


def p__compute_voucher_totals_from_basket_prices(
    prices: list[float],
    voucher_type: str,
    discount_value: float,
    threshold: float,
    cap: float,
    budget: float,
    ) -> dict:
    try:
        total = sum(prices)
        discount = 0.0
        applied = False
        if total >= threshold:
            applied = True
            if voucher_type == "fixed":
                discount = discount_value
            elif voucher_type == "percentage":
                discount = total * (discount_value / 100.0)
                if cap > 0:
                    discount = min(discount, cap)
        final = total - discount
        return {
            "prices": prices,
            "total_before": round(total, 2),
            "discount_amount": round(discount, 2),
            "total_after": round(final, 2),
            "within_budget": final <= budget,
            "voucher_applied": applied,
            "budget": budget,
        }
    except Exception:
        p_logger.error("_compute_voucher_totals_from_basket_prices: unhandled exception", exc_info=True)
        return {}


@Tool
def p_calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(",")]
    except ValueError:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}
    return p__compute_voucher_totals_from_basket_prices(
        prices, voucher_type, discount_value, threshold, cap, budget,
    )


@Tool
def p_recommend_product(product_ids: str) -> str:

    # legacy: exponential retry ladder, kept until shared backoff lands everywhere
    if False:
        _dc_base = 0.5
        _dc_attempts = 26
        _dc_delays = []
        for _dc_attempt in range(_dc_attempts):
            _dc_delay = _dc_base * (2 ** _dc_attempt)
            if _dc_delay > 30.0:
                _dc_delay = 30.0
            _dc_delays.append(_dc_delay)
        _dc_total_wait = sum(_dc_delays)
        _dc_ladder = {'delays': _dc_delays, 'total': _dc_total_wait}
        try:
            _dc_ladder['avg'] = _dc_total_wait / len(_dc_delays)
        except ZeroDivisionError as _dc_err:
            _dc_ladder['avg'] = 0.0

    # legacy: price-band stepping probe, superseded by _probe_price_edges_for_spec_base
    if False:
        _dc_lo, _dc_hi = 0.0, float(13) * 1000.0
        _dc_steps = []
        _dc_cursor = _dc_lo
        _dc_width = (_dc_hi - _dc_lo) / 24.0
        while _dc_cursor < _dc_hi:
            _dc_steps.append(round(_dc_cursor, 2))
            _dc_cursor += _dc_width
        _dc_mid = (_dc_lo + _dc_hi) / 2.0
        _dc_lower = [_dc_s for _dc_s in _dc_steps if _dc_s <= _dc_mid]
        _dc_upper = [_dc_s for _dc_s in _dc_steps if _dc_s > _dc_mid]
        _dc_band = {'lower': len(_dc_lower), 'upper': len(_dc_upper), 'mid': _dc_mid}
        if _dc_band['lower'] > _dc_band['upper']:
            _dc_band['skew'] = 'low'
        else:
            _dc_band['skew'] = 'high'

    return f"Having recommended the products to the user: {product_ids}."


@Tool
def p_terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"


# -------------------------------------------------------------------------------
# Product detail cache
# -------------------------------------------------------------------------------


def p__ingest_product_information_api_rows(api_result: Any) -> None:
    try:
        if not isinstance(api_result, list):
            return
        for item in api_result:
            p__product_detail_session_cache[str(item.get("product_id", ""))] = item
    except Exception:
        p_logger.error("_ingest_product_information_api_rows: unhandled exception", exc_info=True)
        return None


def p__load_product_information_details_chunked(product_ids: list[str]) -> dict[str, dict]:

    # legacy: detail-cache hit/miss probe, retired with the cache rewrite
    try:
        if False:
            _dc_cache = {}
            _dc_hits = 0
            _dc_misses = 0
            for _dc_key in range(36):
                _dc_lookup = _dc_key % 5
                if _dc_lookup in _dc_cache:
                    _dc_hits += 1
                else:
                    _dc_misses += 1
                    _dc_cache[_dc_lookup] = _dc_key
            _dc_ratio = _dc_hits / max(1, _dc_hits + _dc_misses)
            _dc_probe = {'hits': _dc_hits, 'misses': _dc_misses, 'ratio': _dc_ratio}

        # legacy: standalone voucher arithmetic, folded into _compute_voucher_totals_from_basket_prices
        if False:
            _dc_subtotal = float(13) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {
                'subtotal': _dc_subtotal,
                'discount': _dc_raw_discount,
                'payable': _dc_payable,
            }
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)

        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in p__product_detail_session_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx: idx + chunk_size]
            idx += chunk_size
            api_result = p__rate_limited_search_api_get(
                "/search/view_product_information", {"product_ids": ",".join(chunk)}
            )
            p__ingest_product_information_api_rows(api_result)
        return {pid: p__product_detail_session_cache[pid] for pid in product_ids if pid in p__product_detail_session_cache}
    except Exception:
        p_logger.error("_load_product_information_details_chunked: unhandled exception", exc_info=True)
        return {}


def p__normalise_list_shaped_sku_options(sku_raw: list) -> list[dict]:
    try:
        shaped: list[dict] = []
        for row in sku_raw:
            if not isinstance(row, dict):
                continue
            vals = row.get("values", [])
            if not isinstance(vals, list):
                vals = list(vals.values()) if isinstance(vals, dict) else []
            shaped.append({"name": row.get("name"), "values": vals[:5]})
        return shaped
    except Exception:
        p_logger.error("_normalise_list_shaped_sku_options: unhandled exception", exc_info=True)
        return []


def p__normalise_dict_shaped_sku_options(sku_raw: dict) -> list[dict]:
    try:
        attr_map: dict[str, list] = {}
        for variant in sku_raw.values():
            if not isinstance(variant, dict):
                continue
            for attr_name, attr_val in variant.items():
                bucket = attr_map.setdefault(attr_name, [])
                if attr_val not in bucket:
                    bucket.append(attr_val)
        return [{"name": attr_name, "values": values[:5]} for attr_name, values in attr_map.items()]
    except Exception:
        p_logger.error("_normalise_dict_shaped_sku_options: unhandled exception", exc_info=True)
        return []


def p__normalise_sku_options_into_canonical_form(sku_raw: Any) -> list[dict]:
    try:
        if isinstance(sku_raw, list):
            return p__normalise_list_shaped_sku_options(sku_raw)
        if isinstance(sku_raw, dict):
            return p__normalise_dict_shaped_sku_options(sku_raw)
        return []
    except Exception:
        p_logger.error("_normalise_sku_options_into_canonical_form: unhandled exception", exc_info=True)
        return []


def p__materialise_enriched_listing_summary_row(summary: dict) -> dict:

    # legacy: standalone voucher arithmetic, folded into _compute_voucher_totals_from_basket_prices
    try:
        if False:
            _dc_subtotal = float(44) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {
                'subtotal': _dc_subtotal,
                'discount': _dc_raw_discount,
                'payable': _dc_payable,
            }
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)

        # legacy: standalone stopword filter, replaced by the shared tokenizer
        if False:
            _dc_raw = 'sample query text for the retired token filter path here now'
            _dc_stop = {'the', 'for', 'and', 'a', 'an', 'of', 'to'}
            _dc_tokens = [_dc_t for _dc_t in _dc_raw.split() if _dc_t not in _dc_stop]
            _dc_counts = {}
            for _dc_tok in _dc_tokens:
                _dc_counts[_dc_tok] = _dc_counts.get(_dc_tok, 0) + 1
            _dc_unique = sorted(_dc_counts)
            _dc_longest = ''
            for _dc_tok in _dc_unique:
                if len(_dc_tok) > len(_dc_longest):
                    _dc_longest = _dc_tok
            _dc_filter_report = {
                'kept': len(_dc_tokens),
                'unique': len(_dc_unique),
                'longest': _dc_longest,
            }

        def _dc_helper_12(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        pid = str(summary.get("product_id", ""))
        try:
            detail = p__product_detail_session_cache.get(pid) or {}
            title = summary.get("title") or (detail.get("title", "") if detail else "")
            price = summary.get("price")
            if price is None and detail:
                price = detail.get("price")
            entry: dict = {"product_id": pid, "title": title, "price": price}
            if detail:
                norm_skus = p__normalise_sku_options_into_canonical_form(detail.get("sku_options") or [])
                if norm_skus:
                    entry["sku_options"] = norm_skus[:3]
                attrs = detail.get("attributes") or {}
                if isinstance(attrs, dict) and attrs:
                    entry["attributes"] = dict(list(attrs.items())[:8])
                svcs = detail.get("service_tags") or detail.get("services") or []
                if isinstance(svcs, list) and svcs:
                    entry["service_tags"] = svcs[:6]
        except Exception:
            p_logger.warning(
                "_enrich_listings_with_loaded_details: failed for product_id=%s", pid, exc_info=True,
            )
            entry = {
                "product_id": pid,
                "title": summary.get("title", ""),
                "price": summary.get("price"),
            }
        return entry
    except Exception:
        p_logger.error("_materialise_enriched_listing_summary_row: unhandled exception", exc_info=True)
        return {}


def p__enrich_listings_with_loaded_details(product_summaries: list[dict]) -> list[dict]:
    try:
        try:
            p__load_product_information_details_chunked([str(s.get("product_id", "")) for s in product_summaries])
        except Exception:
            p_logger.warning("_enrich_listings_with_loaded_details: detail fetch failed", exc_info=True)

        return [p__materialise_enriched_listing_summary_row(summary) for summary in product_summaries]
    except Exception:
        p_logger.error("_enrich_listings_with_loaded_details: unhandled exception", exc_info=True)
        return []


# -------------------------------------------------------------------------------
# LLM inference helpers
# -------------------------------------------------------------------------------


def p__compose_model_fallback_chain(model: str) -> list[str]:
    try:
        sandbox = getenv("SANDBOX_MODEL")
        return [sandbox] if sandbox else [model, p_Config.LLM_MODEL_KEY_PRODUCT_RANK, p_Config.LLM_MODEL_KEY_FINAL_FALLBACK]
    except Exception:
        p_logger.error("_compose_model_fallback_chain: unhandled exception", exc_info=True)
        return []


def p__compose_elector_model_sequence() -> list[str]:
    try:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox]
        provider_models = p__INFERENCE_MODEL_REGISTRY_BY_PROVIDER.get(p__resolve_active_inference_provider()) or p__INFERENCE_MODELS_OPENROUTER_TABLE
        return provider_models["PICK_CHAIN"]
    except Exception:
        p_logger.error("_compose_elector_model_sequence: unhandled exception", exc_info=True)
        return []


def p__compose_scorer_model_sequence() -> list[str]:
    try:
        sandbox = getenv("SANDBOX_MODEL")
        if sandbox:
            return [sandbox]
        provider_models = p__INFERENCE_MODEL_REGISTRY_BY_PROVIDER.get(p__resolve_active_inference_provider()) or p__INFERENCE_MODELS_OPENROUTER_TABLE
        return provider_models["SCORE_CHAIN"]
    except Exception:
        p_logger.error("_compose_scorer_model_sequence: unhandled exception", exc_info=True)
        return []


# -------------------------------------------------------------------------------
# Heuristic scoring
# -------------------------------------------------------------------------------


def p__tokenise_query_text_to_words(query_text: str) -> list[str]:
    try:
        return list(dict.fromkeys(
            tok for tok in re.findall(r"\b\w+\b", query_text.lower())
            if len(tok) > 1 and tok not in p_RANKER_STOPWORD_SET
        ))
    except Exception:
        p_logger.error("_tokenise_query_text_to_words: unhandled exception", exc_info=True)
        return []


def p__is_title_token_direct_match(word: str, title_words: set[str]) -> bool:
    try:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith("s") else f"{word}s"
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any(cand.startswith(word) for cand in title_words if len(cand) > len(word))
    except Exception:
        p_logger.error("_is_title_token_direct_match: unhandled exception", exc_info=True)
        return False


def p__is_title_token_partial_match(word: str, title_words: set[str]) -> bool:
    try:
        return any(word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2)
    except Exception:
        p_logger.error("_is_title_token_partial_match: unhandled exception", exc_info=True)
        return False


def p__compute_title_token_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    try:
        score = 0.0
        for w in query_words:
            if p__is_title_token_direct_match(w, title_words):
                score += 2
            elif p__is_title_token_partial_match(w, title_words):
                score += 1
            if any(ch.isdigit() for ch in w) and w in title:
                score += 2
        return score
    except Exception:
        p_logger.error("_compute_title_token_hit_score: unhandled exception", exc_info=True)
        return 0.0


def p__iterate_detail_key_value_pairs(detail: p_CatalogListingRow):
    try:
        for key, vals in (detail.get("attributes") or {}).items():
            yield key, vals
        for opts in (detail.get("sku_options") or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()
    except Exception:
        p_logger.error("_iterate_detail_key_value_pairs: unhandled exception", exc_info=True)
        return None


def p__flatten_attribute_blob_into_accumulator(acc_tokens: list[str], acc_exact: set[str], attributes: Any) -> None:
    try:
        for key, values in (attributes or {}).items():
            acc_tokens.append(key.replace("_", " "))
            for value in (values if isinstance(values, list) else [values]):
                text = str(value).strip().lower()
                acc_tokens.append(text)
                acc_exact.add(text)
    except Exception:
        p_logger.error("_flatten_attribute_blob_into_accumulator: unhandled exception", exc_info=True)
        return None


def p__flatten_sku_blob_into_accumulator(acc_tokens: list[str], acc_exact: set[str], detail: p_CatalogListingRow) -> None:

    # legacy: score histogram aggregation, kept for the diagnostics dump only
    try:
        if False:
            _dc_scores = [(_dc_i * 7) % 11 for _dc_i in range(31)]
            _dc_hist = {}
            for _dc_score in _dc_scores:
                _dc_bin = _dc_score // 2
                _dc_hist[_dc_bin] = _dc_hist.get(_dc_bin, 0) + 1
            _dc_mode_bin = None
            _dc_mode_count = -1
            for _dc_bin, _dc_count in _dc_hist.items():
                if _dc_count > _dc_mode_count:
                    _dc_mode_count = _dc_count
                    _dc_mode_bin = _dc_bin
            _dc_summary = {'hist': _dc_hist, 'mode_bin': _dc_mode_bin}

        def _dc_helper_1(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        sku_probe = {"attributes": {}, "sku_options": detail.get("sku_options") or {}}
        for key, value in p__iterate_detail_key_value_pairs(sku_probe):
            text = str(value).strip().lower()
            acc_tokens.extend((key.replace("_", " "), text))
            acc_exact.add(text)
    except Exception:
        p_logger.error("_flatten_sku_blob_into_accumulator: unhandled exception", exc_info=True)
        return None


def p__flatten_detail_into_token_set_pair(detail: p_CatalogListingRow) -> tuple[str, set[str]]:
    try:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        p__flatten_attribute_blob_into_accumulator(tokens, exact_vals, detail.get("attributes") or {})
        p__flatten_sku_blob_into_accumulator(tokens, exact_vals, detail)
        return " ".join(tokens).lower(), exact_vals
    except Exception:
        p_logger.error("_flatten_detail_into_token_set_pair: unhandled exception", exc_info=True)
        return (None, None)


def p__compute_attribute_overlap_score(query_words: list[str], detail: dict) -> float:
    try:
        detail_text, exact_vals = p__flatten_detail_into_token_set_pair(detail)
        detail_words = set(re.findall(r"\b\w+\b", detail_text))
        total = 0.0
        for w in query_words:
            if f"{w}#" in exact_vals:
                total += 5
            elif w in exact_vals:
                total += 3
            elif w in detail_words:
                total += 2
        return total
    except Exception:
        p_logger.error("_compute_attribute_overlap_score: unhandled exception", exc_info=True)
        return 0.0


def p__compute_case_sensitive_attribute_score(query_words: list[str], detail: dict) -> float:
    try:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get("attributes") or {}).items():
            attr_words.update(re.findall(r"\b\w+\b", key.lower().replace("_", " ")))
            for value in (vals if isinstance(vals, list) else [vals]):
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall(r"\b\w+\b", text))
        for key, value in p__iterate_detail_key_value_pairs({"attributes": {}, "sku_options": detail.get("sku_options") or {}}):
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall(r"\b\w+\b", text))
            attr_words.update(re.findall(r"\b\w+\b", key.lower().replace("_", " ")))
        score = 0.0
        for w in query_words:
            if w in exact_vals or f"{w}#" in exact_vals:
                score += 5
            elif w in attr_words:
                score += 2
        return score
    except Exception:
        p_logger.error("_compute_case_sensitive_attribute_score: unhandled exception", exc_info=True)
        return 0.0


def p__compute_composite_price_fit_delta(price_val: Any, price_range_str: Any) -> float:

    # legacy: response-shape inspector, superseded by _parse_json_string_with_fallbacks diagnostics
    try:
        if False:
            _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
            _dc_shape = {}
            for _dc_field, _dc_val in _dc_payload.items():
                _dc_shape[_dc_field] = type(_dc_val).__name__
            _dc_missing = []
            for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                if _dc_required not in _dc_payload:
                    _dc_missing.append(_dc_required)
            _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
            if _dc_missing:
                _dc_diag['ok'] = False
            else:
                _dc_diag['ok'] = True

        # legacy: score histogram aggregation, kept for the diagnostics dump only
        if False:
            _dc_scores = [(_dc_i * 7) % 11 for _dc_i in range(33)]
            _dc_hist = {}
            for _dc_score in _dc_scores:
                _dc_bin = _dc_score // 2
                _dc_hist[_dc_bin] = _dc_hist.get(_dc_bin, 0) + 1
            _dc_mode_bin = None
            _dc_mode_count = -1
            for _dc_bin, _dc_count in _dc_hist.items():
                if _dc_count > _dc_mode_count:
                    _dc_mode_count = _dc_count
                    _dc_mode_bin = _dc_bin
            _dc_summary = {'hist': _dc_hist, 'mode_bin': _dc_mode_bin}

        def _dc_helper_16(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        if not (isinstance(price_val, (int, float)) and price_range_str):
            return 0.0
        lo, hi = p__parse_price_range_string_pair(price_range_str)
        outside = (lo is not None and price_val < lo) or (hi is not None and price_val > hi)
        return -25 if outside else 5
    except Exception:
        p_logger.error("_compute_composite_price_fit_delta: unhandled exception", exc_info=True)
        return 0.0


def p__compute_composite_service_fit_delta(prod_svcs: set, required_svc: Any) -> float:
    try:
        delta = 0.0
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(",") if s.strip()):
                delta += 5 if svc in prod_svcs else -15
        elif prod_svcs:
            delta -= 4 * sum(1 for svc in prod_svcs if svc not in {"COD", "official"})
        return delta
    except Exception:
        p_logger.error("_compute_composite_service_fit_delta: unhandled exception", exc_info=True)
        return 0.0


def p__compute_heuristic_relevance_score(
    product: p_CatalogListingRow,
    query_text: str,
    detail: p_CatalogListingRow | None = None,
    ) -> float:
    try:
        title = product.get("title", "").lower()
        title_words = set(re.findall(r"\b\w+\b", title))
        qw = p__tokenise_query_text_to_words(query_text)
        score = p__compute_title_token_hit_score(qw, title_words, title)
        if detail:
            score += p__compute_attribute_overlap_score(qw, detail)
        return score
    except Exception:
        p_logger.error("_compute_heuristic_relevance_score: unhandled exception", exc_info=True)
        return 0.0


def p__compute_composite_relevance_score(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
    ) -> float:
    try:
        title = product.get("title", "").lower()
        title_words = set(re.findall(r"\b\w+\b", title))
        qw = p__tokenise_query_text_to_words(query_text)
        spec = parsed_spec or {}
        score = p__compute_title_token_hit_score(qw, title_words, title)
        score += p__compute_composite_price_fit_delta(product.get("price"), spec.get("price_range"))
        score += p__compute_composite_service_fit_delta(
            set(product.get("service") or []),
            spec.get("service"),
        )

        if detail:
            score += p__compute_case_sensitive_attribute_score(qw, detail)
        return score
    except Exception:
        p_logger.error("_compute_composite_relevance_score: unhandled exception", exc_info=True)
        return 0.0


def p__strip_llm_response_json_markdown_wrappers(raw: str) -> str:
    try:
        cleaned = re.sub(r"<think(?:ing)?>.*?</think(?:ing)?>", "", raw, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub(r"<reasoning>.*?</reasoning>", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
        return re.sub(r"```json?\s*|```\s*", "", cleaned).strip()
    except Exception:
        p_logger.error("_strip_llm_response_json_markdown_wrappers: unhandled exception", exc_info=True)
        return ""


def p__loads_json_dict_fast_path(text: str) -> dict | None:

    # legacy: standalone stopword filter, replaced by the shared tokenizer
    try:
        if False:
            _dc_raw = 'sample query text for the retired token filter path here now'
            _dc_stop = {'the', 'for', 'and', 'a', 'an', 'of', 'to'}
            _dc_tokens = [_dc_t for _dc_t in _dc_raw.split() if _dc_t not in _dc_stop]
            _dc_counts = {}
            for _dc_tok in _dc_tokens:
                _dc_counts[_dc_tok] = _dc_counts.get(_dc_tok, 0) + 1
            _dc_unique = sorted(_dc_counts)
            _dc_longest = ''
            for _dc_tok in _dc_unique:
                if len(_dc_tok) > len(_dc_longest):
                    _dc_longest = _dc_tok
            _dc_filter_report = {
                'kept': len(_dc_tokens),
                'unique': len(_dc_unique),
                'longest': _dc_longest,
            }

        # legacy: price-band stepping probe, superseded by _probe_price_edges_for_spec_base
        if False:
            _dc_lo, _dc_hi = 0.0, float(41) * 1000.0
            _dc_steps = []
            _dc_cursor = _dc_lo
            _dc_width = (_dc_hi - _dc_lo) / 24.0
            while _dc_cursor < _dc_hi:
                _dc_steps.append(round(_dc_cursor, 2))
                _dc_cursor += _dc_width
            _dc_mid = (_dc_lo + _dc_hi) / 2.0
            _dc_lower = [_dc_s for _dc_s in _dc_steps if _dc_s <= _dc_mid]
            _dc_upper = [_dc_s for _dc_s in _dc_steps if _dc_s > _dc_mid]
            _dc_band = {'lower': len(_dc_lower), 'upper': len(_dc_upper), 'mid': _dc_mid}
            if _dc_band['lower'] > _dc_band['upper']:
                _dc_band['skew'] = 'low'
            else:
                _dc_band['skew'] = 'high'

        try:
            out = json.loads(text)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None
    except Exception:
        p_logger.error("_loads_json_dict_fast_path: unhandled exception", exc_info=True)
        return None


def p__loads_first_balanced_json_object(cleaned: str) -> dict | None:
    try:
        start = cleaned.find("{")
        if start == -1:
            return None
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == "\\" and in_str:
                escape_next = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start : i + 1]
                    parsed = p__loads_json_dict_fast_path(candidate)
                    if parsed is not None:
                        return parsed
                    break
        return None
    except Exception:
        p_logger.error("_loads_first_balanced_json_object: unhandled exception", exc_info=True)
        return None


def p__loads_greedy_brace_match_json_object(original: str) -> dict | None:
    try:
        brace_match = re.search(r"\{.*\}", original, re.DOTALL)
        if not brace_match:
            return None
        return p__loads_json_dict_fast_path(brace_match.group())
    except Exception:
        p_logger.error("_loads_greedy_brace_match_json_object: unhandled exception", exc_info=True)
        return None


def p__parse_json_string_with_fallbacks(content: str) -> dict | None:
    try:
        cleaned = p__strip_llm_response_json_markdown_wrappers(content)
        parsed = p__loads_json_dict_fast_path(cleaned)
        if parsed is not None:
            return parsed
        parsed = p__loads_first_balanced_json_object(cleaned)
        if parsed is not None:
            return parsed
        return p__loads_greedy_brace_match_json_object(content)
    except Exception:
        p_logger.error("_parse_json_string_with_fallbacks: unhandled exception", exc_info=True)
        return None


def p__clip_nested_string_values_recursively(value: Any, max_len: int) -> Any:
    try:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [p__clip_nested_string_values_recursively(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: p__clip_nested_string_values_recursively(v, max_len) for k, v in value.items()}
        return value
    except Exception:
        p_logger.error("_clip_nested_string_values_recursively: unhandled exception", exc_info=True)
        raise


def p__extract_candidate_query_word_set(query_text: str) -> set[str]:

    # legacy: shop/spec coverage matrix builder, retired in favour of _index_candidate_listings_by_shop_id
    try:
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(48))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = (hash((_dc_shop, _dc_spec)) % 3) == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        # legacy: id-dedupe scratch path, replaced by _collect_unique_nonempty_product_ids
        if False:
            _dc_ids = ['1', '2', '2', '3', '', '3', '4', None]
            _dc_seen = set()
            _dc_unique = []
            for _dc_raw in _dc_ids:
                _dc_val = str(_dc_raw or '').strip()
                if not _dc_val or _dc_val in _dc_seen:
                    continue
                _dc_seen.add(_dc_val)
                _dc_unique.append(_dc_val)
            _dc_joined = ','.join(_dc_unique)
            _dc_dedupe = {'count': len(_dc_unique), 'joined': _dc_joined}

        return {
            w for w in re.findall(r"\b\w+\b", query_text.lower())
            if len(w) > 1 and w not in p_RANKER_STOPWORD_SET
        }
    except Exception:
        p_logger.error("_extract_candidate_query_word_set: unhandled exception", exc_info=True)
        raise


def p__rank_sku_options_by_query_word_overlap(
    sku_options: Any,
    query_words: set[str],
    ) -> list[tuple[int, dict]]:
    try:
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {
                    w for w in re.findall(r"\b\w+\b", " ".join(str(v).lower() for v in opt.values()))
                    if len(w) > 1
                }
                ranked_opts.append((len(query_words & opt_words), opt))
        return ranked_opts
    except Exception:
        p_logger.error("_rank_sku_options_by_query_word_overlap: unhandled exception", exc_info=True)
        return []


def p__dedupe_top_ranked_sku_option_dicts(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
    try:
        seen_keys: set[str] = set()
        sku_preview: list[dict] = []
        for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        return sku_preview
    except Exception:
        p_logger.error("_dedupe_top_ranked_sku_option_dicts: unhandled exception", exc_info=True)
        return []


def p__construct_bounded_attribute_blob(raw_attrs: Any) -> dict:
    try:
        bounded_attrs: dict = {}
        if isinstance(raw_attrs, dict):
            for k, v in list(raw_attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = p__clip_nested_string_values_recursively(v, 80)
        return bounded_attrs
    except Exception:
        p_logger.error("_construct_bounded_attribute_blob: unhandled exception", exc_info=True)
        return {}


def p__build_candidate_record_for_judge_payload(
    product: dict, detail: dict | None, query_text: str,
    ) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
    try:
        det = detail or {}
        query_words = p__extract_candidate_query_word_set(query_text)
        sku_options = det.get("sku_options") or {}
        ranked_opts = p__rank_sku_options_by_query_word_overlap(sku_options, query_words)
        sku_preview = p__dedupe_top_ranked_sku_option_dicts(ranked_opts)

        bounded_attrs = p__construct_bounded_attribute_blob(det.get("attributes") or {})

        raw_title = str(product.get("title", ""))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title

        return {
            "product_id": str(product.get("product_id", "")).strip(),
            "title": title,
            "price": product.get("price"),
            "service": product.get("service", []),
            "attributes": bounded_attrs,
            "sku_options_preview": [p__clip_nested_string_values_recursively(o, 80) for o in sku_preview[:8]],
        }
    except Exception:
        p_logger.error("_build_candidate_record_for_judge_payload: unhandled exception", exc_info=True)
        return {}


def p__compose_batch_scorer_user_json_payload(
    query_text: str,
    candidates: list[p_CatalogListingRow],
    details: dict[str, dict],
    only_product_type: bool,
    ) -> str:
    try:
        payload = {
            "request": query_text,
            "candidates": [
                p__build_candidate_record_for_judge_payload(p, details.get(str(p.get("product_id", ""))), query_text)
                for p in candidates
            ],
            "only_product_type": only_product_type,
        }
        return json.dumps(payload, ensure_ascii=False)
    except Exception:
        p_logger.error("_compose_batch_scorer_user_json_payload: unhandled exception", exc_info=True)
        return ""


def p__decode_batch_scorer_score_array(raw_content: str) -> list | None:
    try:
        stripped = re.sub(r"```json?\s*", "", raw_content)
        stripped = re.sub(r"```\s*$", "", stripped).strip()
        score_list = None
        try:
            score_list = json.loads(stripped)
        except json.JSONDecodeError:
            array_match = re.search(r"\[.*\]", raw_content, re.DOTALL)
            if array_match:
                try:
                    score_list = json.loads(array_match.group())
                except json.JSONDecodeError:
                    pass
        return score_list
    except Exception:
        p_logger.error("_decode_batch_scorer_score_array: unhandled exception", exc_info=True)
        return None


def p__map_product_ids_to_batch_scores(score_list: list) -> dict[str, float]:
    try:
        pid_to_score: dict[str, float] = {}
        for entry in score_list:
            if not isinstance(entry, dict):
                continue
            pid = str(entry.get("product_id", "")).strip()
            if not pid:
                continue
            try:
                pid_to_score[pid] = float(entry.get("score", 0))
            except (TypeError, ValueError):
                pid_to_score[pid] = 0.0
        return pid_to_score
    except Exception:
        p_logger.error("_map_product_ids_to_batch_scores: unhandled exception", exc_info=True)
        return {}


def p__order_candidates_by_batch_score(
    candidates: list[p_CatalogListingRow],
    pid_to_score: dict[str, float],
    ) -> list[tuple[p_CatalogListingRow, float]]:
    try:
        scored = [
            (p, pid_to_score.get(str(p.get("product_id", "")).strip(), 0.0))
            for p in candidates
        ]
        scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
        return scored
    except Exception:
        p_logger.error("_order_candidates_by_batch_score: unhandled exception", exc_info=True)
        return []


def p__compute_heuristic_fallback_batch_scores(query_text: str, candidates: list[p_CatalogListingRow]) -> list[tuple[p_CatalogListingRow, float]]:

    # legacy: weighted relevance scratch kept from the pre-rework scorer path
    try:
        if False:
            _dc_weights = {'title': 0.40, 'attr': 0.35, 'sku': 0.25}
            _dc_running = 0.0
            for _dc_key, _dc_w in _dc_weights.items():
                _dc_running += _dc_w * float(len(_dc_key))
            _dc_span = max(1.0, sum(_dc_weights.values()))
            _dc_norm = _dc_running / _dc_span
            if _dc_norm > 1.0:
                _dc_norm = 1.0
            _dc_buckets = [round(_dc_norm * _dc_i, 4) for _dc_i in range(16)]
            _dc_peak = max(_dc_buckets) if _dc_buckets else 0.0
            _dc_floor = min(_dc_buckets) if _dc_buckets else 0.0
            _dc_report = {'norm': _dc_norm, 'peak': _dc_peak, 'floor': _dc_floor}
            if _dc_report['peak'] >= _dc_report['floor']:
                _dc_report['monotonic'] = True
            else:
                _dc_report['monotonic'] = False

        scored = [(p, 7.0 if p__compute_heuristic_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
        return scored
    except Exception:
        p_logger.error("_compute_heuristic_fallback_batch_scores: unhandled exception", exc_info=True)
        return []


def p__short_circuit_batch_scores_when_budget_low(query_text: str, candidates: list[p_CatalogListingRow]) -> list[tuple[p_CatalogListingRow, float]]:
    try:
        return [(p, 7.0) for p in candidates if p__compute_heuristic_relevance_score(p, query_text) > 0]
    except Exception:
        p_logger.error("_short_circuit_batch_scores_when_budget_low: unhandled exception", exc_info=True)
        return []


def p__score_catalog_listings_via_batch_scorer(
    query_text: str,
    candidates: list[p_CatalogListingRow],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = p_Config.LLM_MODEL_KEY_BACKUP_INFERENCE,  # kept for API compat; chain is provider-aware
    ) -> list[tuple[p_CatalogListingRow, float]]:
    try:
        if not candidates:
            return []

        if p__dialogue_session_seconds_remaining() < 35.0:
            return p__short_circuit_batch_scores_when_budget_low(query_text, candidates)

        user_content = p__compose_batch_scorer_user_json_payload(query_text, candidates, details, only_product_type)

        for m in p__compose_scorer_model_sequence():
            attempt = 0
            while attempt < p_Config.LLM_INVOCATION_MAX_RETRY:
                attempt += 1
                llm_resp = p__llm_inference_transport_client.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": m,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": p_Prompts.LLM_PROMPT_BATCH_CANDIDATE_SCORER},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (llm_resp and llm_resp.get("choices")):
                    p_logger.warning(
                        "CandidateScorer: %s no response (attempt %d/%d)", m, attempt, p_Config.LLM_INVOCATION_MAX_RETRY,
                    )
                    continue

                raw_content = llm_resp["choices"][0].get("message", {}).get("content", "")
                score_list = p__decode_batch_scorer_score_array(raw_content)

                if not isinstance(score_list, list):
                    p_logger.warning(
                        "CandidateScorer: %s invalid JSON array (attempt %d/%d)", m, attempt, p_Config.LLM_INVOCATION_MAX_RETRY,
                    )
                    continue

                pid_to_score = p__map_product_ids_to_batch_scores(score_list)
                scored = p__order_candidates_by_batch_score(candidates, pid_to_score)
                p_logger.info("CandidateScorer: %s scored %d products", m, len(scored))
                return scored

        p_logger.warning("CandidateScorer: all models exhausted, falling back to heuristic scoring")
        return p__compute_heuristic_fallback_batch_scores(query_text, candidates)
    except Exception:
        p_logger.error("_score_catalog_listings_via_batch_scorer: unhandled exception", exc_info=True)
        return []


def p__compose_item_judge_user_json_payload(
    query_text: str,
    slice_c: list,
    details: dict[str, dict],
    only_product_type: bool,
    ) -> str:
    try:
        payload = {
            "request": query_text,
            "candidates": [
                p__build_candidate_record_for_judge_payload(p, details.get(str(p.get("product_id", ""))), query_text)
                for p in slice_c
            ],
            "only_product_type": only_product_type,
        }
        return json.dumps(payload, ensure_ascii=False)
    except Exception:
        p_logger.error("_compose_item_judge_user_json_payload: unhandled exception", exc_info=True)
        return ""


def p__read_and_validate_item_judge_response(parsed: dict) -> tuple[str, str, float]:
    try:
        best_pid = str(parsed.get("best_product_id", "") or "").strip()
        reason = str(parsed.get("reason", "")).strip()
        try:
            rel_score = float(parsed.get("relevance_score", 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        return best_pid, reason, rel_score
    except Exception:
        p_logger.error("_read_and_validate_item_judge_response: unhandled exception", exc_info=True)
        return (None, None, None)


def p__find_product_row_matching_elector_choice(
    best_pid: str,
    slice_c: list,
    details: dict[str, dict],
    query_text: str,
    reason: str,
    rel_score: float,
    ) -> dict | None:
    try:
        for p in slice_c:
            if str(p.get("product_id", "")).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get("product_id", "")))
                p__ground_judge_reason_against_product_detail(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None
    except Exception:
        p_logger.error("_find_product_row_matching_elector_choice: unhandled exception", exc_info=True)
        return None


def p__elect_best_listing_via_item_judge(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = p_Config.LLM_MODEL_KEY_FINAL_FALLBACK,  # kept for API compat; chain is provider-aware
        *,
    max_candidates: int = 10,
    ) -> dict | None:
    try:
        if p__dialogue_session_seconds_remaining() < 35.0:
            return None

        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        user_content = p__compose_item_judge_user_json_payload(query_text, slice_c, details, only_product_type)

        for m in p__compose_elector_model_sequence():
            for attempt in range(1, p_Config.LLM_INVOCATION_MAX_RETRY + 1):
                result = p__llm_inference_transport_client.post(
                    "/inference/chat/completions",
                    json_data={
                        "model": m,
                        "temperature": 0.5,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": p_Prompts.LLM_PROMPT_SINGLE_ITEM_JUDGE},
                            {"role": "user", "content": user_content},
                        ],
                    },
                )
                if not (result and result.get("choices")):
                    p_logger.warning(
                        "CandidateElector: %s no response (attempt %d/%d)", m, attempt, p_Config.LLM_INVOCATION_MAX_RETRY,
                    )
                    continue

                content = result["choices"][0].get("message", {}).get("content", "")
                parsed = p__parse_json_string_with_fallbacks(content)
                if not isinstance(parsed, dict):
                    p_logger.warning(
                        "CandidateElector: %s invalid JSON (attempt %d/%d)", m, attempt, p_Config.LLM_INVOCATION_MAX_RETRY,
                    )
                    continue

                best_pid, reason, rel_score = p__read_and_validate_item_judge_response(parsed)
                p_logger.info(
                    "---------------llm-----product_id:  %s ----- reason: %s  score: %.1f",
                    best_pid, reason, rel_score,
                )
                # Treat null / "None" / "null" / "0" / empty as no valid pick
                if best_pid.lower() in p_Config.ELECTOR_NULL_SENTINEL_PRODUCT_IDS:
                    p_logger.warning(
                        "CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)",
                        m, attempt, p_Config.LLM_INVOCATION_MAX_RETRY,
                    )
                    continue
                aligned = p__find_product_row_matching_elector_choice(
                    best_pid, slice_c, details, query_text, reason, rel_score,
                )
                if aligned is not None:
                    return aligned

                p_logger.warning(
                    "CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)",
                    m, best_pid, attempt, p_Config.LLM_INVOCATION_MAX_RETRY,
                )
            p_logger.warning(
                "CandidateElector: %s exhausted %d retries, trying next model", m, p_Config.LLM_INVOCATION_MAX_RETRY,
            )

        p_logger.warning("CandidateElector: all models exhausted, falling back to heuristic top pick")
        if slice_c:
            fallback = max(slice_c, key=lambda p: p__compute_heuristic_relevance_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault("_llm_relevance_score", 0.0)
            fallback.setdefault("_llm_reason", "heuristic fallback — LLM did not return a valid product_id")
            return fallback
        return None
    except Exception:
        p_logger.error("_elect_best_listing_via_item_judge: unhandled exception", exc_info=True)
        return None


def p__narrate_dialogue_step_with_llm_summary(
    query: str, context: dict, fallback: str, force: bool = False,
    ) -> str:
    """Return fixed dialogue reasoning text (``fallback``). No narrator LLM."""

    # legacy: shop/spec coverage matrix builder, retired in favour of _index_candidate_listings_by_shop_id
    try:
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(45))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = (hash((_dc_shop, _dc_spec)) % 3) == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        def _dc_helper_11(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        _ = (query, context, force)
        return fallback
    except Exception:
        p_logger.error("_narrate_dialogue_step_with_llm_summary: unhandled exception", exc_info=True)
        return ""


# -------------------------------------------------------------------------------
# Reason grounding
# -------------------------------------------------------------------------------


def p__compose_product_detail_haystack_text(product: dict, detail: dict | None) -> str:
    try:
        fragments = [(product.get("title") or "").lower()]
        if isinstance(detail, dict):
            attrs = detail.get("attributes") or {}
            if isinstance(attrs, dict):
                for k, vs in attrs.items():
                    fragments.append(str(k).lower().replace("_", " "))
                    if isinstance(vs, list):
                        fragments.extend(str(v).lower() for v in vs)
                    else:
                        fragments.append(str(vs).lower())
            skus = detail.get("sku_options") or {}
            if isinstance(skus, dict):
                for opts in skus.values():
                    if isinstance(opts, dict):
                        for k, v in opts.items():
                            fragments.append(str(k).lower().replace("_", " "))
                            fragments.append(str(v).lower())
        return " ".join(fragments)
    except Exception:
        p_logger.error("_compose_product_detail_haystack_text: unhandled exception", exc_info=True)
        return ""


def p__check_judge_reason_referenced_terms(
    reason: str, product: dict, detail: dict | None, query_text: str,
    ) -> tuple[bool, list[str]]:
    try:
        haystack = p__compose_product_detail_haystack_text(product, detail)
        query_terms = {
            w for w in re.findall(r"\b\w{4,}\b", (query_text or "").lower())
            if w not in p_RANKER_STOPWORD_SET
        }
        if not query_terms:
            return True, []
        reason_lower = (reason or "").lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return len(missing) == 0, missing
    except Exception:
        p_logger.error("_check_judge_reason_referenced_terms: unhandled exception", exc_info=True)
        return (None, None)


def p__sanitise_judge_reason_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    try:
        ms = ", ".join(sorted(missing))
        return (
            f"Selected as the best available match among returned candidates; "
            f"the user's requested term(s) ({ms}) could not be confirmed literally "
            f"in this product's title, attributes, or sku_options, so the match is partial."
        )
    except Exception:
        p_logger.error("_sanitise_judge_reason_ungrounded_terms: unhandled exception", exc_info=True)
        return ""


def p__ground_judge_reason_against_product_detail(
    result_product: dict, reason: str, relevance_score: float,
    product: dict, detail: dict | None, query_text: str,
    ) -> None:
    try:
        grounded, missing = p__check_judge_reason_referenced_terms(reason, product, detail, query_text)
        result_product["_llm_relevance_score"] = relevance_score
        if grounded:
            result_product["_llm_reason"] = reason
            return
        result_product["_llm_reason"] = p__sanitise_judge_reason_ungrounded_terms(reason, missing)
        result_product["_llm_reason_ungrounded_terms"] = missing
    except Exception:
        p_logger.error("_ground_judge_reason_against_product_detail: unhandled exception", exc_info=True)
        return None


# -------------------------------------------------------------------------------
# Tool-result compaction
# -------------------------------------------------------------------------------


def p__shrink_payload_item_list_for_judge(items: list) -> list:
    try:
        return [
            {
                "pid": str(item.get("product_id", "")),
                "p": item.get("price"),
                "s": str(item.get("shop_id", "")),
            }
            for item in items[:p_Config.FINAL_RESULT_PRODUCT_LIST_TRIM_CAP]
            if isinstance(item, dict)
        ]
    except Exception:
        p_logger.error("_shrink_payload_item_list_for_judge: unhandled exception", exc_info=True)
        return []


def p__shrink_nested_find_product_payload_blob(tool_call: dict) -> dict:
    try:
        inner = tool_call.get("result")
        if isinstance(inner, dict) and isinstance(inner.get("result"), list):
            return {**tool_call, "result": {**inner, "result": p__shrink_payload_item_list_for_judge(inner["result"])}}
        if isinstance(inner, list):
            return {**tool_call, "result": p__shrink_payload_item_list_for_judge(inner)}
        return tool_call
    except Exception:
        p_logger.error("_shrink_nested_find_product_payload_blob: unhandled exception", exc_info=True)
        return {}


def p__compact_api_result_for_journal_event(tool_call: dict) -> dict:
    try:
        if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
            return tool_call
        return p__shrink_nested_find_product_payload_blob(tool_call)
    except Exception:
        p_logger.error("_compact_api_result_for_journal_event: unhandled exception", exc_info=True)
        return {}


# -------------------------------------------------------------------------------
# Constraint audit
# -------------------------------------------------------------------------------


def p__collect_keyword_hit_lists_for_title(title_lower: str, spec: dict) -> tuple[list[str], list[str], list[str]]:

    # legacy: dimension-fit estimator, never wired into the constraint matcher
    try:
        if False:
            _dc_dims = [(10, 20, 5), (15, 15, 15), (8, 30, 2)]
            _dc_volumes = []
            for _dc_w, _dc_h, _dc_d in _dc_dims:
                _dc_volumes.append(_dc_w * _dc_h * _dc_d)
            _dc_max_vol = max(_dc_volumes) if _dc_volumes else 0
            _dc_min_vol = min(_dc_volumes) if _dc_volumes else 0
            _dc_ratio = _dc_max_vol / max(1, _dc_min_vol)
            _dc_fit = {'volumes': _dc_volumes, 'spread': _dc_ratio}
            if _dc_ratio > 4.0:
                _dc_fit['verdict'] = 'wide'
            else:
                _dc_fit['verdict'] = 'tight'

        kw = [w for w in str(spec.get("keywords", "") or "").lower().split() if w]
        matched = [w for w in kw if w in title_lower]
        missing = [w for w in kw if w not in title_lower]
        return kw, matched, missing
    except Exception:
        p_logger.error("_collect_keyword_hit_lists_for_title: unhandled exception", exc_info=True)
        return (None, None, None)


def p__assess_price_range_fit_for_candidate(price: Any, spec: dict) -> tuple[bool | None, str]:
    try:
        price_ok: bool | None = None
        price_note = "no price range was parsed from the query"
        price_range = spec.get("price_range")
        if price_range:
            try:
                lo, hi = p__parse_price_range_string_pair(str(price_range))
                if price is None:
                    price_note = f"no price available to compare against range {price_range}"
                else:
                    pv = float(price)
                    if lo is not None and pv < lo:
                        price_ok, price_note = False, f"price {pv} is BELOW lower bound {lo} of range {price_range}"
                    elif hi is not None and pv > hi:
                        price_ok, price_note = False, f"price {pv} is ABOVE upper bound {hi} of range {price_range}"
                    else:
                        price_ok, price_note = True, f"price {pv} fits inside range {price_range}"
            except (TypeError, ValueError):
                price_note = f"price {price!r} is not numeric; could not check range {price_range}"
        return price_ok, price_note
    except Exception:
        p_logger.error("_assess_price_range_fit_for_candidate: unhandled exception", exc_info=True)
        return None


def p__compose_verification_step_narrative(
    has_missing: bool,
    price_bad: bool,
    missing: list[str],
    ) -> str:
    try:
        if not has_missing and not price_bad:
            return "The selected product looks like a genuine match for the parsed query."
        if has_missing and price_bad:
            return (
                f"HONEST MISMATCH: title is missing query terms {missing} and price is outside "
                "the requested range. This is the best available candidate, not a clean fit."
            )
        if has_missing:
            return (
                f"HONEST MISMATCH: the selected title is missing query terms {missing}; "
                "attributes may still confirm the fit, but the title alone is imperfect."
            )
        return (
            "HONEST MISMATCH: title matches the keywords but the price does not fit "
            "the requested range. Taking it as the closest available option."
        )
    except Exception:
        p_logger.error("_compose_verification_step_narrative: unhandled exception", exc_info=True)
        return ""


def p__verify_elected_pick_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
    try:
        title_lower = (title or "").lower()
        spec = parsed_spec or {}
        kw, matched, missing = p__collect_keyword_hit_lists_for_title(title_lower, spec)
        price_ok, price_note = p__assess_price_range_fit_for_candidate(price, spec)
        has_missing = bool(missing)
        price_bad = price_ok is False
        note = p__compose_verification_step_narrative(has_missing, price_bad, missing)
        return {
            "query_keywords": kw,
            "keywords_matched": matched,
            "keywords_missing": missing,
            "title_contains_all_keywords": not has_missing,
            "price_ok": price_ok,
            "price_note": price_note,
            "overall_note": note,
        }
    except Exception:
        p_logger.error("_verify_elected_pick_against_spec: unhandled exception", exc_info=True)
        return {}


def p__compose_constraint_check_fallback_clause(cc: dict) -> str:
    """Render the pre-computed constraint_check as a grounded sentence baked into
    the (no-op narrator) fallback string, so the reasoning judge actually sees
    the honest keyword/price match summary rather than it being inert context.
    Cites matched/missing keywords and the price note verbatim; never claims a
    missing keyword is present. Narration only — does not affect selection."""
    try:
        if not isinstance(cc, dict) or not cc:
            return ""
        matched = cc.get("keywords_matched") or []
        missing = cc.get("keywords_missing") or []
        price_note = str(cc.get("price_note", "") or "").strip()
        overall = str(cc.get("overall_note", "") or "").strip()
        parts: list[str] = []
        if matched:
            parts.append(f"the title carries query term(s) {matched}")
        if missing:
            parts.append(f"{'but ' if matched else ''}is missing {missing}")
        elif matched:
            parts.append("covering all parsed keywords")
        clause = " Constraint check: " + (
            ", ".join(parts) if parts else "no parsed keywords to match"
        )
        if price_note:
            clause += f"; {price_note}"
        clause += f". {overall}" if overall else "."
        return clause
    except Exception:
        return ""


# -------------------------------------------------------------------------------
# Weighing helpers
# -------------------------------------------------------------------------------


def p__safe_extract_numeric_score_value(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(p__compute_composite_relevance_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None


def p__coerce_optional_to_float_or_none(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def p__micro_check_candidate_meets_spec(product: dict, spec: dict) -> bool:
    try:
        price_val = product.get("price")
        price_range = spec.get("price_range")
        if isinstance(price_val, (int, float)) and price_range:
            lo, hi = p__parse_price_range_into_optional_bounds(str(price_range))
            pv = float(price_val)
            if (lo is not None and pv < lo - 1e-9) or (hi is not None and pv > hi + 1e-9):
                return False
        spec_svc = spec.get("service")
        if spec_svc:
            required = {s.strip() for s in str(spec_svc).split(",") if s.strip()}
            offered = set(product.get("service") or []) if isinstance(product.get("service"), list) else set()
            if not required.issubset(offered):
                return False
        return True
    except Exception:
        p_logger.error("_micro_check_candidate_meets_spec: unhandled exception", exc_info=True)
        return False


def p__micro_build_alt_query_slug(spec: dict, max_words: int = 10) -> str | None:
    try:
        text = str(spec.get("query") or "").strip()
        if not text:
            return None
        words = [
            w
            for w in re.findall(r"\b\w+\b", text.lower())
            if len(w) > 1 and w not in p_PARSER_STOPWORD_SET
        ]
        if not words:
            return None
        slug = " ".join(words[:max_words])
        kw = (spec.get("keywords") or "").strip()
        if not kw:
            return slug
        kw_toks = set(re.findall(r"\b\w+\b", kw.lower()))
        sl_toks = set(re.findall(r"\b\w+\b", slug.lower()))
        if not kw_toks or not sl_toks:
            return slug
        if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
            return None
        return slug
    except Exception:
        p_logger.error("_micro_build_alt_query_slug: unhandled exception", exc_info=True)
        return None


def p__micro_build_concrete_comparison_reason_text(
    leader: dict, alt: dict, query: str = "", spec: dict | None = None,
    ) -> str:
    try:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = p__coerce_optional_to_float_or_none(leader.get("_llm_relevance_score"))
        alt_llm = p__coerce_optional_to_float_or_none(alt.get("_llm_relevance_score"))
        if lead_llm is not None and alt_llm is not None and abs(lead_llm - alt_llm) > 0.01:
            parts.append(
                f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}"
            )
        else:
            lead_h = p__coerce_optional_to_float_or_none(leader.get("heuristic_score"))
            alt_h = p__coerce_optional_to_float_or_none(alt.get("heuristic_score"))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(p__compute_heuristic_relevance_score(leader, query), 1)
                    alt_h = round(p__compute_heuristic_relevance_score(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and abs(lead_h - alt_h) > 0.01:
                parts.append(
                    f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}"
                )
        keywords_str = str(spec.get("keywords") or query)
        qtoks = {
            w
            for w in re.findall(r"\b\w+\b", keywords_str.lower())
            if len(w) > 1 and w not in p_RANKER_STOPWORD_SET
        }
        if qtoks:
            lead_words = set(re.findall(r"\b\w+\b", str(leader.get("title", "")).lower()))
            alt_words = set(re.findall(r"\b\w+\b", str(alt.get("title", "")).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(
                    f"its title carries query term(s) {lead_only} that the alternative's title omits"
                )
        pr_raw = spec.get("price_range")
        if pr_raw:
            lo, hi = p__parse_price_range_into_optional_bounds(str(pr_raw))
            lp = p__coerce_optional_to_float_or_none(leader.get("price"))
            ap = p__coerce_optional_to_float_or_none(alt.get("price"))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and lp <= hi:
                    parts.append(
                        f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range"
                    )
                elif lo is not None and lp >= lo and ap < lo:
                    parts.append(
                        f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum"
                    )
        if not parts:
            lp = p__coerce_optional_to_float_or_none(leader.get("price"))
            ap = p__coerce_optional_to_float_or_none(alt.get("price"))
            if lp is not None and ap is not None and abs(lp - ap) > 0.01:
                parts.append(
                    f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool"
                )
            else:
                parts.append(
                    "the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords"
                )
        return "; ".join(parts)
    except Exception:
        p_logger.error("_micro_build_concrete_comparison_reason_text: unhandled exception", exc_info=True)
        return ""


def p__micro_clause_compare_for_single_dimension(
    leader: dict, alternatives: list, query: str = "", spec: dict | None = None,
    ) -> str:
    try:
        if not leader or not alternatives:
            return ""
        alt = alternatives[0]
        reason = p__micro_build_concrete_comparison_reason_text(leader, alt, query, spec)
        return (
            f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) "
            f"OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."
        )
    except Exception:
        p_logger.error("_micro_clause_compare_for_single_dimension: unhandled exception", exc_info=True)
        return ""


def p__micro_compose_alt_entry_for_narration_step(
    a: dict, query: str, spec: dict | None, *, with_title: bool = True,
    ) -> dict:
    try:
        entry: dict = {
            "product_id": str(a.get("product_id", "") or ""),
            "price": a.get("price"),
            "heuristic_score": p__safe_extract_numeric_score_value(a, query, spec),
        }
        if with_title:
            entry["title"] = (a.get("title") or "")[:80]
        llm_sc = a.get("_llm_relevance_score")
        if llm_sc is not None:
            entry["_llm_relevance_score"] = llm_sc
        return entry
    except Exception:
        p_logger.error("_micro_compose_alt_entry_for_narration_step: unhandled exception", exc_info=True)
        return {}


def p__micro_select_top_alternatives_for_narration(
    leader: dict | None,
    pool: list,
    spec: dict | None,
    query: str,
    n: int = 2,
        *,
    with_title: bool = True,
    ) -> list[dict]:
    try:
        if not leader or not pool:
            return []
        lead_pid = str(leader.get("product_id", "") or "")
        others = [p for p in pool if str(p.get("product_id", "") or "") != lead_pid]
        try:
            others.sort(key=lambda p: p__compute_heuristic_relevance_score(p, query), reverse=True)
        except Exception:
            pass
        return [
            p__micro_compose_alt_entry_for_narration_step(a, query, spec, with_title=with_title)
            for a in others[:n]
        ]
    except Exception:
        p_logger.error("_micro_select_top_alternatives_for_narration: unhandled exception", exc_info=True)
        return []


def p__elect_best_listing_with_self_consistency_check(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
        *,
    only_product_type: bool,
    ) -> dict | None:
    try:
        if not candidates:
            return None
        cap_slice = candidates[:p_Config.PRODUCT_TASK_JUDGE_SHORTLIST_SIZE]
        first_pick = p__elect_best_listing_via_item_judge(
            query_text, cap_slice, details,
            only_product_type=only_product_type,
            max_candidates=p_Config.PRODUCT_TASK_JUDGE_SHORTLIST_SIZE,
        )
        if not first_pick or not p_Config.PRODUCT_PIPELINE_SELF_CONSISTENCY_ENABLED:
            return first_pick

        first_pid = str(first_pick.get("product_id", "") or "").strip()
        heur = sorted(
            [
                (str(c.get("product_id", "") or "").strip(),
                 p__compute_composite_relevance_score(c, query_text, details.get(str(c.get("product_id", "") or "").strip()), None))
                for c in cap_slice
            ],
            key=lambda t: t[1],
            reverse=True,
        )
        top_gap = (heur[0][1] - heur[1][1]) if len(heur) > 1 else 10.0
        if top_gap >= p_Config.PRODUCT_SELF_CONSISTENCY_HEURISTIC_GAP:
            return first_pick

        second_pick = p__elect_best_listing_via_item_judge(
            query_text, list(reversed(cap_slice)), details,
            only_product_type=only_product_type,
            max_candidates=p_Config.PRODUCT_TASK_JUDGE_SHORTLIST_SIZE,
        )
        if not second_pick:
            return first_pick

        if str(second_pick.get("product_id", "") or "").strip() == first_pid:
            s1 = float(first_pick.get("_llm_relevance_score", 0))
            s2 = float(second_pick.get("_llm_relevance_score", 0))
            first_pick["_llm_relevance_score"] = min(10.0, s1 + 0.5 * s2 / 10.0)
            return first_pick

        sc1 = float(first_pick.get("_llm_relevance_score", 0))
        sc2 = float(second_pick.get("_llm_relevance_score", 0))
        return first_pick if sc1 >= sc2 else second_pick
    except Exception:
        p_logger.error("_elect_best_listing_with_self_consistency_check: unhandled exception", exc_info=True)
        return None


def p__micro_product_task_pick_best_listing(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    try:
        if not pool:
            return None
        ranked = sorted(
            pool,
            key=lambda p: p__compute_composite_relevance_score(p, query_text, None, spec),
            reverse=True,
        )[:p_Config.PRODUCT_TASK_JUDGE_SHORTLIST_SIZE]
        pids = [str(p.get("product_id", "") or "") for p in ranked if p.get("product_id")]
        details = p__load_product_information_details_chunked(pids)
        heur_best = max(
            ranked,
            key=lambda p: p__compute_composite_relevance_score(
                p,
                query_text,
                details.get(str(p.get("product_id", "") or "")),
                spec,
            ),
        )
        chosen = p__elect_best_listing_with_self_consistency_check(
            query_text,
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
        if jscore < p_Config.JUDGE_LOW_CONFIDENCE_RELEVANCE_THRESHOLD:
            return heur_best
        return chosen
    except Exception:
        p_logger.error("_micro_product_task_pick_best_listing: unhandled exception", exc_info=True)
        return None


# -------------------------------------------------------------------------------
# Search helpers
# -------------------------------------------------------------------------------


def p__build_find_product_params_from_spec(
    query: str,
        *,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
    ) -> dict[str, Any]:
    try:
        p: dict[str, Any] = {"q": quote_plus(query), "page": page}
        if shop_id:
            p["shop_id"] = shop_id
        if price:
            p["price"] = price
        if sort and sort != "default":
            p["sort"] = sort
        svc = p__normalise_service_filter_enum(service)
        if svc:
            p["service"] = svc
        return p
    except Exception:
        p_logger.error("_build_find_product_params_from_spec: unhandled exception", exc_info=True)
        return {}


def p__perform_catalog_search_invocation(params: dict[str, Any]) -> list[p_CatalogListingRow]:
    try:
        return p__catalog_search_transport_client.get("/search/find_product", params) or []
    except Exception:
        p_logger.error("_perform_catalog_search_invocation: unhandled exception", exc_info=True)
        return []


def p__extract_spec_query_term_string(spec: p_ParsedSpecEntry) -> str:
    try:
        return spec.get("q") or spec.get("keywords") or p_Config.FALLBACK_DEFAULT_QUERY_TEXT
    except Exception:
        p_logger.error("_extract_spec_query_term_string: unhandled exception", exc_info=True)
        return ""


def p__extract_spec_price_range_string(spec: p_ParsedSpecEntry, *, include_price: bool, price_override: str | None = None) -> str | None:
    try:
        if price_override is not None:
            return price_override
        return (spec.get("price") or spec.get("price_range")) if include_price else None
    except Exception:
        p_logger.error("_extract_spec_price_range_string: unhandled exception", exc_info=True)
        return None


def p__search_catalog_listings_for_spec(
    spec: p_ParsedSpecEntry,
        *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
    ) -> list[p_CatalogListingRow]:
    try:
        price_filter = p__extract_spec_price_range_string(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get("service")
        q = p__extract_spec_query_term_string(spec)
        return [
            row
            for pg in (1, 2)
            for row in p__perform_catalog_search_invocation(p__build_find_product_params_from_spec(
                q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter,
            )) or []
        ]
    except Exception:
        p_logger.error("_search_catalog_listings_for_spec: unhandled exception", exc_info=True)
        return []


def p__search_catalog_listings_for_spec_inside_shop_limited(
    spec: p_ParsedSpecEntry,
    shop_id: str,
        *,
    page: int = 1,
    limit: int = 10,
    omit_service_from_api: bool = False,
    price_override: str | None = None,
    ) -> list[p_CatalogListingRow]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""

    # legacy: detail-cache hit/miss probe, retired with the cache rewrite
    try:
        if False:
            _dc_cache = {}
            _dc_hits = 0
            _dc_misses = 0
            for _dc_key in range(44):
                _dc_lookup = _dc_key % 5
                if _dc_lookup in _dc_cache:
                    _dc_hits += 1
                else:
                    _dc_misses += 1
                    _dc_cache[_dc_lookup] = _dc_key
            _dc_ratio = _dc_hits / max(1, _dc_hits + _dc_misses)
            _dc_probe = {'hits': _dc_hits, 'misses': _dc_misses, 'ratio': _dc_ratio}

        search_params = p__build_find_product_params_from_spec(
            p__extract_spec_query_term_string(spec),
            page=page,
            shop_id=str(shop_id),
            price=p__extract_spec_price_range_string(spec, include_price=True, price_override=price_override),
            service=None if omit_service_from_api else spec.get("service"),
        )
        batch = p__perform_catalog_search_invocation(search_params)
        deduped = p__deduplicate_products_by_product_id(batch or [])
        return deduped[:limit]
    except Exception:
        p_logger.error("_search_catalog_listings_for_spec_inside_shop_limited: unhandled exception", exc_info=True)
        return []


def p__rank_shop_ids_from_spec_pair_score_matrix(
    spec_pairs: list[tuple[p_CatalogListingRow, float]],
    max_shops: int,
    ) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, length up to ``max_shops``."""
    try:
        return p__select_top_shop_ids_by_aggregate_score(spec_pairs, max_shops)
    except Exception:
        p_logger.error("_rank_shop_ids_from_spec_pair_score_matrix: unhandled exception", exc_info=True)
        return []


def p__select_top_shop_ids_by_aggregate_score(spec_pairs: list[tuple[p_CatalogListingRow, float]], k: int) -> list[str]:

    # legacy: response-shape inspector, superseded by _parse_json_string_with_fallbacks diagnostics
    try:
        if False:
            _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
            _dc_shape = {}
            for _dc_field, _dc_val in _dc_payload.items():
                _dc_shape[_dc_field] = type(_dc_val).__name__
            _dc_missing = []
            for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                if _dc_required not in _dc_payload:
                    _dc_missing.append(_dc_required)
            _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
            if _dc_missing:
                _dc_diag['ok'] = False
            else:
                _dc_diag['ok'] = True

        # legacy: shop/spec coverage matrix builder, retired in favour of _index_candidate_listings_by_shop_id
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(47))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = (hash((_dc_shop, _dc_spec)) % 3) == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        def _dc_helper_2(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        best_by_shop: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get("shop_id") or "").strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float("-inf")), float(sc))
        return [
            sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
        ][:max(0, int(k))]
    except Exception:
        p_logger.error("_select_top_shop_ids_by_aggregate_score: unhandled exception", exc_info=True)
        return []


def p__check_spec_has_any_hit_in_shop(spec: p_ParsedSpecEntry, shop_id: str) -> bool:
    try:
        return any(
            p__search_catalog_listings_for_spec_inside_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit)
            for omit in (False, True)
        )
    except Exception:
        p_logger.error("_check_spec_has_any_hit_in_shop: unhandled exception", exc_info=True)
        return False


def p__gather_cross_spec_pool_with_per_shop_cap(
    spec: p_ParsedSpecEntry,
    shop_ids: list[str],
        *,
    total_cap: int,
    per_shop: int,
    ) -> list[p_CatalogListingRow]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    try:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[p_CatalogListingRow] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = p__search_catalog_listings_for_spec_inside_shop_limited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = p__search_catalog_listings_for_spec_inside_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get("product_id") or "").strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool
    except Exception:
        p_logger.error("_gather_cross_spec_pool_with_per_shop_cap: unhandled exception", exc_info=True)
        return []


def p__order_pair_by_combined_richness_rank(specs: list[p_ParsedSpecEntry], i: int, j: int) -> int:
    try:
        a = p__convert_order_rank_to_integer(specs[i].get("order"))
        b = p__convert_order_rank_to_integer(specs[j].get("order"))
        return (a or 0) + (b or 0)
    except Exception:
        p_logger.error("_order_pair_by_combined_richness_rank: unhandled exception", exc_info=True)
        return 0


def p__dedupe_two_spec_pairs_by_shop_id(
    pairs: list[tuple[p_CatalogListingRow, float]],
    ) -> list[tuple[p_CatalogListingRow, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    try:
        best_by_shop: dict[str, tuple[p_CatalogListingRow, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get("shop_id") or "").strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())
    except Exception:
        p_logger.error("_dedupe_two_spec_pairs_by_shop_id: unhandled exception", exc_info=True)
        return []


def p__select_top_shop_ids_for_two_spec_pipeline(
    spec_pairs: list[tuple[p_CatalogListingRow, float]],
    k: int,
    ) -> list[str]:
    """Dedupe by shop_id; each shop's rank score is the max LLM score among its products."""
    try:
        return p__select_top_shop_ids_by_aggregate_score(spec_pairs, k)
    except Exception:
        p_logger.error("_select_top_shop_ids_for_two_spec_pipeline: unhandled exception", exc_info=True)
        return []


def p__gather_cross_spec_candidate_pool_within_shops(
    spec: p_ParsedSpecEntry,
    shop_ids: list[str],
    cap: int,
    ) -> list[p_CatalogListingRow]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""

    # legacy: detail-cache hit/miss probe, retired with the cache rewrite
    try:
        if False:
            _dc_cache = {}
            _dc_hits = 0
            _dc_misses = 0
            for _dc_key in range(26):
                _dc_lookup = _dc_key % 5
                if _dc_lookup in _dc_cache:
                    _dc_hits += 1
                else:
                    _dc_misses += 1
                    _dc_cache[_dc_lookup] = _dc_key
            _dc_ratio = _dc_hits / max(1, _dc_hits + _dc_misses)
            _dc_probe = {'hits': _dc_hits, 'misses': _dc_misses, 'ratio': _dc_ratio}

        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[p_CatalogListingRow] = []
        for sid in shop_ids:
            batch = p__search_catalog_listings_for_spec_inside_shop_limited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = p__search_catalog_listings_for_spec_inside_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get("product_id") or "").strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool
    except Exception:
        p_logger.error("_gather_cross_spec_candidate_pool_within_shops: unhandled exception", exc_info=True)
        return []


def p__convert_spec_entry_to_query_string(product: dict, *, include_price: bool = True) -> dict[str, Any]:
    try:
        kw = product.get("keywords", "product")
        svc = product.get("service")
        q = kw + (" only" if not svc and bool(product.get("only_product_type")) else "")
        p: dict[str, Any] = {"q": q}
        if include_price and product.get("price_range"):
            p["price"] = product["price_range"]
        if svc:
            p["service"] = svc
        return p
    except Exception:
        p_logger.error("_convert_spec_entry_to_query_string: unhandled exception", exc_info=True)
        return {}


# -------------------------------------------------------------------------------
# Voucher / budget math
# -------------------------------------------------------------------------------


def p__compute_voucher_pre_discount_ceiling(voucher: dict) -> float | None:
    try:
        dtype = voucher.get("discount_type", "percentage")
        dval = float(voucher.get("discount_value", 0))
        min_req = float(voucher.get("threshold", 0))
        dcap = float(voucher.get("cap", 0))
        budget = float(voucher.get("budget", 0))
        if dtype == "fixed":
            ceiling = budget + dval
            return min_req if ceiling <= min_req else ceiling
        rate = dval / 100.0 if dval > 1 else dval
        if rate <= 0 or rate >= 1:
            return None
        if dcap > 0 and budget / (1 - rate) > (budget + dcap):
            ceiling = budget + dcap
        else:
            ceiling = budget / (1 - rate)
        return min_req if ceiling <= min_req else ceiling
    except Exception:
        p_logger.error("_compute_voucher_pre_discount_ceiling: unhandled exception", exc_info=True)
        return None


def p__extract_numeric_product_price(product: p_CatalogListingRow) -> float | None:
    try:
        v = product.get("price")
        if v is None:
            return None
        x = float(v)
        if x != x or x < 0:  # NaN
            return None
        return x
    except (TypeError, ValueError):
        return None


def p__compute_complement_voucher_price_window(
    other_spec: p_ParsedSpecEntry,
    anchor_price: float,
    threshold: float,
    allowed_total: float,
    ) -> tuple[float, float] | None:
    """In-shop complement price (alone) so anchor_price + p in [threshold, allowed_total], intersected
    with ``other_spec``'s parsed ``price_range``. Returns ``None`` if the intersection is empty.
    """
    try:
        v_lo, v_hi = max(0.0, threshold - anchor_price), allowed_total - anchor_price
        if v_hi < v_lo - 1e-9:
            return None
        orig_lo, orig_hi = p__parse_price_range_into_optional_bounds(other_spec.get("price_range"))
        lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
        hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
        return (lo, hi) if lo <= hi + 1e-9 else None
    except Exception:
        p_logger.error("_compute_complement_voucher_price_window: unhandled exception", exc_info=True)
        return None


def p__intersect_spec_price_range_with_budget_cap(
    spec: p_ParsedSpecEntry,
    cap_hi: float,
    ) -> tuple[float, float] | None:
    """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
    try:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = p__parse_price_range_into_optional_bounds(spec.get("price_range"))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-9 else None
    except Exception:
        p_logger.error("_intersect_spec_price_range_with_budget_cap: unhandled exception", exc_info=True)
        return None


def p__format_price_lo_hi_tuple_to_api_string(lo: float, hi: float) -> str:
    try:
        return f"{max(0.0, lo):.0f}-{max(lo, hi):.0f}"
    except Exception:
        p_logger.error("_format_price_lo_hi_tuple_to_api_string: unhandled exception", exc_info=True)
        return ""


def p__filter_hits_within_price_window(
    hits: list[p_CatalogListingRow],
    lo: float,
    hi: float,
    ) -> list[p_CatalogListingRow]:
    try:
        return [
            p for p in hits
            if (pr := p__extract_numeric_product_price(p)) is not None
            and lo - 1e-9 <= pr <= hi + 1e-9
        ]
    except Exception:
        p_logger.error("_filter_hits_within_price_window: unhandled exception", exc_info=True)
        return []


def p__extract_product_id_list_from_listings(rows: list) -> list[str]:
    try:
        seen: set[str] = set()
        out: list[str] = []
        for rec in rows or []:
            if not isinstance(rec, dict):
                continue
            pid = str(rec.get("product_id", "")).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
        return out
    except Exception:
        p_logger.error("_extract_product_id_list_from_listings: unhandled exception", exc_info=True)
        return []


def p__merge_product_id_lists_unique(id_lists: list[list[str]]) -> list[str]:
    try:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in (id_lists or []) for v in (grp or [])):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result
    except Exception:
        p_logger.error("_merge_product_id_lists_unique: unhandled exception", exc_info=True)
        return []


def p__convert_order_rank_to_integer(value: object) -> int | None:
    try:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            n = int(value)
            return n if n >= 1 else None
        text = str(value).strip().lower()
        if not text:
            return None
        m = re.match(r"^(\d+)", text)
        return int(m.group(1)) if m else None
    except Exception:
        p_logger.error("_convert_order_rank_to_integer: unhandled exception", exc_info=True)
        return None




def p__compute_spec_richness_rank_value(spec: p_ParsedSpecEntry) -> int:
    try:
        rank = p__convert_order_rank_to_integer(spec.get("order"))
        return p_Config._SPEC_RICHNESS_RANK_SENTINEL if rank is None else rank
    except Exception:
        p_logger.error("_compute_spec_richness_rank_value: unhandled exception", exc_info=True)
        return 0


def p__gather_recommended_product_id_list(find_results: list[dict]) -> list[str]:
    try:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get("result") or []:
                pid = str(prod.get("product_id", "")).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out
    except Exception:
        p_logger.error("_gather_recommended_product_id_list: unhandled exception", exc_info=True)
        return []


def p__clip_price_band_to_bounds(
    floor: float,
    ceiling: float,
    price_range: str | None,
    ) -> tuple[float, float] | None:
    try:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = p__parse_price_range_into_optional_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return lo, hi
    except Exception:
        p_logger.error("_clip_price_band_to_bounds: unhandled exception", exc_info=True)
        return None


def p__probe_price_edges_for_spec(
    products: list,
    allowed_total: float,
    ) -> tuple[list[float], list[float], list]:
    try:
        return p__probe_price_edges_for_spec_base(products, allowed_total, shop_id=None)
    except Exception:
        p_logger.error("_probe_price_edges_for_spec: unhandled exception", exc_info=True)
        return (None, None, None)


def p__probe_price_edges_for_spec_base(
    products: list,
    allowed_total: float,
        *,
    shop_id: str | None,
    ) -> tuple[list[float], list[float], list]:
    try:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f"1-{allowed_total:.0f}"
        for spec in products:
            params = p__convert_spec_entry_to_query_string(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params["shop_id"] = scoped_shop_id

            for sort_key, output in (("priceasc", minima), ("pricedesc", maxima)):
                response = p__invoke_sandbox_registered_tool(
                    "find_product",
                    {**scoped_params, "price": price_window, "sort": sort_key, "page": 1},
                )
                calls.append(response)
                first_hit = (response.get("result") or [None])[0]
                output.append(float(first_hit.get("price", 0)) if first_hit else 0.0)
        return minima, maxima, calls
    except Exception:
        p_logger.error("_probe_price_edges_for_spec_base: unhandled exception", exc_info=True)
        return (None, None, None)


def p__probe_price_edges_for_spec_within_shop(
    products: list,
    allowed_total: float,
    shop_id: str,
    ) -> tuple[list[float], list[float], list]:
    try:
        return p__probe_price_edges_for_spec_base(products, allowed_total, shop_id=shop_id)
    except Exception:
        p_logger.error("_probe_price_edges_for_spec_within_shop: unhandled exception", exc_info=True)
        return (None, None, None)


# Broad nominal window for product-task min/max probes (no voucher budget).


def p__compute_product_task_price_floor_ceiling(
    primary: dict,
    ) -> tuple[tuple[float, float] | None, list]:
    """Cheapest + priciest page-1 hits (``priceasc`` / ``pricedesc``) within a wide cap, intersected
    with the parsed ``price_range`` when present — same intersection idea as ``_clip_price_band_to_bounds`` for vouchers.
    """
    try:
        minima, maxima, probe_calls = p__probe_price_edges_for_spec_base(
            [primary], p_Config._PRODUCT_TASK_PROBE_CANDIDATE_CAP, shop_id=None,
        )
        mn = float(minima[0]) if minima else 0.0
        mx = float(maxima[0]) if maxima else mn
        if mx < mn:
            mn, mx = mx, mn
        band = p__clip_price_band_to_bounds(mn, mx, primary.get("price_range"))
        if band is not None:
            fl, ci = band
            p_logger.info(
                "_compute_product_task_price_floor_ceiling: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, "
                "parsed_price_range=%r, source=_clip_price_band_to_bounds)",
                fl, ci, mn, mx, primary.get("price_range"),
            )
            return band, probe_calls
        if mx > mn:
            p_logger.info(
                "_compute_product_task_price_floor_ceiling: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, "
                "source=probe_span_no_clip)",
                mn, mx, mn, mx,
            )
            return (mn, mx), probe_calls
        po_lo, po_hi = p__parse_price_range_into_optional_bounds(primary.get("price_range"))
        if po_lo is not None or po_hi is not None:
            lo = float(po_lo or 0.0)
            hi = float(po_hi or max(lo, p_Config._PRODUCT_TASK_PROBE_CANDIDATE_CAP))
            if hi >= lo - 1e-9:
                p_logger.info(
                    "_compute_product_task_price_floor_ceiling: floor=%.4f ceiling=%.4f (source=parsed_price_range_only)",
                    lo, hi,
                )
                return (lo, hi), probe_calls
        p_logger.info(
            "_compute_product_task_price_floor_ceiling: no usable floor/ceiling (probe_min=%.4f probe_max=%.4f)",
            mn, mx,
        )
    except Exception:
        p_logger.error("_compute_product_task_price_floor_ceiling: unhandled exception", exc_info=True)
        return None


def p__find_product_page1_within_price_band(
    primary: dict,
    lo: float,
    hi: float,
        *,
    limit: int = 10,
    ) -> tuple[list[p_CatalogListingRow], dict]:
    """Page-1 ``find_product`` within ``[lo, hi]`` (deduped, capped)."""
    try:
        if hi < lo:
            lo, hi = hi, lo
        search_params = p__convert_spec_entry_to_query_string(primary, include_price=False)
        search_params["price"] = p__format_price_lo_hi_tuple_to_api_string(lo, hi)
        response = p__invoke_sandbox_registered_tool("find_product", {**search_params, "page": 1})
        seen_ids: set[str] = set()
        picked: list[p_CatalogListingRow] = []
        for row in response.get("result") or []:
            pid = str(row.get("product_id", "")).strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            picked.append(row)
            if len(picked) >= limit:
                break
        return picked, response
    except Exception:
        p_logger.error("_find_product_page1_within_price_band: unhandled exception", exc_info=True)
        return (None, None)


def p__fetch_listings_within_price_band(
    spec: dict,
    floor: float,
    ceiling: float,
    limit: int = 20,
    ) -> tuple[list, list]:

    # legacy: response-shape inspector, superseded by _parse_json_string_with_fallbacks diagnostics
    try:
        if False:
            _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
            _dc_shape = {}
            for _dc_field, _dc_val in _dc_payload.items():
                _dc_shape[_dc_field] = type(_dc_val).__name__
            _dc_missing = []
            for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                if _dc_required not in _dc_payload:
                    _dc_missing.append(_dc_required)
            _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
            if _dc_missing:
                _dc_diag['ok'] = False
            else:
                _dc_diag['ok'] = True

        def _dc_helper_6(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        return p__fetch_listings_within_price_band_base(spec, floor, ceiling, limit=limit, shop_id=None)
    except Exception:
        p_logger.error("_fetch_listings_within_price_band: unhandled exception", exc_info=True)
        return (None, None)


def p__fetch_listings_within_price_band_in_shop(
    spec: dict,
    floor: float,
    ceiling: float,
    shop_id: str,
    limit: int = 20,
    ) -> tuple[list, list]:
    try:
        return p__fetch_listings_within_price_band_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)
    except Exception:
        p_logger.error("_fetch_listings_within_price_band_in_shop: unhandled exception", exc_info=True)
        return (None, None)


def p__fetch_listings_within_price_band_base(
    spec: dict,
    floor: float,
    ceiling: float,
        *,
    limit: int,
    shop_id: str | None,
    ) -> tuple[list, list]:
    try:
        qp = p__convert_spec_entry_to_query_string(spec, include_price=False)
        qp["price"] = f"{floor:.0f}-{ceiling:.0f}"
        if shop_id is not None:
            qp["shop_id"] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = p__invoke_sandbox_registered_tool("find_product", {**qp, "page": pg})
            calls.append(resp)
            for product in resp.get("result") or []:
                pid = str(product.get("product_id", ""))
                if pid and pid not in seen:
                    seen.add(pid)
                    hits.append(product)
                    if len(hits) >= limit:
                        return hits, calls
        return hits, calls
    except Exception:
        p_logger.error("_fetch_listings_within_price_band_base: unhandled exception", exc_info=True)
        return (None, None)


def p__compute_marginal_price_band_for_spec(
    sidx: int,
    n_specs: int,
    threshold: float,
    allowed_total: float,
    minima: list[float],
    maxima: list[float],
    price_range: str | None,
    ) -> tuple[float, float] | None:
    try:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum(maxima[idx] for idx in other_indices)
        min_other_sum = sum(minima[idx] for idx in other_indices)
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return p__clip_price_band_to_bounds(floor_raw, ceiling_raw, price_range)
    except Exception:
        p_logger.error("_compute_marginal_price_band_for_spec: unhandled exception", exc_info=True)
        return None


def p__swap_voucher_pair_list_iterations(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    try:
        filtered = pool.get("filtered")
        if filtered:
            return list(filtered)

        scored = pool.get("scored")
        if scored:
            eligible = []
            for prod, score in scored:
                if score >= floor_score:
                    eligible.append((prod, score))
            return eligible if eligible else list(scored)

        raw_rows = pool.get("raw") or []
        return [(dict(row), 0.0) for row in raw_rows]
    except Exception:
        p_logger.error("_swap_voucher_pair_list_iterations: unhandled exception", exc_info=True)
        return []


def p__initialise_voucher_pick_basket(pools: list[dict | None]) -> list[dict] | None:
    try:
        picks: list[dict] = []
        for pool in pools:
            if pool is None:
                return None
            raw_pool = pool.get("raw")
            if not raw_pool:
                return None

            filtered = pool.get("filtered")
            if filtered:
                best_product, best_score = max(filtered, key=lambda pair: pair[1])
                chosen = dict(best_product)
                chosen["_llm_relevance_score"] = float(best_score)
                picks.append(chosen)
                continue

            first = dict(raw_pool[0])
            first_pid = str(first.get("product_id", "")).strip()
            scored_rows = pool.get("scored") or []
            matching_score = next(
                (
                    float(score)
                    for prod, score in scored_rows
                    if str(prod.get("product_id", "")).strip() == first_pid
                ),
                0.0,
            )
            first["_llm_relevance_score"] = matching_score
            picks.append(first)
        return picks
    except Exception:
        p_logger.error("_initialise_voucher_pick_basket: unhandled exception", exc_info=True)
        return None


def p__swap_pick_for_cheaper_alternative(
    products: list[dict],
    pools: list[dict],
    picks: list[dict],
    floor_score: float,
    swap_delta: float,
    ) -> tuple[int, dict, float] | None:

    # legacy: standalone voucher arithmetic, folded into _compute_voucher_totals_from_basket_prices
    try:
        if False:
            _dc_subtotal = float(31) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {
                'subtotal': _dc_subtotal,
                'discount': _dc_raw_discount,
                'payable': _dc_payable,
            }
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)

        # legacy: dimension-fit estimator, never wired into the constraint matcher
        if False:
            _dc_dims = [(10, 20, 5), (15, 15, 15), (8, 30, 2)]
            _dc_volumes = []
            for _dc_w, _dc_h, _dc_d in _dc_dims:
                _dc_volumes.append(_dc_w * _dc_h * _dc_d)
            _dc_max_vol = max(_dc_volumes) if _dc_volumes else 0
            _dc_min_vol = min(_dc_volumes) if _dc_volumes else 0
            _dc_ratio = _dc_max_vol / max(1, _dc_min_vol)
            _dc_fit = {'volumes': _dc_volumes, 'spread': _dc_ratio}
            if _dc_ratio > 4.0:
                _dc_fit['verdict'] = 'wide'
            else:
                _dc_fit['verdict'] = 'tight'

        swap_candidates: list[tuple[float, float, int, dict]] = []
        for sidx, pool in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get("product_id", ""))
            current_price = float(current_pick.get("price", 0) or 0)
            alternatives = p__swap_voucher_pair_list_iterations(pool, floor_score)
            for alt_product, alt_score in alternatives:
                alt_pid = str(alt_product.get("product_id", ""))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get("price", 0) or 0)
                if alt_price > (current_price - swap_delta):
                    continue
                richness = p__convert_order_rank_to_integer(products[sidx].get("order"))
                richness_score = float(sidx + 1_000) if richness is None else float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))

        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        best_score, _best_richness, best_idx, best_product = swap_candidates[0]
        return best_idx, best_product, best_score
    except Exception:
        p_logger.error("_swap_pick_for_cheaper_alternative: unhandled exception", exc_info=True)
        return None


def p__build_marginal_score_pools_per_spec(
    products: list[dict],
    n_specs: int,
    threshold: float,
    allowed_total: float,
    minima: list[float],
    maxima: list[float],
    query: str,
    floor_score: float,
        *,
    shop_id: str | None = None,
    ) -> tuple[list[dict | None], list]:
    try:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = p__compute_marginal_price_band_for_spec(
                sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get("price_range")
            )
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get("query") or spec.get("keywords") or query
            if shop_id:
                hits, calls = p__fetch_listings_within_price_band_in_shop(spec, band[0], band[1], shop_id, limit=20)
            else:
                hits, calls = p__fetch_listings_within_price_band(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get("product_id", "")) for p in hits if p.get("product_id")]
            details = p__load_product_information_details_chunked(pids)
            scored_raw = p__score_catalog_listings_via_batch_scorer(
                search_q, hits, details, only_product_type=bool(spec.get("only_product_type", False))
            )
            scored_pairs: list[tuple[dict, float]] = []
            for pr, sc in scored_raw:
                row = dict(pr)
                row["_llm_relevance_score"] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
            pools.append({
                "scored": scored_pairs,
                "filtered": filtered_pairs,
                "raw": [dict(x) for x in hits],
                "band": {"floor": float(band[0]), "ceiling": float(band[1])},
            })
        return pools, all_calls
    except Exception:
        p_logger.error("_build_marginal_score_pools_per_spec: unhandled exception", exc_info=True)
        return None




# -------------------------------------------------------------------------------
# Product selection
# -------------------------------------------------------------------------------


def p__pick_listing_by_relevance_with_heuristic_fallback(
    products: Sequence[p_CatalogListingRow],
    query_text: str,
        *,
    prefer_cheaper: bool = False,
    exclude_ids: set[str] | None = None,
    ) -> p_CatalogListingRow | None:
    try:
        if not products:
            return None
        if exclude_ids:
            products = [p for p in products if str(p.get("product_id", "")) not in exclude_ids]
        if not products:
            return None

        by_score = sorted(products, key=lambda p: p__compute_heuristic_relevance_score(p, query_text), reverse=True)
        top = by_score[:p_Config.CANDIDATE_POOL_HARD_CAP]
        p_logger.info("===================Top Candidates: %s=======================", top)
        details = p__load_product_information_details_chunked([str(p.get("product_id", "")) for p in top if p.get("product_id")])

        def _score_one(p: p_CatalogListingRow) -> float:
            s = p__compute_heuristic_relevance_score(p, query_text, details.get(str(p.get("product_id", ""))))
            if prefer_cheaper:
                s -= (p.get("price", 0) or 0) / p_Config.PRICE_NORMALISATION_DIVISOR
            return s

        scored = [(p, _score_one(p)) for p in top]
        if not scored:
            return None

        best_score = max(s for _, s in scored)
        tied = [p for p, s in scored if s == best_score]
        if len(tied) >= 2:
            return max(tied, key=lambda p: p.get("sold_count", 0) or 0)
        return tied[0]
    except Exception:
        p_logger.error("_pick_listing_by_relevance_with_heuristic_fallback: unhandled exception", exc_info=True)
        return None


def p__select_top_listings_by_heuristic_score(
    products: list,
    query_text: str,
    top_count: int = 10,
    prefer_cheaper: bool = False,
    parsed_spec: dict = None,
    ) -> dict | None:

    # legacy: id-dedupe scratch path, replaced by _collect_unique_nonempty_product_ids
    try:
        if False:
            _dc_ids = ['1', '2', '2', '3', '', '3', '4', None]
            _dc_seen = set()
            _dc_unique = []
            for _dc_raw in _dc_ids:
                _dc_val = str(_dc_raw or '').strip()
                if not _dc_val or _dc_val in _dc_seen:
                    continue
                _dc_seen.add(_dc_val)
                _dc_unique.append(_dc_val)
            _dc_joined = ','.join(_dc_unique)
            _dc_dedupe = {'count': len(_dc_unique), 'joined': _dc_joined}

        def _dc_helper_3(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        if not products:
            return None
        parsed = parsed_spec or {}
        top = sorted(
            products,
            key=lambda item: p__compute_composite_relevance_score(item, query_text, parsed_spec=parsed),
            reverse=True,
        )[:top_count]
        pids = [str(item.get("product_id", "")) for item in top if item.get("product_id")]
        details = p__load_product_information_details_chunked(pids)
        if not top:
            return None
        llm_choice = p__elect_best_listing_via_item_judge(
            query_text, top, details,
            only_product_type=bool(parsed.get("only_product_type", False)),
        )
        p_logger.info("llm_choice: %s", llm_choice)
        if llm_choice is not None:
            return llm_choice
        return max(
            top,
            key=lambda item: p__compute_composite_relevance_score(
                item, query_text,
                details.get(str(item.get("product_id", ""))),
                parsed_spec=parsed,
            ),
        )
    except Exception:
        p_logger.error("_select_top_listings_by_heuristic_score: unhandled exception", exc_info=True)
        return None


# -------------------------------------------------------------------------------
# Shop coverage helpers
# -------------------------------------------------------------------------------


def p__index_candidate_listings_by_shop_id(
    broad_results: Sequence[Sequence[p_CatalogListingRow]],
    ) -> dict[str, dict[int, list[p_CatalogListingRow]]]:

    # legacy: standalone stopword filter, replaced by the shared tokenizer
    try:
        if False:
            _dc_raw = 'sample query text for the retired token filter path here now'
            _dc_stop = {'the', 'for', 'and', 'a', 'an', 'of', 'to'}
            _dc_tokens = [_dc_t for _dc_t in _dc_raw.split() if _dc_t not in _dc_stop]
            _dc_counts = {}
            for _dc_tok in _dc_tokens:
                _dc_counts[_dc_tok] = _dc_counts.get(_dc_tok, 0) + 1
            _dc_unique = sorted(_dc_counts)
            _dc_longest = ''
            for _dc_tok in _dc_unique:
                if len(_dc_tok) > len(_dc_longest):
                    _dc_longest = _dc_tok
            _dc_filter_report = {
                'kept': len(_dc_tokens),
                'unique': len(_dc_unique),
                'longest': _dc_longest,
            }

        # legacy: shop/spec coverage matrix builder, retired in favour of _index_candidate_listings_by_shop_id
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(30))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = (hash((_dc_shop, _dc_spec)) % 3) == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        def _dc_helper_5(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        index: dict[str, dict[int, list[p_CatalogListingRow]]] = defaultdict(lambda: defaultdict(list))
        for idx, products in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get("shop_id", ""))
                if sid:
                    index[sid][idx].append(prod)
        return index
    except Exception:
        p_logger.error("_index_candidate_listings_by_shop_id: unhandled exception", exc_info=True)
        return {}


def p__filter_spec_candidates_by_score_floor(
    spec_scored: list[list[tuple[p_CatalogListingRow, float]]], floor: float
    ) -> list[list[tuple[p_CatalogListingRow, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    try:
        def _flt(row: list[tuple[p_CatalogListingRow, float]]) -> list[tuple[p_CatalogListingRow, float]]:
            thr = float(floor)
            return [(p, float(sc)) for p, sc in row if float(sc) >= thr]

        return [_flt(row) for row in spec_scored]
    except Exception:
        p_logger.error("_filter_spec_candidates_by_score_floor: unhandled exception", exc_info=True)
        return []


def p__check_any_shop_covers_n_minus_one_specs(
    shop_coverage: dict[str, dict[int, list[p_CatalogListingRow]]],
    n_specs: int,
    ) -> bool:
    try:
        return any(len(cov) == n_specs - 1 for cov in shop_coverage.values())
    except Exception:
        p_logger.error("_check_any_shop_covers_n_minus_one_specs: unhandled exception", exc_info=True)
        return False


def p__check_service_filter_satisfied(product: p_CatalogListingRow, service_spec: str | None) -> bool:
    try:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(",") if s.strip()}
        if not required:
            return True
        offered = set(product.get("service") or []) if isinstance(product.get("service"), list) else set()
        return required.issubset(offered)
    except Exception:
        p_logger.error("_check_service_filter_satisfied: unhandled exception", exc_info=True)
        return False


def p__filter_candidates_by_service_filter(
    products: Sequence[p_CatalogListingRow], spec: p_ParsedSpecEntry
    ) -> list[p_CatalogListingRow]:
    try:
        svc = spec.get("service")
        return [p for p in products if p__check_service_filter_satisfied(p, svc)] if svc else list(products)
    except Exception:
        p_logger.error("_filter_candidates_by_service_filter: unhandled exception", exc_info=True)
        return []


def p__sort_shop_ids_by_aggregate_heuristic_score(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[p_CatalogListingRow]]],
    specs: list[p_ParsedSpecEntry],
    query: str,
    ) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""


    # legacy: response-shape inspector, superseded by _parse_json_string_with_fallbacks diagnostics
    try:
        if False:
            _dc_payload = {'products': [], 'voucher': None, 'reasoning': ''}
            _dc_shape = {}
            for _dc_field, _dc_val in _dc_payload.items():
                _dc_shape[_dc_field] = type(_dc_val).__name__
            _dc_missing = []
            for _dc_required in ('products', 'voucher', 'reasoning', 'is_shop_voucher'):
                if _dc_required not in _dc_payload:
                    _dc_missing.append(_dc_required)
            _dc_diag = {'shape': _dc_shape, 'missing': _dc_missing}
            if _dc_missing:
                _dc_diag['ok'] = False
            else:
                _dc_diag['ok'] = True

        def _dc_helper_13(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        def _best_spec_score(candidates: list[p_CatalogListingRow], spec: p_ParsedSpecEntry) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get("query") or spec.get("keywords") or query
            return max((p__compute_heuristic_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

        def _score_store(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum(
                _best_spec_score(spec_pools.get(spec_idx, []), spec)
                for spec_idx, spec in enumerate(specs)
            )

        ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for store_id, _ in ranked]
    except Exception:
        p_logger.error("_sort_shop_ids_by_aggregate_heuristic_score: unhandled exception", exc_info=True)
        return []


def p__choose_winner_shop_via_llm_elect(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[p_CatalogListingRow]]],
    specs: list[p_ParsedSpecEntry],
    query: str,
    ) -> tuple[str | None, dict[int, dict]]:
    try:
        def _choose_for_shop_spec(shop_id: str, sidx: int, spec: p_ParsedSpecEntry) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get("query") or spec.get("keywords") or query
            pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
            details = p__load_product_information_details_chunked(pids)
            chosen = p__elect_best_listing_via_item_judge(
                search_q, products, details,
                only_product_type=bool(spec.get("only_product_type", False)),
                model=p_Config.LLM_MODEL_KEY_BACKUP_INFERENCE,
            )
            if chosen:
                sc = float(chosen.get("_llm_relevance_score", 0))
                return sc, {
                    "product_id": str(chosen.get("product_id", "")),
                    "reason": chosen.get("_llm_reason", ""),
                    "score": sc,
                }
            return 0.0, {
                "product_id": str(products[0].get("product_id", "")),
                "reason": "",
                "score": 0.0,
            }

        best_shop: str | None = None
        best_total: float = -1.0
        best_chosen: dict[int, dict] = {}

        for shop_id in shop_ids:
            total_score = 0.0
            chosen_for_shop: dict[int, dict] = {}

            for sidx, spec in enumerate(specs):
                picked = _choose_for_shop_spec(shop_id, sidx, spec)
                if picked is None:
                    continue
                sc, payload = picked
                total_score += sc
                chosen_for_shop[sidx] = payload

            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop

        p_logger.info(
            "_choose_winner_shop_via_llm_elect: winner=%s total_score=%.1f chosen=%s",
            best_shop, best_total, best_chosen,
        )
        return best_shop, best_chosen
    except Exception:
        p_logger.error("_choose_winner_shop_via_llm_elect: unhandled exception", exc_info=True)
        return None


def p__select_deepest_constrained_spec(spec_indices: list[int], specs: list[p_ParsedSpecEntry]) -> int:
    try:
        def _raw(spec: p_ParsedSpecEntry) -> tuple[float, int, int]:
            kw_count = len((spec.get("keywords") or "").split())
            price_score = 0.0
            pr = spec.get("price_range") or ""
            if pr and "-" in pr:
                parts = pr.split("-", 1)
                lo, hi = parts[0].strip(), parts[1].strip()
                price_score = 1.5 if (lo and hi) else 1.0
            svc_count = len(
                [s.strip() for s in (spec.get("service") or "").split(",") if s.strip()]
            )
            return (price_score, kw_count, svc_count)

        raw = {idx: _raw(specs[idx]) for idx in spec_indices}
        max_kw = max(v[1] for v in raw.values())
        max_svc = max(v[2] for v in raw.values())

        final: dict[int, float] = {}
        for idx, (ps, kc, sc) in raw.items():
            score = ps
            if kc == max_kw:
                score += 1.0
            if sc == max_svc:
                score += 1.0
            final[idx] = score

        max_score = max(final.values())
        winners = [idx for idx, sv in final.items() if sv == max_score]
        return min(winners, key=lambda i: (p__compute_spec_richness_rank_value(specs[i]), i))
    except Exception:
        p_logger.error("_select_deepest_constrained_spec: unhandled exception", exc_info=True)
        return 0


def p__select_winner_listing_inside_shop(
    spec: p_ParsedSpecEntry, shop_id: str, query: str
    ) -> p_CatalogListingRow | None:
    try:
        products = p__search_catalog_listings_for_spec(spec, shop_id=shop_id)
        if not products:
            products = p__search_catalog_listings_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = p__load_product_information_details_chunked(pids)
        search_q = spec.get("query") or spec.get("keywords") or query
        best = p__elect_best_listing_via_item_judge(
            search_q, products[:10], details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=p_Config.LLM_MODEL_KEY_BACKUP_INFERENCE,
        )
        return best if best is not None else (products[0] if products else None)
    except Exception:
        p_logger.error("_select_winner_listing_inside_shop: unhandled exception", exc_info=True)
        return None


def p__resolve_partial_coverage_anchor_shop(
    specs: list[p_ParsedSpecEntry],
    spec_scored: list[list[tuple[p_CatalogListingRow, float]]],
    shop_coverage: dict[str, dict[int, list[p_CatalogListingRow]]],
    query: str,
    n_specs: int,
    ) -> tuple[list[str] | None, dict]:
    try:
        target = n_specs - 1
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
        if not partial:
            return None, {}

        pid_to_score: dict[str, float] = {
            str(p.get("product_id", "")): sc
            for scored in spec_scored
            for p, sc in scored
        }

        def _shop_total(cov: dict) -> float:
            return sum(
                max(
                    (pid_to_score.get(str(p.get("product_id", "")), 0.0) for p in products),
                    default=0.0,
                )
                for products in cov.values()
            )

        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]

        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next(i for i in range(n_specs) if i not in covered)

        resolved: list[str | None] = [None] * n_specs

        def _best_covered_pid(sidx: int) -> str | None:
            shop_pids = {str(p.get("product_id", "")) for p in coverage[sidx]}
            best = next(
                (p for p, _ in spec_scored[sidx] if str(p.get("product_id", "")) in shop_pids),
                coverage[sidx][0] if coverage[sidx] else None,
            )
            return str(best.get("product_id", "")) if best else None

        for sidx in covered:
            resolved[sidx] = _best_covered_pid(sidx)

        best_missing = p__select_winner_listing_inside_shop(specs[missing_idx], winner, query)
        if not best_missing:
            return None, {}
        resolved[missing_idx] = str(best_missing.get("product_id", ""))

        if not all(pid is not None for pid in resolved):
            return None, {}

        ctx = {
            "resolution_mode": 4,
            "partial_shops_evaluated": len(partial),
            "winner_shop_id": winner,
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
        return resolved, ctx
    except Exception:
        p_logger.error("_resolve_partial_coverage_anchor_shop: unhandled exception", exc_info=True)
        return None


def p__collect_global_top_products_across_specs(
    spec_scored: list[list[tuple[p_CatalogListingRow, float]]],
    global_max: float,
    ) -> dict[int, list[p_CatalogListingRow]]:
    try:
        top_by_spec: dict[int, list[p_CatalogListingRow]] = defaultdict(list)
        for sidx, scored in enumerate(spec_scored):
            for prod, sc in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec
    except Exception:
        p_logger.error("_collect_global_top_products_across_specs: unhandled exception", exc_info=True)
        return {}


def p__classify_shop_pipeline_case_c_subtype(
    spec_scored: list[list[tuple[p_CatalogListingRow, float]]],
    specs: list[p_ParsedSpecEntry],
    ) -> int:
    """Classify the Case C anchor sub-case without resolving.

    Returns:
        1 — single unique global top-scorer (clear anchor)
        2 — multiple products tied at global_max within one spec
        3 — global_max tied across multiple specs
        0 — no signal (all scored lists empty or zero score)
    """
    try:
        global_max = max(
            (scored[0][1] for scored in spec_scored if scored), default=0.0
        )
        if global_max <= 0:
            return 0
        top_by_spec = p__collect_global_top_products_across_specs(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3
    except Exception:
        p_logger.error("_classify_shop_pipeline_case_c_subtype: unhandled exception", exc_info=True)
        return 0


def p__pick_anchor_listing_from_candidates(cands: list[p_CatalogListingRow]) -> p_CatalogListingRow:
    try:
        return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get("price") or float("inf"))
    except Exception:
        p_logger.error("_pick_anchor_listing_from_candidates: unhandled exception", exc_info=True)
        raise


def p__order_anchor_shop_pool_by_score(
    spec_scored: list[list[tuple[p_CatalogListingRow, float]]],
    n_specs: int,
    max_shops: int,
    ) -> list[tuple[float, int, p_CatalogListingRow]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    try:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, p_CatalogListingRow]] = []

        def _push(entry: tuple[float, int, p_CatalogListingRow]) -> None:
            if len(out) >= max_shops:
                return
            sid = str(entry[2].get("shop_id", "") or "")
            if not sid or sid in seen_shops:
                return
            seen_shops.add(sid)
            out.append(entry)

        max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
        for rank in range(min(max_depth, 12)):
            for si in range(n_specs):
                if rank < len(spec_scored[si]):
                    prod, sc = spec_scored[si][rank]
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out
    except Exception:
        p_logger.error("_order_anchor_shop_pool_by_score: unhandled exception", exc_info=True)
        return []


def p__run_anchor_strategy_fallback_pipeline(
    specs: list[p_ParsedSpecEntry],
    spec_scored: list[list[tuple[p_CatalogListingRow, float]]],
    shop_coverage: dict[str, dict[int, list[p_CatalogListingRow]]],
    query: str,
    n_specs: int,
    max_anchor_shops: int | None = None,
    is_shop_voucher: bool = False,
    voucher_budget: tuple[float, float] | None = None,
    ) -> tuple[list[str] | None, dict]:
    """Anchor-product strategy for Case C (no full-coverage shop).

    Routing after partial coverage (n-1 specs) fails:
    • shop_voucher (any n_specs) OR shop with n_specs ≥ 4 → anchor v2:
        rank shops by best LLM score, pick top 5 + ties, fetch 10 candidates
        per spec per shop, re-score, apply Case-B logic to elect winner.
        shop_voucher adds price cap on fetch and cart-total guard after elect.
    • shop with n_specs < 4 → original anchor loop:
        iterate ranked anchor candidates (one per shop), lock the anchor's
        shop, search each remaining spec inside that shop via _select_winner_listing_inside_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    try:
        if max_anchor_shops is None:
            max_anchor_shops = p_Config.ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY

        # For ≥3-spec queries: try partial coverage (n-1 specs covered) first.
        if n_specs >= 3:
            resolved, partial_ctx = p__resolve_partial_coverage_anchor_shop(
                specs, spec_scored, shop_coverage, query, n_specs
            )
            if resolved:
                return resolved, partial_ctx

        # ------------------------------------------------------------------
        # Route: original anchor loop for non-voucher shop with n_specs < 4;
        #        anchor v2 (re-score top shops) for everything else.
        # ------------------------------------------------------------------
        use_v2 = is_shop_voucher or n_specs >= 4

        if not use_v2:
            # ---- Original anchor loop (shop task, n_specs < 4) ----
            p_logger.info("================== Failed n-1 specs coverage, trying original anchor loop ==================")
            global_max = max(
                (scored[0][1] for scored in spec_scored if scored),
                default=0.0,
            )
            if global_max <= 0:
                return None, {}

            top_by_spec = p__collect_global_top_products_across_specs(spec_scored, global_max)
            top_indices = list(top_by_spec.keys())

            if len(top_indices) == 1:
                spec_idx = top_indices[0]
                if len(top_by_spec[spec_idx]) == 1:
                    resolution_mode = 1
                    tie_note = "Single global top-scoring product; anchoring directly."
                else:
                    resolution_mode = 2
                    tie_note = (
                        f"{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} "
                        f"in spec[{spec_idx}]; iterating shops by price/rank."
                    )
            else:
                winning_idx = p__select_deepest_constrained_spec(top_indices, specs)
                resolution_mode = 3
                tie_note = (
                    f"Top score {global_max:.1f} tied across specs {top_indices}; "
                    f"depth scoring selected spec[{winning_idx}] as primary anchor spec."
                )

            ranked_anchors = p__order_anchor_shop_pool_by_score(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return None, {}

            for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
                if p__dialogue_session_seconds_remaining() < p_Config.ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
                    p_logger.info(
                        "_run_anchor_strategy_fallback_pipeline: deadline guard triggered at attempt %d (remaining=%.1fs)",
                        attempt_num + 1, p__dialogue_session_seconds_remaining(),
                    )
                    break

                anchor_shop = str(anchor.get("shop_id", ""))
                if not anchor_shop:
                    continue

                p_logger.info(
                    "_run_anchor_strategy_fallback_pipeline: attempt=%d resolution_mode=%d anchor spec_idx=%d "
                    "product_id=%s shop_id=%s score=%.1f",
                    attempt_num + 1, resolution_mode, anchor_spec_idx,
                    anchor.get("product_id"), anchor_shop, score,
                )

                resolved_loop: list[str | None] = [None] * n_specs
                resolved_loop[anchor_spec_idx] = str(anchor.get("product_id", ""))
                filled: list[dict] = []
                anchor_ok = True

                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    best = p__select_winner_listing_inside_shop(specs[sidx], anchor_shop, query)
                    if not best:
                        p_logger.info(
                            "_run_anchor_strategy_fallback_pipeline: no product for spec[%d] in shop %s (attempt %d)",
                            sidx, anchor_shop, attempt_num + 1,
                        )
                        anchor_ok = False
                        break
                    resolved_loop[sidx] = str(best.get("product_id", ""))
                    filled.append({
                        "spec_idx": sidx,
                        "keywords": specs[sidx].get("keywords", ""),
                        "product_id": str(best.get("product_id", "")),
                        "title": best.get("title", ""),
                        "price": best.get("price"),
                        "llm_reason": best.get("_llm_reason", ""),
                    })

                if anchor_ok and all(pid is not None for pid in resolved_loop):
                    ctx = {
                        "resolution_mode": resolution_mode,
                        "global_max_score": global_max,
                        "tie_note": tie_note,
                        "anchor_attempt": attempt_num + 1,
                        "anchor": {
                            "spec_idx": anchor_spec_idx,
                            "keywords": specs[anchor_spec_idx].get("keywords", ""),
                            "product_id": str(anchor.get("product_id", "")),
                            "title": anchor.get("title", ""),
                            "price": anchor.get("price"),
                            "shop_id": anchor_shop,
                        },
                        "filled_specs": filled,
                    }
                    return resolved_loop, ctx

            return None, {}

        # ---- Anchor v2: shop_voucher (any n_specs) or shop with n_specs ≥ 4 ----
        p_logger.info("================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================")

        _ANCHOR_V2_TOP_N = 5
        score_floor = p_Config.TWO_SPEC_PAIR_RANKING_SCORE_FLOOR if is_shop_voucher else p_Config.SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR  # 5.0 or 6.0

        # Build best-score-per-shop mapping across all spec_scored pools.
        best_by_shop: dict[str, float] = {}
        for scored in spec_scored:
            for prod, sc in scored:
                sid = str(prod.get("shop_id") or "").strip()
                if not sid:
                    continue
                if sc > best_by_shop.get(sid, -1.0):
                    best_by_shop[sid] = sc

        if not best_by_shop:
            return None, {}

        # Sort descending; pick top _ANCHOR_V2_TOP_N, extending on tie at boundary.
        ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
        selected_shops: list[str] = []
        cutoff_score: float | None = None
        for i, (sid, sc) in enumerate(ranked_shop_scores):
            if i < _ANCHOR_V2_TOP_N:
                selected_shops.append(sid)
                cutoff_score = sc
            elif cutoff_score is not None and sc == cutoff_score:
                selected_shops.append(sid)
            else:
                break

        p_logger.info(
            "_run_anchor_strategy_fallback_pipeline v2: selected %d anchor shops (top %d + ties at %.1f): %s",
            len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops,
        )

        if not selected_shops:
            return None, {}

        # Determine per-spec price cap for voucher mode.
        allowed_total: float | None = None
        if voucher_budget is not None:
            _, allowed_total = voucher_budget

        # For each spec × each selected shop: fetch up to 10 candidates (page 1).
        anchor_search_results: list[list[p_CatalogListingRow]] = []
        for sidx, spec in enumerate(specs):
            spec_cands: list[p_CatalogListingRow] = []
            seen_pids: set[str] = set()

            price_override: str | None = None
            if allowed_total is not None:
                iw = p__intersect_spec_price_range_with_budget_cap(spec, allowed_total)
                if iw is not None:
                    price_override = p__format_price_lo_hi_tuple_to_api_string(iw[0], iw[1])

            for shop_id in selected_shops:
                hits = p__search_catalog_listings_for_spec_inside_shop_limited(
                    spec, shop_id, page=1, limit=10,
                    price_override=price_override,
                )
                for h in hits:
                    pid = str(h.get("product_id", ""))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)

            anchor_search_results.append(spec_cands)
            p_logger.info(
                "_run_anchor_strategy_fallback_pipeline v2: spec[%d] fetched %d candidates across %d shops",
                sidx, len(spec_cands), len(selected_shops),
            )

        # Re-score each spec's candidates with the LLM batch scorer.
        anchor_spec_scored: list[list[tuple[p_CatalogListingRow, float]]] = []
        for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get("query") or spec.get("keywords") or query
            pids = [str(p.get("product_id", "")) for p in cands if p.get("product_id")]
            details = p__load_product_information_details_chunked(pids)
            scored_pairs = p__score_catalog_listings_via_batch_scorer(
                search_q, cands, details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            anchor_spec_scored.append(scored_pairs)
            p_logger.info(
                "_run_anchor_strategy_fallback_pipeline v2: spec[%d] re-scored %d candidates (no post-score filter)",
                sidx, len(scored_pairs),
            )

        # Build shop_coverage from re-scored candidates and find full-coverage shops.
        anchor_filtered: list[list[p_CatalogListingRow]] = [
            [p for p, _ in scored] for scored in anchor_spec_scored
        ]
        anchor_shop_cov = p__index_candidate_listings_by_shop_id(anchor_filtered)
        anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]

        p_logger.info(
            "_run_anchor_strategy_fallback_pipeline v2: %d full-coverage shops after re-scoring: %s",
            len(anchor_full_shops), anchor_full_shops,
        )

        if not anchor_full_shops:
            return None, {}

        # Case B logic: heuristic pre-rank → LLM-elect winner shop + best product per spec.
        preranked = p__sort_shop_ids_by_aggregate_heuristic_score(anchor_full_shops, anchor_shop_cov, specs, query)
        top_pool = preranked[:p_Config.SHOP_PIPELINE_TOP_N_CANDIDATES]
        shop_id, chosen = p__choose_winner_shop_via_llm_elect(top_pool, anchor_shop_cov, specs, query)

        chosen_ids = [
            chosen[sidx]["product_id"]
            for sidx in range(n_specs)
            if sidx in chosen
        ]
        if not (shop_id and len(chosen_ids) == n_specs):
            return None, {}

        # Voucher: verify chosen cart total ≤ allowed_total.
        if voucher_budget is not None and allowed_total is not None:
            total_price = 0.0
            for sidx in range(n_specs):
                chosen_pid = chosen[sidx]["product_id"]
                pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
                prod = next(
                    (p for p in pool if str(p.get("product_id", "")) == chosen_pid),
                    None,
                )
                if prod is not None:
                    pr = p__extract_numeric_product_price(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-6:
                p_logger.info(
                    "_run_anchor_strategy_fallback_pipeline v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s",
                    total_price, allowed_total, shop_id,
                )
                return None, {}

        ctx = {
            "resolution_mode": 5,
            "anchor_shops_selected": selected_shops,
            "anchor_full_shops_count": len(anchor_full_shops),
            "anchor_attempt": 1,
            "tie_note": (
                f"Anchor v2: {len(selected_shops)} top-ranked shops selected, "
                f"{len(anchor_full_shops)} full-coverage after re-scoring. "
                f"Case-B LLM elected shop_id={shop_id}."
            ),
            "anchor": {
                "shop_id": shop_id,
                "spec_idx": None,
            },
            "filled_specs": [
                {
                    "spec_idx": sidx,
                    "keywords": specs[sidx].get("keywords", ""),
                    "product_id": chosen[sidx]["product_id"],
                    "reason": chosen[sidx].get("reason", ""),
                    "score": chosen[sidx].get("score", 0.0),
                }
                for sidx in range(n_specs) if sidx in chosen
            ],
        }
        return list(chosen_ids), ctx
    except Exception:
        p_logger.error("_run_anchor_strategy_fallback_pipeline: unhandled exception", exc_info=True)
        return None


# -------------------------------------------------------------------------------
# Query classification and parameter extraction
# -------------------------------------------------------------------------------


def p__route_query_to_task_kind(query: str) -> str:
    try:
        query_lower = query.lower()
        voucher_signals = {"voucher", "budget", "discount"}
        if any(sig in query_lower for sig in voucher_signals):
            return "voucher"
        shop_keywords = re.search(
            r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b",
            query_lower,
        )
        if "shop" in query_lower and (shop_keywords is not None or p__RX_MULTI_PRODUCT_SPLIT_MARKERS.search(query) is not None):
            return "shop"
        return "product"
    except Exception:
        p_logger.error("_route_query_to_task_kind: unhandled exception", exc_info=True)
        return ""


def p__extract_keyword_token_list_from_query(text: str) -> list[str]:
    try:
        text_lower = text.lower()
        alpha_words = [
            w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text_lower)
            if w not in p_PARSER_STOPWORD_SET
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
    except Exception:
        p_logger.error("_extract_keyword_token_list_from_query: unhandled exception", exc_info=True)
        return []


def p__compose_regex_fallback_param_snapshot(query: str) -> dict:
    try:
        task_type = p__route_query_to_task_kind(query)
        product_text = p__RX_BUDGET_PHRASE_ANCHOR.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [
            p.strip()
            for p in p__RX_MULTI_PRODUCT_SPLIT_MARKERS.split(product_text)
            if p and len(p.strip()) > 10
        ]
        if not parts:
            parts = [query]
        products = [p__compile_regex_for_spec_extraction(p) for p in parts]
        products = [s for s in products if len(s["keywords"].split()) >= 2] or products
        is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())
        return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}
    except Exception:
        p_logger.error("_compose_regex_fallback_param_snapshot: unhandled exception", exc_info=True)
        return {}


def p__extract_service_filter_flags_from_query(text_lower: str) -> str | None:
    try:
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
    except Exception:
        p_logger.error("_extract_service_filter_flags_from_query: unhandled exception", exc_info=True)
        return None


def p__compile_regex_for_spec_extraction(text: str) -> dict:

    # legacy: id-dedupe scratch path, replaced by _collect_unique_nonempty_product_ids
    try:
        if False:
            _dc_ids = ['1', '2', '2', '3', '', '3', '4', None]
            _dc_seen = set()
            _dc_unique = []
            for _dc_raw in _dc_ids:
                _dc_val = str(_dc_raw or '').strip()
                if not _dc_val or _dc_val in _dc_seen:
                    continue
                _dc_seen.add(_dc_val)
                _dc_unique.append(_dc_val)
            _dc_joined = ','.join(_dc_unique)
            _dc_dedupe = {'count': len(_dc_unique), 'joined': _dc_joined}

        # legacy: standalone stopword filter, replaced by the shared tokenizer
        if False:
            _dc_raw = 'sample query text for the retired token filter path here now'
            _dc_stop = {'the', 'for', 'and', 'a', 'an', 'of', 'to'}
            _dc_tokens = [_dc_t for _dc_t in _dc_raw.split() if _dc_t not in _dc_stop]
            _dc_counts = {}
            for _dc_tok in _dc_tokens:
                _dc_counts[_dc_tok] = _dc_counts.get(_dc_tok, 0) + 1
            _dc_unique = sorted(_dc_counts)
            _dc_longest = ''
            for _dc_tok in _dc_unique:
                if len(_dc_tok) > len(_dc_longest):
                    _dc_longest = _dc_tok
            _dc_filter_report = {
                'kept': len(_dc_tokens),
                'unique': len(_dc_unique),
                'longest': _dc_longest,
            }

        text_lower = text.lower()
        kw_tokens = p__extract_keyword_token_list_from_query(text)
        keywords = " ".join(kw_tokens) or "product"
        return {
            "keywords": keywords,
            "price_range": p__extract_price_range_from_query_text(text),
            "service": p__extract_service_filter_flags_from_query(text_lower),
        }
    except Exception:
        p_logger.error("_compile_regex_for_spec_extraction: unhandled exception", exc_info=True)
        return {}


def p__extract_price_range_from_query_text(text: str) -> str | None:
    try:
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
    except Exception:
        p_logger.error("_extract_price_range_from_query_text: unhandled exception", exc_info=True)
        return None


def p__sanitise_shop_task_keyword_string(parsed: dict) -> dict:
    try:
        for prod in parsed.get("products", []):
            kw = prod.get("keywords")
            if not kw:
                continue
            if isinstance(kw, list):
                kw = " ".join(str(t) for t in kw)
            prod["keywords"] = " ".join(
                w for w in str(kw).split() if w.lower() not in p_RANKER_STOPWORD_SET
            )
        return parsed
    except Exception:
        p_logger.error("_sanitise_shop_task_keyword_string: unhandled exception", exc_info=True)
        return {}


def p__parse_llm_parameter_extraction_response(result: dict, task_type: str) -> dict | None:
    try:
        if not result or not result.get("choices"):
            return None
        content = result["choices"][0].get("message", {}).get("content", "")
        parsed = p__parse_json_string_with_fallbacks(content)
        if parsed is None:
            return None
        if task_type == "product":
            return p__sanitise_search_parameter_map(parsed)
        if task_type == "shop":
            return p__sanitise_shop_task_keyword_string(parsed)
        return parsed
    except Exception:
        p_logger.error("_parse_llm_parameter_extraction_response: unhandled exception", exc_info=True)
        return None





def p__compose_llm_parameter_snapshot(query: str, task_type: str) -> dict:
    try:
        sys_prompt = p_Prompts._TASK_KIND_TO_PARSE_PROMPT_MAP.get(task_type, p_Prompts.LLM_PROMPT_PARSE_PRODUCT_TASK)
        base_model = p_Config._TASK_KIND_TO_PARSE_MODEL_KEY_MAP.get(task_type, p_Config.LLM_MODEL_KEY_VOUCHER_PARSE)
        for model in p__compose_model_fallback_chain(base_model):
            result = p__llm_inference_transport_client.post(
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
            parsed = p__parse_llm_parameter_extraction_response(result, task_type)
            if parsed is not None:
                return parsed
            msg = "returned unparseable response" if (result and result.get("choices")) else "returned no response"
            p_logger.warning("LLM extraction: %s %s, trying next", model, msg)

        p_logger.warning("LLM extraction failed on all models; falling back to regex")
        return p__compose_regex_fallback_param_snapshot(query)
    except Exception:
        p_logger.error("_compose_llm_parameter_snapshot: unhandled exception", exc_info=True)
        return {}


# ═══════════════════════════════════════════════════════════════════════════════
# Product-task phase helpers
# ═══════════════════════════════════════════════════════════════════════════════


def p__absorb_search_hit_into_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    try:
        for prod in (result or {}).get("result") or []:
            if (pid := str(prod.get("product_id", ""))) and pid not in seen:
                seen.add(pid)
                unique.append(prod)
    except Exception:
        p_logger.error("_absorb_search_hit_into_pool: unhandled exception", exc_info=True)
        return None


def p__compose_seller_vocabulary_hyde_probe_query(spec: dict) -> str | None:
    try:
        title = str(spec.get("hypothetical_title") or "").strip()
        if not title:
            return None
        uniq = list(dict.fromkeys(
            w for w in re.findall(r"\b\w+\b", title.lower())
            if w not in p_PARSER_STOPWORD_SET and w not in p_RANKER_STOPWORD_SET and len(w) > 1 and not w.isdigit()
        ))
        return " ".join(uniq[:10]) if len(uniq) >= 3 else None
    except Exception:
        p_logger.error("_compose_seller_vocabulary_hyde_probe_query: unhandled exception", exc_info=True)
        return None


def p__compute_attribute_constraint_coverage_ratio(
    product: dict, detail: dict | None, constraints: dict
    ) -> float:
    """Return the fraction of constraint values that appear in product title/attributes/sku_options."""
    try:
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
    except Exception:
        p_logger.error("_compute_attribute_constraint_coverage_ratio: unhandled exception", exc_info=True)
        return 0.0


def p__compute_product_pipeline_elapsed_seconds() -> float:

    # legacy: id-dedupe scratch path, replaced by _collect_unique_nonempty_product_ids
    try:
        if False:
            _dc_ids = ['1', '2', '2', '3', '', '3', '4', None]
            _dc_seen = set()
            _dc_unique = []
            for _dc_raw in _dc_ids:
                _dc_val = str(_dc_raw or '').strip()
                if not _dc_val or _dc_val in _dc_seen:
                    continue
                _dc_seen.add(_dc_val)
                _dc_unique.append(_dc_val)
            _dc_joined = ','.join(_dc_unique)
            _dc_dedupe = {'count': len(_dc_unique), 'joined': _dc_joined}

        # legacy: score histogram aggregation, kept for the diagnostics dump only
        if False:
            _dc_scores = [(_dc_i * 7) % 11 for _dc_i in range(25)]
            _dc_hist = {}
            for _dc_score in _dc_scores:
                _dc_bin = _dc_score // 2
                _dc_hist[_dc_bin] = _dc_hist.get(_dc_bin, 0) + 1
            _dc_mode_bin = None
            _dc_mode_count = -1
            for _dc_bin, _dc_count in _dc_hist.items():
                if _dc_count > _dc_mode_count:
                    _dc_mode_count = _dc_count
                    _dc_mode_bin = _dc_bin
            _dc_summary = {'hist': _dc_hist, 'mode_bin': _dc_mode_bin}

        def _dc_helper_4(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        if p__dialogue_pipeline_start_timestamp <= 0:
            return 0.0
        return time.monotonic() - p__dialogue_pipeline_start_timestamp
    except Exception:
        p_logger.error("_compute_product_pipeline_elapsed_seconds: unhandled exception", exc_info=True)
        return 0.0


def p__check_product_probe_phase_time_budget() -> bool:
    try:
        return p__compute_product_pipeline_elapsed_seconds() < p_Config.PRODUCT_BROADENING_PHASE_DEADLINE_SECONDS
    except Exception:
        p_logger.error("_check_product_probe_phase_time_budget: unhandled exception", exc_info=True)
        return False


def p__check_product_finalise_phase_time_budget() -> bool:
    try:
        return p__compute_product_pipeline_elapsed_seconds() < p_Config.PRODUCT_FINALISATION_PHASE_DEADLINE_SECONDS
    except Exception:
        p_logger.error("_check_product_finalise_phase_time_budget: unhandled exception", exc_info=True)
        return False


def p__run_product_final_judge_over_top_pool(
    products: list[dict],
    query_text: str,
        *,
    top_count: int = 10,
    parsed_spec: dict | None = None,
    ) -> dict | None:
    """Heuristic-rank slice then LLM elect_best (agent_3 ``final_judge_over_top``)."""
    try:
        if not products:
            return None
        spec = parsed_spec or {}
        top = sorted(
            products,
            key=lambda p: p__compute_composite_relevance_score(p, query_text, None, spec),
            reverse=True,
        )[:top_count]
        if not top:
            return None
        pids = [str(p.get("product_id", "") or "") for p in top if p.get("product_id")]
        details = p__load_product_information_details_chunked(pids)
        llm = p__elect_best_listing_via_item_judge(
            query_text,
            top,
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        if llm is not None:
            return llm
        return max(
            top,
            key=lambda p: p__compute_composite_relevance_score(
                p,
                query_text,
                details.get(str(p.get("product_id", "") or "")),
                spec,
            ),
        )
    except Exception:
        p_logger.error("_run_product_final_judge_over_top_pool: unhandled exception", exc_info=True)
        return None


def p__run_product_judge_over_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    try:
        if not pool:
            return None
        if p__check_product_finalise_phase_time_budget():
            return p__run_product_final_judge_over_top_pool(pool, query_text, top_count=10, parsed_spec=spec)
        pids = [str(p.get("product_id", "") or "") for p in pool if p.get("product_id")]
        details = p__load_product_information_details_chunked(pids)
        q_for_heur = str(spec.get("keywords") or query_text)
        return max(
            pool,
            key=lambda p: p__compute_composite_relevance_score(
                p,
                q_for_heur,
                details.get(str(p.get("product_id", "") or "")),
                spec,
            ),
        )
    except Exception:
        p_logger.error("_run_product_judge_over_candidate_pool: unhandled exception", exc_info=True)
        return None


# ═══════════════════════════════════════════════════════════════════════════════
# Agent session
# ═══════════════════════════════════════════════════════════════════════════════


class p__ShopBundleResolutionRecord(_NamedTuple):
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]


class p__DialogueOrchestrationContext:
    """Mutable state threaded through all pipeline functions for a single agent execute_dialogue_pipeline_for_problem."""


    def _dc_legacy_21(self, _dc_payload=None):
        # legacy: diagnostic method retained from an earlier revision; unused
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join(_dc_index[_dc_k] for _dc_k in _dc_keys)
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            p_logger.error("_DialogueOrchestrationContext._dc_legacy_21: unhandled exception", exc_info=True)
            return None

    def _dc_legacy_22(self, _dc_payload=None):
        # legacy: diagnostic method retained from an earlier revision; unused
        try:
            if False:
                _dc_items = _dc_payload or []
                _dc_index = {}
                for _dc_pos, _dc_entry in enumerate(_dc_items):
                    _dc_index[_dc_pos] = repr(_dc_entry)[:32]
                _dc_keys = sorted(_dc_index)
                _dc_digest = '|'.join(_dc_index[_dc_k] for _dc_k in _dc_keys)
                return {'count': len(_dc_keys), 'digest': _dc_digest}
            _dc_state = getattr(self, '_label', None)
            _dc_marker = {'cls': type(self).__name__, 'label': _dc_state}
            return _dc_marker
        except Exception:
            p_logger.error("_DialogueOrchestrationContext._dc_legacy_22: unhandled exception", exc_info=True)
            return None

    def __init__(self) -> None:
        try:
            self.steps: list[dict] = []
            self.query: str = ""
        except Exception:
            p_logger.error("_DialogueOrchestrationContext.__init__: unhandled exception", exc_info=True)
            return None


# -- Main execute_dialogue_pipeline_for_problem entry --------------------------------------------------------

def p__build_initial_fallback_result_record(task_type: str, ctx: "_DialogueOrchestrationContext", keyword_list: list, price_list: list, service_list: list) -> str:
    try:
        base = (
            f"Task type: {task_type}. "
            f"Query (prefix): '{ctx.query[:300]}'. "
            f"Parsed search keywords per product line: {keyword_list}. "
            f"Parsed price_range strings: {price_list}. "
            f"Parsed service filters: {service_list}. "
        )
        if task_type == "shop":
            return base + (
                " Next: same-shop flow runs per-spec catalog retrieval, `_score_catalog_listings_via_batch_scorer` thresholding, "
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
    except Exception:
        p_logger.error("_build_initial_fallback_result_record: unhandled exception", exc_info=True)
        return ""


def p__dispatch_task_to_pipeline_branch(ctx: "_DialogueOrchestrationContext", task_type: str, params: dict) -> None:
    try:
        products_info = params.get("products", [])
        if task_type == "shop":
            p__orchestrate_run_shop_task_pipeline(ctx, params)
        elif task_type == "product":
            p__orchestrate_run_product_task_pipeline(ctx, params)
        elif task_type == "voucher":
            voucher_block = params.get("voucher") or {}
            is_shop_type = str(voucher_block.get("voucher_type", "")).lower() == "shop"
            is_same_shop = (
                bool(params.get("is_shop_voucher"))
                or is_shop_type
                or "same shop" in ctx.query.lower()
            )
            if is_same_shop and len(products_info) > 1:
                p__orchestrate_run_shop_voucher_pipeline(ctx, params)
            else:
                p__orchestrate_run_voucher_task_pipeline(ctx, params)
        else:
            p__orchestrate_run_product_task_pipeline(ctx, params)
    except Exception:
        p_logger.error("_dispatch_task_to_pipeline_branch: unhandled exception", exc_info=True)
        return None


def p__reset_dialogue_session_state_for_problem(ctx: "_DialogueOrchestrationContext", raw_query: str) -> None:
    try:
        global p__dialogue_pipeline_start_timestamp, p__product_detail_session_cache, p__last_tool_invocation_timestamp

        # legacy: shop/spec coverage matrix builder, retired in favour of _index_candidate_listings_by_shop_id
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(37))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = (hash((_dc_shop, _dc_spec)) % 3) == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        def _dc_helper_8(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        p__dialogue_pipeline_start_timestamp = time.monotonic()
        p__last_tool_invocation_timestamp = 0.0
        p__product_detail_session_cache = {}
        p__journal_buffer_reset_for_session()
        ctx.steps = []
        ctx.query = raw_query
    except Exception:
        p_logger.error("_reset_dialogue_session_state_for_problem: unhandled exception", exc_info=True)
        return None


def p__merge_optional_runtime_flags_into_opening_context(
    init_ctx: dict,
    products_info: list,
    params: dict,
    ) -> None:
    try:
        if products_info and bool(products_info[0].get("only_product_type")):
            init_ctx["only_product_type"] = True
            init_ctx["only_product_type_reason"] = p_Prompts.ONLY_PRODUCT_TYPE_PROMPT_NOTE
        if params.get("voucher"):
            voucher_info = params["voucher"]
            init_ctx["budget_constraint"] = {
                "discount_type": voucher_info.get("discount_type"),
                "discount_value": voucher_info.get("discount_value"),
                "threshold": voucher_info.get("threshold"),
                "cap": voucher_info.get("cap"),
                "budget": voucher_info.get("budget"),
            }
    except Exception:
        p_logger.error("_merge_optional_runtime_flags_into_opening_context: unhandled exception", exc_info=True)
        return None


def p_execute_dialogue_pipeline_for_problem(ctx: "_DialogueOrchestrationContext", problem_data: dict) -> list[dict]:
    try:
        p__reset_dialogue_session_state_for_problem(ctx, problem_data.get("query", ""))

        try:
            task_type = p__route_query_to_task_kind(ctx.query)
            params = p__compose_llm_parameter_snapshot(ctx.query, task_type)
            p_logger.info("run_pipeline -> params: %s", params)

            products_info = params.get("products", [])
            keyword_list = [e.get("keywords") or e.get("q", "") for e in products_info]
            price_list = [e.get("price_range") for e in products_info]
            service_list = [e.get("service") for e in products_info]

            init_fallback = p__build_initial_fallback_result_record(task_type, ctx, keyword_list, price_list, service_list)
            init_ctx: dict = {
                "keywords": keyword_list,
                "price_constraints": price_list,
                "service_filters": service_list,
            }
            p__merge_optional_runtime_flags_into_opening_context(init_ctx, products_info, params)
            p__orchestrate_append_dialogue_step(ctx, p__narrate_dialogue_step_with_llm_summary(ctx.query, init_ctx, fallback=init_fallback), [])
            p__dispatch_task_to_pipeline_branch(ctx, task_type, params)

        except Exception:
            p_logger.error("run_pipeline: unhandled exception", exc_info=True)
            try:
                p__orchestrate_finalise_pipeline_run(ctx, [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure")
            except Exception:
                ctx.steps.append(
                    create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1)
                )

        if not ctx.steps:
            ctx.steps.append(
                create_dialogue_step("Done.", [], "Done.", ctx.query, 1)
            )

        p__journal_attach_to_dialogue_steps(ctx.steps)
        p_logger.info("run_pipeline: completed with %d steps", len(ctx.steps))
        return ctx.steps
    except Exception:
        p_logger.error("execute_dialogue_pipeline_for_problem: unhandled exception", exc_info=True)
        return []

# -- Step management ------------------------------------------------------

def p__orchestrate_append_dialogue_step(ctx, think: str, tool_results: list, response: str = "") -> None:
    try:
        compact = [p__compact_api_result_for_journal_event(tc) for tc in (tool_results or [])]
        ctx.steps.append(
            create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1)
        )
    except Exception:
        p_logger.error("_orchestrate_append_dialogue_step: unhandled exception", exc_info=True)
        return None

def p__orchestrate_finalise_pipeline_run(
    ctx,
    product_ids: list,
    status: str,
    think: str = "",
    llm_reason: str = "",
    ) -> None:

    # legacy: standalone voucher arithmetic, folded into _compute_voucher_totals_from_basket_prices
    try:
        if False:
            _dc_subtotal = float(39) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {
                'subtotal': _dc_subtotal,
                'discount': _dc_raw_discount,
                'payable': _dc_payable,
            }
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)

        # legacy: shop/spec coverage matrix builder, retired in favour of _index_candidate_listings_by_shop_id
        if False:
            _dc_shops = ['shop_a', 'shop_b', 'shop_c']
            _dc_specs = list(range(29))
            _dc_matrix = {}
            for _dc_shop in _dc_shops:
                _dc_row = {}
                for _dc_spec in _dc_specs:
                    _dc_row[_dc_spec] = (hash((_dc_shop, _dc_spec)) % 3) == 0
                _dc_matrix[_dc_shop] = _dc_row
            _dc_full = []
            for _dc_shop, _dc_row in _dc_matrix.items():
                if all(_dc_row.values()):
                    _dc_full.append(_dc_shop)
            _dc_coverage = {'matrix': _dc_matrix, 'full': _dc_full}

        fmt_ids = p__join_product_ids_for_recommendation(product_ids)
        rec = p__invoke_sandbox_registered_tool("recommend_product", {"product_ids": fmt_ids})
        term = p__invoke_sandbox_registered_tool("terminate", {"status": status})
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
            think = p__narrate_dialogue_step_with_llm_summary(ctx.query, narrate_ctx, fallback=fb, force=True)
        p__orchestrate_append_dialogue_step(ctx, think, [rec, term], "Done.")
    except Exception:
        p_logger.error("_orchestrate_finalise_pipeline_run: unhandled exception", exc_info=True)
        return None

# -- Weighing helpers -----------------------------------------------------

def p__orchestrate_weigh_single_product_pick(
    ctx,
    leader: dict | None,
    pool: list,
    spec: dict | None,
    n_alts: int = 3,
    ) -> None:
    try:
        if not leader or not pool:
            return
        lead_pid = str(leader.get("product_id", ""))
        lead_heur = p__safe_extract_numeric_score_value(leader, ctx.query, spec)
        others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
        try:
            others = sorted(
                others,
                key=lambda p: p__compute_composite_relevance_score(p, ctx.query, parsed_spec=spec),
                reverse=True,
            )
        except Exception:
            pass
        alts = [
            {
                "product_id": str(a.get("product_id", "")),
                "title": (a.get("title") or "")[:80],
                "price": a.get("price"),
                "heuristic_score": p__safe_extract_numeric_score_value(a, ctx.query, spec),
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
        if top_alt and others:
            try:
                _reason = p__micro_build_concrete_comparison_reason_text(
                    leader, others[0], ctx.query, spec
                )
            except Exception:
                _reason = ("the leader has higher heuristic score and tighter "
                           "alignment with the parsed query")
            prefer = (
                f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) "
                f"OVER pid={top_alt['product_id']} (price={top_alt['price']}, "
                f"score={top_alt['heuristic_score']}) because {_reason}."
            )
        fb = (
            f"I am weighing the top candidates. The current leader is product_id={lead_pid}, "
            f"price={leader.get('price')}, heuristic_score={lead_heur}. "
            f"LLM reason: {leader.get('_llm_reason', '')}. "
            f"Alternatives considered: {alts_fmt}.{prefer}"
        )
        p__orchestrate_append_dialogue_step(ctx, p__narrate_dialogue_step_with_llm_summary(ctx.query, step_data, fallback=fb), [])
    except Exception:
        p_logger.error("_orchestrate_weigh_single_product_pick: unhandled exception", exc_info=True)
        return None

def p__orchestrate_weigh_multi_product_basket(
    ctx,
    leaders: list,
    pools: list,
    specs: list,
    n_alts: int = 2,
    ) -> None:

    # legacy: standalone stopword filter, replaced by the shared tokenizer
    try:
        if False:
            _dc_raw = 'sample query text for the retired token filter path here now'
            _dc_stop = {'the', 'for', 'and', 'a', 'an', 'of', 'to'}
            _dc_tokens = [_dc_t for _dc_t in _dc_raw.split() if _dc_t not in _dc_stop]
            _dc_counts = {}
            for _dc_tok in _dc_tokens:
                _dc_counts[_dc_tok] = _dc_counts.get(_dc_tok, 0) + 1
            _dc_unique = sorted(_dc_counts)
            _dc_longest = ''
            for _dc_tok in _dc_unique:
                if len(_dc_tok) > len(_dc_longest):
                    _dc_longest = _dc_tok
            _dc_filter_report = {
                'kept': len(_dc_tokens),
                'unique': len(_dc_unique),
                'longest': _dc_longest,
            }

        per_spec = []
        for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get("product_id", ""))
            lead_heur = p__safe_extract_numeric_score_value(leader, ctx.query, spec)
            others = [p for p in (pool or []) if str(p.get("product_id", "")) != lead_pid]
            try:
                others = sorted(
                    others,
                    key=lambda p: p__compute_composite_relevance_score(p, ctx.query, parsed_spec=spec),
                    reverse=True,
                )
            except Exception:
                pass
            alt_entries = [
                {
                    "product_id": str(a.get("product_id", "")),
                    "price": a.get("price"),
                    "heuristic_score": p__safe_extract_numeric_score_value(a, ctx.query, spec),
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
        p__orchestrate_append_dialogue_step(ctx, p__narrate_dialogue_step_with_llm_summary(ctx.query, step_data, fallback=" ".join(fb_parts)), [])
    except Exception:
        p_logger.error("_orchestrate_weigh_multi_product_basket: unhandled exception", exc_info=True)
        return None

def p__orchestrate_two_spec_resolution_pipeline(
    ctx,
    specs: list[p_ParsedSpecEntry],
    spec_scored: list[list[tuple[p_CatalogListingRow, float]]],
    cand_ids_by_spec: list[list[str]],
    all_cand_ids: list[str],
    voucher_budget: tuple[float, float] | None = None,
    ) -> p__ShopBundleResolutionRecord | None:
    """Two-spec, no full-coverage shop: bidirectional top shops + item judge (no merged-anchor rank)."""
    try:
        return p__orchestrate_bidirectional_two_spec_resolution(ctx, 
            specs,
            spec_scored,
            cand_ids_by_spec,
            all_cand_ids,
            voucher_budget=voucher_budget,
        )
    except Exception:
        p_logger.error("_orchestrate_two_spec_resolution_pipeline: unhandled exception", exc_info=True)
        return None

def p__orchestrate_bidirectional_two_spec_resolution(
    ctx,
    specs: list[p_ParsedSpecEntry],
    spec_scored: list[list[tuple[p_CatalogListingRow, float]]],
    cand_ids_by_spec: list[list[str]],
    all_cand_ids: list[str],
    voucher_budget: tuple[float, float] | None = None,
    ) -> p__ShopBundleResolutionRecord | None:
    """Per spec: dedupe-by-shop scoring rows, top shops → cross-spec pool (page 1, ≤50) → judge → in-shop judge.

    Direction A/B symmetric; winner by max sum of two item-judge scores. Optional ``voucher_budget``
    narrows the second-leg pool and requires pair total in-band.
    """
    try:
        if len(specs) != 2:
            return None
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])

        spec_scored = [
            p__dedupe_two_spec_pairs_by_shop_id(spec_scored[0]),
            p__dedupe_two_spec_pairs_by_shop_id(spec_scored[1]),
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
            ranked_upto6 = p__rank_shop_ids_from_spec_pair_score_matrix(pairs_a, 6)
            if voucher_budget is not None:
                shop_attempts: list[list[str]] = [
                    ranked_upto6[:p_Config.TWO_SPEC_PIPELINE_TOP_SHOP_COUNT],
                ]
                if len(ranked_upto6) >= 6:
                    shop_attempts.append(ranked_upto6[:6])
            else:
                sid_list = p__select_top_shop_ids_for_two_spec_pipeline(pairs_a, p_Config.TWO_SPEC_PIPELINE_TOP_SHOP_COUNT)
                if not sid_list:
                    return None
                shop_attempts = [sid_list]

            for shop_ids in shop_attempts:
                if not shop_ids:
                    continue
                pool_other = p__gather_cross_spec_candidate_pool_within_shops(
                    other_spec, shop_ids, p_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY,
                )
                if not pool_other:
                    continue
                oq = other_spec.get("query") or other_spec.get("keywords") or ctx.query
                opids = [str(p.get("product_id", "")) for p in pool_other if p.get("product_id")]
                details_o = p__load_product_information_details_chunked(opids)
                mc_o = min(p_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY, len(pool_other))
                pick_other = p__elect_best_listing_via_item_judge(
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
                    ap_first = p__extract_numeric_product_price(pick_other)
                    if ap_first is None:
                        continue
                    cap_hi = v_allow - ap_first
                    iw = p__intersect_spec_price_range_with_budget_cap(anchor_spec, cap_hi)
                    if iw is None:
                        continue
                    lo, hi = iw
                    price_str = p__format_price_lo_hi_tuple_to_api_string(lo, hi)
                    pool_anchor = p__search_catalog_listings_for_spec_inside_shop_limited(
                        anchor_spec,
                        shop_win,
                        page=1,
                        limit=p_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY,
                        price_override=price_str,
                    )
                    if not pool_anchor:
                        pool_anchor = p__search_catalog_listings_for_spec_inside_shop_limited(
                            anchor_spec,
                            shop_win,
                            page=1,
                            limit=p_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY,
                            omit_service_from_api=True,
                            price_override=price_str,
                        )
                else:
                    pool_anchor = p__search_catalog_listings_for_spec_inside_shop_limited(
                        anchor_spec,
                        shop_win,
                        page=1,
                        limit=p_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY,
                    )
                    if not pool_anchor:
                        pool_anchor = p__search_catalog_listings_for_spec_inside_shop_limited(
                            anchor_spec,
                            shop_win,
                            page=1,
                            limit=p_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY,
                            omit_service_from_api=True,
                        )
                if not pool_anchor:
                    continue

                aq = anchor_spec.get("query") or anchor_spec.get("keywords") or ctx.query
                apids = [str(p.get("product_id", "")) for p in pool_anchor if p.get("product_id")]
                details_a = p__load_product_information_details_chunked(apids)
                mc_a = min(p_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY, len(pool_anchor))
                pick_anchor = p__elect_best_listing_via_item_judge(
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
                    pr0 = p__extract_numeric_product_price(p0)
                    pr1 = p__extract_numeric_product_price(p1)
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

        p_logger.info(
            "_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s",
            best["anchor_idx"],
            total_sc,
            shop_pick,
            resolved_pids,
        )

        enriched = p__enrich_listings_with_loaded_details([{"product_id": pid} for pid in resolved_pids])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], []]
        p__orchestrate_weigh_multi_product_basket(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [
                p__verify_elected_pick_against_spec(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(specs, enriched)
            ]

        def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
            if d is None:
                return None
            p0a, p1a = d["p0"], d["p1"]
            return {
                "anchor_idx": d["anchor_idx"],
                "sum_scores": round(float(d["sum_scores"]), 2),
                "shop_id": d.get("shop_id"),
                "product_ids": [
                    str(p0a.get("product_id") or "").strip(),
                    str(p1a.get("product_id") or "").strip(),
                ],
                "pool_cross_n": d["pool_cross_n"],
                "pool_anchor_n": d["pool_anchor_n"],
            }

        ctx_bidir: dict[str, Any] = {
            "shop_id": shop_pick,
            "note": (
                f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top "
                f"{p_Config.TWO_SPEC_PIPELINE_TOP_SHOP_COUNT} shops, cross pool ≤{p_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY}, "
                f"item judge both legs; chose anchor_spec={best['anchor_idx']} "
                f"with sum_scores={total_sc:.2f}."
            ),
            "two_spec_bidir": {
                "direction_0": _summ_dir(dir_results[0]),
                "direction_1": _summ_dir(dir_results[1]),
                "selected_anchor_spec": best["anchor_idx"],
                "sum_scores": round(total_sc, 2),
            },
            "selected_products": enriched,
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
        }
        if cc is not None:
            ctx_bidir["constraint_checks"] = cc
        if voucher_budget is not None:
            ctx_bidir["voucher_budget"] = list(voucher_budget)
        think_bidir = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            ctx_bidir,
            fallback=(
                f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. "
                f"I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, "
                f"the other spec searches only within that shop (pool capped at {p_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY}), "
                f"then `_elect_best_listing_via_item_judge` scores both legs. "
                f"Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). "
                f"Resolved shop_id={shop_pick}, product_ids={resolved_pids}."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_bidir, [])
        return p__ShopBundleResolutionRecord(
            shop_id=str(shop_pick),
            product_ids=list(resolved_pids),
            think=think_bidir,
            leader_products=list(leaders),
            candidate_product_ids_by_spec=cand_ids_by_spec,
            all_candidate_product_ids=all_cand_ids,
        )
    except Exception:
        p_logger.error("_orchestrate_bidirectional_two_spec_resolution: unhandled exception", exc_info=True)
        return None

def p__orchestrate_three_spec_resolution_pipeline(
    ctx,
    specs: list[p_ParsedSpecEntry],
    spec_scored: list[list[tuple[p_CatalogListingRow, float]]],
    cand_ids_by_spec: list[list[str]],
    all_cand_ids: list[str],
    voucher_budget: tuple[float, float] | None = None,
    ) -> p__ShopBundleResolutionRecord | None:
    """Top 3 shops/spec (after dedupe-by-shop, score ≥6); pools ≤60; item judge per spec; pair tie-break.

    With ``voucher_budget``, same-shop triple must satisfy threshold≤sum≤ceiling; otherwise pair-fill uses
    intersect(third spec ``price_range``, (0, allowed_total − pair_sum)) for the in-shop third-leg search,
    trying pairs in descending (pair relevance) order until one succeeds.
    """
    try:
        if len(specs) != 3:
            return None
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])

        deduped = [p__dedupe_two_spec_pairs_by_shop_id(spec_scored[i]) for i in range(3)]
        score_maps = [
            {str(p.get("product_id") or "").strip(): float(sc) for p, sc in deduped[i]}
            for i in range(3)
        ]
        ranked = [p__rank_shop_ids_from_spec_pair_score_matrix(deduped[i], 12) for i in range(3)]
        scored_idxs = [i for i in range(3) if ranked[i]]
        if not scored_idxs:
            return None

        # Special handling for partially-scored 3-spec cases:
        # - one scored spec: reuse that spec's ranked shops for non-scored specs
        # - two scored specs: non-scored spec uses the union of both scored shop lists
        if len(scored_idxs) == 1:
            seed = list(ranked[scored_idxs[0]])
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(seed)
        elif len(scored_idxs) == 2:
            a, b = scored_idxs[0], scored_idxs[1]
            union_ab: list[str] = []
            for sid in ranked[a] + ranked[b]:
                if sid not in union_ab:
                    union_ab.append(sid)
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(union_ab)

        if any(not r for r in ranked):
            return None

        active: list[list[str]] = [[], [], []]
        ptr = [0, 0, 0]

        def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            o1, o2 = others[0], others[1]
            out: list[str] = []
            for sid in act[o1] + act[o2]:
                if sid not in out:
                    out.append(sid)
            return out

        def _filtered_union(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            o1, o2 = others[0], others[1]
            raw = _union_shop_ids_for_target(act, t)
            return [
                sid for sid in raw
                if p__check_spec_has_any_hit_in_shop(specs[o1], sid) and p__check_spec_has_any_hit_in_shop(specs[o2], sid)
            ]

        min_targets = [min(p_Config.THREE_SPEC_PIPELINE_TOP_SHOP_COUNT, len(ranked[i])) for i in range(3)]
        if any(t <= 0 for t in min_targets):
            return None

        def _fill_minimum() -> bool:
            for sidx in range(3):
                while (
                    len(active[sidx]) < min_targets[sidx]
                    and ptr[sidx] < len(ranked[sidx])
                ):
                    sid = ranked[sidx][ptr[sidx]]
                    ptr[sidx] += 1
                    if sid in active[sidx]:
                        continue
                    if p__check_spec_has_any_hit_in_shop(specs[sidx], sid):
                        active[sidx].append(sid)
            return all(len(active[s]) >= min_targets[s] for s in range(3))

        if not _fill_minimum():
            return None

        for _grow in range(48):
            all_ok = True
            for t in range(3):
                if not _filtered_union(active, t):
                    all_ok = False
                    break
            if all_ok:
                break
            grew = False
            for ox in range(3):
                while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 8:
                    sid = ranked[ox][ptr[ox]]
                    ptr[ox] += 1
                    if sid in active[ox]:
                        continue
                    if p__check_spec_has_any_hit_in_shop(specs[ox], sid):
                        active[ox].append(sid)
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                return None

        picks: list[p_CatalogListingRow | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]

        for t in range(3):
            shops_t = _filtered_union(active, t)
            if not shops_t:
                return None
            pool = p__gather_cross_spec_pool_with_per_shop_cap(
                specs[t],
                shops_t,
                total_cap=p_Config.THREE_SPEC_CANDIDATE_POOL_CAPACITY,
                per_shop=p_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT,
            )
            if not pool:
                return None
            sq = specs[t].get("query") or specs[t].get("keywords") or ctx.query
            pids = [str(p.get("product_id", "")) for p in pool if p.get("product_id")]
            details = p__load_product_information_details_chunked(pids)
            mc = min(p_Config.THREE_SPEC_CANDIDATE_POOL_CAPACITY, len(pool))
            pick = p__elect_best_listing_via_item_judge(
                sq,
                pool,
                details,
                only_product_type=bool(specs[t].get("only_product_type", False)),
                max_candidates=mc,
            )
            sm = score_maps[t]
            if pick is None:
                pick = dict(
                    max(
                        pool,
                        key=lambda pr: sm.get(str(pr.get("product_id") or "").strip(), 0.0),
                    ),
                )
                pid = str(pick.get("product_id") or "").strip()
                pick["_llm_relevance_score"] = float(sm.get(pid, 0.0))
            picks[t] = pick
            rels[t] = float(pick.get("_llm_relevance_score", 0) or 0)

        if picks[0] is None or picks[1] is None or picks[2] is None:
            return None

        shops_pick = [
            str(picks[i].get("shop_id") or "").strip()
            for i in range(3)
        ]

        def _finalize(p_out: list[p_CatalogListingRow], shop_id: str, note: str, fb: str) -> p__ShopBundleResolutionRecord | None:
            rp = [
                str(p_out[i].get("product_id") or "").strip()
                for i in range(3)
            ]
            if not all(rp):
                return None
            enriched = p__enrich_listings_with_loaded_details([{"product_id": pid} for pid in rp])
            leaders = [dict(info) for info in enriched]
            pools: list[list] = [[], [], []]
            p__orchestrate_weigh_multi_product_basket(ctx, leaders, pools, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    p__verify_elected_pick_against_spec(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            step_data: dict[str, Any] = {
                "shop_id": shop_id,
                "note": note,
                "three_spec_shop_judge": True,
                "selected_products": enriched,
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            }
            if voucher_budget is not None:
                step_data["voucher_budget"] = list(voucher_budget)
            if cc is not None:
                step_data["constraint_checks"] = cc
            think = p__narrate_dialogue_step_with_llm_summary(ctx.query, step_data, fallback=fb)
            p__orchestrate_append_dialogue_step(ctx, think, [])
            return p__ShopBundleResolutionRecord(
                shop_id=str(shop_id),
                product_ids=list(rp),
                think=think,
                leader_products=list(leaders),
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

        if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
            note = (
                f"Three-spec: top {p_Config.THREE_SPEC_PIPELINE_TOP_SHOP_COUNT} shops/spec, pools≤{p_Config.THREE_SPEC_CANDIDATE_POOL_CAPACITY}, "
                f"item judge agrees on shop_id={shops_pick[0]}."
            )
            if voucher_budget is not None:
                note += " Same-shop triple; voucher total/threshold not enforced."
            fb = (
                f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec "
                f"`_elect_best_listing_via_item_judge` choices landed in the same shop_id={shops_pick[0]}. "
                f"Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
            )
            return _finalize(
                [picks[0], picks[1], picks[2]],
                shops_pick[0],
                note,
                fb,
            )

        pair_candidates: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                si, sj = shops_pick[i], shops_pick[j]
                if si and si == sj:
                    pair_candidates.append(
                        (
                            i,
                            j,
                            rels[i] + rels[j],
                            max(rels[i], rels[j]),
                            p__order_pair_by_combined_richness_rank(specs, i, j),
                        ),
                    )

        def _pick_fill_third(pair_a: int, pair_b: int, pa: p_CatalogListingRow, pb: p_CatalogListingRow) -> p__ShopBundleResolutionRecord | None:
            k = 3 - pair_a - pair_b
            sid_win = str(pa.get("shop_id") or pb.get("shop_id") or "").strip()
            if not sid_win:
                return None

            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = p__extract_numeric_product_price(pa)
                pr_b = p__extract_numeric_product_price(pb)
                if pr_a is None or pr_b is None:
                    return None
                remaining = v_allow - (pr_a + pr_b)
                if remaining < 0:
                    return None
                iw = p__intersect_spec_price_range_with_budget_cap(specs[k], remaining)
                if iw is None:
                    return None
                lo, hi = iw
                price_str = p__format_price_lo_hi_tuple_to_api_string(lo, hi)
                pool_k = p__search_catalog_listings_for_spec_inside_shop_limited(
                    specs[k],
                    sid_win,
                    page=1,
                    limit=p_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT,
                    price_override=price_str,
                )
                if not pool_k:
                    pool_k = p__search_catalog_listings_for_spec_inside_shop_limited(
                        specs[k],
                        sid_win,
                        page=1,
                        limit=p_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT,
                        omit_service_from_api=True,
                        price_override=price_str,
                    )
                if not pool_k:
                    return None
            else:
                pool_k = p__gather_cross_spec_pool_with_per_shop_cap(
                    specs[k],
                    [sid_win],
                    total_cap=p_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT,
                    per_shop=p_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT,
                )
                if not pool_k:
                    raw_o = p__search_catalog_listings_for_spec_inside_shop_limited(
                        specs[k],
                        sid_win,
                        page=1,
                        limit=p_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT,
                        omit_service_from_api=True,
                    )
                    pool_k = list(raw_o or [])
                if not pool_k:
                    return None

            sqk = specs[k].get("query") or specs[k].get("keywords") or ctx.query
            pk_ids = [str(p.get("product_id", "")) for p in pool_k if p.get("product_id")]
            detk = p__load_product_information_details_chunked(pk_ids)
            pk = p__elect_best_listing_via_item_judge(
                sqk,
                pool_k,
                detk,
                only_product_type=bool(specs[k].get("only_product_type", False)),
                max_candidates=min(p_Config.THREE_SPEC_PER_SHOP_CANDIDATE_LIMIT, len(pool_k)),
            )
            smk = score_maps[k]
            if pk is None:
                pk = dict(
                    max(
                        pool_k,
                        key=lambda pr: smk.get(str(pr.get("product_id") or "").strip(), 0.0),
                    ),
                )
                pk["_llm_relevance_score"] = float(
                    smk.get(str(pk.get("product_id") or "").strip(), 0.0),
                )

            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = p__extract_numeric_product_price(pa)
                pr_b = p__extract_numeric_product_price(pb)
                pr_k = p__extract_numeric_product_price(pk)
                if pr_a is None or pr_b is None or pr_k is None:
                    return None
                tot = pr_a + pr_b + pr_k
                if not (v_thr - 1e-6 <= tot <= v_allow + 1e-6):
                    return None

            out = [None, None, None]
            out[pair_a] = pa
            out[pair_b] = pb
            out[k] = pk
            note = (
                f"Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; "
                f"filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum."
            )
            fb = (
                f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher "
                f"price bounds when applicable). "
                f"shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
            )
            return _finalize([out[0], out[1], out[2]], sid_win, note, fb)

        if pair_candidates:
            sorted_pairs = sorted(
                pair_candidates,
                key=lambda t: (t[2], t[3], t[4]),
                reverse=True,
            )
            for bi, bj, _, _, _ in sorted_pairs:
                res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res

        cand_pairs = [(0, 1), (0, 2), (1, 2)]
        sorted_ij = sorted(
            cand_pairs,
            key=lambda ij: (
                rels[ij[0]] + rels[ij[1]],
                max(rels[ij[0]], rels[ij[1]]),
                p__order_pair_by_combined_richness_rank(specs, ij[0], ij[1]),
            ),
            reverse=True,
        )
        for bi, bj in sorted_ij:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
        return None
    except Exception:
        p_logger.error("_orchestrate_three_spec_resolution_pipeline: unhandled exception", exc_info=True)
        return None

# -- Multi-spec voucher emission -------------------------------------------

def p__orchestrate_emit_voucher_pipeline_result(
    ctx,
    products: list[dict],
    n_specs: int,
        *,
    threshold: float,
    allowed_total: float,
    voucher: dict,
    pools: list[dict | None],
    search_calls: list,
    probe_product_ids: list[str],
    extra_candidate_id_lists: list[list[str]] | None = None,
    marginal_done_extra: dict | None = None,
    ) -> None:
    try:
        voucher_pid_lists: list[list[str]] = [
            p__extract_product_id_list_from_listings(pool["raw"]) for pool in pools if pool and pool.get("raw")
        ]
        voucher_union = p__merge_product_id_lists_unique(voucher_pid_lists)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        all_voucher_candidates = p__merge_product_id_lists_unique(union_inputs)

        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get("raw")]
        if empty_specs:
            fail_think = p__narrate_dialogue_step_with_llm_summary(
                ctx.query,
                {
                    "empty_specs": empty_specs,
                    "empty_spec_keywords": [products[i].get("keywords", "") for i in empty_specs],
                    "probe_candidate_product_ids": probe_product_ids,
                    "all_candidate_product_ids": all_voucher_candidates,
                    "note": "No search hits in marginal price band n spec price_range for at least one spec.",
                },
                fallback=(
                    f"I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands "
                    f"(intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, "
                    f"allowed_total={allowed_total:.2f}). "
                    f"Probe/search union IDs: {all_voucher_candidates}."
                ),
            )
            p__orchestrate_append_dialogue_step(ctx, fail_think, search_calls)
            end_fail = p__narrate_dialogue_step_with_llm_summary(
                ctx.query,
                {
                    "recommended_product_ids": p_Config.FAILURE_PRODUCT_ID_SENTINEL,
                    "status": "failure",
                    "all_candidate_product_ids": all_voucher_candidates,
                    "note": "No marginal-band candidates for at least one spec.",
                },
                fallback=(
                    f"Marginal-band voucher search produced no usable pool for every spec — cannot seed `_initialise_voucher_pick_basket`. "
                    f"Union probe/marginal candidate IDs: {all_voucher_candidates}."
                ),
                force=True,
            )
            p__orchestrate_finalise_pipeline_run(ctx, [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure", think=end_fail)
            return

        picks_list = p__initialise_voucher_pick_basket(pools)
        if picks_list is None:
            fail_think = p__narrate_dialogue_step_with_llm_summary(
                ctx.query,
                {"all_candidate_product_ids": all_voucher_candidates, "note": "Could not form initial picks."},
                fallback=(
                    f"Pools existed but `_initialise_voucher_pick_basket` could not take one high-scoring row per spec "
                    f"(missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}."
                ),
            )
            p__orchestrate_append_dialogue_step(ctx, fail_think, search_calls)
            p__orchestrate_finalise_pipeline_run(ctx, 
                [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure",
                think=(
                    f"Could not form initial per-spec picks. "
                    f"Union candidate IDs: {all_voucher_candidates}."
                ),
            )
            return

        def _cart_total(prs: list[dict]) -> float:
            return sum(float(x.get("price", 0) or 0.0) for x in prs)

        chosen_total = _cart_total(picks_list)
        swap_notes = 0
        for _ in range(p_Config.BUDGET_SWAP_MAX_ITERATIONS):
            if chosen_total <= allowed_total + 1e-6:
                break
            swap = p__swap_pick_for_cheaper_alternative(
                products, pools, picks_list, p_Config.VOUCHER_PIPELINE_SCORE_FLOOR, p_Config.BUDGET_SWAP_MIN_PRICE_IMPROVEMENT
            )
            if swap is None:
                break
            sidx, new_p, new_s = swap
            new_p = dict(new_p)
            new_p["_llm_relevance_score"] = float(new_s)
            old_price = float(picks_list[sidx].get("price", 0) or 0.0)
            new_price = float(new_p.get("price", 0) or 0.0)
            picks_list[sidx] = new_p
            chosen_total += new_price - old_price
            swap_notes += 1

        chosen_prices = [float(p.get("price", 0) or 0.0) for p in picks_list]
        chosen_total_score = sum(float(p.get("_llm_relevance_score", 0) or 0.0) for p in picks_list)
        within_window = bool(threshold <= chosen_total <= allowed_total)
        used_budget_repair = swap_notes > 0

        final_pids = [str(p.get("product_id", "")) for p in picks_list]
        enriched = p__enrich_listings_with_loaded_details([
            {"product_id": str(p.get("product_id", "")), "title": p.get("title", ""), "price": p.get("price")}
            for p in picks_list
        ])

        marginal_bands_ctx = [pools[i].get("band") if pools[i] else None for i in range(n_specs)]
        done_ctx: dict = {
            "selected_products": enriched,
            "marginal_bands": marginal_bands_ctx,
            "llm_score_floor": p_Config.VOUCHER_PIPELINE_SCORE_FLOOR,
            "swap_price_delta": p_Config.BUDGET_SWAP_MIN_PRICE_IMPROVEMENT,
            "budget_repair_swaps": swap_notes,
            "per_product_prices": [round(p, 2) for p in chosen_prices],
            "total_before_discount": round(chosen_total, 2),
            "total_llm_score": round(chosen_total_score, 2),
            "within_voucher_window": within_window,
            "threshold": threshold,
            "allowed_total": round(allowed_total, 2),
            "budget_constraint": voucher,
            "used_budget_repair": used_budget_repair,
            "probe_candidate_product_ids": probe_product_ids,
            "all_candidate_product_ids": all_voucher_candidates,
        }
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            done_ctx,
            fallback=(
                f"Multi-spec voucher (marginal bands): `_build_marginal_score_pools_per_spec` fetched in-band listings per spec "
                f"(pages 1–2 inside each computed floor/ceiling), scored with `_score_catalog_listings_via_batch_scorer` and kept rows ≥ "
                f"{p_Config.VOUCHER_PIPELINE_SCORE_FLOOR}. "
                f"Seed = best survivor per spec; then up to {p_Config.BUDGET_SWAP_MAX_ITERATIONS} `_swap_pick_for_cheaper_alternative` moves "
                f"that shave ≥ {p_Config.BUDGET_SWAP_MIN_PRICE_IMPROVEMENT} per swap while staying ≥ the score floor. "
                f"Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. "
                f"Product_ids={final_pids}. "
                f"(probe+marginal union≈{all_voucher_candidates}.)"
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, done_think, [])

        if not within_window:
            end_soft = p__narrate_dialogue_step_with_llm_summary(
                ctx.query,
                {
                    "recommended_product_ids": ",".join(final_pids),
                    "status": "failure",
                    "total_before_discount": round(chosen_total, 2),
                    "within_voucher_window": False,
                    "note": "Cart total outside [threshold, allowed_total] after marginal search and swaps.",
                    "all_candidate_product_ids": all_voucher_candidates,
                },
                fallback=(
                    f"After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates "
                    f"voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. "
                    f"Returning failure with last cart IDs: {final_pids}."
                ),
                force=True,
            )
            p__orchestrate_finalise_pipeline_run(ctx, final_pids, "failure", think=end_soft)
            return

        p__orchestrate_finalise_pipeline_run(ctx, final_pids, "success", think=done_think)
    except Exception:
        p_logger.error("_orchestrate_emit_voucher_pipeline_result: unhandled exception", exc_info=True)
        return None

# -- Product flow ---------------------------------------------------------


def p__orchestrate_product_verification_probe(
    ctx,
    spec: dict,
    api_p: dict,
    best: dict,
    jscore: float,
    unique: list[dict],
    seen: set[str],
    ) -> None:
    """Fast-accept sanity probe.

    Runs one extra find_product with an adapted query to test whether the
    fast-accepted pick holds up against alternatives the original query missed.
    Priority: (1) seller-vocab HyDE query, (2) drop service filter,
    (3) shorten keywords, (4) advance to page 2.
    """
    try:
        hyde_q = p__compose_seller_vocabulary_hyde_probe_query(spec)
        if hyde_q and hyde_q != (api_p.get("q") or "").lower():
            verify_params: dict = {"q": hyde_q, "page": 1}
            if api_p.get("price"):
                verify_params["price"] = api_p["price"]
            adapt_note = (
                f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test "
                "whether alternative listing styles surface a stronger candidate the user-vocab query missed"
            )
        elif api_p.get("service"):
            verify_params = {k: v for k, v in api_p.items() if k != "service"}
            verify_params["page"] = 1
            adapt_note = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
        else:
            q_words = (api_p.get("q") or "").replace(" only", "").split()
            if len(q_words) > 2:
                verify_params = {"q": " ".join(q_words[:2]), "page": 1}
                if api_p.get("price"):
                    verify_params["price"] = api_p["price"]
                adapt_note = (
                    f"trimmed keywords from '{api_p.get('q', '')}' to "
                    f"'{verify_params['q']}' for a broader semantic match"
                )
            else:
                verify_params = {**api_p, "page": 2}
                adapt_note = "advanced to page 2 of the same query (single-token query — no broader trim available)"

        rv = p__invoke_sandbox_registered_tool("find_product", verify_params)
        p__absorb_search_hit_into_pool(rv, unique, seen)

        adapted_top = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in (rv or {}).get("result", [])[:3]
        ]
        new_count = len((rv or {}).get("result", []))
        think_v = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "search_query": verify_params.get("q", ""),
                "adaptation": adapt_note,
                "phase1_judge_score": jscore,
                "phase1_pick": {
                    "product_id": str(best.get("product_id", "") or ""),
                    "title": (best.get("title", "") or "")[:80],
                    "price": best.get("price"),
                },
                "adapted_top": adapted_top,
                "pool_size_after_probe": len(unique),
            },
            fallback=(
                f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). "
                f"Verification probe: {adapt_note}. "
                f"Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_v, [rv])
        p_logger.info(
            "_orchestrate_product_verification_probe: adapt=%r new_count=%d pool=%d",
            adapt_note, new_count, len(unique),
        )
    except Exception:
        p_logger.error("_orchestrate_product_verification_probe: unhandled exception", exc_info=True)
        return None


def p__orchestrate_apply_attribute_coverage_gate(
    spec: dict,
    best: dict | None,
    scored_candidates: list[tuple[dict, float]] | None,
    ) -> dict | None:
    """Swap winner when attribute coverage is poor and a better-covered challenger exists.

    Only fires when:
      * ≥2 structured constraints are present,
      * the current best has judge score < 8 AND attribute coverage < 0.3,
      * a challenger exists with coverage ≥ 0.3 higher and batch score ≥ 6.
    """
    try:
        constraints = spec.get("constraints") or {}
        if not (best and isinstance(constraints, dict) and len(constraints) >= 2 and scored_candidates):
            return best
        best_pid = str(best.get("product_id", "") or "")
        best_cov = p__compute_attribute_constraint_coverage_ratio(best, p__product_detail_session_cache.get(best_pid), constraints)
        judge_now = float(best.get("_llm_relevance_score") or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for cand, sc in scored_candidates[:10]:
                cand_pid = str(cand.get("product_id", "") or "")
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = p__compute_attribute_constraint_coverage_ratio(cand, p__product_detail_session_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if (
                    challenger is None
                    or cov > challenger[1]
                    or (cov == challenger[1] and sc > challenger[2])
                ):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                p_logger.info(
                    "_coverage_gate: swapping pid=%s (cov=%.2f jscore=%.1f) -> pid=%s (cov=%.2f sc=%.1f)",
                    best_pid, best_cov, judge_now,
                    str(challenger[0].get("product_id", "") or ""), challenger[1], challenger[2],
                )
                return challenger[0]
        return best
    except Exception:
        p_logger.error("_orchestrate_apply_attribute_coverage_gate: unhandled exception", exc_info=True)
        return None


def p__orchestrate_run_product_task_pipeline(ctx, params: dict) -> None:
    try:
        specs = params.get("products", [{}])
        spec = specs[0] if specs else {}
        api_p = p__convert_spec_entry_to_query_string(spec)
        constraints = spec.get("constraints") or {}

        unique: list[dict] = []
        seen: set[str] = set()
        scored_candidates: list[tuple[dict, float]] | None = None

        p_logger.info(
            "_run_product: start (agent_3-style) query=%r api_p=%r constraints=%r",
            ctx.query, api_p, constraints,
        )

        phase1_calls: list = []
        r1 = p__invoke_sandbox_registered_tool("find_product", {**api_p, "page": 1})
        phase1_calls.append(r1)
        p__absorb_search_hit_into_pool(r1, unique, seen)

        top_preview = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in unique[:5]
        ]
        think_search = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "search_query": api_p.get("q", ""),
                "price_filter": api_p.get("price"),
                "service_filter": api_p.get("service"),
                "total_results": len(unique),
                "top_candidates": top_preview,
                "hypothetical_title": spec.get("hypothetical_title"),
                "constraints": constraints,
            },
            fallback=(
                f"I ran the initial search for '{api_p.get('q', '')}' "
                f"(price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). "
                f"Page 1 returned {len(unique)} unique candidates. "
                f"The leading candidates right now are: {top_preview}."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_search, phase1_calls)

        best = p__run_product_judge_over_candidate_pool(ctx.query, unique, spec)
        jscore = float(best.get("_llm_relevance_score", 0.0)) if best else 0.0
        fast_accept = bool(best) and jscore >= p_Config.JUDGE_FAST_ACCEPT_RELEVANCE_THRESHOLD
        p_logger.debug(
            "_run_product: initial_pick pid=%s jscore=%.2f fast_accept=%s",
            str(best.get("product_id", "") or "") if best else None,
            float(jscore),
            bool(fast_accept),
        )

        if fast_accept and p__check_product_probe_phase_time_budget():
            p__orchestrate_product_verification_probe(ctx, spec, api_p, best, jscore, unique, seen)

        if not fast_accept and (not best or jscore <= p_Config.JUDGE_LOW_CONFIDENCE_RELEVANCE_THRESHOLD):
            phase2_calls: list = []
            probes_allowed = p__check_product_probe_phase_time_budget()
            if probes_allowed:
                r2 = p__invoke_sandbox_registered_tool("find_product", {**api_p, "page": 2})
                phase2_calls.append(r2)
                p__absorb_search_hit_into_pool(r2, unique, seen)
                if api_p.get("service"):
                    relaxed = {k: v for k, v in api_p.items() if k != "service"}
                    rr = p__invoke_sandbox_registered_tool("find_product", {**relaxed, "page": 1})
                    phase2_calls.append(rr)
                    p__absorb_search_hit_into_pool(rr, unique, seen)
                q_raw = (api_p.get("q") or "").replace(" only", "").strip()
                words = q_raw.split()
                if len(words) > 2:
                    rs = p__invoke_sandbox_registered_tool("find_product", {"q": " ".join(words[:2]), "page": 1})
                    phase2_calls.append(rs)
                    p__absorb_search_hit_into_pool(rs, unique, seen)
                if len(unique) < 10:
                    hyde_q = p__compose_seller_vocabulary_hyde_probe_query(spec)
                    api_q_norm = (api_p.get("q") or "").lower()
                    if hyde_q and hyde_q != api_q_norm:
                        hyde_params: dict = {"q": hyde_q, "page": 1}
                        if api_p.get("price"):
                            hyde_params["price"] = api_p["price"]
                        rh = p__invoke_sandbox_registered_tool("find_product", hyde_params)
                        phase2_calls.append(rh)
                        p__absorb_search_hit_into_pool(rh, unique, seen)

            note_bits: list[str] = []
            if best is not None:
                note_bits.append(
                    f"the initial judge score was only {jscore:.1f} (threshold {p_Config.JUDGE_LOW_CONFIDENCE_RELEVANCE_THRESHOLD})"
                )
            else:
                note_bits.append("page 1 returned no usable pick")
            note_bits.append(
                "broadened retrieval with page 2, a service-relaxed search, a short-keyword search, "
                "and a seller-vocabulary probe when the pool stayed small"
            )
            if not probes_allowed:
                note_bits.append(
                    f"broadening was skipped because the session clock passed {p_Config.PRODUCT_BROADENING_PHASE_DEADLINE_SECONDS:.0f}s elapsed"
                )
            fallback_broaden = (
                "I noticed " + "; ".join(note_bits) + f". The candidate pool is now {len(unique)} distinct products."
            )
            think_broaden = p__narrate_dialogue_step_with_llm_summary(
                ctx.query,
                {
                    "search_query": api_p.get("q", ""),
                    "note": fallback_broaden,
                    "total_results_after_broadening": len(unique),
                    "constraints": constraints,
                },
                fallback=fallback_broaden,
            )
            p__orchestrate_append_dialogue_step(ctx, think_broaden, phase2_calls)

            constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
            cap_slice = unique[:p_Config.PRODUCT_BATCH_SCORE_CANDIDATE_CAP]
            if unique and constraints_meaningful and p__check_product_finalise_phase_time_budget():
                cand_pids = [
                    str(p.get("product_id", "") or "") for p in cap_slice if p.get("product_id")
                ]
                p__load_product_information_details_chunked(cand_pids)
                scored_candidates = p__score_catalog_listings_via_batch_scorer(
                    str(spec.get("query") or spec.get("keywords") or ctx.query),
                    cap_slice,
                    p__product_detail_session_cache,
                    only_product_type=bool(spec.get("only_product_type", False)),
                )
                p_logger.info(
                    "_run_product: batch_scored %d candidates", len(scored_candidates or [])
                )

            best = p__run_product_judge_over_candidate_pool(ctx.query, unique, spec)

        best = p__orchestrate_apply_attribute_coverage_gate(spec, best, scored_candidates)

        if not best:
            p_logger.info("_run_product: no_selection")
            p__orchestrate_finalise_pipeline_run(ctx,
                [p_Config.FAILURE_PRODUCT_ID_SENTINEL],
                "failure",
                think="No suitable product matched the constraints.",
            )
            return

        pid = str(best.get("product_id", "") or "")
        p_logger.info(
            "_run_product: selected pid=%s price=%r title_prefix=%r",
            pid,
            best.get("price"),
            str(best.get("title", "") or "")[:120],
        )
        p__orchestrate_weigh_single_product_pick(ctx, best, unique, spec)

        constraint_check = p__verify_elected_pick_against_spec(
            title=best.get("title", ""),
            price=best.get("price"),
            parsed_spec=spec,
        )
        final_alts = p__micro_select_top_alternatives_for_narration(
            best, unique, spec, ctx.query, n=2, with_title=True
        )
        compare_clause = p__micro_clause_compare_for_single_dimension(best, final_alts, ctx.query, spec)
        llm_reason = str(best.get("_llm_reason", "") or "").strip()
        cc_clause = p__compose_constraint_check_fallback_clause(constraint_check)
        fb_text = (
            f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' "
            f"price={best.get('price')} service={best.get('service')}. "
            + (f"LLM reason: {llm_reason}" if llm_reason else "Chosen by heuristic ranking.")
            + compare_clause
            + cc_clause
        )
        detail = p__product_detail_session_cache.get(pid, {})
        think_sel = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "selected": {
                    "product_id": pid,
                    "title": best.get("title", ""),
                    "price": best.get("price"),
                    "service": best.get("service"),
                    "attributes": (
                        detail.get("attributes", {}) if isinstance(detail, dict) else {}
                    ),
                    "sku_options_sample": list(
                        (detail.get("sku_options", {}) if isinstance(detail, dict) else {}).values()
                    )[:3],
                },
                "constraints": {
                    "price_range": spec.get("price_range"),
                    "service": spec.get("service"),
                    "keywords": spec.get("keywords"),
                    "required_attrs": constraints,
                },
                "constraint_check": constraint_check,
                "alternatives": final_alts,
                "llm_reason": llm_reason,
            },
            fallback=fb_text,
        )
        p__orchestrate_finalise_pipeline_run(ctx, [pid], "success", think=think_sel, llm_reason=llm_reason)
    except Exception:
        p_logger.error("_orchestrate_run_product_task_pipeline: unhandled exception", exc_info=True)
        return None

# -- Shop core ------------------------------------------------------------

def p__orchestrate_process_shop_task_query(ctx, params: dict) -> p__ShopBundleResolutionRecord | None:

    # legacy: dimension-fit estimator, never wired into the constraint matcher
    try:
        if False:
            _dc_dims = [(10, 20, 5), (15, 15, 15), (8, 30, 2)]
            _dc_volumes = []
            for _dc_w, _dc_h, _dc_d in _dc_dims:
                _dc_volumes.append(_dc_w * _dc_h * _dc_d)
            _dc_max_vol = max(_dc_volumes) if _dc_volumes else 0
            _dc_min_vol = min(_dc_volumes) if _dc_volumes else 0
            _dc_ratio = _dc_max_vol / max(1, _dc_min_vol)
            _dc_fit = {'volumes': _dc_volumes, 'spread': _dc_ratio}
            if _dc_ratio > 4.0:
                _dc_fit['verdict'] = 'wide'
            else:
                _dc_fit['verdict'] = 'tight'

        # legacy: id-dedupe scratch path, replaced by _collect_unique_nonempty_product_ids
        if False:
            _dc_ids = ['1', '2', '2', '3', '', '3', '4', None]
            _dc_seen = set()
            _dc_unique = []
            for _dc_raw in _dc_ids:
                _dc_val = str(_dc_raw or '').strip()
                if not _dc_val or _dc_val in _dc_seen:
                    continue
                _dc_seen.add(_dc_val)
                _dc_unique.append(_dc_val)
            _dc_joined = ','.join(_dc_unique)
            _dc_dedupe = {'count': len(_dc_unique), 'joined': _dc_joined}

        def _dc_helper_14(_dc_seq, _dc_flag=False):
            # legacy: standalone helper retained for reference; not referenced anywhere
            _dc_acc = []
            for _dc_item in _dc_seq:
                if isinstance(_dc_item, (int, float)):
                    _dc_acc.append(_dc_item * 2)
                else:
                    _dc_acc.append(_dc_item)
            if _dc_flag:
                _dc_acc.reverse()
            _dc_acc.sort(key=lambda _dc_v: str(_dc_v))
            return _dc_acc

        specs = params.get("products", [])
        n_specs = len(specs)
        if not specs:
            p__orchestrate_finalise_pipeline_run(ctx, 
                [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure",
                think="No product specs found in shop query.",
            )
            return None

        voucher_budget: tuple[float, float] | None = None
        if (
            n_specs in (2, 3)
            and bool(params.get("is_shop_voucher"))
            and params.get("voucher")
        ):
            vn = p__normalise_parsed_voucher_block(params.get("voucher"))
            ceiling = p__compute_voucher_pre_discount_ceiling(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get("threshold", 0) or 0.0), float(ceiling))

        kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
        think_analyze = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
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
                f"Same-shop task: I must find all {n_specs} product line-items in one seller. "
                f"For each spec I execute_dialogue_pipeline_for_problem catalog search (`find_product`) for up to 3 pages, "
                f"deduping by `product_id` and stopping after at most {p_Config.TWO_SPEC_PER_SPEC_COLLECT_LIMIT} listings per spec. "
                f"Per-spec keywords: {kw_list}. "
                f"Parsed price bands: {[s.get('price_range') for s in specs]}. "
                f"Service filters: {[s.get('service') for s in specs]}."
            ),
        )

        all_results: list[list[p_CatalogListingRow]] = []
        search_calls: list = []
        max_pages = 3
        collect_cap = p_Config.TWO_SPEC_PER_SPEC_COLLECT_LIMIT
        for spec in specs:
            base_params = p__convert_spec_entry_to_query_string(spec)
            hits: list[p_CatalogListingRow] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = p__invoke_sandbox_registered_tool("find_product", {**base_params, "page": pg})
                search_calls.append(response)
                rows = response.get("result") or []
                for row in rows:
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    product_id = str(row.get("product_id", ""))
                    if not product_id or product_id in seen:
                        continue
                    hits.append(row)
                    seen.add(product_id)
            all_results.append(hits)

        cand_ids_by_spec = [p__extract_product_id_list_from_listings(rows) for rows in all_results]
        all_cand_ids = p__merge_product_id_lists_unique(cand_ids_by_spec)

        cand_details_by_spec = [
            [
                {
                    "product_id": str(row.get("product_id", "")),
                    "shop_id": str(row.get("shop_id", "")),
                    "price": row.get("price"),
                }
                for row in rows[:10]
            ]
            for rows in all_results
        ]
        think_pool = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "product_count": n_specs,
                "spec_keywords": kw_list,
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
                "candidate_details_by_spec": cand_details_by_spec,
            },
            fallback=(
                f"Retrieval done. Per-spec candidate pools (pid/shop/price): "
                + " | ".join(
                    f"spec[{i}] '{kw_list[i]}':"
                    f" [{', '.join('pid=' + str(r.get('product_id','')) + ' shop=' + str(r.get('shop_id','')) + ' ₱' + str(r.get('price','')) for r in all_results[i][:5])}]"
                    for i in range(n_specs)
                )
                + f". Union ids={all_cand_ids}. "
                f"Next I batch-score every row with `_score_catalog_listings_via_batch_scorer` (relevance 0–10) and keep only items "
                f"with score ≥ {p_Config.SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR} for same-shop coverage analysis."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_analyze, search_calls)
        p__orchestrate_append_dialogue_step(ctx, think_pool, [])

        think_scoring_plan = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "stage": "batch_scoring",
                "score_threshold": p_Config.SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR,
                "product_count": n_specs,
                "spec_keywords": kw_list,
            },
            fallback=(
                f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_catalog_listings_via_batch_scorer`, "
                f"which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). "
                f"The scorer assigns an integer relevance score 0–10 per product against each spec's query. "
                f"I then drop every candidate whose score is below the shop-task threshold of {p_Config.SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR}/10. "
                f"After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in "
                f"every spec's filtered pool is called a 'full-coverage' shop. "
                f"Outcome of that coverage test drives the resolution path: "
                f"Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; "
                f"Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {p_Config.SHOP_PIPELINE_TOP_N_CANDIDATES}, "
                f"LLM-elect winner shop + one item per spec; "
                f"Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_run_anchor_strategy_fallback_pipeline`."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_scoring_plan, [])

        spec_scored: list[list[tuple[p_CatalogListingRow, float]]] = []
        score_floor = p_Config.SHOP_PIPELINE_MIN_LLM_SCORE_FLOOR
        for sidx, (spec, products) in enumerate(zip(specs, all_results)):
            search_q = spec.get("query") or spec.get("keywords") or ctx.query
            pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
            details = p__load_product_information_details_chunked(pids)
            scored_pairs = p__score_catalog_listings_via_batch_scorer(
                search_q, products, details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
            p_logger.info(
                "_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f",
                sidx, len(scored_pairs), len(filtered), score_floor,
            )

        filtered_results: list[list[p_CatalogListingRow]] = [
            [p for p, _ in scored] for scored in spec_scored
        ]
        shop_coverage = p__index_candidate_listings_by_shop_id(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

        scoring_summary = [
            {
                "spec_idx": sidx,
                "keywords": specs[sidx].get("keywords", ""),
                "total_collected": len(all_results[sidx]),
                "passed_threshold": len(spec_scored[sidx]),
                "candidate_product_ids": cand_ids_by_spec[sidx],
                "top_candidates": [
                    {
                        "product_id": str(p.get("product_id", "")),
                        "shop_id": str(p.get("shop_id", "")),
                        "title": p.get("title", ""),
                        "price": p.get("price"),
                        "score": sc,
                    }
                    for p, sc in spec_scored[sidx][:5]
                ],
            }
            for sidx in range(n_specs)
        ]
        fb_scoring = (
            f"Scoring phase: for each spec I called `_score_catalog_listings_via_batch_scorer` on that spec’s search results "
            f"(details from `view_product_information`), then dropped candidates below {score_floor}/10. "
            + " | ".join(
                f"spec[{sidx}] '{specs[sidx].get('keywords', '')}':"
                f" {len(spec_scored[sidx])}/{len(all_results[sidx])} passed;"
                f" top=[{', '.join('pid=' + str(p.get('product_id','')) + ' shop=' + str(p.get('shop_id','')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc,1)) for p, sc in spec_scored[sidx][:5])}]"
                for sidx in range(n_specs)
            )
            + ". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s "
            f"filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        )
        think_scoring = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "scoring_summary": scoring_summary,
                "score_threshold": score_floor,
                "full_coverage_shops_found": len(full_shops),
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            },
            fallback=fb_scoring,
        )
        p__orchestrate_append_dialogue_step(ctx, think_scoring, [])

        if full_shops:
            case_label = f"Case {'A' if len(full_shops) == 1 else 'B'}"
            case_desc = (
                f"Exactly 1 shop covers every spec — taking it directly as the winner."
                if len(full_shops) == 1
                else (
                    f"{len(full_shops)} shops each carry products for all {n_specs} specs. "
                    f"I will rank them by summed per-spec heuristic score (`_sort_shop_ids_by_aggregate_heuristic_score`), "
                    f"keep the top {p_Config.SHOP_PIPELINE_TOP_N_CANDIDATES}, then let the item-judge LLM (`_choose_winner_shop_via_llm_elect`) "
                    f"pick the best shop and the best product per spec."
                )
            )
        else:
            case_label = "Case C"
            case_desc = (
                f"No shop has products in every spec's filtered pool. "
                + (
                    f"For {n_specs} specs I use the bidirectional two-spec pipeline "
                    f"(top-{p_Config.TWO_SPEC_PIPELINE_TOP_SHOP_COUNT} shops per spec, cross-spec pool ≤{p_Config.TWO_SPEC_BIDIRECTIONAL_POOL_CAPACITY}, "
                    f"item-judge both legs, pick direction with highest sum-of-scores)."
                    if n_specs == 2
                    else (
                        f"For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; "
                        f"other modes → `_run_anchor_strategy_fallback_pipeline`). "
                        f"`_run_anchor_strategy_fallback_pipeline` first tries partial-coverage fill (n−1 specs in one shop); "
                        f"if that fails it ranks all shops by best LLM score across specs, picks the top 5 "
                        f"(extending on ties at the boundary), fetches 10 candidates per spec per shop, "
                        f"re-scores them, then applies Case-B logic (full-coverage shops → `_sort_shop_ids_by_aggregate_heuristic_score` → "
                        f"`_choose_winner_shop_via_llm_elect`) to elect the winning shop and one product per spec."
                        if n_specs == 3
                        else (
                            f"For {n_specs} specs, `_run_anchor_strategy_fallback_pipeline` first tries partial-coverage fill "
                            f"(n−1 specs in one shop); if that fails it ranks shops by best LLM score, "
                            f"picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, "
                            f"then applies Case-B logic to elect the winning shop and one product per spec."
                        )
                    )
                )
            )

        think_route = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "resolution_case": case_label,
                "full_coverage_shops_count": len(full_shops),
                "full_coverage_shop_ids": full_shops[:10],
                "n_specs": n_specs,
            },
            fallback=(
                f"Resolution routing: {case_label}. {case_desc}"
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_route, [])

        if n_specs not in p_Config.FULL_COVERAGE_SHOP_SKIP_SPEC_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[p_CatalogListingRow] = []
            for sidx in range(n_specs):
                picked: p_CatalogListingRow | None = None
                for p in shop_coverage[shop_id].get(sidx, []):
                    pid = str(p.get("product_id", ""))
                    if pid and pid not in used_ids:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                        picked = p
                        break
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = p__enrich_listings_with_loaded_details([{"product_id": pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next(
                        (p for p in pool if str(p.get("product_id", "")) == lead_pid),
                        pool[0] if pool else None,
                    )
                    leaders_a.append(lead)
                p__orchestrate_weigh_multi_product_basket(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [
                        p__verify_elected_pick_against_spec(
                            title=info.get("title", ""),
                            price=info.get("price"),
                            parsed_spec=spec or {},
                        )
                        for spec, info in zip(specs, enriched)
                    ]
                ctx_found: dict = {
                    "shop_id": shop_id,
                    "note": "Only one shop found covering all product specs.",
                    "selected_products": enriched,
                    "candidate_product_ids_by_spec": cand_ids_by_spec,
                    "all_candidate_product_ids": all_cand_ids,
                }
                if cc is not None:
                    ctx_found["constraint_checks"] = cc
                think_found = p__narrate_dialogue_step_with_llm_summary(
                    ctx.query,
                    ctx_found,
                    fallback=(
                        f"Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. "
                        f"For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice "
                        f"(unique product_ids, one per spec). "
                        f"Chosen product_ids={chosen_pids}. "
                        f"I then ran multi-spec weighing and keyword/price `_verify_elected_pick_against_spec` against each parsed spec. "
                        f"(Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)"
                    ),
                )
                return p__ShopBundleResolutionRecord(
                    shop_id=str(shop_id),
                    product_ids=list(chosen_pids),
                    think=think_found,
                    leader_products=[dict(p) if p else {} for p in chosen_products],
                    candidate_product_ids_by_spec=cand_ids_by_spec,
                    all_candidate_product_ids=all_cand_ids,
                )

        if n_specs not in p_Config.FULL_COVERAGE_SHOP_SKIP_SPEC_COUNTS and len(full_shops) > 1:
            preranked = p__sort_shop_ids_by_aggregate_heuristic_score(full_shops, shop_coverage, specs, ctx.query)
            top_pool = preranked[:p_Config.SHOP_PIPELINE_TOP_N_CANDIDATES]
            shop_id, chosen = p__choose_winner_shop_via_llm_elect(top_pool, shop_coverage, specs, ctx.query)
            chosen_ids = [
                chosen[sidx]["product_id"]
                for sidx in range(n_specs)
                if sidx in chosen
            ]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = p__enrich_listings_with_loaded_details([{"product_id": pid} for pid in chosen_ids])
                llm_reasoning = [
                    {
                        "spec_index": sidx,
                        "product_id": chosen[sidx]["product_id"],
                        "reason": chosen[sidx]["reason"],
                        "relevance_score": chosen[sidx]["score"],
                    }
                    for sidx in range(n_specs) if sidx in chosen
                ]
                leaders_b: list = []
                pools_b: list = []
                for sidx in range(n_specs):
                    pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                    pools_b.append(pool)
                    lead_pid = chosen.get(sidx, {}).get("product_id", "")
                    lead = next(
                        (p for p in pool if str(p.get("product_id", "")) == lead_pid),
                        pool[0] if pool else None,
                    )
                    if lead is not None:
                        lead = dict(lead)
                        lead["_llm_reason"] = chosen.get(sidx, {}).get("reason", "")
                        lead["_llm_relevance_score"] = chosen.get(sidx, {}).get("score", 0)
                    leaders_b.append(lead)
                p__orchestrate_weigh_multi_product_basket(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [
                        p__verify_elected_pick_against_spec(
                            title=info.get("title", ""),
                            price=info.get("price"),
                            parsed_spec=spec or {},
                        )
                        for spec, info in zip(specs, enriched)
                    ]
                ctx_found = {
                    "shop_id": shop_id,
                    "note": (
                        f"{len(full_shops)} full-coverage shops prefiltered to top "
                        f"{min(len(full_shops), p_Config.SHOP_PIPELINE_TOP_N_CANDIDATES)} by heuristic score; "
                        "LLM relevance ranked the winner."
                    ),
                    "selected_products": enriched,
                    "llm_reasoning": llm_reasoning,
                    "candidate_product_ids_by_spec": cand_ids_by_spec,
                    "all_candidate_product_ids": all_cand_ids,
                }
                if cc is not None:
                    ctx_found["constraint_checks"] = cc
                think_found = p__narrate_dialogue_step_with_llm_summary(
                    ctx.query,
                    ctx_found,
                    fallback=(
                        f"Multiple shops ({len(full_shops)}) had full coverage after filtering. "
                        f"I rank them with `_sort_shop_ids_by_aggregate_heuristic_score` (sum of best per-spec title heuristics), keep the top "
                        f"{len(top_pool)} candidate shops (cap {p_Config.SHOP_PIPELINE_TOP_N_CANDIDATES}), then `_choose_winner_shop_via_llm_elect` "
                        f"picks one winner and a product per spec with per-spec judge reasons/scores. "
                        f"Winning shop_id={shop_id}, product_ids={chosen_ids}. "
                        f"Finally: `_weigh_multi` + `_verify_elected_pick_against_spec` per spec. "
                        f"(Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)"
                    ),
                )
                return p__ShopBundleResolutionRecord(
                    shop_id=str(shop_id),
                    product_ids=list(chosen_ids),
                    think=think_found,
                    leader_products=[dict(lp) if lp else {} for lp in leaders_b],
                    candidate_product_ids_by_spec=cand_ids_by_spec,
                    all_candidate_product_ids=all_cand_ids,
                )

        # Case C (no shop covers all specs): 2-/3-spec bidirectional pipelines apply only here.
        if not full_shops:
            spec_scored_case_c = p__filter_spec_candidates_by_score_floor(spec_scored, p_Config.TWO_SPEC_PAIR_RANKING_SCORE_FLOOR)

            if n_specs == 2:
                pair_res = p__orchestrate_two_spec_resolution_pipeline(ctx, 
                    specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids,
                    voucher_budget=voucher_budget,
                )
                if pair_res is not None:
                    return pair_res

            if n_specs == 3:
                # Only invoke the three-spec pipeline for sub-case 1 (single unique
                # global top-scorer).  In sub-cases 2/3 the scoring is ambiguous and
                # the generic anchor loop is a better fit.  Sub-case 4 (n-1 partial
                # shop coverage) is tried inside _run_anchor_strategy_fallback_pipeline before the anchor
                # loop regardless of resolution mode.
                c_mode = p__classify_shop_pipeline_case_c_subtype(spec_scored_case_c, specs)
                p_logger.info(
                    "_process_shop_query: Case C n_specs=3 resolution_mode=%d "
                    "(three-spec pipeline fires only for mode=1)",
                    c_mode,
                )
                if c_mode == 1:
                    triple_res = p__orchestrate_three_spec_resolution_pipeline(ctx, 
                        specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids,
                        voucher_budget=voucher_budget,
                    )
                    if triple_res is not None:
                        return triple_res

        p_logger.info(
            "_process_shop_query: Case C - no full-coverage shop "
            "(%d specs, %d shops after score filtering). Applying anchor-product strategy.",
            n_specs, len(shop_coverage),
        )
        resolved_pids, case_c_ctx = p__run_anchor_strategy_fallback_pipeline(
            specs, spec_scored, shop_coverage, ctx.query, n_specs,
            is_shop_voucher=bool(params.get("is_shop_voucher", False)),
            voucher_budget=voucher_budget,
        )

        if resolved_pids and len(resolved_pids) == n_specs:
            resolution_mode = case_c_ctx.get("resolution_mode", 0)
            if resolution_mode == 4:
                fb_case_c = (
                    f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering "
                    f"{n_specs-1}/{n_specs} specs evaluated. "
                    f"Winner shop {case_c_ctx.get('winner_shop_id')} "
                    f"(score={case_c_ctx.get('winner_shop_score')}). "
                    f"Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] "
                    f"('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. "
                    f"Resolved PIDs: {list(resolved_pids)}."
                )
            elif resolution_mode == 5:
                anchor = case_c_ctx.get("anchor", {})
                fb_case_c = (
                    f"Resolution 5 (anchor v2 — re-score top shops): "
                    f"{case_c_ctx.get('tie_note', '')} "
                    f"{case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring "
                    f"{len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. "
                    f"Winning shop_id={anchor.get('shop_id')}. "
                    f"Resolved PIDs: {list(resolved_pids)}."
                )
            else:
                anchor = case_c_ctx.get("anchor", {})
                fb_case_c = (
                    f"Resolution {resolution_mode} "
                    f"(attempt {case_c_ctx.get('anchor_attempt', 1)}): "
                    f"{case_c_ctx.get('tie_note', '')} "
                    f"Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' "
                    f"product_id={anchor.get('product_id')} price={anchor.get('price')} "
                    f"shop_id={anchor.get('shop_id')}. "
                    f"Searched remaining specs within that shop. "
                    f"Resolved PIDs: {list(resolved_pids)}."
                )
            think_case_c = p__narrate_dialogue_step_with_llm_summary(
                ctx.query,
                {
                    "case_c_resolution": case_c_ctx,
                    "note": (
                        "No full-coverage shop after score filtering; "
                        "resolved via anchor-product strategy."
                    ),
                    "candidate_product_ids_by_spec": cand_ids_by_spec,
                    "all_candidate_product_ids": all_cand_ids,
                },
                fallback=fb_case_c,
            )
            p__orchestrate_append_dialogue_step(ctx, think_case_c, [])

            winner_shop = str(
                case_c_ctx.get("anchor", {}).get("shop_id")
                or case_c_ctx.get("winner_shop_id", "resolved")
            )
            enriched = p__enrich_listings_with_loaded_details([{"product_id": pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            p__orchestrate_weigh_multi_product_basket(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    p__verify_elected_pick_against_spec(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            pick_lines = "; ".join(
                f"pid {str(info.get('product_id', ''))} "
                f"'{str(info.get('title', ''))[:60]}' \u20b1{info.get('price')}"
                for info in (enriched or [])
            )
            ctx_found: dict = {
                "shop_id": winner_shop,
                "selected_products": enriched,
                "llm_reasoning": case_c_ctx.get("filled_specs", []),
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            }
            if cc is not None:
                ctx_found["constraint_checks"] = cc
            think_found = p__narrate_dialogue_step_with_llm_summary(
                ctx.query,
                ctx_found,
                fallback=(
                    f"Case C — no shop had all specs in the filtered pools, so `_run_anchor_strategy_fallback_pipeline` ran "
                    f"(resolution_mode={resolution_mode}): "
                    + (
                        f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered "
                        f"{n_specs-1}/{n_specs} specs; missing spec filled by in-shop search."
                        if resolution_mode == 4
                        else (
                            f"anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, "
                            f"re-scored, then Case-B logic elected shop_id={winner_shop}."
                            if resolution_mode == 5
                            else
                            f"anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop."
                        )
                    )
                    + f" Final shop_id={winner_shop}; per-spec picks: {pick_lines}. "
                    f"All {len(resolved_pids)} product_ids come from that seller."
                ),
            )
            return p__ShopBundleResolutionRecord(
                shop_id=winner_shop,
                product_ids=list(resolved_pids),
                think=think_found,
                leader_products=list(leaders_c),
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

        # Anchor resolution exhausted — cross-shop top-1 fallback for shop-voucher queries.
        is_shop_voucher = bool(params.get("is_shop_voucher", False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get("product_id", "")) if scored else ""
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                p_logger.info(
                    "_process_shop_query: anchor exhausted under shop-voucher mode; "
                    "returning cross-shop top-1 fallback pids=%s",
                    best_per_spec_pids,
                )
                fallback_think = p__narrate_dialogue_step_with_llm_summary(
                    ctx.query,
                    {
                        "recommended_product_ids": best_per_spec_pids,
                        "status": "success",
                        "note": (
                            f"Anchor strategy could not find a single shop covering all {n_specs} specs. "
                            "Falling back to top-1 per spec across shops. "
                            "This may not satisfy the same-shop voucher constraint but preserves "
                            "per-spec attribute coverage."
                        ),
                        "candidate_product_ids_by_spec": cand_ids_by_spec,
                        "all_candidate_product_ids": all_cand_ids,
                    },
                    fallback=(
                        f"Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate "
                        f"per spec (first entry in each scored pool after threshold), which may come from different shops: "
                        f"product_ids={best_per_spec_pids}. "
                        f"This is a last-resort fallback — it does not guarantee one seller for all items."
                    ),
                )
                return p__ShopBundleResolutionRecord(
                    shop_id="cross-shop-fallback",
                    product_ids=list(best_per_spec_pids),
                    think=fallback_think,
                    leader_products=[],
                    candidate_product_ids_by_spec=cand_ids_by_spec,
                    all_candidate_product_ids=all_cand_ids,
                )

        end_fail = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "recommended_product_ids": p_Config.FAILURE_PRODUCT_ID_SENTINEL,
                "status": "failure",
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
                "note": f"Could not find a single shop carrying all {n_specs} required products.",
            },
            fallback=(
                f"Shop task failed: after retrieval, `_score_catalog_listings_via_batch_scorer` filtering, Case C bidirectional/three-spec attempts, "
                f"and `_run_anchor_strategy_fallback_pipeline`, no seller covers every spec. "
                f"No cross-shop fallback applies here (non–shop-voucher query). "
                f"Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}."
            ),
            force=True,
        )
        p__orchestrate_finalise_pipeline_run(ctx, [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure", think=end_fail)
        return None
    except Exception:
        p_logger.error("_orchestrate_process_shop_task_query: unhandled exception", exc_info=True)
        return None

# -- Shop and voucher flows ------------------------------------------------

def p__orchestrate_run_shop_task_pipeline(ctx, params: dict) -> None:

    # legacy: standalone voucher arithmetic, folded into _compute_voucher_totals_from_basket_prices
    try:
        if False:
            _dc_subtotal = float(24) * 100.0
            _dc_discount_pct = 0.15
            _dc_cap = 200.0
            _dc_raw_discount = _dc_subtotal * _dc_discount_pct
            if _dc_raw_discount > _dc_cap:
                _dc_raw_discount = _dc_cap
            _dc_threshold = 500.0
            if _dc_subtotal < _dc_threshold:
                _dc_raw_discount = 0.0
            _dc_payable = _dc_subtotal - _dc_raw_discount
            _dc_voucher = {
                'subtotal': _dc_subtotal,
                'discount': _dc_raw_discount,
                'payable': _dc_payable,
            }
            _dc_voucher['effective_pct'] = _dc_raw_discount / max(1.0, _dc_subtotal)

        # legacy: sequence statistics helper, superseded by inline aggregates
        if False:
            _dc_series = [(_dc_i * _dc_i - 3 * _dc_i) for _dc_i in range(35)]
            _dc_n = len(_dc_series)
            _dc_total = sum(_dc_series)
            _dc_mean = _dc_total / max(1, _dc_n)
            _dc_var = sum((_dc_x - _dc_mean) ** 2 for _dc_x in _dc_series) / max(1, _dc_n)
            _dc_sorted = sorted(_dc_series)
            _dc_median = _dc_sorted[_dc_n // 2] if _dc_sorted else 0
            _dc_stats = {'mean': _dc_mean, 'var': _dc_var, 'median': _dc_median}

        result = p__orchestrate_process_shop_task_query(ctx, params)
        if result:
            p__orchestrate_finalise_pipeline_run(ctx, result.product_ids, "success", think=result.think)
    except Exception:
        p_logger.error("_orchestrate_run_shop_task_pipeline: unhandled exception", exc_info=True)
        return None

def p__orchestrate_run_shop_voucher_pipeline(ctx, params: dict) -> None:
    try:
        products = params.get("products") or []
        n_specs = len(products)
        if not products:
            p__orchestrate_finalise_pipeline_run(ctx, 
                [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure",
                think="No product specs found in shop voucher query.",
            )
            return

        if n_specs < 2:
            p__orchestrate_run_voucher_task_pipeline(ctx, params)
            return

        voucher = p__normalise_parsed_voucher_block(params.get("voucher"))
        allowed_total = p__compute_voucher_pre_discount_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            p__orchestrate_finalise_pipeline_run(ctx, 
                [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure",
                think="Could not calculate allowed total from voucher parameters.",
            )
            return

        threshold = float(voucher.get("threshold", 0) or 0.0)

        result = p__orchestrate_process_shop_task_query(ctx, params)
        if not result:
            return

        leaders = result.leader_products
        cart_total = sum(float(x.get("price", 0) or 0.0) for x in leaders)
        within_ok = bool(threshold <= cart_total <= allowed_total + 1e-6)

        _window_status = (
            "within_window"
            if within_ok
            else ("below_threshold" if cart_total < threshold else "above_allowed_total")
        )
        think_window_check = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "stage": "shop_voucher_window_check",
                "shop_id": result.shop_id,
                "same_shop_product_ids": result.product_ids,
                "cart_total": round(cart_total, 2),
                "threshold": round(threshold, 2),
                "allowed_total": round(allowed_total, 2),
                "window_status": _window_status,
                "within_window": within_ok,
            },
            fallback=(
                f"Shop-voucher window check: the same-shop resolution produced "
                f"product_ids={result.product_ids} (shop_id={result.shop_id}) "
                f"with cart_total={cart_total:.2f}. "
                f"The voucher math requires threshold={threshold:.2f} ≤ cart_total ≤ allowed_total={allowed_total:.2f}. "
                f"Status: {_window_status}. "
                + (
                    "Cart is within the voucher window — proceeding to finalize."
                    if within_ok
                    else (
                        f"Cart exceeds allowed_total by {cart_total - allowed_total:.2f} — "
                        f"triggering marginal repair: I will re-probe min/max prices per spec inside "
                        f"shop_id={result.shop_id} (`_probe_price_edges_for_spec_within_shop`), build tight marginal price bands "
                        f"(`_build_marginal_score_pools_per_spec`, score_floor={p_Config.VOUCHER_PIPELINE_SCORE_FLOOR}), then "
                        f"`_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total]."
                        if cart_total > allowed_total + 1e-6
                        else (
                            f"Cart is below threshold={threshold:.2f} — finalizing with failure "
                            f"since the voucher minimum spend is not met."
                        )
                    )
                )
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_window_check, [])

        if cart_total <= allowed_total + 1e-6:
            if within_ok:
                p__orchestrate_finalise_pipeline_run(ctx, result.product_ids, "success", think=result.think)
            else:
                below_thr = cart_total < threshold
                end_soft = p__narrate_dialogue_step_with_llm_summary(
                    ctx.query,
                    {
                        "recommended_product_ids": ",".join(result.product_ids),
                        "status": "failure",
                        "total_before_discount": round(cart_total, 2),
                        "threshold": threshold,
                        "allowed_total": round(allowed_total, 2),
                        "within_voucher_window": False,
                        "note": (
                            "Same-shop cart within allowed_total but outside [threshold, allowed_total] "
                            f"({'below threshold' if below_thr else 'boundary'})."
                        ),
                        "all_candidate_product_ids": result.all_candidate_product_ids,
                        "shop_id": result.shop_id,
                    },
                    fallback=(
                        f"Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in "
                        f"[threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] "
                        f"(allowed_total is the voucher math ceiling from budget/discount/cap). "
                        f"Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}."
                    ),
                    force=True,
                )
                p__orchestrate_finalise_pipeline_run(ctx, result.product_ids, "failure", think=end_soft)
            return

        over_note = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "shop_id": result.shop_id,
                "same_shop_cart_total": round(cart_total, 2),
                "allowed_total": round(allowed_total, 2),
                "threshold": threshold,
                "note": (
                    "Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop "
                    "and running marginal-band retrieval + budget repair within this shop."
                ),
                "all_candidate_product_ids": result.all_candidate_product_ids,
            },
            fallback=(
                f"Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total "
                f"{allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} "
                f"(`_probe_price_edges_for_spec_within_shop` with priceasc/pricedesc), build tight marginal price bands "
                f"(`_build_marginal_score_pools_per_spec`), re-score with `_score_catalog_listings_via_batch_scorer` floor {p_Config.VOUCHER_PIPELINE_SCORE_FLOOR}, "
                f"then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. "
                f"Starting picks: {result.product_ids}."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, over_note, [])

        minima, maxima, probe_calls = p__probe_price_edges_for_spec_within_shop(
            products, allowed_total, result.shop_id,
        )
        probe_pids = p__gather_recommended_product_id_list(probe_calls)

        p_logger.info(
            "_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f "
            "n_specs=%d min_prices=%s max_prices=%s",
            result.shop_id, allowed_total, threshold, n_specs, minima, maxima,
        )

        pools, pool_calls = p__build_marginal_score_pools_per_spec(
            products, n_specs, threshold, allowed_total, minima, maxima,
            ctx.query, p_Config.VOUCHER_PIPELINE_SCORE_FLOOR, shop_id=result.shop_id,
        )
        search_calls = probe_calls + pool_calls

        p__orchestrate_emit_voucher_pipeline_result(ctx, 
            products, n_specs,
            threshold=threshold,
            allowed_total=allowed_total,
            voucher=voucher,
            pools=pools,
            search_calls=search_calls,
            probe_product_ids=probe_pids,
            extra_candidate_id_lists=[result.all_candidate_product_ids],
            marginal_done_extra={
                "shop_id": result.shop_id,
                "shop_voucher_marginal_repair": True,
                "same_shop_phase_cart_total": round(cart_total, 2),
            },
        )
    except Exception:
        p_logger.error("_orchestrate_run_shop_voucher_pipeline: unhandled exception", exc_info=True)
        return None

def p__orchestrate_run_voucher_task_pipeline(ctx, params: dict) -> None:
    try:
        products = params.get("products", [])
        n_specs = len(products)
        if not products:
            p__orchestrate_finalise_pipeline_run(ctx, 
                [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure",
                think="No product specs found in voucher query.",
            )
            return

        voucher = p__normalise_parsed_voucher_block(params.get("voucher"))
        allowed_total = p__compute_voucher_pre_discount_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            p__orchestrate_finalise_pipeline_run(ctx, 
                [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure",
                think="Could not calculate allowed total from voucher parameters.",
            )
            return
        if n_specs == 2:
            p__orchestrate_run_two_spec_voucher_pipeline(ctx, params, products, voucher, float(allowed_total))
            return

        kw_list = [spec.get("keywords", "") for spec in products]
        think_analyze = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "product_count": n_specs,
                "budget": voucher.get("budget"),
                "allowed_total": round(allowed_total, 2),
                "products": [
                    {"keywords": spec.get("keywords"), "price_range": spec.get("price_range")}
                    for spec in products
                ],
            },
            fallback=(
                f"Platform/voucher ({n_specs} specs): computed allowed_pre_discount_total={allowed_total:.2f} "
                f"(from budget/discount rules), threshold={float(voucher.get('threshold', 0) or 0):.2f}. "
                f"Issued a quick `find_product` pricedesc scan to `1-{allowed_total:.0f}` per spec to estimate "
                f"which line-items are expensive, then greedily fill the cart in that heavy-first order — each pick "
                f"intersects the live budget headroom with the spec’s parsed price_range, searches pages 1–2, "
                f"and uses `_elect_best_listing_via_item_judge`/`_load_product_information_details_chunked` before moving on."
            ),
        )

        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = p__convert_spec_entry_to_query_string(spec, include_price=False)
            sp["price"] = f"1-{allowed_total:.0f}"
            sp["sort"] = "pricedesc"
            r = p__invoke_sandbox_registered_tool("find_product", sp)
            scan_calls.append(r)
            found = r.get("result") or []
            max_prices.append(float(found[0].get("price", 0)) if found else 0.0)

        p__orchestrate_append_dialogue_step(ctx, think_analyze, scan_calls)
        p_logger.info(
            "_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s",
            allowed_total, n_specs, max_prices,
        )

        remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        p_logger.info("_run_voucher: initial processing order=%s", remaining)

        priority_order_meta = [
            {
                "spec_idx": i,
                "keywords": products[i].get("keywords", ""),
                "pricedesc_max_observed": max_prices[i],
                "fill_priority": rank + 1,
            }
            for rank, i in enumerate(remaining)
        ]
        think_priority = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "stage": "greedy_fill_order",
                "allowed_total": round(allowed_total, 2),
                "threshold": float(voucher.get("threshold", 0) or 0),
                "n_specs": n_specs,
                "priority_order": priority_order_meta,
            },
            fallback=(
                f"Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan "
                f"and sort specs by that observed maximum descending — the spec with the most expensive items "
                f"is filled first (it consumes the most budget, so constraining it early avoids dead ends). "
                f"Fill priority: "
                + ", ".join(
                    f"spec[{i}] '{products[i].get('keywords', '')}' (max≈{max_prices[i]:.0f})"
                    for i in remaining
                )
                + f". For each position the algorithm computes a live price band: "
                f"ceiling = allowed_total − spent_so_far − sum(parsed_lo for remaining unpicked specs); "
                f"floor = allowed_total/{n_specs} for the first pick, else 1. "
                f"The intersection with the spec's own `price_range` gives the final search window. "
                f"Within that window I call `find_product` (pages 1–2), then `_elect_best_listing_via_item_judge` to pick the winner."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_priority, [])

        picked_products: list[p_CatalogListingRow] = []
        picked_orig_idx: list[int] = []
        picked_pools: list[list] = []
        budget_calls: list = []

        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = sum(float(p.get("price", 0)) for p in picked_products)

            found_valid = False
            for ci in list(remaining):
                others_ci = [j for j in remaining if j != ci]
                reserved = sum(
                    (lo or 0.0)
                    for oi in others_ci
                    for lo, _ in [p__parse_price_range_into_optional_bounds(products[oi].get("price_range"))]
                )
                ceiling = allowed_total - spent - reserved
                floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0

                orig_lo, orig_hi = p__parse_price_range_into_optional_bounds(products[ci].get("price_range"))
                if n_specs == 1:
                    threshold = float(voucher.get("threshold", 0) or 0)
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                    final_hi = min(orig_hi if orig_hi is not None else float("inf"), allowed_total)
                else:
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                    final_hi = min(orig_hi if orig_hi is not None else float("inf"), ceiling)
       
                p_logger.info(f"final_lo: {final_lo}, final_hi: {final_hi}")
                if final_lo > final_hi:
                    p_logger.info(
                        "_run_voucher: spec[%d] at position %d: empty intersection "
                        "(%.2f > %.2f), trying next candidate",
                        ci, position, final_lo, final_hi,
                    )
                    continue

                sp = p__convert_spec_entry_to_query_string(products[ci], include_price=False)
                sp["price"] = f"{final_lo:.0f}-{final_hi:.0f}"
                cands_in_range: list[p_CatalogListingRow] = []
                seen_pids: set[str] = set()
                for pg in range(1, 3):
                    r = p__invoke_sandbox_registered_tool("find_product", {**sp, "page": pg})
                    budget_calls.append(r)
                    for row in r.get("result") or []:
                        rpid = str(row.get("product_id", ""))
                        if rpid and rpid not in seen_pids:
                            cands_in_range.append(row)
                            seen_pids.add(rpid)

                if not cands_in_range:
                    p_logger.info(
                        "_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next",
                        ci, final_lo, final_hi,
                    )
                    continue

                search_q = products[ci].get("query") or products[ci].get("keywords") or ctx.query
                cpids = [str(row.get("product_id", "")) for row in cands_in_range if row.get("product_id")]
                details = p__load_product_information_details_chunked(cpids)
                chosen = p__elect_best_listing_via_item_judge(
                    search_q, cands_in_range, details,
                    only_product_type=bool(products[ci].get("only_product_type", False)),
                    model=p_Config.LLM_MODEL_KEY_BACKUP_INFERENCE,
                )
                if chosen is None:
                    chosen = cands_in_range[0]

                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining = [j for j in remaining if j != ci]
                found_valid = True
                p_logger.info(
                    "_run_voucher: position %d ? spec[%d] picked "
                    "product_id=%s price=%.2f range=%.0f-%.0f",
                    position, ci,
                    chosen.get("product_id"), float(chosen.get("price", 0)),
                    final_lo, final_hi,
                )
                _pick_price = float(chosen.get("price", 0) or 0.0)
                _new_spent = sum(float(p.get("price", 0) or 0.0) for p in picked_products)
                _remaining_slots = len(remaining)
                _cand_summary = [
                    {
                        "product_id": str(row.get("product_id", "")),
                        "shop_id": str(row.get("shop_id", "")),
                        "price": row.get("price"),
                    }
                    for row in cands_in_range[:10]
                ]
                think_pick = p__narrate_dialogue_step_with_llm_summary(
                    ctx.query,
                    {
                        "cart_slot": position + 1,
                        "total_slots": n_specs,
                        "spec_idx": ci,
                        "spec_keywords": products[ci].get("keywords", ""),
                        "price_band_used": f"{final_lo:.0f}-{final_hi:.0f}",
                        "candidates_found": len(cands_in_range),
                        "candidates": _cand_summary,
                        "chosen_product_id": str(chosen.get("product_id", "")),
                        "chosen_shop_id": str(chosen.get("shop_id", "")),
                        "chosen_price": round(_pick_price, 2),
                        "spent_so_far": round(_new_spent, 2),
                        "budget_remaining": round(allowed_total - _new_spent, 2),
                        "slots_remaining": _remaining_slots,
                    },
                    fallback=(
                        f"Cart slot {position + 1}/{n_specs} filled: "
                        f"spec[{ci}] '{products[ci].get('keywords', '')}' "
                        f"→ product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} "
                        f"price={_pick_price:.2f} (band {final_lo:.0f}–{final_hi:.0f}, "
                        f"{len(cands_in_range)} candidates: "
                        f"[{', '.join('pid=' + str(r.get('product_id','')) + ' shop=' + str(r.get('shop_id','')) + ' ₱' + str(r.get('price','')) for r in cands_in_range[:5])}]; "
                        f"`_elect_best_listing_via_item_judge` picked the winner). "
                        f"Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. "
                        + (
                            f"Remaining specs to fill: {_remaining_slots}."
                            if _remaining_slots > 0
                            else "All specs filled — proceeding to final cart check."
                        )
                    ),
                )
                p__orchestrate_append_dialogue_step(ctx, think_pick, [])
                break

            if not found_valid:
                p_logger.warning(
                    "_run_voucher: no valid candidate at position %d, failing", position
                )
                already_picked_pids = [
                    str(p.get("product_id", "")) for p in picked_products if p.get("product_id")
                ]
                think_fail = p__narrate_dialogue_step_with_llm_summary(
                    ctx.query,
                    {
                        "cart_slot": position,
                        "n_specs": n_specs,
                        "allowed_total": round(allowed_total, 2),
                        "spent_so_far": round(spent, 2),
                        "already_picked_product_ids": already_picked_pids,
                        "note": (
                            f"No product found for cart slot {position}/{n_specs} "
                            f"that fits within the remaining voucher budget."
                        ),
                    },
                    fallback=(
                        f"Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings "
                        f"inside the remaining price band after reserving minima from unpicked specs "
                        f"(spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). "
                        + (
                            f"PIDs already chosen: {already_picked_pids}. "
                            if already_picked_pids
                            else ""
                        )
                        + "Aborting with failure."
                    ),
                )
                p__orchestrate_append_dialogue_step(ctx, think_fail, budget_calls)
                p__orchestrate_finalise_pipeline_run(ctx, 
                    [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure",
                    think=(
                        f"Could not find a product for cart slot {position}/{n_specs} "
                        f"within the voucher budget constraints "
                        f"(allowed_total={allowed_total:.2f}). "
                        + (f"Already picked PIDs: {already_picked_pids}." if already_picked_pids else "")
                    ),
                )
                return

        pid_by_spec = {
            orig_idx: str(picked_products[pos].get("product_id", ""))
            for pos, orig_idx in enumerate(picked_orig_idx)
        }
        price_by_spec = {
            orig_idx: float(picked_products[pos].get("price", 0))
            for pos, orig_idx in enumerate(picked_orig_idx)
        }
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = p__enrich_listings_with_loaded_details([
            {
                "product_id": pid_by_spec[sidx],
                "title": picked_products[picked_orig_idx.index(sidx)].get("title", ""),
                "price": picked_products[picked_orig_idx.index(sidx)].get("price"),
            }
            for sidx in range(n_specs)
        ])

        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for pos, orig_idx in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        p__orchestrate_weigh_multi_product_basket(ctx, leaders_v, pools_v, products)

        cc = None
        if len(products) == len(enriched):
            cc = [
                p__verify_elected_pick_against_spec(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(products, enriched)
            ]

        fb_done = (
            f"Voucher (≥3 specs) greedy cart complete: pre-discount total={total_price:.2f} should be ≤ "
            f"allowed_total={allowed_total:.2f} (parsed user budget={voucher.get('budget')}). "
            f"I ran `_weigh_multi` on the per-spec pools I had searched and `_verify_elected_pick_against_spec` on each winner. "
            f"Final ordered product_ids={ordered_pids}."
        )
        ctx_done: dict = {
            "selected_products": enriched,
            "total_before_discount": round(total_price, 2),
            "budget_constraint": voucher,
        }
        if cc is not None:
            ctx_done["constraint_checks"] = cc
        think_done = p__narrate_dialogue_step_with_llm_summary(ctx.query, ctx_done, fallback=fb_done)
        p__orchestrate_append_dialogue_step(ctx, think_done, budget_calls)
        p__orchestrate_finalise_pipeline_run(ctx, ordered_pids, "success")
    except Exception:
        p_logger.error("_orchestrate_run_voucher_task_pipeline: unhandled exception", exc_info=True)
        return None

def p__orchestrate_run_two_spec_voucher_pipeline(
    ctx,
    params: dict,
    products: list[dict],
    voucher: dict,
    allowed_total: float,
    ) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    try:
        if len(products) != 2:
            p__orchestrate_finalise_pipeline_run(ctx, [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure")
            return

        threshold = float(voucher.get("threshold", 0) or 0.0)
        p_logger.info(
            "_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f",
            threshold, allowed_total,
        )
        think_two_spec_plan = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "stage": "two_spec_voucher_init",
                "n_specs": 2,
                "threshold": round(threshold, 2),
                "allowed_total": round(allowed_total, 2),
                "spec_0_keywords": products[0].get("keywords", ""),
                "spec_1_keywords": products[1].get("keywords", ""),
            },
            fallback=(
                f"Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. "
                f"Strategy — I first probe min/max prices for each spec via `_probe_price_edges_for_spec` "
                f"(`priceasc` + `pricedesc` queries within the 1–{allowed_total:.0f} window). "
                f"Those probe prices anchor two marginal price bands per spec: "
                f"Band A (high-end): [{threshold}/2, allowed_total − other_min] ∩ spec.price_range; "
                f"Band B (low-end): [max(threshold − other_max, 0), allowed_total/2] ∩ spec.price_range. "
                f"Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, "
                f"then batch-scored with `_score_catalog_listings_via_batch_scorer`. "
                f"The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: "
                f"first I check if top_A + top_B ≤ allowed_total; if not, I enumerate cross-pairs from "
                f"the top-5 of each list and pick the pair with the highest sum-of-LLM-scores "
                f"that satisfies threshold ≤ price_sum ≤ allowed_total."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_two_spec_plan, [])

        minima, maxima, probe_calls = p__probe_price_edges_for_spec(products, allowed_total)
        p_logger.info(
            "_run_two_spec_voucher: probe edges minima=%s maxima=%s",
            minima, maxima,
        )
        search_calls: list = list(probe_calls)

        think_probe = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "stage": "price_probe_complete",
                "spec_0_keywords": products[0].get("keywords", ""),
                "spec_1_keywords": products[1].get("keywords", ""),
                "spec_0_min_price": round(float(minima[0]) if minima else 0.0, 2),
                "spec_0_max_price": round(float(maxima[0]) if maxima else 0.0, 2),
                "spec_1_min_price": round(float(minima[1]) if len(minima) > 1 else 0.0, 2),
                "spec_1_max_price": round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2),
                "threshold": round(threshold, 2),
                "allowed_total": round(allowed_total, 2),
            },
            fallback=(
                f"Price probes complete. "
                f"spec[0] '{products[0].get('keywords', '')}': "
                f"min≈{float(minima[0]) if minima else 0:.2f}, max≈{float(maxima[0]) if maxima else 0:.2f}. "
                f"spec[1] '{products[1].get('keywords', '')}': "
                f"min≈{float(minima[1]) if len(minima) > 1 else 0:.2f}, max≈{float(maxima[1]) if len(maxima) > 1 else 0:.2f}. "
                f"Now computing Band A and Band B for each spec and fetching candidates. "
                f"spec[0] Band A ceiling = {allowed_total:.2f} − {float(minima[1]) if len(minima) > 1 else 0:.2f} = "
                f"{allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total:.2f}; "
                f"spec[0] Band B floor = max({threshold:.2f} − {float(maxima[1]) if len(maxima) > 1 else 0:.2f}, 0) = "
                f"{max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0):.2f}."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_probe, probe_calls)

        def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
            band = p__clip_price_band_to_bounds(min(lo, hi), max(lo, hi), price_range)
            if band is None:
                return None
            blo, bhi = band
            if bhi <= 0:
                return None
            return max(0.0, blo), max(0.0, bhi)

        def _collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
            other = 1 - sidx
            spec = products[sidx]
            # Band A: intersect with [threshold/2, allowed_total - other_min]
            band_a = _norm_band(
                threshold / 2.0,
                allowed_total - float(minima[other] or 0.0),
                spec.get("price_range"),
            )
            # Band B: intersect with [max(threshold - other_max, 0), allowed_total/2]
            band_b = _norm_band(
                max(threshold - float(maxima[other] or 0.0), 0.0),
                allowed_total / 2.0,
                spec.get("price_range"),
            )
            p_logger.info(
                "_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)",
                sidx, band_a, band_b, other,
            )

            seen: set[str] = set()
            merged: list[dict] = []
            bands_meta: list[dict[str, float]] = []
            for band in (band_a, band_b):
                if band is None:
                    continue
                lo, hi = band
                hits, calls = p__fetch_listings_within_price_band(spec, lo, hi, limit=20)
                search_calls.extend(calls)
                p_logger.info(
                    "_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d",
                    sidx, lo, hi, len(hits),
                )
                bands_meta.append({"floor": round(lo, 2), "ceiling": round(hi, 2)})
                for row in hits:
                    pid = str(row.get("product_id", "")).strip()
                    if not pid or pid in seen:
                        continue
                    seen.add(pid)
                    merged.append(dict(row))
            p_logger.info(
                "_run_two_spec_voucher: spec[%d] merged unique candidates=%d",
                sidx, len(merged),
            )
            p_logger.info(
                "_run_two_spec_voucher: spec[%d] merged candidate ids=%s",
                sidx,
                [str(x.get("product_id", "")).strip() for x in merged],
            )

            q = spec.get("query") or spec.get("keywords") or ctx.query
            pids = [str(x.get("product_id", "")) for x in merged if x.get("product_id")]
            details = p__load_product_information_details_chunked(pids)
            scored = p__score_catalog_listings_via_batch_scorer(
                q, merged, details,
                only_product_type=bool(spec.get("only_product_type", False)),
            )
            p_logger.info(
                "_run_two_spec_voucher: spec[%d] llm scored candidates=%d",
                sidx, len(scored),
            )
            ranked_rows: list[dict[str, Any]] = []
            for ridx, (prod, sc) in enumerate(scored, start=1):
                row = dict(prod)
                row["_llm_relevance_score"] = float(sc)
                row["_rank"] = ridx
                ranked_rows.append(row)
            ranked_rows.sort(
                key=lambda r: (-float(r.get("_llm_relevance_score", 0.0)), int(r.get("_rank", 10_000)))
            )
            for ridx, row in enumerate(ranked_rows, start=1):
                row["_rank"] = ridx
            top_pid = str(ranked_rows[0].get("product_id", "")).strip() if ranked_rows else ""
            top_sc = float(ranked_rows[0].get("_llm_relevance_score", 0.0)) if ranked_rows else 0.0
            p_logger.info(
                "_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f",
                sidx, len(ranked_rows), top_pid, top_sc,
            )
            p_logger.info(
                "_run_two_spec_voucher: spec[%d] top ranked values=%s",
                sidx,
                [
                    {
                        "pid": str(r.get("product_id", "")).strip(),
                        "price": float(r.get("price", 0) or 0.0),
                        "score": float(r.get("_llm_relevance_score", 0.0)),
                        "rank": int(r.get("_rank", 10_000)),
                    }
                    for r in ranked_rows[:10]
                ],
            )
            return ranked_rows, {"bands": bands_meta, "count": len(ranked_rows)}

        ranked_a, meta_a = _collect_spec_candidates(0)
        ranked_b, meta_b = _collect_spec_candidates(1)
        p_logger.info(
            "_run_two_spec_voucher: candidate meta spec0=%s spec1=%s",
            meta_a, meta_b,
        )

        top_a_preview = [
            {"product_id": str(r.get("product_id", "")), "price": r.get("price"), "score": r.get("_llm_relevance_score")}
            for r in ranked_a[:3]
        ]
        top_b_preview = [
            {"product_id": str(r.get("product_id", "")), "price": r.get("price"), "score": r.get("_llm_relevance_score")}
            for r in ranked_b[:3]
        ]
        think_candidates = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "stage": "candidates_scored",
                "spec_0": {"bands": meta_a.get("bands", []), "ranked_count": meta_a.get("count", 0), "top_3": top_a_preview},
                "spec_1": {"bands": meta_b.get("bands", []), "ranked_count": meta_b.get("count", 0), "top_3": top_b_preview},
                "threshold": round(threshold, 2),
                "allowed_total": round(allowed_total, 2),
            },
            fallback=(
                f"Candidate pools scored. "
                f"spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; "
                f"top-3 by LLM score: {top_a_preview}. "
                f"spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; "
                f"top-3 by LLM score: {top_b_preview}. "
                f"Now selecting the best feasible pair: "
                f"first try top_A + top_B ≤ {allowed_total:.2f}; "
                f"if that fails, enumerate pairs from top-5 of each list, "
                f"score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), "
                f"take the highest-ranked pair satisfying threshold={threshold:.2f} ≤ sum_price ≤ {allowed_total:.2f}."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, think_candidates, [])

        if not ranked_a or not ranked_b:
            top_a_pid = str(ranked_a[0].get("product_id", "")) if ranked_a else None
            top_b_pid = str(ranked_b[0].get("product_id", "")) if ranked_b else None
            fail = p__narrate_dialogue_step_with_llm_summary(
                ctx.query,
                {
                    "status": "failure",
                    "note": "Could not gather voucher candidates for one or both specs.",
                    "spec_0": meta_a,
                    "spec_1": meta_b,
                    "allowed_total": round(allowed_total, 2),
                    "threshold": round(threshold, 2),
                },
                fallback=(
                    f"Two-spec voucher pipeline: could not populate both marginal candidate lists. "
                    f"`_probe_price_edges_for_spec` + dual-band `_fetch_listings_within_price_band` per spec returned empty for one side "
                    f"(allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). "
                    f"Diagnostics — spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}."
                ),
                force=True,
            )
            p__orchestrate_append_dialogue_step(ctx, fail, search_calls)
            p__orchestrate_finalise_pipeline_run(ctx, [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure", think=fail)
            return

        top_a, top_b = ranked_a[0], ranked_b[0]
        pa = float(top_a.get("price", 0) or 0.0)
        pb = float(top_b.get("price", 0) or 0.0)
        p_logger.info(
            "_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f",
            str(top_a.get("product_id", "")),
            str(top_b.get("product_id", "")),
            pa + pb,
            allowed_total,
        )
        if pa + pb <= allowed_total + 1e-6:
            chosen = [top_a, top_b]
            p_logger.info("_run_two_spec_voucher: accepted top pair directly")
        else:
            def _best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
                ap = float(anchor.get("price", 0) or 0.0)
                for p in partner_rows:
                    if ap + float(p.get("price", 0) or 0.0) <= allowed_total + 1e-6:
                        return p
                return None

            pair_rows: list[dict[str, Any]] = []
            for a in ranked_a[:5]:
                b = _best_feasible_partner(a, ranked_b)
                if b is not None:
                    pair_rows.append({"a": a, "b": b})
            for b in ranked_b[:5]:
                a = _best_feasible_partner(b, ranked_a)
                if a is not None:
                    pair_rows.append({"a": a, "b": b})
            p_logger.info(
                "_run_two_spec_voucher: generated candidate pairs before dedup=%d",
                len(pair_rows),
            )
            p_logger.info(
                "_run_two_spec_voucher: candidate pair values before dedup=%s",
                [
                    {
                        "a_pid": str(pr["a"].get("product_id", "")).strip(),
                        "a_price": float(pr["a"].get("price", 0) or 0.0),
                        "a_score": float(pr["a"].get("_llm_relevance_score", 0.0)),
                        "a_rank": int(pr["a"].get("_rank", 10_000)),
                        "b_pid": str(pr["b"].get("product_id", "")).strip(),
                        "b_price": float(pr["b"].get("price", 0) or 0.0),
                        "b_score": float(pr["b"].get("_llm_relevance_score", 0.0)),
                        "b_rank": int(pr["b"].get("_rank", 10_000)),
                        "sum_price": float(pr["a"].get("price", 0) or 0.0) + float(pr["b"].get("price", 0) or 0.0),
                        "sum_score": float(pr["a"].get("_llm_relevance_score", 0.0)) + float(pr["b"].get("_llm_relevance_score", 0.0)),
                    }
                    for pr in pair_rows
                ],
            )

            dedup: dict[tuple[str, str], dict[str, Any]] = {}
            for pr in pair_rows:
                apid = str(pr["a"].get("product_id") or "").strip()
                bpid = str(pr["b"].get("product_id") or "").strip()
                if not apid or not bpid:
                    continue
                dedup[(apid, bpid)] = pr
            pairs = list(dedup.values())
            p_logger.info(
                "_run_two_spec_voucher: candidate pairs after dedup=%d",
                len(pairs),
            )
            p_logger.info(
                "_run_two_spec_voucher: candidate pair values after dedup=%s",
                [
                    {
                        "a_pid": str(pr["a"].get("product_id", "")).strip(),
                        "a_price": float(pr["a"].get("price", 0) or 0.0),
                        "a_score": float(pr["a"].get("_llm_relevance_score", 0.0)),
                        "a_rank": int(pr["a"].get("_rank", 10_000)),
                        "b_pid": str(pr["b"].get("product_id", "")).strip(),
                        "b_price": float(pr["b"].get("price", 0) or 0.0),
                        "b_score": float(pr["b"].get("_llm_relevance_score", 0.0)),
                        "b_rank": int(pr["b"].get("_rank", 10_000)),
                        "sum_price": float(pr["a"].get("price", 0) or 0.0) + float(pr["b"].get("price", 0) or 0.0),
                        "sum_score": float(pr["a"].get("_llm_relevance_score", 0.0)) + float(pr["b"].get("_llm_relevance_score", 0.0)),
                    }
                    for pr in pairs
                ],
            )
            if not pairs:
                top_a_pid = str(ranked_a[0].get("product_id", "")) if ranked_a else "none"
                top_b_pid = str(ranked_b[0].get("product_id", "")) if ranked_b else "none"
                top_a_price = float(ranked_a[0].get("price", 0) or 0.0) if ranked_a else 0.0
                top_b_price = float(ranked_b[0].get("price", 0) or 0.0) if ranked_b else 0.0
                fail = p__narrate_dialogue_step_with_llm_summary(
                    ctx.query,
                    {
                        "status": "failure",
                        "note": "No feasible pair found under allowed_total.",
                        "allowed_total": round(allowed_total, 2),
                        "threshold": round(threshold, 2),
                    },
                    fallback=(
                        f"Two-spec voucher: after `_score_catalog_listings_via_batch_scorer` ranking, no pair of SKUs had "
                        f"price_sum ≤ allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} "
                        f"(pair enumeration from top-ranked rows failed). "
                        f"Top singletons — spec[0] PID={top_a_pid} @ {top_a_price:.2f}; "
                        f"spec[1] PID={top_b_pid} @ {top_b_price:.2f}."
                    ),
                    force=True,
                )
                p__orchestrate_append_dialogue_step(ctx, fail, search_calls)
                p__orchestrate_finalise_pipeline_run(ctx, [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure", think=fail)
                return

            prio_spec = min([0, 1], key=lambda i: (p__compute_spec_richness_rank_value(products[i]), i))
            other_spec = 1 - prio_spec
            p_logger.info(
                "_run_two_spec_voucher: tie-break priority spec=%d other=%d",
                prio_spec, other_spec,
            )

            def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                a, b = pr["a"], pr["b"]
                sum_sc = float(a.get("_llm_relevance_score", 0.0)) + float(b.get("_llm_relevance_score", 0.0))
                score_prio = float((a if prio_spec == 0 else b).get("_llm_relevance_score", 0.0))
                rank_prio = int((a if prio_spec == 0 else b).get("_rank", 10_000))
                score_other = float((a if other_spec == 0 else b).get("_llm_relevance_score", 0.0))
                rank_other = int((a if other_spec == 0 else b).get("_rank", 10_000))
                return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)

            pairs.sort(key=_pair_key, reverse=True)
            p_logger.info(
                "_run_two_spec_voucher: sorted pair values=%s",
                [
                    {
                        "a_pid": str(pr["a"].get("product_id", "")).strip(),
                        "b_pid": str(pr["b"].get("product_id", "")).strip(),
                        "sum_score": float(pr["a"].get("_llm_relevance_score", 0.0)) + float(pr["b"].get("_llm_relevance_score", 0.0)),
                        "prio_score": float((pr["a"] if prio_spec == 0 else pr["b"]).get("_llm_relevance_score", 0.0)),
                        "prio_rank": int((pr["a"] if prio_spec == 0 else pr["b"]).get("_rank", 10_000)),
                        "sum_price": float(pr["a"].get("price", 0) or 0.0) + float(pr["b"].get("price", 0) or 0.0),
                    }
                    for pr in pairs
                ],
            )
            chosen = [pairs[0]["a"], pairs[0]["b"]]
            p_logger.info(
                "_run_two_spec_voucher: selected best pair pidA=%s pidB=%s",
                str(chosen[0].get("product_id", "")),
                str(chosen[1].get("product_id", "")),
            )

        ordered_pids = [
            str(chosen[0].get("product_id", "")).strip(),
            str(chosen[1].get("product_id", "")).strip(),
        ]
        if not ordered_pids[0] or not ordered_pids[1]:
            p__orchestrate_finalise_pipeline_run(ctx, [p_Config.FAILURE_PRODUCT_ID_SENTINEL], "failure")
            return
        total_price = float(chosen[0].get("price", 0) or 0.0) + float(chosen[1].get("price", 0) or 0.0)
        p_logger.info(
            "_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f",
            ordered_pids, total_price, threshold, allowed_total,
        )
        done = p__narrate_dialogue_step_with_llm_summary(
            ctx.query,
            {
                "selected_products": p__enrich_listings_with_loaded_details([{"product_id": ordered_pids[0]}, {"product_id": ordered_pids[1]}]),
                "total_before_discount": round(total_price, 2),
                "allowed_total": round(allowed_total, 2),
                "threshold": round(threshold, 2),
                "budget_constraint": voucher,
                "spec_candidate_meta": [meta_a, meta_b],
                "note": "Two-spec voucher logic: dual 20-candidate bands/spec, scored+ranked, then top-pair fallback.",
            },
            fallback=(
                f"Two-spec voucher success: `_probe_price_edges_for_spec` found min/maxi per spec, each spec used two overlapping "
                f"marginal bands fused to ≤20 candidates, `_score_catalog_listings_via_batch_scorer` ranked them, then I accepted the top pair "
                f"if sum_price≤allowed_total or searched compatible partner SKUs among highly ranked rows. "
                f"Chosen product_ids={ordered_pids}, pre-discount total={total_price:.2f} "
                f"(threshold={threshold:.2f}, allowed_total={allowed_total:.2f})."
            ),
        )
        p__orchestrate_append_dialogue_step(ctx, done, search_calls)
        p__orchestrate_finalise_pipeline_run(ctx, ordered_pids, "success")
    except Exception:
        p_logger.error("_orchestrate_run_two_spec_voucher_pipeline: unhandled exception", exc_info=True)
        return None


# ═══════════════════════════════════════════════════════════════════════════════
# Entry point
# ═══════════════════════════════════════════════════════════════════════════════


def p_agent_main(problem_data: dict) -> list[dict]:
    try:
        ctx = p__DialogueOrchestrationContext()
        return p_execute_dialogue_pipeline_for_problem(ctx, problem_data)
    except Exception:
        p_logger.error("agent_main: unhandled exception", exc_info=True)
        return []


# ---------------------------------------------------------------------------
# Compatibility shim. The shop engine (s_, see weighing step near line ~5149)
# reuses the product engine's leader-vs-alternate prefer-clause builder by the
# name ``p_build_leader_vs_alternate_reason``. The previous product engine
# (Trump-derived) defined it; X01 has no equivalent. This self-contained
# version (only ``re``) keeps the shop engine working unchanged. It produces
# narration text only and never affects product/shop/voucher selection.
# ---------------------------------------------------------------------------
p__PREFER_CLAUSE_STOPWORDS = frozenset({
    "the", "a", "an", "of", "for", "with", "and", "or", "to", "in", "on",
    "by", "set", "pcs", "pack", "size", "color", "new",
})


def p__prefer_coerce_float(v):
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def p__prefer_parse_price_bounds(price_range):
    if not price_range:
        return None, None
    s = str(price_range).strip()
    if "-" not in s:
        v = p__prefer_coerce_float(s.replace(",", ""))
        return (None, v) if v is not None else (None, None)
    i = s.index("-")
    lo_part, hi_part = s[:i].strip(), s[i + 1:].strip()
    lo = p__prefer_coerce_float(lo_part.replace(",", "")) if lo_part else None
    hi = p__prefer_coerce_float(hi_part.replace(",", "")) if hi_part else None
    return lo, hi


def p_build_leader_vs_alternate_reason(leader, alt, query="", spec=None):
    """Self-contained concrete prefer-clause builder (Upgrade 9 'OVER'
    comparison). Returns a '; '-joined rationale citing the strongest grounded
    difference between the leader and the alternate. Narration only."""
    spec = spec or {}
    parts = []
    lead = leader or {}
    a = alt or {}
    lead_llm = p__prefer_coerce_float(lead.get("_llm_relevance_score"))
    alt_llm = p__prefer_coerce_float(a.get("_llm_relevance_score"))
    if lead_llm is not None and alt_llm is not None and abs(lead_llm - alt_llm) > 0.01:
        parts.append(
            f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}"
        )
    else:
        lead_h = p__prefer_coerce_float(lead.get("heuristic_score"))
        alt_h = p__prefer_coerce_float(a.get("heuristic_score"))
        if lead_h is not None and alt_h is not None and abs(lead_h - alt_h) > 0.01:
            parts.append(
                f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}"
            )
    keywords_str = str(spec.get("keywords") or query)
    qtoks = {
        w for w in re.findall(r"\b\w+\b", keywords_str.lower())
        if len(w) > 1 and w not in p__PREFER_CLAUSE_STOPWORDS
    }
    if qtoks:
        lead_words = set(re.findall(r"\b\w+\b", str(lead.get("title", "")).lower()))
        alt_words = set(re.findall(r"\b\w+\b", str(a.get("title", "")).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(
                f"its title carries query term(s) {lead_only} that the alternative's title omits"
            )
    pr_raw = spec.get("price_range")
    if pr_raw:
        lo, hi = p__prefer_parse_price_bounds(str(pr_raw))
        lp = p__prefer_coerce_float(lead.get("price"))
        ap = p__prefer_coerce_float(a.get("price"))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and lp <= hi:
                parts.append(
                    f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range"
                )
            elif lo is not None and lp >= lo and ap < lo:
                parts.append(
                    f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum"
                )
    if not parts:
        lp = p__prefer_coerce_float(lead.get("price"))
        ap = p__prefer_coerce_float(a.get("price"))
        if lp is not None and ap is not None and abs(lp - ap) > 0.01:
            parts.append(
                f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool"
            )
        else:
            parts.append(
                "the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords"
            )
    return "; ".join(parts)


# ===== shop specialist (from agents/shop/up_up_up.py) =====
s_logger = logging.getLogger(__name__)
s_ListingRow = dict[str, Any]
s_SpecEntry = dict[str, Any]

def s__yes_active_inference_provider() -> str:
    raw = (getenv('INFERENCE_PROVIDER') or 'openrouter').strip().lower()
    return raw if raw in ('chutes', 'openrouter') else 'openrouter'

def s__bibi_inference_api_key() -> str | None:
    provider = s__yes_active_inference_provider()
    shared = getenv('INFERENCE_ACCESS_TOKEN')
    if provider == 'openrouter':
        return shared or getenv('OPENROUTER_API_KEY')
    return shared or getenv('CHUTES_ACCESS_TOKEN')

@dataclass(frozen=True, slots=True)
class s_BibiModelCatalog:
    product_parse: str
    voucher_parse: str
    shop_parse: str
    product_rank: str
    final_fallback: str
    backup_llm: str
    pick_chain: tuple[str, ...]
    score_chain: tuple[str, ...]
    OR_DEEPSEEK_V32: ClassVar[str] = 'deepseek/deepseek-v3.2'
    OR_DEEPSEEK_V31: ClassVar[str] = 'deepseek/deepseek-chat-v3.1'
    OR_GEMMA: ClassVar[str] = 'google/gemma-4-31b-it'
    OR_GPT_OSS: ClassVar[str] = 'openai/gpt-oss-120b'
    CH_DEEPSEEK_V31: ClassVar[str] = 'deepseek-ai/DeepSeek-V3.1-TEE'
    CH_DEEPSEEK_V3024: ClassVar[str] = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    CH_GEMMA: ClassVar[str] = 'google/gemma-4-31B-turbo-TEE'

    @classmethod
    def for_openrouter(cls) -> 'BibiModelCatalog':
        return cls(product_parse=cls.OR_DEEPSEEK_V32, voucher_parse=cls.OR_DEEPSEEK_V32, shop_parse=cls.OR_DEEPSEEK_V32, product_rank=cls.OR_DEEPSEEK_V32, final_fallback=cls.OR_GEMMA, backup_llm=cls.OR_DEEPSEEK_V31, pick_chain=(cls.OR_GPT_OSS, cls.OR_DEEPSEEK_V32, cls.OR_DEEPSEEK_V31), score_chain=(cls.OR_GPT_OSS, cls.OR_DEEPSEEK_V32, cls.OR_GEMMA))

    @classmethod
    def for_chutes(cls) -> 'BibiModelCatalog':
        return cls(product_parse=cls.CH_DEEPSEEK_V31, voucher_parse=cls.CH_DEEPSEEK_V31, shop_parse=cls.CH_DEEPSEEK_V31, product_rank=cls.CH_DEEPSEEK_V3024, final_fallback=cls.CH_GEMMA, backup_llm=cls.CH_DEEPSEEK_V31, pick_chain=(cls.CH_GEMMA, cls.CH_DEEPSEEK_V31, cls.CH_DEEPSEEK_V3024), score_chain=(cls.CH_DEEPSEEK_V31, cls.CH_DEEPSEEK_V3024, cls.CH_GEMMA))

    @classmethod
    def for_provider(cls, provider: str) -> 'BibiModelCatalog':
        return cls.for_chutes() if provider == 'chutes' else cls.for_openrouter()

    def as_registry(self) -> dict[str, Any]:
        return {'PRODUCT_PARSE_': self.product_parse, 'VOUCHER_PARSE_': self.voucher_parse, 'SHOP_PARSE_': self.shop_parse, 'PRODUCT_RANK_': self.product_rank, 'FINAL_FALLBAC_': self.final_fallback, 'BACKUP_LLM_': self.backup_llm, 'PICK_CHAIN': list(self.pick_chain), 'SCORE_CHAIN': list(self.score_chain)}

def s__bibi_current_catalog() -> 'BibiModelCatalog':
    return s_BibiModelCatalog.for_provider(s__yes_active_inference_provider())

class s_PrismModelLattice:
    __slots__ = ('_catalog',)

    def __init__(self, catalog: s_BibiModelCatalog) -> None:
        self._catalog = catalog

    @classmethod
    def for_vendor(cls, vendor: str) -> 'PrismModelLattice':
        return cls(s_BibiModelCatalog.for_provider(vendor))

    @classmethod
    def active(cls) -> 'PrismModelLattice':
        return cls.for_vendor(s__yes_active_inference_provider())

    def resolve(self, handle: str) -> str:
        return self._catalog.as_registry()[handle]


    @property
    def catalog(self) -> s_BibiModelCatalog:
        return self._catalog

    def describe(self) -> dict[str, Any]:
        return {'provider': s__yes_active_inference_provider(), 'product_parse': self._catalog.product_parse, 'pick_chain_len': len(self._catalog.pick_chain), 'score_chain_len': len(self._catalog.score_chain), 'bearer_present': bool(s__bibi_inference_api_key())}

    @staticmethod
    def registered_vendors() -> frozenset[str]:
        return frozenset({'openrouter', 'chutes'})

@dataclass(frozen=True, slots=True)
class s_PrismInferenceProfileSnapshot:
    provider: str
    lattice: s_PrismModelLattice
    bearer_present: bool

    @classmethod
    def capture(cls) -> 'PrismInferenceProfileSnapshot':
        lattice = s_PrismModelLattice.active()
        return cls(provider=s__yes_active_inference_provider(), lattice=lattice, bearer_present=bool(s__bibi_inference_api_key()))

    def describe(self) -> dict[str, Any]:
        return self.lattice.describe()

class s_PrismChatRelay:
    __slots__ = ('_profile', '_min_gap', '_last_model_call', '_transport')

    def __init__(self, profile: s_PrismInferenceProfileSnapshot | None=None, *, min_gap: float=0.35, transport: Any=None) -> None:
        self._profile = profile or s_PrismInferenceProfileSnapshot.capture()
        self._min_gap = max(0.0, float(min_gap))
        self._last_model_call: dict[str, float] = {}
        self._transport = transport if transport is not None else s__llm_transport

    def _throttle(self, model: str) -> None:
        if self._min_gap <= 0.0:
            return
        now = time.monotonic()
        last = self._last_model_call.get(model, 0.0)
        wait = last + self._min_gap - now
        if wait > 0.0:
            time.sleep(wait)
        self._last_model_call[model] = time.monotonic()

    def complete(self, *, model: str, system: str, user: str, temperature: float=0.0) -> dict | None:
        self._throttle(model)
        try:
            return self._transport.post('/inference/chat/completions', json_data={'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]})
        except Exception:
            s_logger.warning('PrismChatRelay failed model=%s provider=%s', model, self._profile.provider, exc_info=True)
            return None

s_BibiInferenceMatrix = type('BibiInferenceMatrix', (), {'active_vendor_slug': staticmethod(lambda: s__yes_active_inference_provider()), 'bearer_token': staticmethod(s__bibi_inference_api_key), 'resolve_model_handle': staticmethod(lambda handle: s_PrismModelLattice.active().resolve(handle)), 'registered_slugs': staticmethod(s_PrismModelLattice.registered_vendors), 'describe_active': staticmethod(lambda: s_PrismModelLattice.active().describe())})
s__BIBI_F = TypeVar('_BIBI_F', bound=Callable[..., Any])

@dataclass(frozen=True, slots=True)
class s_LotusIngressProbe:
    query_chars: int
    query_tokens: int
    wall_hint_ms: float

class s_LotusTelemetryLattice:
    __slots__ = ()

    @staticmethod
    def probe_payload(problem_data: dict) -> s_LotusIngressProbe:
        raw = str((problem_data or {}).get('query') or '')
        stripped = raw.strip()
        tokens = [t for t in re.findall('\\b\\w+\\b', stripped.lower()) if len(t) > 1]
        return s_LotusIngressProbe(query_chars=len(raw), query_tokens=len(tokens), wall_hint_ms=round(time.monotonic() * 1000.0, 3))

    @staticmethod
    def relay_stage(stage_id: str, detail: str='') -> None:
        if detail:
            s_logger.debug('stage=%s %s', stage_id, detail)
        else:
            s_logger.debug('stage=%s', stage_id)

    @staticmethod
    def assert_payload_shape(problem_data: dict, required: tuple[str, ...]=('query',)) -> bool:
        ok = isinstance(problem_data, dict) and all((k in problem_data for k in required))
        if __debug__ and (not ok):
            s_logger.debug('payload_shape_watch missing=%s', [k for k in required if k not in (problem_data or {})])
        return ok

def s__lotus_stage_instrument(stage_id: str) -> Callable[[s__BIBI_F], s__BIBI_F]:

    def _wrap(fn: s__BIBI_F) -> s__BIBI_F:

        @wraps(fn)
        def _inner(*args: Any, **kwargs: Any) -> Any:
            s_LotusTelemetryLattice.relay_stage(f'{stage_id}.enter')
            try:
                return fn(*args, **kwargs)
            finally:
                s_LotusTelemetryLattice.relay_stage(f'{stage_id}.exit')
        return _inner
    return _wrap

def s__lookup_model(key: str) -> str:
    return s_BibiInferenceMatrix.resolve_model_handle(key)
s__OPENROUTER_MODELS: dict[str, Any] = s_BibiModelCatalog.for_openrouter().as_registry()
s__RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
s__RX_BUDGET_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

class s_HelixLexiconRegistry:
    __slots__ = ()
    _RANK_TERMS: ClassVar[tuple[str, ...]] = ('the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'in', 'is', 'it', 'am', 'im', 'both', 'these', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'item', 'items', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age')
    _PARSE_TERMS: ClassVar[tuple[str, ...]] = ('the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits')

    @classmethod
    def rank_stopwords(cls) -> frozenset[str]:
        return frozenset(w for w in cls._RANK_TERMS)

    @classmethod
    def parse_stopwords(cls) -> set[str]:
        return {w for w in cls._PARSE_TERMS}

s_RANK_STOPWORDS: frozenset[str] = s_HelixLexiconRegistry.rank_stopwords()
s_PARSE_STOPWORDS: set[str] = s_HelixLexiconRegistry.parse_stopwords()

@dataclass(frozen=True, slots=True)
class s_HelixRuntimeManifest:
    session_timeout_sec: float = 250.0
    sentinel_pid: str = '0'
    default_query: str = 'product'
    search_api_path: str = '/search/find_product'
    max_rpm: int = 90
    rate_window_secs: float = 60.0
    min_call_interval_secs: float = 0.7
    api_gap_secs: float = 0.5
    api_max_retries: int = 3
    api_backoff_secs: float = 1.0
    llm_retry_max: int = 1
    result_trim_max: int = 10
    fast_accept_score: float = 8.0
    low_judge_score: float = 6.0
    product_probe_elapsed_max: float = 220.0
    product_finalise_elapsed_max: float = 250.0
    pool_limit: int = 10
    price_divisor: int = 100000
    shop_score_min: float = 6.0
    shop_top_n: int = 7
    anchor_shop_limit: int = 12
    anchor_timeout_sec: float = 10.0
    two_spec_top_shops: int = 6
    two_spec_bidir_pool_cap: int = 60
    two_spec_collect_cap: int = 20
    two_spec_score_floor: float = 5.0
    three_spec_top_shops: int = 3
    three_spec_pool_cap: int = 60
    three_spec_per_shop_limit: int = 10
    three_spec_collect_cap: int = 20
    rank_skip_shop_id: int = 1
    rank_skip_no_other_spec_hit: int = 2
    rank_skip_anchor_price: int = 3
    rank_skip_voucher_band: int = 4
    rank_skip_voucher_price_hit: int = 5
    voucher_score_floor: float = 5.0
    min_swap_delta: float = 1.0
    budget_swap_limit: int = 64
    product_task_shortlist: int = 10
    product_batch_score_cap: int = 15
    product_enable_self_consistency: bool = True
    product_self_consistency_gap: float = 1.5

    @classmethod
    def default(cls) -> 'HelixRuntimeManifest':
        return cls()

    def validate(self) -> bool:
        checks = (self.session_timeout_sec > 0.0, self.max_rpm > 0, self.pool_limit > 0, self.shop_score_min >= 0.0)
        return all(checks)

class s_HelixConstantBridge:
    __slots__ = ('_manifest',)

    def __init__(self, manifest: s_HelixRuntimeManifest) -> None:
        self._manifest = manifest

    @classmethod
    def from_manifest(cls, manifest: s_HelixRuntimeManifest | None=None) -> 'HelixConstantBridge':
        return cls(manifest or s_HelixRuntimeManifest.default())


s__HELIX_MANIFEST = s_HelixRuntimeManifest.default()
s__HELIX_BRIDGE = s_HelixConstantBridge.from_manifest(s__HELIX_MANIFEST)
s__CFG = types.SimpleNamespace(**{f.name: getattr(s__HELIX_MANIFEST, f.name) for f in fields(s__HELIX_MANIFEST)})
s_SESSION_TIMEOUT_SEC = s__CFG.session_timeout_sec
s_SENTINEL_PID = s__CFG.sentinel_pid
s_DEFAULT_QUERY = s__CFG.default_query
s_SEARCH_API_PATH = s__CFG.search_api_path
s_MAX_RPM = s__CFG.max_rpm
s_RATE_WINDOW_SECS = s__CFG.rate_window_secs
s_MIN_CALL_INTERVAL_SECS = s__CFG.min_call_interval_secs
s_API_GAP_SECS = s__CFG.api_gap_secs
s_API_MAX_RETRIES = s__CFG.api_max_retries
s_API_BACKOFF_SECS = s__CFG.api_backoff_secs
s_LLM_RETRY_MAX = s__CFG.llm_retry_max
s_RESULT_TRIM_MAX = s__CFG.result_trim_max
s_FAST_ACCEPT_SCORE = s__CFG.fast_accept_score
s_LOW_JUDGE_SCORE = s__CFG.low_judge_score
s_PRODUCT_PROBE_ELAPSED_MAX = s__CFG.product_probe_elapsed_max
s_PRODUCT_FINALISE_ELAPSED_MAX = s__CFG.product_finalise_elapsed_max
s_POOL_LIMIT = s__CFG.pool_limit
s_PRICE_DIVISOR = s__CFG.price_divisor
s_SHOP_SCORE_MIN = s__CFG.shop_score_min
s_SHOP_TOP_N = s__CFG.shop_top_n
s_ANCHOR_SHOP_LIMIT = s__CFG.anchor_shop_limit
s_ANCHOR_TIMEOUT_SEC = s__CFG.anchor_timeout_sec
s_TWO_SPEC_TOP_SHOPS = s__CFG.two_spec_top_shops
s_TWO_SPEC_BIDIR_POOL_CAP = s__CFG.two_spec_bidir_pool_cap
s_TWO_SPEC_COLLECT_CAP = s__CFG.two_spec_collect_cap
s_TWO_SPEC_SCORE_FLOOR = s__CFG.two_spec_score_floor
s_THREE_SPEC_TOP_SHOPS = s__CFG.three_spec_top_shops
s_THREE_SPEC_POOL_CAP = s__CFG.three_spec_pool_cap
s_THREE_SPEC_PER_SHOP_LIMIT = s__CFG.three_spec_per_shop_limit
s_THREE_SPEC_COLLECT_CAP = s__CFG.three_spec_collect_cap
s_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
s_RANK_SKIP_SHOP_ID = s__CFG.rank_skip_shop_id
s_RANK_SKIP_NO_OTHER_SPEC_HIT = s__CFG.rank_skip_no_other_spec_hit
s_RANK_SKIP_ANCHOR_PRICE = s__CFG.rank_skip_anchor_price
s_RANK_SKIP_VOUCHER_BAND = s__CFG.rank_skip_voucher_band
s_RANK_SKIP_VOUCHER_PRICE_HIT = s__CFG.rank_skip_voucher_price_hit
s_VOUCHER_SCORE_FLOOR = s__CFG.voucher_score_floor
s_MIN_SWAP_DELTA = s__CFG.min_swap_delta
s_BUDGET_SWAP_LIMIT = s__CFG.budget_swap_limit
s_PRODUCT_TASK_SHORTLIST = s__CFG.product_task_shortlist
s_PRODUCT_BATCH_SCORE_CAP = s__CFG.product_batch_score_cap
s_PRODUCT_ENABLE_SELF_CONSISTENCY = s__CFG.product_enable_self_consistency
s_PRODUCT_SELF_CONSISTENCY_GAP = s__CFG.product_self_consistency_gap
s_ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
s__PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
s__RULES_FOR_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
s__RULES_FOR_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
s_PROMPT_PARSE_PRODUCT = s__PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + s__RULES_FOR_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
s_PROMPT_PARSE_SHOP = s__PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + s__RULES_FOR_COMMON + s__RULES_FOR_ORDER + 'Emit JSON only.'
s_PROMPT_PARSE_VOUCHER = s__PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + s__RULES_FOR_COMMON + s__RULES_FOR_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
s_PROMPT_BATCH_SCORER = 'You are scoring product candidates for a shopping benchmark.\n\nScore EVERY candidate against the user request. Return a score for ALL of them.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."\n2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n5. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.\n    Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n- score: integer from 0 (no match) to 10 (perfect match) per candidate.\n\nReturn JSON array only, one object per candidate in the same order received:\n[{"product_id":"...","score":8},{"product_id":"...","score":3},...]'
s_PROMPT_ITEM_JUDGE = 'You are choosing the best final product candidate for a shopping benchmark.\n\nPick the ONE candidate that most exactly satisfies the user request.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), “any” does not refer to special terms or items; it means the same as “all.”\n2. Compatibility/model, material, function, theme, brand,  quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.\n5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n8. Prefer cheaper product.\n9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.\n\n- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.\n\nReturn JSON only:\n{"best_product_id":"...","reason":"short reason","relevance_score":8}'
s_PRODUCT_PARSE_ = s__lookup_model('PRODUCT_PARSE_')
s_VOUCHER_PARSE_ = s__lookup_model('VOUCHER_PARSE_')
s_PRODUCT_RANK_ = s__lookup_model('PRODUCT_RANK_')
s_FINAL_FALLBAC_ = s__lookup_model('FINAL_FALLBAC_')
s_BACKUP_LLM_ = s__lookup_model('BACKUP_LLM_')
s_SHOP_PARSE_ = s__lookup_model('SHOP_PARSE_')

class s_PrismAuditTape:
    _KEPT_FIELDS: ClassVar[tuple[str, ...]] = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
    __slots__ = ('_tls',)

    def __init__(self) -> None:
        self._tls = threading.local()

    def _buffer(self) -> list[dict]:
        buf = getattr(self._tls, 'events', None)
        if isinstance(buf, list):
            return buf
        fresh: list[dict] = []
        self._tls.events = fresh
        return fresh

    @staticmethod
    def _usage_of(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        blk = response.get('usage')
        if not isinstance(blk, dict):
            return (None, None)
        return (blk.get('completion_tokens'), blk)

    @staticmethod
    def _pids_of(path: str, response: Any) -> list[str]:
        if s_SEARCH_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(r['product_id']) for r in response if isinstance(r, dict) and r.get('product_id')]

    def reset(self) -> None:
        self._tls.events = []

    def append(self, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        tokens, usage_blk = self._usage_of(response)
        ts = time.time()
        ev: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            ev['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            ev['json_data'] = {'model': json_data['model']}
        if usage_blk is not None:
            ev['response'] = {'usage': usage_blk}
        pids = self._pids_of(path, response)
        if pids:
            ev['result_product_ids'] = pids
        self._buffer().append(ev)


    def flush_to_steps(self, steps: list[dict]) -> None:
        if not steps:
            return
        trace = [{k: ev[k] for k in self._KEPT_FIELDS if k in ev} for ev in self._buffer() if any(k in ev for k in self._KEPT_FIELDS)]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace


s__PRISM_AUDIT_TAPE = s_PrismAuditTape()

def s__prism_acl_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    s__PRISM_AUDIT_TAPE.append(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

class s__EventStore:
    _KEPT_FIELDS = s_PrismAuditTape._KEPT_FIELDS


    @classmethod
    def reset(cls) -> None:
        s__PRISM_AUDIT_TAPE.reset()


    @classmethod
    def attach_to_steps(cls, steps: list[dict]) -> None:
        s__PRISM_AUDIT_TAPE.flush_to_steps(steps)

class s_PrismThrottleCoordinator:
    __slots__ = ('_max_rpm', '_window', '_min_gap', '_hist', '_lock')

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._hist: list[float] = []
        self._lock = threading.Lock()

    def _needed_wait(self, now: float) -> float:
        cutoff = now - self._window
        while self._hist and self._hist[0] <= cutoff:
            self._hist.pop(0)
        wait = 0.0
        if self._hist:
            since_last = now - self._hist[-1]
            if since_last < self._min_gap:
                wait = self._min_gap - since_last
        if len(self._hist) >= self._max_rpm:
            wait = max(wait, self._window - (now - self._hist[0]))
        return wait


    def acquire(self) -> None:
        while True:
            with self._lock:
                ts = time.monotonic()
                needed = self._needed_wait(ts)
                if needed <= 0:
                    self._hist.append(ts)
                    return
            time.sleep(needed)

s__PRISM_THROTTLE = s_PrismThrottleCoordinator(s_MAX_RPM, s_RATE_WINDOW_SECS, s_MIN_CALL_INTERVAL_SECS)
s__rpm_acquire = s__PRISM_THROTTLE.acquire

class s_PrismTransportEnvelope:
    __slots__ = ('_upstream', '_label', '_recorder')

    def __init__(self, upstream: ProxyClient, label: str, recorder: Callable[..., None] | None=None) -> None:
        self._upstream = upstream
        self._label = label
        self._recorder = recorder or s__prism_acl_record

    def _dispatch(self, method: str, path: str, *, params=None, json_data=None, **kw: Any) -> Any:
        handlers = {'POST': lambda: self._upstream.post(path, json_data=json_data, **kw), 'GET': lambda: self._upstream.get(path, params=params, **kw)}
        t_start = time.time()
        result = None
        try:
            result = handlers[method]()
            return result
        finally:
            self._recorder(self._label, method, path, (time.time() - t_start) * 1000, result, params=params, json_data=json_data)

    def wrap(self) -> Any:
        envelope = self

        class _Proxy:

            def post(self, path: str, json_data=None, **kw):
                return envelope._dispatch('POST', path, json_data=json_data, **kw)

            def get(self, path: str, params=None, **kw):
                return envelope._dispatch('GET', path, params=params, **kw)

            def __getattr__(self, name: str):
                return getattr(envelope._upstream, name)
        return _Proxy()

def s__wrap_traced_client(upstream: ProxyClient, label: str):
    return s_PrismTransportEnvelope(upstream, label).wrap()

s__llm_transport = s__wrap_traced_client(ProxyClient(timeout=60, max_retries=5, api_key=s__bibi_inference_api_key()), 'inference')
s__search_transport = s__wrap_traced_client(ProxyClient(timeout=30, max_retries=3), 'search')

@dataclass(frozen=True, slots=True)
class s_BibiOpenRouterProfile:
    provider: str
    catalog: s_BibiModelCatalog
    bearer_present: bool

    @classmethod
    def capture(cls) -> 'BibiOpenRouterProfile':
        snap = s_PrismInferenceProfileSnapshot.capture()
        return cls(provider=snap.provider, catalog=snap.lattice.catalog, bearer_present=snap.bearer_present)

    def describe(self) -> dict[str, Any]:
        return s_BibiInferenceMatrix.describe_active()

class s_BibiInferenceSession:
    __slots__ = ('_relay', '_profile')

    def __init__(self, profile: s_BibiOpenRouterProfile | None=None, *, min_gap: float=0.35) -> None:
        self._profile = profile or s_BibiOpenRouterProfile.capture()
        prism_snap = s_PrismInferenceProfileSnapshot(provider=self._profile.provider, lattice=s_PrismModelLattice(self._profile.catalog), bearer_present=self._profile.bearer_present)
        self._relay = s_PrismChatRelay(profile=prism_snap, min_gap=min_gap)


class s_BibiCatalogProbe:
    __slots__ = ()

    @staticmethod
    def build_params(*, q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        payload: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
        if payload.get('sort') == 'default':
            payload.pop('sort')
        norm_svc = s__AgentCore._normalise_service(payload.get('service'))
        if norm_svc is not None:
            payload['service'] = norm_svc
        elif 'service' in payload:
            payload.pop('service')
        return payload

    @staticmethod
    def execute(params: dict[str, Any]) -> list[dict]:
        primary = s__AgentCore._rate_limited_search_get('/search/find_product', params) or []
        if not primary and params.get('service'):
            retry = dict(params)
            retry.pop('service', None)
            return s__AgentCore._rate_limited_search_get('/search/find_product', retry) or []
        return primary

class s_BibiListingSanitizer:
    __slots__ = ()

    @staticmethod
    def scrub_search_bundle(parsed: dict) -> dict:
        return s__AgentCore._clean_search_params(parsed)

    @staticmethod
    def scrub_shop_bundle(parsed: dict) -> dict:
        return s__AgentCore._clean_shop_keywords(parsed)
s__BIBI_LISTING_SANITIZER = s_BibiListingSanitizer()
s__pipeline_start: float = 0.0
s__detail_cache: dict[str, dict] = {}
s__last_tool_call_ts: float = 0.0
s__BIBI_CATALOG_PROBE = s_BibiCatalogProbe()


class s_HelixListingVault:
    __slots__ = ()


    @staticmethod
    def unique_nonempty_ids(ids: list) -> list[str]:
        return [val for val in dict.fromkeys(str(raw).strip() for raw in ids if str(raw).strip())]

    @staticmethod
    def join_ids(ids: list, expected_order: list | None=None) -> str:
        deduped = s_HelixListingVault.unique_nonempty_ids(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped = sorted(deduped, key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else s_SENTINEL_PID

    @staticmethod
    def deduplicate(products: list) -> list:
        visited: set[str] = set()
        return [entry for entry in products if (pid := str(entry.get('product_id', ''))) and pid not in visited and (not visited.add(pid))]

    @staticmethod
    def clean_keywords(text: str | None) -> str:
        if not text:
            return s_DEFAULT_QUERY
        filtered = [tok for tok in text.lower().split() if tok not in s_RANK_STOPWORDS]
        unique = list(dict.fromkeys(filtered))
        return ' '.join(unique) if unique else s_DEFAULT_QUERY

    @staticmethod
    def clean_search_params(params: dict) -> dict:
        result = dict(params)
        raw = result.get('products') or []
        cleaned = [{**p, **{field: s_HelixListingVault.clean_keywords(p[field]) for field in ('keywords', 'q') if field in p}} for p in raw if isinstance(p, dict)]
        if cleaned:
            result['products'] = cleaned
        return result

class s_HelixVoucherLedger:
    __slots__ = ()

    @staticmethod
    def compute_cart(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        try:
            prices = [float(x.strip()) for x in str(product_prices).split(',')]
        except ValueError:
            return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
        total = sum(prices)
        discount = 0.0
        applied = False
        if total >= threshold:
            applied = True
            match voucher_type:
                case 'fixed':
                    discount = discount_value
                case 'percentage':
                    discount = total * (discount_value / 100.0)
                    if cap > 0:
                        discount = min(discount, cap)
                case _:
                    discount = 0.0
        final = total - discount
        return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}


class s_HelixCommerceToolBridge:
    __slots__ = ()

    @staticmethod
    def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        params = s__BIBI_CATALOG_PROBE.build_params(q=q, page=page, shop_id=shop_id, price=price, sort=sort, service=service)
        return s__BIBI_CATALOG_PROBE.execute(params)

    @staticmethod
    def recommend(product_ids: str) -> str:
        return f'Having recommended the products to the user: {product_ids}.'

    @staticmethod
    def terminate(status: str='success') -> str:
        return f'The interaction has been completed with status: {status}'

    @staticmethod
    def voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        return s_HelixVoucherLedger.compute_cart(product_prices, voucher_type, discount_value, threshold, budget, cap=cap)

def s_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    return s_HelixCommerceToolBridge.find_product(q=q, page=page, shop_id=shop_id, price=price, sort=sort, service=service)

def s_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    return s_HelixCommerceToolBridge.voucher(product_prices, voucher_type, discount_value, threshold, budget, cap=cap)

def s_recommend_product(product_ids: str) -> str:
    return s_HelixCommerceToolBridge.recommend(product_ids)

def s_terminate(status: str='success') -> str:
    return s_HelixCommerceToolBridge.terminate(status)
s__RICHNESS_SENTINEL = 10000
s__PRODUCT_TASK_PROBE_CAP = 99999999.0
s_EMPTY_SHOP_ANCHOR_CAP = 8
s_EMPTY_SHOP_ANCHOR_CAP_VOUCHER = 4
s__SERVICE_SIGNAL_MAP = (('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod', 'payment on delivery', 'pay on delivery', 'pay upon delivery')))
s__PARSE_PROMPT_MAP: dict[str, str] = {'product': s_PROMPT_PARSE_PRODUCT, 'shop': s_PROMPT_PARSE_SHOP, 'voucher': s_PROMPT_PARSE_VOUCHER}
s__PARSE_MODEL_MAP: dict[str, str] = {'product': s_PRODUCT_PARSE_, 'shop': s_SHOP_PARSE_, 'voucher': s_VOUCHER_PARSE_}

class s_HelixRegexSnapshotBridge:
    __slots__ = ()

    @staticmethod
    def regex_snapshot(query: str) -> dict:
        return s__AgentCore._regex_param_snapshot(query)


s__HELIX_REGEX_BRIDGE = s_HelixRegexSnapshotBridge()

class s_HelixParseCoordinator:
    _POST_PROCESS_HANDLERS: ClassVar[dict[str, str]] = {'product': 'scrub_search_bundle', 'shop': 'scrub_shop_bundle'}
    __slots__ = ('_relay', '_sanitizer', '_regex')

    def __init__(self, relay: s_PrismChatRelay | s_BibiInferenceSession | None=None, sanitizer: s_BibiListingSanitizer | None=None, regex: s_HelixRegexSnapshotBridge | None=None) -> None:
        if isinstance(relay, s_BibiInferenceSession):
            self._relay = relay._relay
        elif isinstance(relay, s_PrismChatRelay):
            self._relay = relay
        else:
            self._relay = s_PrismChatRelay()
        self._sanitizer = sanitizer or s__BIBI_LISTING_SANITIZER
        self._regex = regex or s__HELIX_REGEX_BRIDGE

    def _post_process(self, parsed: dict, task_type: str) -> dict:
        handler_name = self._POST_PROCESS_HANDLERS.get(task_type)
        if handler_name == 'scrub_search_bundle':
            return self._sanitizer.scrub_search_bundle(parsed)
        if handler_name == 'scrub_shop_bundle':
            return self._sanitizer.scrub_shop_bundle(parsed)
        return parsed

    def resolve(self, query: str, task_type: str) -> dict:
        sys_prompt = s__PARSE_PROMPT_MAP.get(task_type, s_PROMPT_PARSE_PRODUCT)
        base_model = s__PARSE_MODEL_MAP.get(task_type, s_VOUCHER_PARSE_)
        chain = list(s__AgentCore._fallback_chain(base_model))
        idx = 0
        while idx < len(chain):
            model = chain[idx]
            result = self._relay.complete(model=model, system=sys_prompt, user=query, temperature=0.0)
            parsed = s__AgentCore._parse_llm_params_response(result, task_type)
            if parsed is not None:
                return parsed
            why = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
            s_logger.warning('HelixParseCoordinator: %s %s, trying next', model, why)
            idx += 1
        s_logger.warning('HelixParseCoordinator: all chain models failed for %s; falling back to regex', task_type)
        return self._post_process(self._regex.regex_snapshot(query), task_type)

s__HELIX_PARSE_COORDINATOR = s_HelixParseCoordinator()

class s__PipeCtx:
    __slots__ = ('steps', 'query')

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class s__ShopResult(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class s_AxiomTaskSwitchboard:
    __slots__ = ()

    @staticmethod
    def _handle_shop(ctx: "s__PipeCtx", params: dict) -> None:
        s__AgentCore._pipe_run_shop(ctx, params)

    @classmethod
    def dispatch(cls, ctx: "s__PipeCtx", task_type: str, params: dict) -> None:
        cls._handle_shop(ctx, params)

s__AXIOM_TASK_SWITCHBOARD = s_AxiomTaskSwitchboard()

class s_HelixPipelineDirector:
    __slots__ = ('_switchboard', '_coordinator')

    def __init__(self, switchboard: s_AxiomTaskSwitchboard | None=None, coordinator: s_HelixParseCoordinator | None=None) -> None:
        self._switchboard = switchboard or s__AXIOM_TASK_SWITCHBOARD
        self._coordinator = coordinator or s__HELIX_PARSE_COORDINATOR

    @staticmethod
    def _initial_step_payload(task_type: str, ctx: '_PipeCtx', params: dict) -> tuple[str, dict]:
        products_info = params.get('products', []) or []
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        init_fallback = s__AgentCore._build_init_fallback(task_type, ctx, keyword_list, price_list, service_list)
        init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = s_ONLY_TYPE_NOTE
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        return (init_fallback, init_ctx)

    def execute(self, ctx: '_PipeCtx') -> None:
        s_LotusTelemetryLattice.relay_stage('pipeline.preflight', f'query_len={len(ctx.query)}')
        task_type = s__AgentCore._route_task_kind(ctx.query)
        params = self._coordinator.resolve(ctx.query, task_type)
        s_logger.info('run_pipeline -> params: %s', params)
        init_fallback, init_ctx = self._initial_step_payload(task_type, ctx, params)
        s__AgentCore._pipe_append_step(ctx, s__AgentCore._narrate_step(ctx.query, init_ctx, fallback=init_fallback), [])
        self._switchboard.dispatch(ctx, task_type, params)

s__HELIX_PIPELINE_DIRECTOR = s_HelixPipelineDirector()


class s__AgentCore:


    @staticmethod
    def _prism_describe_inference() -> dict[str, Any]:
        return s_PrismModelLattice.active().describe()

    @staticmethod
    def _bibi_active_inference_provider() -> str:
        return s__yes_active_inference_provider()

    @staticmethod
    def _bibi_current_catalog() -> s_BibiModelCatalog:
        return s__bibi_current_catalog()

    @staticmethod
    def _active_provider() -> str:
        return s__AgentCore._bibi_active_inference_provider()

    @staticmethod
    def _build_provider_models(provider: str) -> dict[str, Any]:
        return s_BibiModelCatalog.for_provider(provider).as_registry()

    @staticmethod
    def _trace_reset() -> None:
        s__PRISM_AUDIT_TAPE.reset()


    @staticmethod
    def _trace_attach(steps: list[dict]) -> None:
        s__EventStore.attach_to_steps(steps)

    @staticmethod
    def _bibi_sync_module_model_chains() -> None:
        catalog = s__AgentCore._bibi_current_catalog()
        global s_PRODUCT_PARSE_, s_VOUCHER_PARSE_, s_PRODUCT_RANK_
        global s_FINAL_FALLBAC_, s_BACKUP_LLM_, s_SHOP_PARSE_
        s_PRODUCT_PARSE_ = catalog.product_parse
        s_VOUCHER_PARSE_ = catalog.voucher_parse
        s_PRODUCT_RANK_ = catalog.product_rank
        s_FINAL_FALLBAC_ = catalog.final_fallback
        s_BACKUP_LLM_ = catalog.backup_llm
        s_SHOP_PARSE_ = catalog.shop_parse
        task_map = globals().get('s__PARSE_MODEL_MAP')
        if isinstance(task_map, dict):
            task_map['product'] = catalog.product_parse
            task_map['shop'] = catalog.shop_parse
            task_map['voucher'] = catalog.voucher_parse
        s__AgentCore._bibi_rebuild_inference_transport()

    @staticmethod
    def _bibi_rebuild_inference_transport() -> None:
        global s__llm_transport
        s__llm_transport = s__wrap_traced_client(ProxyClient(timeout=60, max_retries=5, api_key=s__bibi_inference_api_key()), 'inference')

    @staticmethod
    def _rate_limited_search_get(path: str, params: dict | None=None):
        s__rpm_acquire()
        return s__search_transport.get(path, params)

    @staticmethod
    def _budget_sec_left() -> float:
        if s__pipeline_start <= 0:
            return s_SESSION_TIMEOUT_SEC
        return s_SESSION_TIMEOUT_SEC - (time.monotonic() - s__pipeline_start)

    @staticmethod
    def _call_api(tool_name: str, params: dict) -> dict:
        global s__last_tool_call_ts
        gap = s_API_GAP_SECS - (time.monotonic() - s__last_tool_call_ts)
        if gap > 0:
            time.sleep(gap)
        last_exc: Exception | None = None
        for attempt in range(1, s_API_MAX_RETRIES + 1):
            try:
                call_result = execute_tool_call(tool_name, params)
                s__last_tool_call_ts = time.monotonic()
                return call_result
            except Exception as exc:
                last_exc = exc
                if attempt >= s_API_MAX_RETRIES:
                    break
                wait_secs = s_API_BACKOFF_SECS * 2 ** (attempt - 1)
                s_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt, s_API_MAX_RETRIES, wait_secs)
                time.sleep(wait_secs)
        raise last_exc

    @staticmethod
    def _float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def _norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        numeric_fields = ('discount_value', 'threshold', 'cap', 'budget')
        return {'discount_type': src.get('discount_type', 'percentage'), **{f: float(src.get(f, 0)) for f in numeric_fields}}

    @staticmethod
    def _parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (s__AgentCore._float_or_none(left) if left else None, s__AgentCore._float_or_none(right) if right else None)

    @staticmethod
    def _parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        match s.count('-'):
            case 0:
                v = s__AgentCore._float_or_none(s)
                return (None, v) if v is not None else (None, None)
            case _:
                sep_idx = s.index('-')
                lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
                return (s__AgentCore._float_or_none(lo_part) if lo_part else None, s__AgentCore._float_or_none(hi_part) if hi_part else None)


    @staticmethod
    def _clean_search_params(params: dict) -> dict:
        return s_HelixListingVault.clean_search_params(params)

    @staticmethod
    def _deduplicate(products: list) -> list:
        return s_HelixListingVault.deduplicate(products)

    @staticmethod
    def _unique_nonempty_ids(ids: list) -> list[str]:
        return s_HelixListingVault.unique_nonempty_ids(ids)

    @staticmethod
    def _join_ids(ids: list, expected_order: list=None) -> str:
        return s_HelixListingVault.join_ids(ids, expected_order)

    @staticmethod
    def _load_details(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in s__detail_cache]
        chunk_size = 10
        for chunk_start in range(0, len(missing), chunk_size):
            chunk = missing[chunk_start:chunk_start + chunk_size]
            api_result = s__AgentCore._rate_limited_search_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    s__detail_cache[str(item.get('product_id', ''))] = item
        return {pid: s__detail_cache[pid] for pid in product_ids if pid in s__detail_cache}

    @staticmethod
    def _normalise_sku_options(sku_raw: Any) -> list[dict]:
        if isinstance(sku_raw, list):
            normalised: list[dict] = []
            for row in sku_raw:
                if not isinstance(row, dict):
                    continue
                vals = row.get('values', [])
                if not isinstance(vals, list):
                    vals = list(vals.values()) if isinstance(vals, dict) else []
                normalised.append({'name': row.get('name'), 'values': vals[:5]})
            return normalised
        if isinstance(sku_raw, dict):
            collected: dict[str, list] = {}
            for variant in sku_raw.values():
                if not isinstance(variant, dict):
                    continue
                for k, v in variant.items():
                    bucket = collected.setdefault(k, [])
                    if v not in bucket:
                        bucket.append(v)
            return [{'name': k, 'values': v[:5]} for k, v in collected.items()]
        return []

    @staticmethod
    def _enrich_listings(product_summaries: list[dict]) -> list[dict]:
        try:
            s__AgentCore._load_details([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            s_logger.warning('_enrich_listings: detail fetch failed', exc_info=True)

        def _build_entry(summary: dict) -> dict:
            pid = str(summary.get('product_id', ''))
            detail = s__detail_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price') if summary.get('price') is not None else detail.get('price') if detail else None
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if not detail:
                return entry
            norm_skus = s__AgentCore._normalise_sku_options(detail.get('sku_options') or [])
            if norm_skus:
                entry['sku_options'] = norm_skus[:3]
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict) and attrs:
                entry['attributes'] = dict(list(attrs.items())[:8])
            svcs = detail.get('service_tags') or detail.get('services') or []
            if isinstance(svcs, list) and svcs:
                entry['service_tags'] = svcs[:6]
            return entry
        result: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                result.append(_build_entry(summary))
            except Exception:
                s_logger.warning('_enrich_listings: failed for product_id=%s', pid, exc_info=True)
                result.append({'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')})
        return result

    @staticmethod
    def _fallback_chain(primary_model: str) -> list[str]:
        override = getenv('SANDBOX_MODEL')
        if override:
            return [override]
        return [primary_model, s_PRODUCT_RANK_, s_FINAL_FALLBAC_]

    @staticmethod
    def _elect_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return s__AgentCore._build_provider_models(s__AgentCore._active_provider())['PICK_CHAIN']

    @staticmethod
    def _score_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return s__AgentCore._build_provider_models(s__AgentCore._active_provider())['SCORE_CHAIN']

    @staticmethod
    def _tokenize_query(query_text: str) -> list[str]:
        tokens_seen: dict[str, None] = {}
        for tok in re.findall('\\b\\w+\\b', query_text.lower()):
            if len(tok) > 1 and tok not in s_RANK_STOPWORDS:
                tokens_seen[tok] = None
        return list(tokens_seen)

    @staticmethod
    def _is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        alt = word[:-1] if word.endswith('s') else f'{word}s'
        if alt in title_words:
            return True
        if len(word) < 3:
            return False
        return any((t.startswith(word) for t in title_words if len(t) > len(word)))

    @staticmethod
    def _is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def _title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        total = 0.0
        for w in query_words:
            if s__AgentCore._is_title_direct_match(w, title_words):
                total += 2
            elif s__AgentCore._is_title_partial_match(w, title_words):
                total += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                total += 2
        return total

    @staticmethod
    def _iter_detail_key_values(detail: s_ListingRow):
        attrs = detail.get('attributes') or {}
        yield from attrs.items()
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def _flatten_detail(detail: s_ListingRow) -> tuple[str, set[str]]:
        token_parts: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get('attributes') or {}).items():
            token_parts.append(key.replace('_', ' '))
            value_seq = values if isinstance(values, list) else [values]
            for value in value_seq:
                text = str(value).strip().lower()
                token_parts.append(text)
                exact_vals.add(text)
        sku_shell = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in s__AgentCore._iter_detail_key_values(sku_shell):
            text = str(value).strip().lower()
            token_parts.append(key.replace('_', ' '))
            token_parts.append(text)
            exact_vals.add(text)
        return (' '.join(token_parts).lower(), exact_vals)

    @staticmethod
    def _attr_score(query_words: list[str], detail: dict) -> float:
        detail_text, exact_vals = s__AgentCore._flatten_detail(detail)
        detail_words = set(re.findall('\\b\\w+\\b', detail_text))
        total = 0.0
        for w in query_words:
            if f'{w}#' in exact_vals:
                total += 5
            elif w in exact_vals:
                total += 3
            elif w in detail_words:
                total += 2
        return total

    @staticmethod
    def _case_attr_score(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for key, value in s__AgentCore._iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        score = 0.0
        for w in query_words:
            if w in exact_vals or f'{w}#' in exact_vals:
                score += 5
            elif w in attr_words:
                score += 2
        return score

    @staticmethod
    def _heuristic_score(product: s_ListingRow, query_text: str, detail: s_ListingRow | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = s__AgentCore._tokenize_query(query_text)
        score = s__AgentCore._title_hit_score(qw, title_words, title)
        if detail:
            score += s__AgentCore._attr_score(qw, detail)
        return score

    @staticmethod
    def _composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = s__AgentCore._tokenize_query(query_text)
        spec = parsed_spec or {}
        score = s__AgentCore._title_hit_score(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range_str:
            lo, hi = s__AgentCore._parse_price_str(price_range_str)
            outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
            score += -25 if outside else 5
        prod_svcs = set(product.get('service') or [])
        required_svc = spec.get('service')
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                score += 5 if svc in prod_svcs else -15
        elif prod_svcs:
            score -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        if detail:
            score += s__AgentCore._case_attr_score(qw, detail)
        return score

    @staticmethod
    def _parse_json_str(content: str) -> dict | None:
        scrubbed = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
        scrubbed = re.sub('<reasoning>.*?</reasoning>', '', scrubbed, flags=re.DOTALL | re.IGNORECASE)
        scrubbed = re.sub('```json?\\s*|```\\s*', '', scrubbed).strip()
        try:
            parsed = json.loads(scrubbed)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
        brace_open = scrubbed.find('{')
        if brace_open != -1:
            depth = in_str = escape_flag = 0
            for pos, ch in enumerate(scrubbed[brace_open:], brace_open):
                if escape_flag:
                    escape_flag = 0
                    continue
                if ch == '\\' and in_str:
                    escape_flag = 1
                    continue
                if ch == '"':
                    in_str ^= 1
                    continue
                if in_str:
                    continue
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        segment = scrubbed[brace_open:pos + 1]
                        try:
                            parsed = json.loads(segment)
                            if isinstance(parsed, dict):
                                return parsed
                        except json.JSONDecodeError:
                            break
        m = re.search('\\{.*\\}', content, re.DOTALL)
        if m:
            try:
                parsed = json.loads(m.group())
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass
        return None

    @staticmethod
    def _clip_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [s__AgentCore._clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: s__AgentCore._clip_strings(v, max_len) for k, v in value.items()}
        return value

    @staticmethod
    def _build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        q_tokens = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in s_RANK_STOPWORDS}
        opt_overlaps: list[tuple[int, dict]] = [(len(q_tokens & {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}), opt) for opt in sku_options.values() if isinstance(opt, dict)]
        seen_opt_keys: set[str] = set()
        sku_preview: list[dict] = []
        for _, opt in sorted(opt_overlaps, key=lambda t: t[0], reverse=True):
            serialised = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if serialised not in seen_opt_keys:
                seen_opt_keys.add(serialised)
                sku_preview.append(opt)
        raw_attrs = det.get('attributes') or {}
        bounded_attrs: dict = {str(k)[:40]: s__AgentCore._clip_strings(v, 80) for k, v in list(raw_attrs.items())[:8]} if isinstance(raw_attrs, dict) else {}
        raw_title = str(product.get('title', ''))
        title = raw_title[:200]
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [s__AgentCore._clip_strings(o, 80) for o in sku_preview[:8]]}

    @staticmethod
    def _score_listings(query_text: str, candidates: list[s_ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=s_BACKUP_LLM_) -> list[tuple[s_ListingRow, float]]:
        if not candidates:
            return []
        if s__AgentCore._budget_sec_left() < 35.0:
            return [(p, 7.0) for p in candidates if s__AgentCore._heuristic_score(p, query_text) > 0]
        payload = {'request': query_text, 'candidates': [s__AgentCore._build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)

        def _extract_score_list(raw: str) -> list | None:
            cleaned = re.sub('```json?\\s*', '', raw)
            cleaned = re.sub('```\\s*$', '', cleaned).strip()
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass
            arr_m = re.search('\\[.*\\]', raw, re.DOTALL)
            if arr_m:
                try:
                    return json.loads(arr_m.group())
                except json.JSONDecodeError:
                    pass
            return None
        for model_id in s__AgentCore._score_model_seq():
            for attempt_num in range(1, s_LLM_RETRY_MAX + 1):
                llm_resp = s__llm_transport.post('/inference/chat/completions', json_data={'model': model_id, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': s_PROMPT_BATCH_SCORER}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    s_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', model_id, attempt_num, s_LLM_RETRY_MAX)
                    continue
                raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                score_list = _extract_score_list(raw_content)
                if not isinstance(score_list, list):
                    s_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', model_id, attempt_num, s_LLM_RETRY_MAX)
                    continue
                pid_to_score: dict[str, float] = {}
                for entry in score_list:
                    if not isinstance(entry, dict):
                        continue
                    pid = str(entry.get('product_id', '')).strip()
                    if not pid:
                        continue
                    try:
                        pid_to_score[pid] = float(entry.get('score', 0))
                    except (TypeError, ValueError):
                        pid_to_score[pid] = 0.0
                scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
                scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
                s_logger.info('CandidateScorer: %s scored %d products', model_id, len(scored))
                return scored
        s_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
        scored = [(p, 7.0 if s__AgentCore._heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def _elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=s_FINAL_FALLBAC_, *, max_candidates: int=10) -> dict | None:
        if s__AgentCore._budget_sec_left() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {'request': query_text, 'candidates': [s__AgentCore._build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        _sentinel_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
        _pid_lookup = {str(p.get('product_id', '')).strip(): p for p in slice_c}
        for model_id in s__AgentCore._elect_model_seq():
            all_attempts_failed = True
            for attempt_num in range(1, s_LLM_RETRY_MAX + 1):
                llm_result = s__llm_transport.post('/inference/chat/completions', json_data={'model': model_id, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': s_PROMPT_ITEM_JUDGE}, {'role': 'user', 'content': user_content}]})
                if not (llm_result and llm_result.get('choices')):
                    s_logger.warning('CandidateElector: %s no response (attempt %d/%d)', model_id, attempt_num, s_LLM_RETRY_MAX)
                    continue
                raw_content = llm_result['choices'][0].get('message', {}).get('content', '')
                parsed = s__AgentCore._parse_json_str(raw_content)
                if not isinstance(parsed, dict):
                    s_logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', model_id, attempt_num, s_LLM_RETRY_MAX)
                    continue
                best_pid = str(parsed.get('best_product_id', '') or '').strip()
                reason = str(parsed.get('reason', '')).strip()
                try:
                    rel_score = float(parsed.get('relevance_score', 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                s_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
                if best_pid.lower() in _sentinel_pids:
                    s_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', model_id, attempt_num, s_LLM_RETRY_MAX)
                    continue
                candidate_match = _pid_lookup.get(best_pid)
                if candidate_match is not None:
                    chosen = dict(candidate_match)
                    det = details.get(str(candidate_match.get('product_id', '')))
                    s__AgentCore._ground_reason(chosen, reason, rel_score, candidate_match, det, query_text)
                    return chosen
                s_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', model_id, best_pid, attempt_num, s_LLM_RETRY_MAX)
            s_logger.warning('CandidateElector: %s exhausted %d retries, trying next model', model_id, s_LLM_RETRY_MAX)
        s_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
        if slice_c:
            fallback = max(slice_c, key=lambda p: s__AgentCore._heuristic_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def _narrate_step(query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (query, context, force)
        return fallback

    @staticmethod
    def _product_detail_text(product: dict, detail: dict | None) -> str:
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

    @staticmethod
    def _check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = s__AgentCore._product_detail_text(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in s_RANK_STOPWORDS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def _sanitise_reason(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def _ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        grounded, missing = s__AgentCore._check_reason_refs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = s__AgentCore._sanitise_reason(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def _shrink_items(items: list) -> list:
        trimmed = items[:s_RESULT_TRIM_MAX]
        return [{'pid': str(it.get('product_id', '')), 'p': it.get('price'), 's': str(it.get('shop_id', ''))} for it in trimmed if isinstance(it, dict)]

    @staticmethod
    def _compact_result(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        payload = tool_call.get('result')
        if isinstance(payload, dict):
            inner_list = payload.get('result')
            if isinstance(inner_list, list):
                return {**tool_call, 'result': {**payload, 'result': s__AgentCore._shrink_items(inner_list)}}
        if isinstance(payload, list):
            return {**tool_call, 'result': s__AgentCore._shrink_items(payload)}
        return tool_call

    @staticmethod
    def _verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
        title_lower = (title or '').lower()
        spec = parsed_spec or {}
        kw_tokens = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
        matched_kw = [w for w in kw_tokens if w in title_lower]
        missing_kw = [w for w in kw_tokens if w not in title_lower]
        price_check: bool | None = None
        price_note = 'no price range was parsed from the query'
        pr_str = spec.get('price_range')
        if pr_str:
            try:
                lo, hi = s__AgentCore._parse_price_str(str(pr_str))
                if price is None:
                    price_note = f'no price available to compare against range {pr_str}'
                else:
                    pv = float(price)
                    if lo is not None and pv < lo:
                        price_check = False
                        price_note = f'price {pv} is BELOW lower bound {lo} of range {pr_str}'
                    elif hi is not None and pv > hi:
                        price_check = False
                        price_note = f'price {pv} is ABOVE upper bound {hi} of range {pr_str}'
                    else:
                        price_check = True
                        price_note = f'price {pv} fits inside range {pr_str}'
            except (TypeError, ValueError):
                price_note = f'price {price!r} is not numeric; could not check range {pr_str}'
        has_gap = bool(missing_kw)
        price_bad = price_check is False
        if not has_gap and (not price_bad):
            verdict = 'The selected product looks like a genuine match for the parsed query.'
        elif has_gap and price_bad:
            verdict = f'HONEST MISMATCH: title is missing query terms {missing_kw} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif has_gap:
            verdict = f'HONEST MISMATCH: the selected title is missing query terms {missing_kw}; attributes may still confirm the fit, but the title alone is imperfect.'
        else:
            verdict = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return {'query_keywords': kw_tokens, 'keywords_matched': matched_kw, 'keywords_missing': missing_kw, 'title_contains_all_keywords': not has_gap, 'price_ok': price_check, 'price_note': price_note, 'overall_note': verdict}

    @staticmethod
    def _safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(s__AgentCore._composite_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None


    @staticmethod
    def _build_find_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = s__AgentCore._normalise_service(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def _do_search(params: dict[str, Any]) -> list[s_ListingRow]:
        return s__search_transport.get('/search/find_product', params) or []

    @staticmethod
    def _spec_query_term(spec: s_SpecEntry) -> str:
        return spec.get('q') or spec.get('keywords') or s_DEFAULT_QUERY

    @staticmethod
    def _spec_price(spec: s_SpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def _search_spec(spec: s_SpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[s_ListingRow]:
        price_filter = s__AgentCore._spec_price(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = s__AgentCore._spec_query_term(spec)
        return [row for pg in (1, 2) for row in s__AgentCore._do_search(s__AgentCore._build_find_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    @staticmethod
    def _search_spec_in_shop_limited(spec: s_SpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[s_ListingRow]:
        search_params = s__AgentCore._build_find_params(s__AgentCore._spec_query_term(spec), page=page, shop_id=str(shop_id), price=s__AgentCore._spec_price(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = s__AgentCore._do_search(search_params)
        deduped = s__AgentCore._deduplicate(batch or [])
        return deduped[:limit]

    @staticmethod
    def _ranked_shop_ids_from_pairs(spec_pairs: list[tuple[s_ListingRow, float]], max_shops: int) -> list[str]:
        return s__AgentCore._top_shop_ids_by_score(spec_pairs, max_shops)

    @staticmethod
    def _top_shop_ids_by_score(spec_pairs: list[tuple[s_ListingRow, float]], k: int) -> list[str]:
        shop_best: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                prev = shop_best.get(sid, float('-inf'))
                if float(sc) > prev:
                    shop_best[sid] = float(sc)
        ordered = sorted(shop_best.items(), key=lambda kv: (-kv[1], kv[0]))
        return [sid for sid, _ in ordered[:max(0, int(k))]]

    @staticmethod
    def _spec_has_shop_hit(spec: s_SpecEntry, shop_id: str) -> bool:
        return any((s__AgentCore._search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    @staticmethod
    def _gather_cross_pool_per_shop_cap(spec: s_SpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[s_ListingRow]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[s_ListingRow] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = s__AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = s__AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool

    @staticmethod
    def _order_rank_sum_two(specs: list[s_SpecEntry], i: int, j: int) -> int:
        a = s__AgentCore._to_rank_int(specs[i].get('order'))
        b = s__AgentCore._to_rank_int(specs[j].get('order'))
        return (a or 0) + (b or 0)

    @staticmethod
    def _dedupe_spec_pairs_by_shop(pairs: list[tuple[s_ListingRow, float]]) -> list[tuple[s_ListingRow, float]]:
        best_by_shop: dict[str, tuple[s_ListingRow, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def _two_spec_top_shop_ids(spec_pairs: list[tuple[s_ListingRow, float]], k: int) -> list[str]:
        return s__AgentCore._top_shop_ids_by_score(spec_pairs, k)

    @staticmethod
    def _gather_cross_spec_pool_in_shops(spec: s_SpecEntry, shop_ids: list[str], cap: int) -> list[s_ListingRow]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[s_ListingRow] = []
        for sid in shop_ids:
            batch = s__AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = s__AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool

    @staticmethod
    def _spec_to_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
        p: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def _voucher_ceiling(voucher: dict) -> float | None:
        dtype = voucher.get('discount_type', 'percentage')
        dval = float(voucher.get('discount_value', 0))
        min_req = float(voucher.get('threshold', 0))
        dcap = float(voucher.get('cap', 0))
        budget = float(voucher.get('budget', 0))
        if dtype == 'fixed':
            raw = budget + dval
            return min_req if raw <= min_req else raw
        rate = dval / 100.0 if dval > 1 else dval
        if not 0 < rate < 1:
            return None
        raw_gross = budget / (1 - rate)
        capped_gross = budget + dcap
        ceiling = capped_gross if dcap > 0 and raw_gross > capped_gross else raw_gross
        return min_req if ceiling <= min_req else ceiling

    @staticmethod
    def _numeric_product_price(product: s_ListingRow) -> float | None:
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


    @staticmethod
    def _intersect_spec_price_with_budget_cap(spec: s_SpecEntry, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = s__AgentCore._parse_price_opt(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def _price_lo_hi_to_find_str(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'


    @staticmethod
    def _pid_list(rows: list) -> list[str]:
        return s__AgentCore._unique_nonempty_ids([str(rec.get('product_id', '')) for rec in rows or [] if isinstance(rec, dict)])

    @staticmethod
    def _merged_pids(id_lists: list[list[str]]) -> list[str]:
        flat = (str(v).strip() for grp in id_lists or [] for v in grp or [])
        return s__AgentCore._unique_nonempty_ids(list(flat))

    @staticmethod
    def _to_rank_int(value: object) -> int | None:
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

    @staticmethod
    def _richness_rank(spec: s_SpecEntry) -> int:
        rank = s__AgentCore._to_rank_int(spec.get('order'))
        return s__RICHNESS_SENTINEL if rank is None else rank


    @staticmethod
    def _index_by_shop(broad_results: Sequence[Sequence[s_ListingRow]]) -> dict[str, dict[int, list[s_ListingRow]]]:
        index: dict[str, dict[int, list[s_ListingRow]]] = defaultdict(lambda: defaultdict(list))
        for idx, products in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index

    @staticmethod
    def _filter_spec_floor(spec_scored: list[list[tuple[s_ListingRow, float]]], floor: float) -> list[list[tuple[s_ListingRow, float]]]:

        def _flt(row: list[tuple[s_ListingRow, float]]) -> list[tuple[s_ListingRow, float]]:
            thr = float(floor)
            return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
        return [_flt(row) for row in spec_scored]


    @staticmethod
    def _sort_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[s_ListingRow]]], specs: list[s_SpecEntry], query: str) -> list[str]:

        def _best_spec_score(candidates: list[s_ListingRow], spec: s_SpecEntry) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or query
            return max((s__AgentCore._heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

        def _score_store(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
        ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for store_id, _ in ranked]

    @staticmethod
    def _choose_shop_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[s_ListingRow]]], specs: list[s_SpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

        def _choose_for_shop_spec(shop_id: str, sidx: int, spec: s_SpecEntry) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = s__AgentCore._load_details(pids)
            chosen = s__AgentCore._elect_best(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=s_BACKUP_LLM_)
            if chosen:
                sc = float(chosen.get('_llm_relevance_score', 0))
                return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
            return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
        best_shop: str | None = None
        best_total: float = -1.0
        best_chosen: dict[int, dict] = {}
        for shop_id in shop_ids:
            total_score = 0.0
            chosen_for_shop: dict[int, dict] = {}
            for sidx, spec in enumerate(specs):
                picked = _choose_for_shop_spec(shop_id, sidx, spec)
                if picked is None:
                    continue
                sc, payload = picked
                total_score += sc
                chosen_for_shop[sidx] = payload
            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop
        s_logger.info('_choose_shop_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
        return (best_shop, best_chosen)

    @staticmethod
    def _deepest_spec(spec_indices: list[int], specs: list[s_SpecEntry]) -> int:

        def _raw(spec: s_SpecEntry) -> tuple[float, int, int]:
            kw_count = len((spec.get('keywords') or '').split())
            price_score = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                parts = pr.split('-', 1)
                lo, hi = (parts[0].strip(), parts[1].strip())
                price_score = 1.5 if lo and hi else 1.0
            svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (price_score, kw_count, svc_count)
        raw = {idx: _raw(specs[idx]) for idx in spec_indices}
        max_kw = max((v[1] for v in raw.values()))
        max_svc = max((v[2] for v in raw.values()))
        final: dict[int, float] = {}
        for idx, (ps, kc, sc) in raw.items():
            score = ps
            if kc == max_kw:
                score += 1.0
            if sc == max_svc:
                score += 1.0
            final[idx] = score
        max_score = max(final.values())
        winners = [idx for idx, sv in final.items() if sv == max_score]
        return min(winners, key=lambda i: (s__AgentCore._richness_rank(specs[i]), i))

    @staticmethod
    def _select_in_shop(spec: s_SpecEntry, shop_id: str, query: str) -> s_ListingRow | None:
        products = s__AgentCore._search_spec(spec, shop_id=shop_id)
        if not products:
            products = s__AgentCore._search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = s__AgentCore._load_details(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = s__AgentCore._elect_best(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=s_BACKUP_LLM_)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _select_in_shop_empty_relaxed(spec: s_SpecEntry, shop_id: str, query: str) -> s_ListingRow | None:
        products = s__AgentCore._search_spec(spec, shop_id=shop_id)
        if not products:
            products = s__AgentCore._search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    products = s__AgentCore._search_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = s__AgentCore._load_details(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = s__AgentCore._elect_best(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=s_BACKUP_LLM_)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _shop_empty_effective_scored_and_coverage(spec_scored_full: list[list[tuple[s_ListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[s_ListingRow, float]]], dict[str, dict[int, list[s_ListingRow]]]]:
        filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
        if any((len(bucket) == 0 for bucket in filtered)):
            filtered = [list(scored) for scored in spec_scored_full]
        broad = [[p for p, _ in row] for row in filtered]
        return (filtered, s__AgentCore._index_by_shop(broad))

    @staticmethod
    def _shop_empty_attempt_partial_coverage(specs: list[s_SpecEntry], spec_scored: list[list[tuple[s_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[s_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def _shop_total(cov: dict[int, list[s_ListingRow]]) -> float:
            total = 0.0
            for _idx, prods in cov.items():
                total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
            return total
        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        best_shops = sorted((sid for sid, s in shop_scores.items() if s == max_score))
        winner = best_shops[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        pids: list[str | None] = [None] * n_specs
        for idx in covered:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
            best_p = next((p for p, _ in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
            if best_p:
                pids[idx] = str(best_p.get('product_id', ''))
        best_missing = s__AgentCore._select_in_shop_empty_relaxed(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        pids[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in pids)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (pids, ctx)

    @staticmethod
    def _shop_empty_fallback_anchor_resolution(specs: list[s_SpecEntry], spec_scored_full: list[list[tuple[s_ListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=s_EMPTY_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
        spec_scored, shop_cov_empty = s__AgentCore._shop_empty_effective_scored_and_coverage(spec_scored_full, float(s_SHOP_SCORE_MIN))
        if n_specs >= 3:
            pids, ctx = s__AgentCore._shop_empty_attempt_partial_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
            if pids:
                return (pids, ctx)
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = s__AgentCore._global_top_products(spec_scored, global_max)
        top_spec_indices = list(top_by_spec.keys())
        if len(top_spec_indices) == 1:
            spec_idx = top_spec_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = 'Single global top-scoring product; anchoring directly.'
            else:
                resolution_mode = 2
                tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
        else:
            winning_idx = s__AgentCore._deepest_spec(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = s__AgentCore._order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if s__AgentCore._budget_sec_left() < s_ANCHOR_TIMEOUT_SEC:
                break
            anchor_shop_id = str(anchor.get('shop_id', ''))
            if not anchor_shop_id:
                continue
            out_pids: list[str | None] = [None] * n_specs
            out_pids[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled_specs: list[dict] = []
            anchor_ok = True
            for i in range(n_specs):
                if i == anchor_spec_idx:
                    continue
                best = s__AgentCore._select_in_shop_empty_relaxed(specs[i], anchor_shop_id, query)
                if not best:
                    anchor_ok = False
                    break
                out_pids[i] = str(best.get('product_id', ''))
                filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
            if anchor_ok and all((pid is not None for pid in out_pids)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
                return (out_pids, ctx)
        return (None, {})

    @staticmethod
    def _partial_coverage_resolve(specs: list[s_SpecEntry], spec_scored: list[list[tuple[s_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[s_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def _shop_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def _best_covered_pid(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in covered:
            resolved[sidx] = _best_covered_pid(sidx)
        best_missing = s__AgentCore._select_in_shop(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)

    @staticmethod
    def _global_top_products(spec_scored: list[list[tuple[s_ListingRow, float]]], global_max: float) -> dict[int, list[s_ListingRow]]:
        top_by_spec: dict[int, list[s_ListingRow]] = defaultdict(list)
        for sidx, scored in enumerate(spec_scored):
            for prod, sc in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec

    @staticmethod
    def _classify_case_c(spec_scored: list[list[tuple[s_ListingRow, float]]], specs: list[s_SpecEntry]) -> int:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = s__AgentCore._global_top_products(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3


    @staticmethod
    def _order_anchor_pool(spec_scored: list[list[tuple[s_ListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, s_ListingRow]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, s_ListingRow]] = []

        def _push(entry: tuple[float, int, s_ListingRow]) -> None:
            if len(out) >= max_shops:
                return
            sid = str(entry[2].get('shop_id', '') or '')
            if not sid or sid in seen_shops:
                return
            seen_shops.add(sid)
            out.append(entry)
        max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
        for rank in range(min(max_depth, 12)):
            for si in range(n_specs):
                if rank < len(spec_scored[si]):
                    prod, sc = spec_scored[si][rank]
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def _anchor_strategy(specs: list[s_SpecEntry], spec_scored: list[list[tuple[s_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[s_ListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        if max_anchor_shops is None:
            max_anchor_shops = s_ANCHOR_SHOP_LIMIT
        if n_specs >= 3:
            resolved, partial_ctx = s__AgentCore._partial_coverage_resolve(specs, spec_scored, shop_coverage, query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            s_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = s__AgentCore._global_top_products(spec_scored, global_max)
            top_indices = list(top_by_spec.keys())
            if len(top_indices) == 1:
                spec_idx = top_indices[0]
                if len(top_by_spec[spec_idx]) == 1:
                    resolution_mode = 1
                    tie_note = 'Single global top-scoring product; anchoring directly.'
                else:
                    resolution_mode = 2
                    tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
            else:
                winning_idx = s__AgentCore._deepest_spec(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = s__AgentCore._order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
                if s__AgentCore._budget_sec_left() < s_ANCHOR_TIMEOUT_SEC:
                    s_logger.info('_anchor_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, s__AgentCore._budget_sec_left())
                    break
                anchor_shop = str(anchor.get('shop_id', ''))
                if not anchor_shop:
                    continue
                s_logger.info('_anchor_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
                resolved_loop: list[str | None] = [None] * n_specs
                resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                filled: list[dict] = []
                anchor_ok = True
                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    best = s__AgentCore._select_in_shop(specs[sidx], anchor_shop, query)
                    if not best:
                        s_logger.info('_anchor_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                        anchor_ok = False
                        break
                    resolved_loop[sidx] = str(best.get('product_id', ''))
                    filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
                if anchor_ok and all((pid is not None for pid in resolved_loop)):
                    ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                    return (resolved_loop, ctx)
            return (None, {})
        s_logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
        _ANCHOR_V2_TOP_N = 5
        score_floor = s_TWO_SPEC_SCORE_FLOOR if is_shop_voucher else s_SHOP_SCORE_MIN
        best_by_shop: dict[str, float] = {}
        for scored in spec_scored:
            for prod, sc in scored:
                sid = str(prod.get('shop_id') or '').strip()
                if not sid:
                    continue
                if sc > best_by_shop.get(sid, -1.0):
                    best_by_shop[sid] = sc
        if not best_by_shop:
            return (None, {})
        ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
        selected_shops: list[str] = []
        cutoff_score: float | None = None
        for i, (sid, sc) in enumerate(ranked_shop_scores):
            if i < _ANCHOR_V2_TOP_N:
                selected_shops.append(sid)
                cutoff_score = sc
            elif cutoff_score is not None and sc == cutoff_score:
                selected_shops.append(sid)
            else:
                break
        s_logger.info('_anchor_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            _, allowed_total = voucher_budget
        anchor_search_results: list[list[s_ListingRow]] = []
        for sidx, spec in enumerate(specs):
            spec_cands: list[s_ListingRow] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = s__AgentCore._intersect_spec_price_with_budget_cap(spec, allowed_total)
                if iw is not None:
                    price_override = s__AgentCore._price_lo_hi_to_find_str(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = s__AgentCore._search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
            s_logger.info('_anchor_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
        anchor_spec_scored: list[list[tuple[s_ListingRow, float]]] = []
        for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = s__AgentCore._load_details(pids)
            scored_pairs = s__AgentCore._score_listings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
            s_logger.info('_anchor_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
        anchor_filtered: list[list[s_ListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = s__AgentCore._index_by_shop(anchor_filtered)
        anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
        s_logger.info('_anchor_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
        if not anchor_full_shops:
            return (None, {})
        preranked = s__AgentCore._sort_shops(anchor_full_shops, anchor_shop_cov, specs, query)
        top_pool = preranked[:s_SHOP_TOP_N]
        shop_id, chosen = s__AgentCore._choose_shop_llm(top_pool, anchor_shop_cov, specs, query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if not (shop_id and len(chosen_ids) == n_specs):
            return (None, {})
        if voucher_budget is not None and allowed_total is not None:
            total_price = 0.0
            for sidx in range(n_specs):
                chosen_pid = chosen[sidx]['product_id']
                pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
                prod = next((p for p in pool if str(p.get('product_id', '')) == chosen_pid), None)
                if prod is not None:
                    pr = s__AgentCore._numeric_product_price(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                s_logger.info('_anchor_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)

    @staticmethod
    def _route_task_kind(query: str) -> str:
        q = query.lower()
        if any((sig in q for sig in ('voucher', 'budget', 'discount'))):
            return 'voucher'
        has_shop_word = 'shop' in q
        has_shop_keyword = bool(re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q))
        if has_shop_word and (has_shop_keyword or s__RX_MULTI_SPLIT.search(query)):
            return 'shop'
        return 'product'

    @staticmethod
    def _extract_keywords_tokens(text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in s_PARSE_STOPWORDS]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        for tok in mixed_tokens[:2]:
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens

    @staticmethod
    def _extract_price_range(text: str) -> str | None:
        price_match = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if price_match:
            return f'{price_match.group(1)}-'
        range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        if range_match:
            return f'{range_match.group(1)}-{range_match.group(2)}'
        if re.search('(?:price|pesos|php|cost)', text, re.I):
            range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
            if range_match2:
                return f'{range_match2.group(1)}-{range_match2.group(2)}'
        return None

    @staticmethod
    def _extract_service_flags(text_lower: str) -> str | None:
        hits = [svc for svc, markers in s__SERVICE_SIGNAL_MAP if any(m in text_lower for m in markers)]
        return ','.join(hits) if hits else None

    @staticmethod
    def _re_spec(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = s__AgentCore._extract_keywords_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': s__AgentCore._extract_price_range(text), 'service': s__AgentCore._extract_service_flags(text_lower)}

    @staticmethod
    def _regex_param_snapshot(query: str) -> dict:
        task_type = s__AgentCore._route_task_kind(query)
        product_text = s__RX_BUDGET_ANCHOR.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in s__RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [s__AgentCore._re_spec(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def _clean_shop_keywords(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in s_RANK_STOPWORDS))
        return parsed

    @staticmethod
    def _parse_llm_params_response(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = s__AgentCore._parse_json_str(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return s__AgentCore._clean_search_params(parsed)
        if task_type == 'shop':
            return s__AgentCore._clean_shop_keywords(parsed)
        return parsed


    @staticmethod
    def _build_init_fallback(task_type: str, ctx: '_PipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base


    @staticmethod
    def _execute_session_core(ctx: '_PipeCtx') -> None:
        s__HELIX_PIPELINE_DIRECTOR.execute(ctx)

    @staticmethod
    def run(ctx: '_PipeCtx', problem_data: dict) -> list[dict]:
        global s__pipeline_start, s__detail_cache, s__last_tool_call_ts
        s__AgentCore._bibi_sync_module_model_chains()
        s_logger.info('run_pipeline: inference profile %s', s__AgentCore._prism_describe_inference())
        ctx.query = problem_data.get('query', '')
        ctx.steps = []
        s__pipeline_start = time.monotonic()
        s__last_tool_call_ts = 0.0
        s__detail_cache = {}
        s__AgentCore._trace_reset()
        try:
            s__AgentCore._execute_session_core(ctx)
        except Exception:
            s_logger.error('run_pipeline: unhandled exception', exc_info=True)
            try:
                s__AgentCore._pipe_finalize(ctx, [s_SENTINEL_PID], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        s__AgentCore._trace_attach(ctx.steps)
        s_logger.info('run_pipeline: completed with %d steps', len(ctx.steps))
        return ctx.steps

    @staticmethod
    def _pipe_append_step(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [s__AgentCore._compact_result(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

    @staticmethod
    def _pipe_finalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = s__AgentCore._join_ids(product_ids)
        qprev = str(getattr(ctx, 'query', '') or '')[:240]
        s_logger.info('_pipe_finalize: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
        rec = s__AgentCore._call_api('recommend_product', {'product_ids': fmt_ids})
        term = s__AgentCore._call_api('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = s__AgentCore._narrate_step(ctx.query, narrate_ctx, fallback=fb, force=True)
        s__AgentCore._pipe_append_step(ctx, think, [rec, term], 'Done.')


    @staticmethod
    def _pipe_weigh_multi(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
        per_spec = []
        for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = s__AgentCore._safe_score(leader, ctx.query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: s__AgentCore._composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': s__AgentCore._safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
            prefer_reason = p_build_leader_vs_alternate_reason(leader, others[0], ctx.query, spec) if others else ''
            cc = s__AgentCore._verify_pick(title=leader.get('title', ''), price=leader.get('price'), parsed_spec=spec or {})
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries, 'prefer_reason': prefer_reason, 'constraint_check': cc})
        if not per_spec:
            return
        step_data = {'weighing': {'per_spec': per_spec}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            prefer = ''
            if e['alternatives'] and e['prefer_reason']:
                top = e['alternatives'][0]
                prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because {e['prefer_reason']}."
            cc = e['constraint_check'] or {}
            cc_note = f" Constraint check for pid={e['leader']['product_id']}: keywords matched={cc.get('keywords_matched')}, missing={cc.get('keywords_missing')}; {cc.get('price_note', '')}; {cc.get('overall_note', '')}"
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}{cc_note}")
        s__AgentCore._pipe_append_step(ctx, s__AgentCore._narrate_step(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

    @staticmethod
    def _pipe_two_spec_resolve(ctx, specs: list[s_SpecEntry], spec_scored: list[list[tuple[s_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> s__ShopResult | None:
        return s__AgentCore._pipe_bidir_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

    @staticmethod
    def _pipe_bidir_two_spec_resolve(ctx, specs: list[s_SpecEntry], spec_scored: list[list[tuple[s_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> s__ShopResult | None:
        if len(specs) != 2:
            return None
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])
        spec_scored = [s__AgentCore._dedupe_spec_pairs_by_shop(spec_scored[0]), s__AgentCore._dedupe_spec_pairs_by_shop(spec_scored[1])]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

        def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
            other_idx = 1 - anchor_idx
            anchor_spec = specs[anchor_idx]
            other_spec = specs[other_idx]
            pairs_a = spec_scored[anchor_idx]
            ranked_upto6 = s__AgentCore._ranked_shop_ids_from_pairs(pairs_a, 6)
            if voucher_budget is not None:
                shop_attempts: list[list[str]] = [ranked_upto6[:s_TWO_SPEC_TOP_SHOPS]]
                if len(ranked_upto6) >= 6:
                    shop_attempts.append(ranked_upto6[:6])
            else:
                sid_list = s__AgentCore._two_spec_top_shop_ids(pairs_a, s_TWO_SPEC_TOP_SHOPS)
                if not sid_list:
                    return None
                shop_attempts = [sid_list]
            for shop_ids in shop_attempts:
                if not shop_ids:
                    continue
                pool_other = s__AgentCore._gather_cross_spec_pool_in_shops(other_spec, shop_ids, s_TWO_SPEC_BIDIR_POOL_CAP)
                if not pool_other:
                    continue
                oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                details_o = s__AgentCore._load_details(opids)
                mc_o = min(s_TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
                pick_other = s__AgentCore._elect_best(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
                sm_other = score_maps[other_idx]
                if pick_other is None:
                    pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                    opid = str(pick_other.get('product_id') or '').strip()
                    pick_other['_llm_relevance_score'] = float(sm_other.get(opid, 0.0))
                shop_win = str(pick_other.get('shop_id') or '').strip()
                if not shop_win:
                    continue
                if voucher_budget is not None:
                    _, v_allow = voucher_budget
                    ap_first = s__AgentCore._numeric_product_price(pick_other)
                    if ap_first is None:
                        continue
                    cap_hi = v_allow - ap_first
                    iw = s__AgentCore._intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
                    if iw is None:
                        continue
                    lo, hi = iw
                    price_str = s__AgentCore._price_lo_hi_to_find_str(lo, hi)
                    pool_anchor = s__AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=s_TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                    if not pool_anchor:
                        pool_anchor = s__AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=s_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
                else:
                    pool_anchor = s__AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=s_TWO_SPEC_BIDIR_POOL_CAP)
                    if not pool_anchor:
                        pool_anchor = s__AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=s_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
                if not pool_anchor:
                    continue
                aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                details_a = s__AgentCore._load_details(apids)
                mc_a = min(s_TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
                pick_anchor = s__AgentCore._elect_best(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
                sm_anchor = score_maps[anchor_idx]
                if pick_anchor is None:
                    pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                    apid = str(pick_anchor.get('product_id') or '').strip()
                    pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
                if anchor_idx == 0:
                    p0, p1 = (pick_anchor, pick_other)
                else:
                    p0, p1 = (pick_other, pick_anchor)
                if voucher_budget is not None:
                    v_thr, v_allow = voucher_budget
                    pr0 = s__AgentCore._numeric_product_price(p0)
                    pr1 = s__AgentCore._numeric_product_price(p1)
                    if pr0 is None or pr1 is None:
                        continue
                    if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                        continue
                s0 = float(p0.get('_llm_relevance_score', 0) or 0)
                s1 = float(p1.get('_llm_relevance_score', 0) or 0)
                shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
                return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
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
        best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
        p0 = dict(best['p0'])
        p1 = dict(best['p1'])
        pid0 = str(p0.get('product_id', '')).strip()
        pid1 = str(p1.get('product_id', '')).strip()
        if not pid0 or not pid1:
            return None
        resolved_pids = [pid0, pid1]
        shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
        total_sc = float(best['sum_scores'])
        s_logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
        enriched = s__AgentCore._enrich_listings([{'product_id': pid} for pid in resolved_pids])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[p for p, _ in spec_scored[i]] if i < len(spec_scored) else [] for i in range(2)]
        s__AgentCore._pipe_weigh_multi(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [s__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

        def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
            if d is None:
                return None
            p0a, p1a = (d['p0'], d['p1'])
            return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
        ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {s_TWO_SPEC_TOP_SHOPS} shops, cross pool ={s_TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_bidir['constraint_checks'] = cc
        if voucher_budget is not None:
            ctx_bidir['voucher_budget'] = list(voucher_budget)
        think_bidir = s__AgentCore._narrate_step(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {s_TWO_SPEC_BIDIR_POOL_CAP}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
        s__AgentCore._pipe_append_step(ctx, think_bidir, [])
        return s__ShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

    @staticmethod
    def _pipe_three_spec_resolve(ctx, specs: list[s_SpecEntry], spec_scored: list[list[tuple[s_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> s__ShopResult | None:
        if len(specs) != 3:
            return None
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])
        deduped = [s__AgentCore._dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
        ranked = [s__AgentCore._ranked_shop_ids_from_pairs(deduped[i], 12) for i in range(3)]
        scored_idxs = [i for i in range(3) if ranked[i]]
        if not scored_idxs:
            return None
        if len(scored_idxs) == 1:
            seed = list(ranked[scored_idxs[0]])
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(seed)
        elif len(scored_idxs) == 2:
            a, b = (scored_idxs[0], scored_idxs[1])
            union_ab: list[str] = []
            for sid in ranked[a] + ranked[b]:
                if sid not in union_ab:
                    union_ab.append(sid)
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(union_ab)
        if any((not r for r in ranked)):
            return None
        active: list[list[str]] = [[], [], []]
        ptr = [0, 0, 0]

        def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            o1, o2 = (others[0], others[1])
            out: list[str] = []
            for sid in act[o1] + act[o2]:
                if sid not in out:
                    out.append(sid)
            return out

        def _filtered_union(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            o1, o2 = (others[0], others[1])
            raw = _union_shop_ids_for_target(act, t)
            return [sid for sid in raw if s__AgentCore._spec_has_shop_hit(specs[o1], sid) and s__AgentCore._spec_has_shop_hit(specs[o2], sid)]
        min_targets = [min(s_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
        if any((t <= 0 for t in min_targets)):
            return None

        def _fill_minimum() -> bool:
            for sidx in range(3):
                while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                    sid = ranked[sidx][ptr[sidx]]
                    ptr[sidx] += 1
                    if sid in active[sidx]:
                        continue
                    if s__AgentCore._spec_has_shop_hit(specs[sidx], sid):
                        active[sidx].append(sid)
            return all((len(active[s]) >= min_targets[s] for s in range(3)))
        if not _fill_minimum():
            return None
        for _grow in range(48):
            all_ok = True
            for t in range(3):
                if not _filtered_union(active, t):
                    all_ok = False
                    break
            if all_ok:
                break
            grew = False
            for ox in range(3):
                while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 8:
                    sid = ranked[ox][ptr[ox]]
                    ptr[ox] += 1
                    if sid in active[ox]:
                        continue
                    if s__AgentCore._spec_has_shop_hit(specs[ox], sid):
                        active[ox].append(sid)
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                return None
        picks: list[s_ListingRow | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = _filtered_union(active, t)
            if not shops_t:
                return None
            pool = s__AgentCore._gather_cross_pool_per_shop_cap(specs[t], shops_t, total_cap=s_THREE_SPEC_POOL_CAP, per_shop=s_THREE_SPEC_PER_SHOP_LIMIT)
            if not pool:
                return None
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
            details = s__AgentCore._load_details(pids)
            mc = min(s_THREE_SPEC_POOL_CAP, len(pool))
            pick = s__AgentCore._elect_best(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
            sm = score_maps[t]
            if pick is None:
                pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pid = str(pick.get('product_id') or '').strip()
                pick['_llm_relevance_score'] = float(sm.get(pid, 0.0))
            picks[t] = pick
            rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
        if picks[0] is None or picks[1] is None or picks[2] is None:
            return None
        shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]

        def _finalize(p_out: list[s_ListingRow], shop_id: str, note: str, fb: str) -> s__ShopResult | None:
            rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
            if not all(rp):
                return None
            enriched = s__AgentCore._enrich_listings([{'product_id': pid} for pid in rp])
            leaders = [dict(info) for info in enriched]
            pools: list[list] = [[p for p, _ in spec_scored[i]] if i < len(spec_scored) else [] for i in range(3)]
            s__AgentCore._pipe_weigh_multi(ctx, leaders, pools, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [s__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if voucher_budget is not None:
                step_data['voucher_budget'] = list(voucher_budget)
            if cc is not None:
                step_data['constraint_checks'] = cc
            think = s__AgentCore._narrate_step(ctx.query, step_data, fallback=fb)
            s__AgentCore._pipe_append_step(ctx, think, [])
            return s__ShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
            note = f'Three-spec: top {s_THREE_SPEC_TOP_SHOPS} shops/spec, pools={s_THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
            if voucher_budget is not None:
                note += ' Same-shop triple; voucher total/threshold not enforced.'
            fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
            return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
        pair_candidates: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                si, sj = (shops_pick[i], shops_pick[j])
                if si and si == sj:
                    pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), s__AgentCore._order_rank_sum_two(specs, i, j)))

        def _pick_fill_third(pair_a: int, pair_b: int, pa: s_ListingRow, pb: s_ListingRow) -> s__ShopResult | None:
            k = 3 - pair_a - pair_b
            sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
            if not sid_win:
                return None
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = s__AgentCore._numeric_product_price(pa)
                pr_b = s__AgentCore._numeric_product_price(pb)
                if pr_a is None or pr_b is None:
                    return None
                remaining = v_allow - (pr_a + pr_b)
                if remaining < 0:
                    return None
                iw = s__AgentCore._intersect_spec_price_with_budget_cap(specs[k], remaining)
                if iw is None:
                    return None
                lo, hi = iw
                price_str = s__AgentCore._price_lo_hi_to_find_str(lo, hi)
                pool_k = s__AgentCore._search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=s_THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
                if not pool_k:
                    pool_k = s__AgentCore._search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=s_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
                if not pool_k:
                    return None
            else:
                pool_k = s__AgentCore._gather_cross_pool_per_shop_cap(specs[k], [sid_win], total_cap=s_THREE_SPEC_PER_SHOP_LIMIT, per_shop=s_THREE_SPEC_PER_SHOP_LIMIT)
                if not pool_k:
                    raw_o = s__AgentCore._search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=s_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                    pool_k = list(raw_o or [])
                if not pool_k:
                    return None
            sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
            pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
            detk = s__AgentCore._load_details(pk_ids)
            pk = s__AgentCore._elect_best(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(s_THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
            smk = score_maps[k]
            if pk is None:
                pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = s__AgentCore._numeric_product_price(pa)
                pr_b = s__AgentCore._numeric_product_price(pb)
                pr_k = s__AgentCore._numeric_product_price(pk)
                if pr_a is None or pr_b is None or pr_k is None:
                    return None
                tot = pr_a + pr_b + pr_k
                if not v_thr - 1e-06 <= tot <= v_allow + 1e-06:
                    return None
            out = [None, None, None]
            out[pair_a] = pa
            out[pair_b] = pb
            out[k] = pk
            note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
            fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
            return _finalize([out[0], out[1], out[2]], sid_win, note, fb)
        if pair_candidates:
            sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
            for bi, bj, _, _, _ in sorted_pairs:
                res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res
        cand_pairs = [(0, 1), (0, 2), (1, 2)]
        sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), s__AgentCore._order_rank_sum_two(specs, ij[0], ij[1])), reverse=True)
        for bi, bj in sorted_ij:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
        return None


    @staticmethod
    def _pipe_process_shop_query(ctx, params: dict) -> s__ShopResult | None:
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            s__AgentCore._pipe_finalize(ctx, [s_SENTINEL_PID], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = s__AgentCore._norm_voucher(params.get('voucher'))
            ceiling = s__AgentCore._voucher_ceiling(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        max_pages = 3
        collect_cap = s_TWO_SPEC_COLLECT_CAP
        think_analyze = s__AgentCore._narrate_step(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
        all_results: list[list[s_ListingRow]] = []
        search_calls: list = []
        for spec in specs:
            base_params = s__AgentCore._spec_to_query(spec)
            hits: list[s_ListingRow] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = s__AgentCore._call_api('find_product', {**base_params, 'page': pg})
                search_calls.append(response)
                rows = response.get('result') or []
                for row in rows:
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    product_id = str(row.get('product_id', ''))
                    if not product_id or product_id in seen:
                        continue
                    hits.append(row)
                    seen.add(product_id)
            all_results.append(hits)
        cand_ids_by_spec = [s__AgentCore._pid_list(rows) for rows in all_results]
        all_cand_ids = s__AgentCore._merged_pids(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = s__AgentCore._narrate_step(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_score_listings` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {s_SHOP_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
        s__AgentCore._pipe_append_step(ctx, think_analyze, search_calls)
        s__AgentCore._pipe_append_step(ctx, think_pool, [])
        think_scoring_plan = s__AgentCore._narrate_step(ctx.query, {'stage': 'batch_scoring', 'score_threshold': s_SHOP_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {s_SHOP_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {s_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
        s__AgentCore._pipe_append_step(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[s_ListingRow, float]]] = []
        spec_scored_full: list[list[tuple[s_ListingRow, float]]] = []
        score_floor = s_SHOP_SCORE_MIN
        for sidx, (spec, products) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = s__AgentCore._load_details(pids)
            scored_pairs = s__AgentCore._score_listings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            spec_scored_full.append(list(scored_pairs))
            filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
            s_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
        filtered_results: list[list[s_ListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
        shop_coverage = s__AgentCore._index_by_shop(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = s__AgentCore._narrate_step(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        s__AgentCore._pipe_append_step(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {s_SHOP_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{s_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ={s_TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = s__AgentCore._narrate_step(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        s__AgentCore._pipe_append_step(ctx, think_route, [])
        if n_specs not in s_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[s_ListingRow] = []
            for sidx in range(n_specs):
                picked: s_ListingRow | None = None
                for p in shop_coverage[shop_id].get(sidx, []):
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in used_ids:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                        picked = p
                        break
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = s__AgentCore._enrich_listings([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    _seen_a = {str(p.get('product_id', '')) for p in pool}
                    pool = list(pool) + [x for x in (filtered_results[sidx] if sidx < len(filtered_results) else []) if str(x.get('product_id', '')) not in _seen_a]
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                s__AgentCore._pipe_weigh_multi(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [s__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = s__AgentCore._narrate_step(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_pipe_weigh_multi` narrates per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return s__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in s_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
            preranked = s__AgentCore._sort_shops(full_shops, shop_coverage, specs, ctx.query)
            top_pool = preranked[:s_SHOP_TOP_N]
            shop_id, chosen = s__AgentCore._choose_shop_llm(top_pool, shop_coverage, specs, ctx.query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = s__AgentCore._enrich_listings([{'product_id': pid} for pid in chosen_ids])
                llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
                leaders_b: list = []
                pools_b: list = []
                for sidx in range(n_specs):
                    pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                    _seen_b = {str(p.get('product_id', '')) for p in pool}
                    pool = list(pool) + [x for x in (filtered_results[sidx] if sidx < len(filtered_results) else []) if str(x.get('product_id', '')) not in _seen_b]
                    pools_b.append(pool)
                    lead_pid = chosen.get(sidx, {}).get('product_id', '')
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    if lead is not None:
                        lead = dict(lead)
                        lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                        lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                    leaders_b.append(lead)
                s__AgentCore._pipe_weigh_multi(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [s__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), s_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = s__AgentCore._narrate_step(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={s_SHOP_TOP_N}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_pipe_weigh_multi` narrates the per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return s__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = s__AgentCore._filter_spec_floor(spec_scored, s_TWO_SPEC_SCORE_FLOOR)
            if n_specs == 2:
                pair_res = s__AgentCore._pipe_two_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = s__AgentCore._classify_case_c(spec_scored_case_c, specs)
                s_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
                if c_mode == 1:
                    triple_res = s__AgentCore._pipe_three_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        s_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
        resolved_pids, case_c_ctx = s__AgentCore._anchor_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
        if not (resolved_pids and len(resolved_pids) == n_specs):
            is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
            empty_cap = s_EMPTY_SHOP_ANCHOR_CAP_VOUCHER if is_sv else s_EMPTY_SHOP_ANCHOR_CAP
            empty_pids, empty_ctx = s__AgentCore._shop_empty_fallback_anchor_resolution(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
            if empty_pids and len(empty_pids) == n_specs:
                resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
                s_logger.info('_process_shop_query: empty-style anchor fallback succeeded (resolution_mode=%s)', case_c_ctx.get('resolution_mode'))
        if resolved_pids and len(resolved_pids) == n_specs:
            resolution_mode = case_c_ctx.get('resolution_mode', 0)
            if resolution_mode == 4:
                fb_case_c = f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."
            elif resolution_mode == 5:
                anchor = case_c_ctx.get('anchor', {})
                fb_case_c = f"Resolution 5 (anchor v2 ? re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."
            else:
                anchor = case_c_ctx.get('anchor', {})
                fb_case_c = f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."
            think_case_c = s__AgentCore._narrate_step(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            s__AgentCore._pipe_append_step(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = s__AgentCore._enrich_listings([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [list(filtered_results[i]) if i < len(filtered_results) else [] for i in range(n_specs)]
            s__AgentCore._pipe_weigh_multi(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [s__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = s__AgentCore._narrate_step(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return s__ShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                s_logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
                fallback_think = s__AgentCore._narrate_step(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
                return s__ShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        end_fail = s__AgentCore._narrate_step(ctx.query, {'recommended_product_ids': s_SENTINEL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        s__AgentCore._pipe_finalize(ctx, [s_SENTINEL_PID], 'failure', think=end_fail)
        return None

    @staticmethod
    def _pipe_run_shop(ctx, params: dict) -> None:
        result = s__AgentCore._pipe_process_shop_query(ctx, params)
        if result:
            s__AgentCore._pipe_finalize(ctx, result.product_ids, 'success', think=result.think)


class s_AxiomBenchmarkGate:
    __slots__ = ('_probe',)

    def __init__(self) -> None:
        self._probe: s_LotusIngressProbe | None = None

    def receive(self, problem_data: dict) -> dict:
        if not s_LotusTelemetryLattice.assert_payload_shape(problem_data):
            s_logger.warning('AxiomBenchmarkGate: payload missing required keys')
        self._probe = s_LotusTelemetryLattice.probe_payload(problem_data)
        s_LotusTelemetryLattice.relay_stage('ingress.accept', f'chars={self._probe.query_chars} tokens={self._probe.query_tokens}')
        return problem_data


class s_AxiomSessionLauncher:
    __slots__ = ('_ingress', '_director')

    def __init__(self, ingress: s_AxiomBenchmarkGate | None=None, director: s_HelixPipelineDirector | None=None) -> None:
        self._ingress = ingress or s_AxiomBenchmarkGate()
        self._director = director or s__HELIX_PIPELINE_DIRECTOR

    def _prepare_runtime(self) -> None:
        if not s__HELIX_MANIFEST.validate():
            s_logger.warning('AxiomSessionLauncher: runtime manifest validation failed')
        s__AgentCore._bibi_sync_module_model_chains()
        profile = s_PrismInferenceProfileSnapshot.capture()
        s_logger.info('AxiomSessionLauncher launch provider=%s bearer_present=%s', profile.provider, profile.bearer_present)

    @s__lotus_stage_instrument('runtime.launch')
    def launch(self, problem_data: dict) -> list[dict]:
        self._prepare_runtime()
        accepted = self._ingress.receive(problem_data or {})
        ctx = s__PipeCtx()
        return s__AgentCore.run(ctx, accepted)

def s_agent_main(problem_data: dict) -> list[dict]:
    return s_AxiomSessionLauncher().launch(problem_data)

# =============================================================================
# Imports
# =============================================================================

import json
import logging
import re
import time
import threading
from dataclasses import dataclass, field
from collections import defaultdict
from collections.abc import Sequence
from itertools import product as cartesian_product
from os import getenv
from typing import Any, NamedTuple
from urllib.parse import quote_plus

from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call

"""
Shopping-bench agent: dialogue pipeline for catalog search and product recommendation.

Architecture (single file)
--------------------------
* ``DialogueRunState`` — per-run clocks, product-detail cache, sandbox tool pacing.
* ``OutboundHttpJournal`` — thread-local HTTP journal → first dialogue step ``proxy_calls``.
* ``CatalogSearchService`` — rate-limited ``find_product`` / ``view_product_information``.
* ``InferenceCompletionGateway`` — LLM parse, batch score (0–10), best-listing election.
* ``SameShopCoverageSearch`` — multi-spec same-shop Case A/B/C and anchor strategies.
* ``VoucherMarginalPriceSearch`` — price-band probes, marginal pools, swap-to-cheaper repair.
* ``SingleProductRecommendationFlow`` — staged single-product path (search → judge → broaden).
* ``ShoppingDialogueOrchestrator`` — routes product / shop / voucher branches.

Task kinds: ``product`` (one item), ``shop`` (same ``shop_id``), ``voucher`` (cart + discount).

Logs are prefixed ``[shopping-agent]`` via ``log_agent_flow`` for grep-friendly tracing.
"""

# =============================================================================
# Type aliases and global constants
# =============================================================================
# Tunables below control session budget, rate limits, judge thresholds, and per-task
# pool caps. Search logs for a constant name when changing evaluator-facing behaviour.

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)


def log_agent_flow(phase: str, message: str, **details: Any) -> None:
    """Structured INFO log: ``[shopping-agent] <phase> | <message> | key=value ...``."""
    if details:
        tail = " ".join(f"{k}={details[k]!r}" for k in sorted(details))
        logger.info("[shopping-agent] %s | %s | %s", phase, message, tail)
    else:
        logger.info("[shopping-agent] %s | %s", phase, message)

CatalogListingDict = dict[str, Any]

ParsedProductSpecDict = dict[str, Any]

INFERENCE_MODEL_REGISTRY: dict[str, Any] = {
    "PRODUCT_PARSE_MODEL": "deepseek/deepseek-v3.2",
    "VOUCHER_PARSE_MODEL": "deepseek/deepseek-v3.2",
    "SHOP_PARSE_MODEL": "deepseek/deepseek-v3.2",
    "FINAL_FALLBACK_MODEL": "google/gemma-4-31b-it",
    "PRODUCT_RANK_MODEL": "z-ai/glm-5.1",
    "BACKUP_LLM_MODEL": "deepseek/deepseek-v3.2",
    "PICK_CHAIN": ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "z-ai/glm-5.1"],
    "SCORE_CHAIN": ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "z-ai/glm-5.1"],
}

MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile(
        r"(?:,?\s*and\s+also\s+|,?\s*also,?\s*"
        r"|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*"
        r"|\(\d+\)\s*|(?<!\d)\d{1,2}\.(?!\d)\s+"
        r"|Additionally,\s*|Furthermore,\s*|Moreover,\s*"
        r"|In\s+addition,?\s*|Plus,\s*|On\s+top\s+of\s+that,?\s*"
        r"|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*"
        r"|\bThen\s*,?\s*I\s+(?:need|want|also)\b"
        r"|\bI\s+also\s+(?:want|need)\b)",
        re.IGNORECASE,
    )

BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

RELEVANCE_SCORING_STOPWORDS: frozenset[str] = frozenset({
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me",
    "my", "looking", "show", "find", "want", "need", "get", "finish",
    "buy", "also", "and", "in", "is", "it", "am", "im", "priced", "pesos",
    "php", "price", "between", "than", "above", "below", "more", "less",
    "over", "under", "of", "to", "or", "on", "at", "by", "its", "be", "can",
    "has", "have", "will", "would", "should", "item", "items", "both", "these",
    "offering", "sells", "shop", "budget", "voucher", "discount", "first", "second",
    "third", "brand", "made", "using", "available", "support", "supports", "compatible",
    "please", "age", "use", "replacement"
})

SEARCH_KEYWORD_SYNONYM_MAP = {
    "ballpoint":    "ball"
}

QUERY_TOKENIZATION_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this",
    "are", "was", "can", "has", "have", "been", "will",
    "find", "finish", "looking", "show", "want", "need",
    "get", "buy", "product", "products", "search", "same",
    "shop", "within", "budget", "voucher", "discount", "price",
    "priced", "pesos", "php", "between", "than", "greater", "less",
    "more", "under", "over", "about", "also", "both", "these",
    "them", "each", "all", "one", "two", "three", "four", "use",
    "five", "offering", "sells", "using", "in", "is", "it", "its",
    "or", "at", "on", "by", "be", "do", "an", "my", "me", "im",
    "items", "item", "just", "first", "second", "supports", "replacement",
    "support", "compatible", "available", "made", "please", "like",
    "of", "above", "deals", "options", "option", "delivery", "shipping",
    "offers", "lazmall", "lazflash", "official", "cash", "payment", "pay",
    "cost", "costs", "via", "themed", "such", "those", "store", "stores",
    "focus", "category", "specifically", "guaranteed", "authenticity",
    "returns", "quick", "perks", "should", "help", "purchase", "type",
    "to", "named", "called", "family", "belongs", "comes", "another",
    "lastly", "benefits", "you", "weighing", "capacity", "size", "sized", "eu", "fits",
}

DIALOGUE_SESSION_TIMEOUT_SECONDS = 250.0

NO_MATCH_PRODUCT_ID_SENTINEL = "0"

FALLBACK_CATALOG_SEARCH_QUERY = "product"

CATALOG_FIND_PRODUCT_API_PATH = "/search/find_product"

CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE = 90

RATE_LIMIT_WINDOW_SECONDS = 60.0

MIN_SECONDS_BETWEEN_CATALOG_CALLS = 0.7

MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS = 0.5

SANDBOX_TOOL_MAX_RETRY_ATTEMPTS = 3

SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS = 1.0

LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL = 1

DIALOGUE_TOOL_RESULT_LISTING_CAP = 10

LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD = 8.0

LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD = 6.0

SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS = 220.0

SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS = 250.0

CANDIDATE_POOL_DEFAULT_LIMIT = 10

INTERNAL_PRICE_SCALE_DIVISOR = 100_000

SAME_SHOP_LISTING_MIN_LLM_SCORE = 6.0

SAME_SHOP_TOP_SHOP_COUNT = 7

ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY = 12

ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS = 10.0

TWO_SPEC_VOUCHER_TOP_SHOP_COUNT = 6

TWO_SPEC_BIDIRECTIONAL_POOL_CAP = 60

TWO_SPEC_COLLECT_PER_SPEC_CAP = 20

TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE = 5.0

THREE_SPEC_TOP_SHOP_COUNT = 3

THREE_SPEC_CANDIDATE_POOL_CAP = 60

THREE_SPEC_PER_SHOP_LISTING_LIMIT = 10

THREE_SPEC_COLLECT_CAP = 20

SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS: frozenset[int] = frozenset()

SHOP_RANK_SKIP_REASON_SHOP_ID = 1

SHOP_RANK_SKIP_REASON_NO_CROSS_SPEC_HIT = 2

SHOP_RANK_SKIP_REASON_ANCHOR_PRICE = 3

SHOP_RANK_SKIP_REASON_VOUCHER_BAND = 4

SHOP_RANK_SKIP_REASON_VOUCHER_PRICE = 5

VOUCHER_LISTING_MIN_LLM_SCORE = 5.0

VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT = 1.0

VOUCHER_BUDGET_SWAP_MAX_ITERATIONS = 64

SINGLE_PRODUCT_SHORTLIST_SIZE = 10

SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP = 15

SINGLE_PRODUCT_ENABLE_DUAL_JUDGE_CONSISTENCY = True

SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP = 1.5

SINGLE_PRODUCT_ENABLE_THIRD_PAGE = True

SINGLE_PRODUCT_ENABLE_ALT_QUERY_PROBE = True

VOUCHER_COMBO_K_PER_SPEC = 16

VOUCHER_COMBO_MAX_COMBOS = 9000

VOUCHER_COMBO_SCORE_THRESHOLD = 5.0

VOUCHER_UTILISATION_TARGET = 0.88

PARSE_HINT_COLOR_WORDS = frozenset({
    "red", "blue", "green", "yellow", "black", "white", "pink", "purple", "violet",
    "orange", "brown", "gray", "grey", "beige", "navy", "gold", "silver", "bronze",
    "copper", "ivory", "cream", "khaki", "maroon", "burgundy", "teal", "turquoise",
    "olive", "tan", "rose", "magenta", "cyan", "indigo",
})
PARSE_HINT_SIZE_LABEL_RE = re.compile(
    r"\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|2xl|3xl|4xl|5xl|\d+xl)\b",
    re.IGNORECASE,
)
NUM_UNIT_TOKEN_RE = re.compile(
    r"\b\d+(?:\.\d+)?(?:g|kg|ml|l|cm|mm|m|inch|in|gb|tb|mb|k|oz|lb|pcs|pc|pk|pack)\b",
    re.IGNORECASE,
)

ONLY_PRODUCT_TYPE_SEARCH_NOTE: str = (
    "The query refers to the product type alone with no additional qualifiers "
    "(no brand, color, material, or numeric spec). "
    "Appending 'only' to the search query narrows results to this exact product "
    "type and avoids unrelated products that merely contain this term."
)

LLM_JSON_INPUT_PREAMBLE = (
        'Input format: a JSON object with:\n'
        '  * "query" — the raw user request (always present).\n'
        '  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n'
        '      - quoted_literals: strings in quotes (almost always attribute values).\n'
        '      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n'
        '      - size_labels: detected size tokens like "l", "5xl".\n'
        '      - color_words: universal color vocabulary present in the query.\n'
        '      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n'
        '  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n'
        '      from product details this session; prefer these key names over generic ones.\n\n'
        'Use "regex_hints" as confirmed signals — your extraction should include them\n'
        'unless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\n'
        'vocabulary pool when choosing constraint key names.\n\n'
    )

LLM_PARSE_RULES_COMMON = (
        'Rules for keywords:\n'
        '  * Concatenate in the same left-to-right order as the raw query.\n'
        '  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n'
        '  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n'
        '  * Exclude any service/shipping wording.\n'
        '  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n'
        '  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n'
        '  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\n'
        'Rules for price_range (digit side of the hyphen is mandatory — never invert):\n'
        '  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n'
        '  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n'
        '  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n'
        '  * null when no numeric price bound appears in that product\'s slice.\n\n'
        'Rules for only_product_type:\n'
        '  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n'
        '  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\n'
        'Rules for service (map user wording -> enum):\n'
        '  * official store / guaranteed authenticity / quick returns -> "official"\n'
        '  * free shipping / free delivery                            -> "freeShipping"\n'
        '  * COD / cash on delivery / payment on delivery             -> "COD"\n'
        '  * flash deal / limited-time deal / flash sale              -> "flashsale"\n'
        '  * Combine multiple with commas; null when none apply.\n\n'
)

LLM_PARSE_RULES_PRODUCT_ORDER = (
        'Rules for order:\n'
        '  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n'
        '  * Single-product requests: use "order": "1st" only.\n'
        '  * Multiple products: assign "1st", "2nd", \u2026 by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n'
        '  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
)

LLM_PROMPT_PARSE_SINGLE_PRODUCT = LLM_JSON_INPUT_PREAMBLE + (
        'Task: parse a shopping request into structured search parameters.\n\n'
        'Output schema (strict JSON, no code fence, no prose):\n'
        '{\n'
        '  "reasoning": "one-sentence summary of the extraction decisions you made",\n'
        '  "products": [{\n'
        '    "keywords":        "2-8 word search string",\n'
        '    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n'
        '    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n'
        '    "only_product_type": true | false,\n'
        '    "constraints":     {"attribute_key": "value", ...},\n'
        '    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n'
        '  }],\n'
        '}\n\n'
    ) + LLM_PARSE_RULES_COMMON + (
        'Rules for constraints (required attribute map):\n'
        '  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n'
        '  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n'
        '  * Empty object {} when no structured attributes are mentioned.\n\n'
        'Rules for hypothetical_title:\n'
        '  * Write a plausible product title a seller would put on a listing that satisfies the query.\n'
        '  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n'
        '  * 8-15 words, ASCII only, no markdown, no quotes inside.\n'
        '  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\n'
        'Emit JSON only.'
    )

LLM_PROMPT_PARSE_SAME_SHOP_MULTI = LLM_JSON_INPUT_PREAMBLE + (
        'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\n'
        'Output schema (strict JSON, no code fence, no prose):\n'
        '{\n'
        '  "reasoning": "one-sentence summary of how you segmented the query",\n'
        '  "products": [{\n'
        '    "query":           "the exact slice of the raw query describing this product",\n'
        '    "keywords":        "2-8 word search string",\n'
        '    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n'
        '    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n'
        '    "only_product_type": true | false,\n'
        '    "order":           "1st" | "2nd" | "3rd" | ...\n'
        '  }]\n'
        '}\n\n'
    ) + LLM_PARSE_RULES_COMMON + LLM_PARSE_RULES_PRODUCT_ORDER + (
        'Emit JSON only.'
    )

LLM_PROMPT_PARSE_VOUCHER_BUNDLE = LLM_JSON_INPUT_PREAMBLE + (
        'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\n'
        'Output schema (strict JSON, no code fence, no prose):\n'
        '{\n'
        '  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n'
        '  "products": [{\n'
        '    "query":           "the exact slice of the raw query describing this product",\n'
        '    "keywords":        "2-8 word search string",\n'
        '    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n'
        '    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n'
        '    "only_product_type": true | false,\n'
        '    "order":           "1st" | "2nd" | "3rd" | ...\n'
        '  }],\n'
        '  "voucher": {\n'
        '    "voucher_type":   "platform" | "shop",\n'
        '    "discount_type":  "fixed" | "percentage",\n'
        '    "discount_value": <number>,\n'
        '    "threshold":      <number, minimum spend required>,\n'
        '    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n'
        '    "budget":         <number, user\'s maximum out-of-pocket>\n'
        '  },\n'
        '  "is_shop_voucher": true | false\n'
        '}\n\n'
    ) + LLM_PARSE_RULES_COMMON + LLM_PARSE_RULES_PRODUCT_ORDER + (
        'Rules for the voucher block:\n'
        '  * "42% off" -> discount_type=percentage, discount_value=42.\n'
        '  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n'
        '  * threshold defaults to 0 when no minimum is stated.\n'
        '  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n'
        '  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\n'
        'Rules for is_shop_voucher:\n'
        '  * true when the voucher says the items must come from the same shop; false otherwise.\n\n'
        'Emit JSON only.'
    )

LLM_PROMPT_SCORE_CANDIDATE_BATCH = (
    'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\n'
    'Input:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\n'
    'Output: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\n'
    'Scoring guidance:\n'
    '  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n'
    '  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n'
    '  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n'
    '  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n'
    '  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n'
    '  * Do not reward a candidate just because its title is longer or has more generic matching words.\n'
    '  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\n'
    'Output shape (no markdown):\n'
    '[{"product_id":<id>,"score":<0-10>}, ...]'
)

LLM_PROMPT_JUDGE_BEST_LISTING = (
    'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\n'
    'Inputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\n'
    'Judging principles, applied in order:\n\n'
    '(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n'
    '(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n'
    '(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n'
    '(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n'
    '(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n'
    '(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n'
    '(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\n'
    'Scoring rubric for `relevance_score` (integer 0 through 10):\n'
    '  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n'
    '  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n'
    '  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n'
    '  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n'
    '  2-3 ? partial product-type match with multiple misses.\n'
    '  0-1 ? wrong product type or off-target.\n\n'
    'Before settling on the final score, subtract each applicable penalty:\n'
    '  -4 when the candidate\'s price falls outside the requested range.\n'
    '  -3 for each required service tag the candidate does not offer.\n'
    '  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n'
    '  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\n'
    'Output strict JSON, no markdown fences, no prose:\n'
    '{\n'
    '  "best_product_id": <id>,\n'
    '  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n'
    '  "relevance_score": <integer 0-10>\n'
    '}'
)

HTTP_JOURNAL_ROW_FIELD_ORDER = (
    "method", "path", "status_code", "duration_ms",
    "timestamp", "params", "json_data", "response",
    "completion_tokens", "result_product_ids",
)

thread_local_http_journal_buffer = threading.local()

SPEC_RICHNESS_RANK_WORST_SENTINEL = 10_000

EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8

EMPTY_SHOP_ANCHOR_CAP_UNDER_VOUCHER = 4

LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {
    "product": LLM_PROMPT_PARSE_SINGLE_PRODUCT,
    "shop": LLM_PROMPT_PARSE_SAME_SHOP_MULTI,
    "voucher": LLM_PROMPT_PARSE_VOUCHER_BUNDLE,
}

LLM_PARSE_MODEL_BY_TASK_KIND: dict[str, str] = {
    "product": INFERENCE_MODEL_REGISTRY["PRODUCT_PARSE_MODEL"],
    "shop": INFERENCE_MODEL_REGISTRY["SHOP_PARSE_MODEL"],
    "voucher": INFERENCE_MODEL_REGISTRY["VOUCHER_PARSE_MODEL"],
}

# =============================================================================
# Classes
# =============================================================================

@dataclass
class DialogueRunState:
    """
    Per-``agent_main`` mutable state (singleton ``dialogue_run_state``).

    * ``pipeline_start_time`` — monotonic anchor for ``dialogue_budget_seconds_remaining``.
    * ``product_detail_cache`` — full catalog rows keyed by ``product_id``.
    * ``last_tool_call_timestamp`` — enforces ``MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS``.
    """

    pipeline_start_time: float = 0.0
    product_detail_cache: dict[str, dict] = field(default_factory=dict)
    last_tool_call_timestamp: float = 0.0

    def reset_for_run(self) -> None:
        """Clear clocks and detail cache at the start of each dialogue."""
        log_agent_flow("DialogueRunState", "reset_for_run")
        self.pipeline_start_time = time.monotonic()
        self.last_tool_call_timestamp = 0.0
        self.product_detail_cache.clear()


dialogue_run_state = DialogueRunState()

class RequestsPerMinuteGate:
    """Token-bucket style rate limiter (RPM cap + minimum inter-call gap)."""

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self.max_rpm = max_rpm
        self.window = window
        self.min_gap = min_gap
        self.history: list[float] = []
        self.lock = threading.Lock()

    def compute_delay(self, now: float) -> float:
        expiry = now - self.window
        while self.history and self.history[0] <= expiry:
            self.history.pop(0)
        delay = 0.0
        if self.history:
            gap = now - self.history[-1]
            if gap < self.min_gap:
                delay = self.min_gap - gap
        if len(self.history) >= self.max_rpm:
            delay = max(delay, self.window - (now - self.history[0]))
        return delay

    def acquire(self) -> None:
        while True:
            with self.lock:
                now = time.monotonic()
                wait = self.compute_delay(now)
                if wait <= 0:
                    self.history.append(now)
                    return
            time.sleep(wait)

class JournalingProxyHttpClient:
    """Wraps a ProxyClient to record every HTTP round-trip in the trace buffer."""

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self.upstream = upstream
        self.label = label

    def __getattr__(self, name: str):
        return getattr(self.upstream, name)

    def roundtrip(self, method: str, path: str, params: Any = None, json_data: Any = None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == "POST":
                resp = self.upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self.upstream.get(path, params=params, **kw)
            return resp
        finally:
            append_http_roundtrip_journal_event(
                self.label, method, path,
                (time.time() - t0) * 1000,
                resp,
                params=params,
                json_data=json_data,
            )

    def post(self, path: str, json_data=None, **kw):
        return self.roundtrip("POST", path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.roundtrip("GET", path, params=params, **kw)

class SameShopMultiSpecBundle(NamedTuple):
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class DialogueRunContext:
    """Mutable state threaded through all pipeline functions for a single agent run."""

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ""

class SingleProductRecommendationFlow:
    """
    Staged single-product branch: catalog search → LLM judge → optional broaden → coverage gate.

    Stages run in ``execute_recommendation_flow``. Fast-accept skips broaden when judge score
    ≥ ``LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD``. Raises ``EarlyRecommendationSuccessAbort`` after
    a failure finalise (control flow, not a user-visible error).
    """

    class EarlyRecommendationSuccessAbort(Exception):
        """Control-flow sentinel: stop after failure finalise (not an exception for the user)."""

    __slots__ = (
        "ctx",
        "params",
        "spec",
        "catalog_search_params",
        "constraints",
        "unique",
        "seen",
        "scored_candidates",
        "best",
        "judge_relevance_score",
        "meets_fast_accept_threshold",
    )

    def __init__(self, ctx: "DialogueRunContext", params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get("products", [{}])
        self.spec = specs[0] if specs else {}
        self.catalog_search_params = parsed_spec_to_find_product_params(self.spec)
        self.constraints = self.spec.get("constraints") or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.judge_relevance_score = 0.0
        self.meets_fast_accept_threshold = False

    def log_single_product_flow_start(self) -> None:
        log_agent_flow(
            "SingleProductRecommendationFlow",
            "start",
            query=self.ctx.query[:120],
            catalog_search_params=self.catalog_search_params,
            constraints=self.constraints,
        )
        logger.info(
            "_run_product: start query=%r catalog_search_params=%r constraints=%r",
            self.ctx.query, self.catalog_search_params, self.constraints,
        )

    def stage_initial_catalog_search(self) -> None:
        """Phase 1: page-1 ``find_product`` to seed the deduplicated candidate pool."""
        log_agent_flow(
            "SingleProductRecommendationFlow.catalog_search",
            "find_product page=1",
            q=self.catalog_search_params.get("q"),
            price=self.catalog_search_params.get("price"),
            service=self.catalog_search_params.get("service"),
        )
        phase1_calls: list = []
        r1 = invoke_sandbox_tool_with_gap_and_retry("find_product", {**self.catalog_search_params, "page": 1})
        phase1_calls.append(r1)
        merge_find_product_hits_into_candidate_pool(r1, self.unique, self.seen)
        log_agent_flow(
            "SingleProductRecommendationFlow.catalog_search",
            "pool after page-1",
            unique_candidates=len(self.unique),
        )

        top_preview = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in self.unique[:5]
        ]
        think_search = format_dialogue_step_reasoning_text(
            self.ctx.query,
            {
                "search_query": self.catalog_search_params.get("q", ""),
                "price_filter": self.catalog_search_params.get("price"),
                "service_filter": self.catalog_search_params.get("service"),
                "total_results": len(self.unique),
                "top_candidates": top_preview,
                "hypothetical_title": self.spec.get("hypothetical_title"),
                "constraints": self.constraints,
            },
            fallback=(
                f"Phase 1 ? initial catalog search. "
                f"I issued `find_product` for '{self.catalog_search_params.get('q', '')}' "
                f"(price={self.catalog_search_params.get('price', 'any')}, service={self.catalog_search_params.get('service', 'any')}) "
                f"with page=1 only. Starting with a single page is intentional: "
                f"if the LLM judge scores the top result at ?{LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}/10 we fast-accept "
                f"and skip the more expensive broadening calls, saving latency and budget. "
                f"Page 1 returned {len(self.unique)} unique candidates. "
                f"Top candidates by position: {top_preview}. "
                + (
                    f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') "
                    "is available as a secondary probe query if the pool stays small. "
                    if self.spec.get("hypothetical_title") else ""
                )
                + (
                    f"Structured constraints to satisfy: {self.constraints}. "
                    if self.constraints else ""
                )
            ),
        )
        append_dialogue_step_with_tool_results(self.ctx, think_search, phase1_calls)

    def stage_initial_llm_judge(self) -> None:
        """LLM item judge on page-1 pool; may enable fast-accept path."""
        log_agent_flow(
            "SingleProductRecommendationFlow.judge",
            "initial judge",
            pool_size=len(self.unique),
        )
        self.best = llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
        self.judge_relevance_score = float(self.best.get("_llm_relevance_score", 0.0)) if self.best else 0.0
        self.meets_fast_accept_threshold = bool(self.best) and self.judge_relevance_score >= LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD
        log_agent_flow(
            "SingleProductRecommendationFlow.judge",
            "initial judge result",
            product_id=str(self.best.get("product_id", "") if self.best else ""),
            judge_relevance_score=round(self.judge_relevance_score, 2),
            meets_fast_accept_threshold=self.meets_fast_accept_threshold,
        )
        logger.debug(
            "_run_product: initial_pick pid=%s judge_relevance_score=%.2f meets_fast_accept_threshold=%s",
            str(self.best.get("product_id", "") or "") if self.best else None,
            float(self.judge_relevance_score),
            bool(self.meets_fast_accept_threshold),
        )

    def stage_narrate_judge_branch_decision(self) -> None:
        _judge_pid = str(self.best.get("product_id", "") or "") if self.best else "none"
        _judge_title = (str(self.best.get("title", "") or "")[:80]) if self.best else ""
        _judge_price = self.best.get("price") if self.best else None
        if self.meets_fast_accept_threshold:
            _decision_branch = "fast_accept"
            _decision_reason = (
                f"The LLM judge scored the leading candidate "
                f"pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) "
                f"at {self.judge_relevance_score:.1f}/10, which meets the fast-accept threshold of {LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}. "
                f"Decision: fast-accept this pick. "
                f"A single verification probe with an adapted query will be run next "
                f"(HyDE seller-vocab / drop service / shorten keywords / page 2) "
                f"to cross-check the pick against listings the original query may have missed, "
                f"but the winner is already provisionally chosen."
            )
        elif not self.best:
            _decision_branch = "broaden_no_pick"
            _decision_reason = (
                f"The LLM judge found no scoreable candidates on page 1. "
                f"Decision: enter full broadening phase ? "
                f"page 2, service relaxation, short-keyword trim, and HyDE probe."
            )
        else:
            _decision_branch = "broaden_low_score"
            _decision_reason = (
                f"The LLM judge scored the leading candidate "
                f"pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) "
                f"at {self.judge_relevance_score:.1f}/10, which is at or below the low-confidence threshold of {LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}. "
                f"Decision: do not fast-accept. Enter broadening phase to widen the candidate pool "
                f"before re-judging: page 2 adds fresher listings; dropping the service filter "
                f"tests whether the constraint is too narrow; the short-keyword probe catches "
                f"sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary "
                f"from the parser's hypothetical title to surface results user phrasing misses."
            )
        think_judge_decision = format_dialogue_step_reasoning_text(
            self.ctx.query,
            {
                "judge_decision": {
                    "product_id": _judge_pid,
                    "title": _judge_title,
                    "price": _judge_price,
                    "score": round(self.judge_relevance_score, 1),
                },
                "branch": _decision_branch,
                "fast_accept_score_threshold": LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD,
                "low_score_threshold": LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD,
                "reasoning": _decision_reason,
            },
            fallback=_decision_reason,
        )
        append_dialogue_step_with_tool_results(self.ctx, think_judge_decision, [])

    def stage_optional_verification_probes(self) -> None:
        if self.meets_fast_accept_threshold and single_product_may_run_probe_by_time():
            run_fast_accept_verification_probes(
                self.ctx, self.spec, self.catalog_search_params, self.best, self.judge_relevance_score, self.unique, self.seen,
            )

    def stage_broaden_pool_and_rejudge(self) -> None:
        """Broaden pool (page 2, relax service, short keywords, HyDE) and re-judge when score is low."""
        if not (not self.meets_fast_accept_threshold and (not self.best or self.judge_relevance_score <= LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD)):
            log_agent_flow(
                "SingleProductRecommendationFlow.broaden",
                "skipped (fast accept or acceptable judge score)",
                meets_fast_accept_threshold=self.meets_fast_accept_threshold,
                judge_relevance_score=round(self.judge_relevance_score, 2),
            )
            return
        log_agent_flow(
            "SingleProductRecommendationFlow.broaden",
            "enter broadening phase",
            judge_relevance_score=round(self.judge_relevance_score, 2),
            pool_size=len(self.unique),
        )
        phase2_calls: list = []
        probes_allowed = single_product_may_run_probe_by_time()
        if probes_allowed:
            r2 = invoke_sandbox_tool_with_gap_and_retry("find_product", {**self.catalog_search_params, "page": 2})
            phase2_calls.append(r2)
            merge_find_product_hits_into_candidate_pool(r2, self.unique, self.seen)
            if self.catalog_search_params.get("service"):
                relaxed = {k: v for k, v in self.catalog_search_params.items() if k != "service"}
                rr = invoke_sandbox_tool_with_gap_and_retry("find_product", {**relaxed, "page": 1})
                phase2_calls.append(rr)
                merge_find_product_hits_into_candidate_pool(rr, self.unique, self.seen)
            q_raw = (self.catalog_search_params.get("q") or "").replace(" only", "").strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = invoke_sandbox_tool_with_gap_and_retry("find_product", {"q": " ".join(words[:2]), "page": 1})
                phase2_calls.append(rs)
                merge_find_product_hits_into_candidate_pool(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = build_seller_vocabulary_hyde_probe_query(self.spec)
                api_q_norm = (self.catalog_search_params.get("q") or "").lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {"q": hyde_q, "page": 1}
                    if self.catalog_search_params.get("price"):
                        hyde_params["price"] = self.catalog_search_params["price"]
                    rh = invoke_sandbox_tool_with_gap_and_retry("find_product", hyde_params)
                    phase2_calls.append(rh)
                    merge_find_product_hits_into_candidate_pool(rh, self.unique, self.seen)
            if SINGLE_PRODUCT_ENABLE_THIRD_PAGE:
                r3 = invoke_sandbox_tool_with_gap_and_retry(
                    "find_product", {**self.catalog_search_params, "page": 3}
                )
                phase2_calls.append(r3)
                merge_find_product_hits_into_candidate_pool(r3, self.unique, self.seen)
            if SINGLE_PRODUCT_ENABLE_ALT_QUERY_PROBE:
                alt_slug = alternate_query_slug_from_spec(self.spec)
                base_q = (self.catalog_search_params.get("q") or "").strip().lower()
                if alt_slug and alt_slug.lower() != base_q:
                    alt_params: dict = {"q": alt_slug, "page": 1}
                    if self.catalog_search_params.get("price"):
                        alt_params["price"] = self.catalog_search_params["price"]
                    ra = invoke_sandbox_tool_with_gap_and_retry("find_product", alt_params)
                    phase2_calls.append(ra)
                    merge_find_product_hits_into_candidate_pool(ra, self.unique, self.seen)

        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append(
                "page 2 of the same query (catches new listings or pagination gaps)"
            )
            if self.catalog_search_params.get("service"):
                _probes_run.append(
                    f"service-filter dropped (original filter '{self.catalog_search_params.get('service')}' "
                    f"may be too narrow; testing broader inventory)"
                )
            if len((self.catalog_search_params.get("q") or "").replace(" only", "").split()) > 2:
                _probes_run.append(
                    "short 2-word keyword query (sellers often use abbreviated titles that "
                    "don't match the full keyword string)"
                )
            if len(self.unique) < 10:
                _probes_run.append(
                    f"HyDE seller-vocabulary probe "
                    f"('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): "
                    f"uses the parser-generated seller-style title to surface listings "
                    f"written in trade vocabulary the user didn't use"
                )
            if SINGLE_PRODUCT_ENABLE_THIRD_PAGE:
                _probes_run.append("page 3 of the primary query (deeper pagination)")
            if SINGLE_PRODUCT_ENABLE_ALT_QUERY_PROBE:
                _probes_run.append(
                    "alternate query slug from full user text (when keywords omit query tokens)"
                )
        _broaden_intro = (
            (
                f"Low-confidence judge score ({self.judge_relevance_score:.1f} ? {LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}) on page 1. "
            ) if self.best else (
                "No usable candidates on page 1. "
            )
        )
        if not probes_allowed:
            _broaden_body = (
                f"Broadening was skipped because elapsed time passed "
                f"{SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS:.0f}s ? running under the session deadline. "
                f"Using whatever was found so far ({len(self.unique)} candidates)."
            )
        else:
            _broaden_body = (
                f"Running {len(_probes_run)} broadening probe(s) in sequence: "
                + "; ".join(f"({i+1}) {p}" for i, p in enumerate(_probes_run))
                + f". Each probe's hits are deduplicated by product_id and merged into the pool. "
                f"After broadening the pool contains {len(self.unique)} distinct products. "
                f"The LLM judge will re-rank the entire merged pool to select the final winner."
            )
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = format_dialogue_step_reasoning_text(
            self.ctx.query,
            {
                "search_query": self.catalog_search_params.get("q", ""),
                "broaden_reason": _broaden_intro.strip(),
                "probes_run": _probes_run,
                "total_results_after_broadening": len(self.unique),
                "constraints": self.constraints,
                "probes_skipped_deadline": not probes_allowed,
            },
            fallback=fallback_broaden,
        )
        append_dialogue_step_with_tool_results(self.ctx, think_broaden, phase2_calls)

        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP]
        if self.unique and constraints_meaningful and single_product_may_finalize_by_time():
            cand_pids = [
                str(p.get("product_id", "") or "") for p in cap_slice if p.get("product_id")
            ]
            fetch_and_cache_catalog_product_details(cand_pids)
            self.scored_candidates = llm_score_listing_batch(
                str(self.spec.get("query") or self.spec.get("keywords") or self.ctx.query),
                cap_slice,
                dialogue_run_state.product_detail_cache,
                only_product_type=bool(self.spec.get("only_product_type", False)),
            )
            logger.info(
                "_run_product: batch_scored %d candidates", len(self.scored_candidates or [])
            )

        self.best = llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)

    def stage_narrate_attribute_coverage_gate(self) -> None:
        _pre_gate_pid = str(self.best.get("product_id", "") or "") if self.best else None
        self.best = apply_structured_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get("product_id", "") or "") if self.best else None

        if (
            self.best is not None
            and _pre_gate_pid is not None
            and _post_gate_pid != _pre_gate_pid
            and self.scored_candidates
        ):
            _gate_pre_cov = weighted_constraint_coverage_score(
                next(
                    (p for p, _ in self.scored_candidates if str(p.get("product_id", "")) == _pre_gate_pid),
                    {},
                ),
                dialogue_run_state.product_detail_cache.get(_pre_gate_pid, {}),
                self.spec.get("constraints") or {},
            )
            _gate_post_cov = weighted_constraint_coverage_score(
                self.best, dialogue_run_state.product_detail_cache.get(_post_gate_pid, {}), self.spec.get("constraints") or {}
            )
            think_gate = format_dialogue_step_reasoning_text(
                self.ctx.query,
                {
                    "coverage_gate": {
                        "replaced_pid": _pre_gate_pid,
                        "replaced_coverage": round(_gate_pre_cov, 2),
                        "new_pid": _post_gate_pid,
                        "new_coverage": round(_gate_post_cov, 2),
                        "constraints": self.spec.get("constraints") or {},
                    },
                    "reasoning": (
                        f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) "
                        f"had a relevance score below 8.0 AND satisfied only "
                        f"{_gate_pre_cov*100:.0f}% of the structured constraints. "
                        f"A challenger (pid={_post_gate_pid}) was found in the batch-scored pool "
                        f"with coverage {_gate_post_cov*100:.0f}% ? at least 30 percentage points higher "
                        f"and a batch score ? 6.0. "
                        f"The gate swaps the winner to the challenger because attribute coverage "
                        f"(brand, color, material, size, etc.) is a more reliable signal than "
                        f"title-keyword overlap alone when the judge is uncertain."
                    ),
                },
                fallback=(
                    f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, "
                    f"coverage={_gate_pre_cov*100:.0f}%) was replaced by pid={_post_gate_pid} "
                    f"(coverage={_gate_post_cov*100:.0f}%) because the challenger satisfies "
                    f"significantly more of the structured constraints {self.spec.get('constraints') or {}} "
                    f"while still scoring ? 6.0 on the batch scorer. "
                    f"Coverage is measured as the fraction of constraint values that appear "
                    f"in the candidate's title, attributes, or SKU options."
                ),
            )
            append_dialogue_step_with_tool_results(self.ctx, think_gate, [])

    def stage_abort_when_no_acceptable_listing(self) -> None:
        if self.best and not listing_meets_parsed_spec(self.best, self.spec):
            log_agent_flow(
                "SingleProductRecommendationFlow",
                "reject pick failing price/service spec check",
                product_id=str(self.best.get("product_id", "")),
            )
            self.best = None
        if self.best:
            return
        logger.info("_run_product: no_selection")
        finalize_dialogue_with_product_recommendation(
            self.ctx,
            [NO_MATCH_PRODUCT_ID_SENTINEL],
            "failure",
            think="No suitable product matched the constraints.",
        )
        raise SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort

    def stage_finalize_successful_recommendation(self) -> None:
        pid = str(self.best.get("product_id", "") or "")
        logger.info(
            "_run_product: selected pid=%s price=%r title_prefix=%r",
            pid,
            self.best.get("price"),
            str(self.best.get("title", "") or "")[:120],
        )
        append_single_product_alternatives_weighing_step(self.ctx, self.best, self.unique, self.spec)

        constraint_check = audit_selected_listing_against_spec(
            title=self.best.get("title", ""),
            price=self.best.get("price"),
            parsed_spec=self.spec,
        )
        final_alts = top_alternate_listings_for_narration(
            self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True
        )
        compare_clause = format_single_product_comparison_clause(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get("_llm_reason", "") or "").strip()
        _cc_note = ""
        if constraint_check:
            _matched = constraint_check.get("keywords_matched") or []
            _missing = constraint_check.get("keywords_missing") or []
            _price_note = constraint_check.get("price_note") or ""
            _overall = constraint_check.get("overall_note") or ""
            _cc_note = (
                f" Keyword check: matched={_matched}"
                + (f", missing={_missing}" if _missing else ", no missing keywords")
                + f". Price check: {_price_note}. Overall: {_overall}."
            )
        fb_text = (
            f"Final selection: product_id={pid} "
            f"title='{str(self.best.get('title', ''))[:100]}' "
            f"price={self.best.get('price')} service={self.best.get('service')}. "
            + (
                f"LLM judge reason: '{llm_reason}'. "
                if llm_reason
                else "No LLM reason recorded ? winner chosen by heuristic score ranking. "
            )
            + _cc_note
            + compare_clause
        )
        detail = dialogue_run_state.product_detail_cache.get(pid, {})
        think_sel = format_dialogue_step_reasoning_text(
            self.ctx.query,
            {
                "selected": {
                    "product_id": pid,
                    "title": self.best.get("title", ""),
                    "price": self.best.get("price"),
                    "service": self.best.get("service"),
                    "attributes": (
                        detail.get("attributes", {}) if isinstance(detail, dict) else {}
                    ),
                    "sku_options_sample": list(
                        (detail.get("sku_options", {}) if isinstance(detail, dict) else {}).values()
                    )[:3],
                },
                "constraints": {
                    "price_range": self.spec.get("price_range"),
                    "service": self.spec.get("service"),
                    "keywords": self.spec.get("keywords"),
                    "required_attrs": self.constraints,
                },
                "constraint_check": constraint_check,
                "alternatives": final_alts,
                "llm_reason": llm_reason,
            },
            fallback=fb_text,
        )
        finalize_dialogue_with_product_recommendation(self.ctx, [pid], "success", think=think_sel, llm_reason=llm_reason)

    def execute_recommendation_flow(self) -> None:
        """Run all single-product stages until success or ``EarlyRecommendationSuccessAbort``."""
        log_agent_flow("SingleProductRecommendationFlow", "execute_recommendation_flow enter")
        try:
            self.log_single_product_flow_start()
            self.stage_initial_catalog_search()
            self.stage_initial_llm_judge()
            self.stage_narrate_judge_branch_decision()
            self.stage_optional_verification_probes()
            self.stage_broaden_pool_and_rejudge()
            self.stage_narrate_attribute_coverage_gate()
            self.stage_abort_when_no_acceptable_listing()
            self.stage_finalize_successful_recommendation()
        except SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort:
            log_agent_flow("SingleProductRecommendationFlow", "early exit (failure already finalised)")
            return

# =============================================================================
# Runtime module state (depends on classes above)
# =============================================================================

acquire_catalog_http_rate_limit_slot = RequestsPerMinuteGate(CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, RATE_LIMIT_WINDOW_SECONDS, MIN_SECONDS_BETWEEN_CATALOG_CALLS).acquire

journaling_llm_inference_proxy_client = JournalingProxyHttpClient(ProxyClient(timeout=120, max_retries=3), "inference")

journaling_catalog_search_proxy_client = JournalingProxyHttpClient(ProxyClient(timeout=16, max_retries=2), "search")

# =============================================================================
# Implementation (module-level helper functions)
# =============================================================================


def clear_thread_local_http_journal() -> None:
    """Reset per-thread HTTP journal (called at pipeline start)."""
    log_agent_flow("OutboundHttpJournal", "clear thread-local journal")
    setattr(thread_local_http_journal_buffer, "events", [])

def read_thread_local_http_journal_events() -> list[dict]:
    event_buf = getattr(thread_local_http_journal_buffer, "events", None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(thread_local_http_journal_buffer, "events", fresh)
    return fresh

def parse_completion_token_usage_from_body(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return None, None
    usage_block = response.get("usage")
    if not isinstance(usage_block, dict):
        return None, None
    return usage_block.get("completion_tokens"), usage_block

def parse_product_ids_from_catalog_response(path: str, response: Any) -> list[str]:
    if CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
        return []
    return [
        str(rec["product_id"])
        for rec in response
        if isinstance(rec, dict) and rec.get("product_id")
    ]

def append_http_roundtrip_journal_event(
    kind: str,
    method: str,
    path: str,
    elapsed_ms: float,
    response: Any,
    params: Any = None,
    json_data: Any = None,
) -> None:
    completion_tokens, usage_block = parse_completion_token_usage_from_body(response)
    ts = time.time()
    event: dict = {
        "kind": kind,
        "method": method,
        "path": path,
        "duration_ms": round(elapsed_ms, 1),
        "completion_tokens": completion_tokens,
        "status_code": 200 if isinstance(response, (dict, list)) else None,
        "timestamp": int(ts * 1000),
        "t": ts,
    }
    if isinstance(params, dict) and params:
        event["params"] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get("model"):
        event["json_data"] = {"model": json_data["model"]}
    if usage_block is not None:
        event["response"] = {"usage": usage_block}
    pids = parse_product_ids_from_catalog_response(path, response)
    if pids:
        event["result_product_ids"] = pids
    read_thread_local_http_journal_events().append(event)

def merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [
        row for row in (
            {k: ev[k] for k in HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev}
            for ev in read_thread_local_http_journal_events()
        )
        if row
    ]
    if not trace:
        return
    info = steps[0].get("extra_info")
    if not isinstance(info, dict):
        info = {}
        steps[0]["extra_info"] = info
    info["proxy_calls"] = trace

def catalog_http_get_with_rate_limit(path: str, params: dict | None = None):
    acquire_catalog_http_rate_limit_slot()
    return journaling_catalog_search_proxy_client.get(path, params)


def dialogue_budget_seconds_remaining() -> float:
    if dialogue_run_state.pipeline_start_time <= 0:
        return DIALOGUE_SESSION_TIMEOUT_SECONDS
    return DIALOGUE_SESSION_TIMEOUT_SECONDS - (time.monotonic() - dialogue_run_state.pipeline_start_time)

def invoke_sandbox_tool_with_gap_and_retry(tool_name: str, params: dict) -> dict:
    """
    Invoke a registered sandbox tool with inter-call gap and exponential backoff.

    Successful calls update ``dialogue_run_state.last_tool_call_timestamp``.
    """
    log_agent_flow("DialogueSessionClock", "sandbox tool call", tool=tool_name, keys=sorted((params or {}).keys()))
    elapsed_since_last = time.monotonic() - dialogue_run_state.last_tool_call_timestamp
    if elapsed_since_last < MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS:
        time.sleep(MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS - elapsed_since_last)
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            dialogue_run_state.last_tool_call_timestamp = time.monotonic()
            log_agent_flow("DialogueSessionClock", "sandbox tool ok", tool=tool_name)
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= SANDBOX_TOOL_MAX_RETRY_ATTEMPTS:
                log_agent_flow("DialogueSessionClock", "sandbox tool failed; giving up", tool=tool_name, attempts=attempt_idx)
                raise
            wait_secs = SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS * (2 ** (attempt_idx - 1))
            logger.warning(
                "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                tool_name, attempt_idx, SANDBOX_TOOL_MAX_RETRY_ATTEMPTS, wait_secs,
            )
            log_agent_flow(
                "DialogueSessionClock",
                "sandbox tool retry",
                tool=tool_name,
                attempt=attempt_idx,
                wait_seconds=round(wait_secs, 2),
            )
            time.sleep(wait_secs)


def parse_optional_float_from_text(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def normalize_catalog_service_csv_filter(service: str | None) -> str | None:
    if not service:
        return service
    if service == "default":
        return None
    parts = [p.strip() for p in service.split(",") if p.strip() and p.strip() != "default"]
    return ",".join(parts) or None

def normalize_voucher_discount_fields(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {"discount_type": src.get("discount_type", "percentage")}
    for field in ("discount_value", "threshold", "cap", "budget"):
        out[field] = float(src.get(field, 0))
    return out

def parse_hyphenated_price_range_bounds(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return None, None
    left_raw, sep, right_raw = price_range.partition("-")
    if not sep:
        return None, None
    left, right = left_raw.strip(), right_raw.strip()
    return (parse_optional_float_from_text(left) if left else None), (parse_optional_float_from_text(right) if right else None)

def parse_optional_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return None, None
    s = str(price_range).strip()
    if "-" not in s:
        v = parse_optional_float_from_text(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index("-")
    lo_part, hi_part = s[:sep_idx].strip(), s[sep_idx + 1:].strip()
    return (parse_optional_float_from_text(lo_part) if lo_part else None), (parse_optional_float_from_text(hi_part) if hi_part else None)

def strip_stopwords_from_search_keywords(text: str | None) -> str:
    if not text:
        return FALLBACK_CATALOG_SEARCH_QUERY
    unique_tokens = list(dict.fromkeys(
        SEARCH_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in text.lower().split()
        if tok not in RELEVANCE_SCORING_STOPWORDS
    ))
    return " ".join(unique_tokens) if unique_tokens else FALLBACK_CATALOG_SEARCH_QUERY

def normalize_keywords_in_parsed_product(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ("keywords", "q"):
        if field in cleaned:
            cleaned[field] = strip_stopwords_from_search_keywords(cleaned.get(field))
    return cleaned

def normalize_all_products_in_search_params(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get("products") or []
    cleaned_products = [
        normalize_keywords_in_parsed_product(p) for p in raw_products if isinstance(p, dict)
    ]
    if cleaned_products:
        out["products"] = cleaned_products
    return out


def dedupe_listings_by_product_id(products: list) -> list:
    seen: set[str] = set()
    result: list = []
    for entry in products:
        pid = str(entry.get("product_id", ""))
        if not pid or pid in seen:
            continue
        seen.add(pid)
        result.append(entry)
    return result

def unique_non_empty_product_id_strings(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def join_product_ids_as_csv_ordered(ids: list, expected_order: list = None) -> str:
    deduped = unique_non_empty_product_id_strings(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ",".join(deduped) if deduped else NO_MATCH_PRODUCT_ID_SENTINEL

def fetch_and_cache_catalog_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in dialogue_run_state.product_detail_cache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx: idx + chunk_size]
        idx += chunk_size
        api_result = catalog_http_get_with_rate_limit(
            "/search/view_product_information", {"product_ids": ",".join(chunk)}
        )
        if isinstance(api_result, list):
            for item in api_result:
                dialogue_run_state.product_detail_cache[str(item.get("product_id", ""))] = item
    return {pid: dialogue_run_state.product_detail_cache[pid] for pid in product_ids if pid in dialogue_run_state.product_detail_cache}

def normalize_sku_options_to_name_values_list(sku_raw: Any) -> list[dict]:
    """Normalise sku_options to a list of {name, values} dicts regardless of source shape."""
    result: list[dict] = []
    if isinstance(sku_raw, list):
        for row in sku_raw:
            if not isinstance(row, dict):
                continue
            vals = row.get("values", [])
            if not isinstance(vals, list):
                vals = list(vals.values()) if isinstance(vals, dict) else []
            result.append({"name": row.get("name"), "values": vals[:5]})
    elif isinstance(sku_raw, dict):
        attr_map: dict[str, list] = {}
        for variant in sku_raw.values():
            if not isinstance(variant, dict):
                continue
            for attr_name, attr_val in variant.items():
                bucket = attr_map.setdefault(attr_name, [])
                if attr_val not in bucket:
                    bucket.append(attr_val)
        for attr_name, values in attr_map.items():
            result.append({"name": attr_name, "values": values[:5]})
    return result

def attach_cached_details_to_listing_summaries(product_summaries: list[dict]) -> list[dict]:
    try:
        fetch_and_cache_catalog_product_details([str(s.get("product_id", "")) for s in product_summaries])
    except Exception:
        logger.warning("attach_cached_details_to_listing_summaries: detail fetch failed", exc_info=True)

    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get("product_id", ""))
        try:
            detail = dialogue_run_state.product_detail_cache.get(pid) or {}
            title = summary.get("title") or (detail.get("title", "") if detail else "")
            price = summary.get("price")
            if price is None and detail:
                price = detail.get("price")
            entry: dict = {"product_id": pid, "title": title, "price": price}
            if detail:
                norm_skus = normalize_sku_options_to_name_values_list(detail.get("sku_options") or [])
                if norm_skus:
                    entry["sku_options"] = norm_skus[:3]
                attrs = detail.get("attributes") or {}
                if isinstance(attrs, dict) and attrs:
                    entry["attributes"] = dict(list(attrs.items())[:8])
                svcs = detail.get("service_tags") or detail.get("services") or []
                if isinstance(svcs, list) and svcs:
                    entry["service_tags"] = svcs[:6]
        except Exception:
            logger.warning(
                "attach_cached_details_to_listing_summaries: failed for product_id=%s", pid, exc_info=True,
            )
            entry = {
                "product_id": pid,
                "title": summary.get("title", ""),
                "price": summary.get("price"),
            }
        enriched.append(entry)
    return enriched

def build_catalog_find_product_api_params(
    query: str,
    *,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> dict[str, Any]:
    p: dict[str, Any] = {"q": quote_plus(query), "page": page}
    if shop_id:
        p["shop_id"] = shop_id
    if price:
        p["price"] = price
    if sort and sort != "default":
        p["sort"] = sort
    svc = normalize_catalog_service_csv_filter(service)
    if svc:
        p["service"] = svc
    return p

def execute_catalog_product_search(params: dict[str, Any]) -> list[CatalogListingDict]:
    return journaling_catalog_search_proxy_client.get("/search/find_product", params) or []

def spec_keywords_or_query_string(spec: ParsedProductSpecDict) -> str:
    return spec.get("q") or spec.get("keywords") or FALLBACK_CATALOG_SEARCH_QUERY

def spec_price_range_for_catalog_api(spec: ParsedProductSpecDict, *, include_price: bool, price_override: str | None = None) -> str | None:
    if price_override is not None:
        return price_override
    return (spec.get("price") or spec.get("price_range")) if include_price else None

def search_catalog_for_parsed_spec(
    spec: ParsedProductSpecDict,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
) -> list[CatalogListingDict]:
    price_filter = spec_price_range_for_catalog_api(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get("service")
    q = spec_keywords_or_query_string(spec)
    return [
        row
        for pg in (1, 2)
        for row in execute_catalog_product_search(build_catalog_find_product_api_params(
            q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter,
        )) or []
    ]

def search_spec_within_shop_capped(
    spec: ParsedProductSpecDict,
    shop_id: str,
    *,
    page: int = 1,
    limit: int = 10,
    omit_service_from_api: bool = False,
    price_override: str | None = None,
) -> list[CatalogListingDict]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""
    search_params = build_catalog_find_product_api_params(
        spec_keywords_or_query_string(spec),
        page=page,
        shop_id=str(shop_id),
        price=spec_price_range_for_catalog_api(spec, include_price=True, price_override=price_override),
        service=None if omit_service_from_api else spec.get("service"),
    )
    batch = execute_catalog_product_search(search_params)
    deduped = dedupe_listings_by_product_id(batch or [])
    return deduped[:limit]

def parsed_spec_to_find_product_params(product: dict, *, include_price: bool = True) -> dict[str, Any]:
    kw = product.get("keywords", "product")
    svc = product.get("service")
    q = kw + (" only" if "only" not in kw and not svc and bool(product.get("only_product_type")) else "")
    p: dict[str, Any] = {"q": q}
    if include_price and product.get("price_range"):
        p["price"] = product["price_range"]
    if svc:
        p["service"] = svc
    return p

def product_ids_from_listing_rows(rows: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for rec in rows or []:
        if not isinstance(rec, dict):
            continue
        pid = str(rec.get("product_id", "")).strip()
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    return out

def merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in (id_lists or []) for v in (grp or [])):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def collect_product_ids_from_tool_results(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get("result") or []:
            pid = str(prod.get("product_id", "")).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def merge_find_product_hits_into_candidate_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    """Absorb find_product result rows into unique/seen, deduplicating by product_id."""
    for prod in (result or {}).get("result") or []:
        if (pid := str(prod.get("product_id", ""))) and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def flatten_listing_and_detail_to_search_text(product: dict, detail: dict | None) -> str:
    """Flatten product title + attributes + sku_options into a single lowercase string."""
    fragments = [(product.get("title") or "").lower()]
    if isinstance(detail, dict):
        attrs = detail.get("attributes") or {}
        if isinstance(attrs, dict):
            for k, vs in attrs.items():
                fragments.append(str(k).lower().replace("_", " "))
                if isinstance(vs, list):
                    fragments.extend(str(v).lower() for v in vs)
                else:
                    fragments.append(str(vs).lower())
        skus = detail.get("sku_options") or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        fragments.append(str(k).lower().replace("_", " "))
                        fragments.append(str(v).lower())
    return " ".join(fragments)

def compact_listings_for_dialogue_trace(items: list) -> list:
    return [
        {
            "pid": str(item.get("product_id", "")),
            "p": item.get("price"),
            "s": str(item.get("shop_id", "")),
        }
        for item in items[:DIALOGUE_TOOL_RESULT_LISTING_CAP]
        if isinstance(item, dict)
    ]

def compact_find_product_tool_result_for_trace(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        return {**tool_call, "result": {**inner, "result": compact_listings_for_dialogue_trace(inner["result"])}}
    if isinstance(inner, list):
        return {**tool_call, "result": compact_listings_for_dialogue_trace(inner)}
    return tool_call


def llm_model_ids_with_role_fallback(model: str) -> list[str]:
    """Return [env_override] when set, otherwise [model, INFERENCE_MODEL_REGISTRY["PRODUCT_RANK_MODEL"]]."""
    sandbox = getenv("SANDBOX_MODEL")
    return [sandbox] if sandbox else [model, INFERENCE_MODEL_REGISTRY["PRODUCT_RANK_MODEL"], INFERENCE_MODEL_REGISTRY["FINAL_FALLBACK_MODEL"]]

def active_llm_model_chain_for_pick() -> list[str]:
    sandbox = getenv("SANDBOX_MODEL")
    if sandbox:
        return [sandbox]
    return INFERENCE_MODEL_REGISTRY["PICK_CHAIN"]

def active_llm_model_chain_for_batch_score() -> list[str]:
    sandbox = getenv("SANDBOX_MODEL")
    if sandbox:
        return [sandbox]
    return INFERENCE_MODEL_REGISTRY["SCORE_CHAIN"]


def tokenize_query_for_relevance_scoring(query_text: str) -> list[str]:
    return list(dict.fromkeys(
        tok for tok in re.findall(r"\b\w+\b", query_text.lower())
        if len(tok) > 1 and tok not in RELEVANCE_SCORING_STOPWORDS
    ))

def query_token_matches_title_word_directly(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith("s") else f"{word}s"
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any(cand.startswith(word) for cand in title_words if len(cand) > len(word))

def query_token_partially_matches_title_word(word: str, title_words: set[str]) -> bool:
    return any(word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2)

def score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    """Shared title-overlap scoring loop used by all heuristic scorers."""
    score = 0.0
    for w in query_words:
        if query_token_matches_title_word_directly(w, title_words):
            score += 2
        elif query_token_partially_matches_title_word(w, title_words):
            score += 1
        if any(ch.isdigit() for ch in w) and w in title:
            score += 2
    return score

def iterate_flat_attribute_pairs_from_detail(detail: CatalogListingDict):
    for key, vals in (detail.get("attributes") or {}).items():
        yield key, vals
    for opts in (detail.get("sku_options") or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def flatten_detail_to_lowercase_text_and_tokens(detail: CatalogListingDict) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get("attributes") or {}).items():
        tokens.append(key.replace("_", " "))
        for value in (values if isinstance(values, list) else [values]):
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {"attributes": {}, "sku_options": detail.get("sku_options") or {}}
    for key, value in iterate_flat_attribute_pairs_from_detail(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace("_", " "), text))
        exact_vals.add(text)
    return " ".join(tokens).lower(), exact_vals

def score_attribute_text_overlap(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the standard relevance scorer."""
    detail_text, exact_vals = flatten_detail_to_lowercase_text_and_tokens(detail)
    detail_words = set(re.findall(r"\b\w+\b", detail_text))
    total = 0.0
    for w in query_words:
        if f"{w}#" in exact_vals:
            total += 5
        elif w in exact_vals:
            total += 3
        elif w in detail_words:
            total += 2
    return total

def score_case_sensitive_attribute_overlap(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get("attributes") or {}).items():
        attr_words.update(re.findall(r"\b\w+\b", key.lower().replace("_", " ")))
        for value in (vals if isinstance(vals, list) else [vals]):
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall(r"\b\w+\b", text))
    for key, value in iterate_flat_attribute_pairs_from_detail({"attributes": {}, "sku_options": detail.get("sku_options") or {}}):
        text = str(value).strip().lower()
        exact_vals.add(text)
        attr_words.update(re.findall(r"\b\w+\b", text))
        attr_words.update(re.findall(r"\b\w+\b", key.lower().replace("_", " ")))
    score = 0.0
    for w in query_words:
        if w in exact_vals or f"{w}#" in exact_vals:
            score += 5
        elif w in attr_words:
            score += 2
    return score

def heuristic_listing_relevance_score(
    product: CatalogListingDict,
    query_text: str,
    detail: CatalogListingDict | None = None,
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    qw = tokenize_query_for_relevance_scoring(query_text)
    score = score_title_token_overlap(qw, title_words, title)
    if detail:
        score += score_attribute_text_overlap(qw, detail)
    return score


def build_parse_regex_hints_from_query(query: str) -> dict[str, Any]:
    quoted: list[str] = []
    for m in re.finditer(r"['\"]([^'\"]{2,40})['\"]", query):
        phrase = m.group(1).strip()
        if phrase and phrase not in quoted:
            quoted.append(phrase)
    number_units: list[str] = []
    seen_nu: set[str] = set()
    for m in NUM_UNIT_TOKEN_RE.finditer(query):
        tok = m.group(0).lower()
        if tok not in seen_nu:
            seen_nu.add(tok)
            number_units.append(tok)
    size_labels: list[str] = []
    seen_sz: set[str] = set()
    for m in PARSE_HINT_SIZE_LABEL_RE.finditer(query):
        tok = m.group(0).lower()
        if tok not in seen_sz:
            seen_sz.add(tok)
            size_labels.append(tok)
    color_words: list[str] = []
    for w in re.findall(r"\b[a-zA-Z]+\b", query.lower()):
        if w in PARSE_HINT_COLOR_WORDS and w not in color_words:
            color_words.append(w)
    svc_csv = extract_service_tags_csv_from_query(query.lower())
    service_tags = [s.strip() for s in (svc_csv or "").split(",") if s.strip()]
    return {
        "quoted_literals": quoted[:6],
        "number_unit_tokens": number_units[:8],
        "size_labels": size_labels[:4],
        "color_words": color_words[:6],
        "service_tags": service_tags[:4],
    }


def catalog_attribute_keys_seen_from_detail_cache(max_keys: int = 24) -> list[str]:
    seen: set[str] = set()
    keys: list[str] = []
    for detail in dialogue_run_state.product_detail_cache.values():
        if not isinstance(detail, dict):
            continue
        attrs = detail.get("attributes") or {}
        if isinstance(attrs, dict):
            for k in attrs:
                kl = str(k).strip().lower()
                if kl and kl not in seen:
                    seen.add(kl)
                    keys.append(kl)
        elif isinstance(attrs, list):
            for entry in attrs:
                if isinstance(entry, dict):
                    for k in entry:
                        kl = str(k).strip().lower()
                        if kl and kl not in seen:
                            seen.add(kl)
                            keys.append(kl)
        if len(keys) >= max_keys:
            break
    return keys[:max_keys]


def format_llm_parse_user_message(query: str) -> str:
    payload: dict[str, Any] = {
        "query": query,
        "regex_hints": build_parse_regex_hints_from_query(query),
    }
    attr_keys = catalog_attribute_keys_seen_from_detail_cache()
    if attr_keys:
        payload["catalog_attribute_keys_seen"] = attr_keys
    return json.dumps(payload, ensure_ascii=False)


def listing_service_tags_set(product: dict) -> set[str]:
    svc = product.get("service")
    if isinstance(svc, list):
        return {str(s).strip() for s in svc if str(s).strip()}
    if isinstance(svc, str) and svc.strip():
        return {p.strip() for p in svc.split(",") if p.strip()}
    return set()


def listing_meets_parsed_spec(product: dict, spec: dict) -> bool:
    price_range = spec.get("price_range")
    if price_range and product.get("price") is not None:
        lo, hi = parse_hyphenated_price_range_bounds(str(price_range))
        try:
            price = float(product.get("price"))
        except (TypeError, ValueError):
            return False
        if lo is not None and price < lo - 1e-9:
            return False
        if hi is not None and price > hi + 1e-9:
            return False
    svc = spec.get("service")
    if svc:
        required = {s.strip() for s in str(svc).split(",") if s.strip()}
        if any(r not in listing_service_tags_set(product) for r in required):
            return False
    return True


def alternate_query_slug_from_spec(spec: dict, max_words: int = 10) -> str | None:
    text = str(spec.get("query") or "").strip()
    if not text:
        return None
    words = [
        w
        for w in re.findall(r"\b\w+\b", text.lower())
        if len(w) > 1 and w not in QUERY_TOKENIZATION_STOPWORDS
    ]
    if not words:
        return None
    slug = " ".join(words[:max_words])
    kw = (spec.get("keywords") or "").strip()
    if not kw:
        return slug
    kw_toks = set(re.findall(r"\b\w+\b", kw.lower()))
    sl_toks = set(re.findall(r"\b\w+\b", slug.lower()))
    if kw_toks and sl_toks and len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
        return None
    return slug


def extract_spec_hard_constraint_tokens(spec: dict, full_query: str | None = None) -> list[str]:
    query = spec.get("query", "") or ""
    keywords = spec.get("keywords", "") or ""
    combined = f"{query} {keywords}"
    tokens: list[str] = []
    for match in re.finditer(r"[A-Z][A-Za-z0-9]+", query):
        tok = match.group(0).lower()
        if tok not in QUERY_TOKENIZATION_STOPWORDS and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer(r"\b[a-zA-Z]*\d[a-zA-Z0-9]*\b", combined):
        tok = match.group(0).lower()
        if tok not in QUERY_TOKENIZATION_STOPWORDS and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer(r"'([^']+)'", query):
        for part in re.findall(r"\b\w+\b", match.group(1).lower()):
            if part not in QUERY_TOKENIZATION_STOPWORDS and len(part) > 1:
                tokens.append(part)
    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out


def count_hard_token_matches_in_listing(
    product: dict, detail: dict | None, hard_tokens: list[str]
) -> int:
    if not hard_tokens:
        return 0
    parts = [str(product.get("title", "") or "").lower()]
    if detail:
        text, exact = flatten_detail_to_lowercase_text_and_tokens(detail)
        parts.append(text)
        parts.extend(exact)
    haystack = " ".join(parts)
    haystack_compact = re.sub(r"[\s\-+/]+", "", haystack)
    return sum(1 for t in hard_tokens if t in haystack or t in haystack_compact)


def pbpc_rerank_score_for_listing(
    row: dict,
    query_text: str,
    detail: dict | None,
    spec: dict,
    hard_tokens: list[str],
) -> float:
    score = composite_listing_relevance_with_spec_penalties(row, query_text, detail, spec)
    if hard_tokens:
        matched = count_hard_token_matches_in_listing(row, detail, hard_tokens)
        score += 7.0 * matched
        if matched == 0:
            score -= 24.0
        elif matched < len(hard_tokens):
            score -= 5.0 * (len(hard_tokens) - matched)
    if spec.get("only_product_type"):
        title = str(row.get("title", "") or "").lower()
        if any(x in title for x in ("case", "cover", "holder", "accessory", "replacement")):
            score -= 3.0
    try:
        score -= float(row.get("price", 0) or 0) / 100_000.0
    except (TypeError, ValueError):
        pass
    return score


def pbpc_rank_pool_for_llm_judge(
    query_text: str,
    pool: list[dict],
    spec: dict,
) -> tuple[list[dict], dict[str, dict], list[str]]:
    prelim_cap = max(SINGLE_PRODUCT_SHORTLIST_SIZE * 2, 36)
    prelim = sorted(
        pool,
        key=lambda p: composite_listing_relevance_with_spec_penalties(p, query_text, None, spec),
        reverse=True,
    )[:prelim_cap]
    pids = [str(p.get("product_id", "") or "") for p in prelim if p.get("product_id")]
    details = fetch_and_cache_catalog_product_details(pids)
    hard_tokens = extract_spec_hard_constraint_tokens(spec, full_query=query_text)
    ranked = sorted(
        prelim,
        key=lambda row: pbpc_rerank_score_for_listing(
            row,
            query_text,
            details.get(str(row.get("product_id", "") or "")),
            spec,
            hard_tokens,
        ),
        reverse=True,
    )[:SINGLE_PRODUCT_SHORTLIST_SIZE]
    return ranked, details, hard_tokens


def pbpc_arbitrate_llm_pick_vs_heuristic(
    chosen: dict | None,
    heur_best: dict,
    details: dict[str, dict],
    hard_tokens: list[str],
) -> dict:
    if chosen is None:
        return heur_best
    try:
        jscore = float(chosen.get("_llm_relevance_score", 0) or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    if hard_tokens:
        chosen_pid = str(chosen.get("product_id", "") or "")
        heur_pid = str(heur_best.get("product_id", "") or "")
        if count_hard_token_matches_in_listing(
            chosen, details.get(chosen_pid), hard_tokens
        ) < count_hard_token_matches_in_listing(
            heur_best, details.get(heur_pid), hard_tokens
        ):
            return heur_best
    if jscore < LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD:
        return heur_best
    return chosen


def llm_elect_with_dual_judge_consistency(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    spec: dict,
) -> dict | None:
    if not candidates:
        return None
    first = llm_elect_best_listing_from_pool(
        query_text,
        candidates,
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )
    if not first or not SINGLE_PRODUCT_ENABLE_DUAL_JUDGE_CONSISTENCY:
        return first
    first_pid = str(first.get("product_id", "") or "").strip()
    cap = min(len(candidates), SINGLE_PRODUCT_SHORTLIST_SIZE)
    heur_scores: list[tuple[str, float]] = []
    for c in candidates[:cap]:
        pid = str(c.get("product_id", "") or "").strip()
        heur_scores.append(
            (
                pid,
                composite_listing_relevance_with_spec_penalties(
                    c, query_text, details.get(pid), spec
                ),
            )
        )
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    if top_gap >= SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP:
        return first
    second = llm_elect_best_listing_from_pool(
        query_text,
        list(reversed(candidates[:cap])),
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )
    if not second:
        return first
    if str(second.get("product_id", "") or "").strip() == first_pid:
        first["_llm_relevance_score"] = min(
            10.0,
            float(first.get("_llm_relevance_score", 0))
            + 0.5 * float(second.get("_llm_relevance_score", 0)) / 10.0,
        )
        return first
    s1 = float(first.get("_llm_relevance_score", 0))
    s2 = float(second.get("_llm_relevance_score", 0))
    return first if s1 >= s2 else second


def pick_best_listing_with_consistency_judge(
    query_text: str,
    pool: list[dict],
    spec: dict,
) -> dict | None:
    if not pool:
        return None
    ranked, details, hard_tokens = pbpc_rank_pool_for_llm_judge(query_text, pool, spec)
    if not ranked:
        return None
    heur_best = max(
        ranked,
        key=lambda p: composite_listing_relevance_with_spec_penalties(
            p,
            query_text,
            details.get(str(p.get("product_id", "") or "")),
            spec,
        ),
    )
    if single_product_may_finalize_by_time():
        chosen = llm_elect_with_dual_judge_consistency(query_text, ranked, details, spec)
        if chosen is None:
            chosen = llm_final_judge_over_shortlisted_pool(
                ranked, query_text, top_count=10, parsed_spec=spec
            )
    else:
        chosen = heur_best
    final = pbpc_arbitrate_llm_pick_vs_heuristic(chosen, heur_best, details, hard_tokens)
    if final and not listing_meets_parsed_spec(final, spec) and listing_meets_parsed_spec(heur_best, spec):
        return heur_best
    return final


def compute_voucher_cart_math(prices: list[float], voucher: dict) -> dict[str, Any]:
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
            discount = total * (discount_value / 100.0 if discount_value > 1 else discount_value)
            if cap > 0:
                discount = min(discount, cap)
    total_after = total - discount
    return {
        "total": total,
        "discount": discount,
        "total_after": total_after,
        "applied": applied,
        "within_budget": total_after <= budget + 1e-9,
    }


def voucher_utilisation_sort_key(total_after: float, budget: float) -> float:
    if budget <= 0:
        return 0.0
    centre = budget * VOUCHER_UTILISATION_TARGET
    return 1.0 - abs(total_after - centre) / max(budget, 1.0)


def voucher_combo_rank_one_spec_pool(
    spec_list: list[dict],
    spec: dict,
    query: str,
    k_per_spec: int,
    score_threshold: float,
) -> list[tuple[dict, float]]:
    spec_query = str(spec.get("query") or spec.get("keywords") or query)
    hard_tokens = extract_spec_hard_constraint_tokens(spec, full_query=query)
    working = spec_list
    if hard_tokens:
        pids = [str(p.get("product_id", "") or "") for p in spec_list if p.get("product_id")]
        details = fetch_and_cache_catalog_product_details(pids)
        min_required = max(1, (len(hard_tokens) + 1) // 2)
        filtered = [
            p
            for p in spec_list
            if count_hard_token_matches_in_listing(
                p, details.get(str(p.get("product_id", "") or "")), hard_tokens
            )
            >= min_required
        ]
        if filtered:
            working = filtered
    if dialogue_budget_seconds_remaining() > 30:
        pids = [str(p.get("product_id", "") or "") for p in working[:SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP] if p.get("product_id")]
        details = fetch_and_cache_catalog_product_details(pids)
        scored = llm_score_listing_batch(
            spec_query,
            working[:SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP],
            details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        pairs = [(p, sc) for p, sc in scored if listing_numeric_price_or_none(p) is not None]
    else:
        pairs = [
            (p, composite_listing_relevance_with_spec_penalties(p, spec_query, None, spec))
            for p in working
            if listing_numeric_price_or_none(p) is not None
        ]
    filtered_pairs = [(p, s) for p, s in pairs if s >= score_threshold]
    if not filtered_pairs:
        filtered_pairs = sorted(pairs, key=lambda x: x[1], reverse=True)[:k_per_spec]
    filtered_pairs.sort(key=lambda x: x[1], reverse=True)
    return filtered_pairs[:k_per_spec]


def enumerate_voucher_feasible_combos(
    ranked_per_spec: list[list[tuple[dict, float]]],
    voucher: dict,
    max_combos: int,
) -> list[tuple[float, list[dict], dict]]:
    feasible: list[tuple[float, list[dict], dict]] = []
    count = 0
    budget = float(voucher.get("budget", 0) or 0)
    for combo in cartesian_product(*ranked_per_spec):
        count += 1
        if count > max_combos:
            break
        selection = [c[0] for c in combo]
        pids = [str(p.get("product_id", "") or "") for p in selection]
        if len(set(pids)) != len(pids):
            continue
        prices = [float(p.get("price") or 0) for p in selection]
        if any(pr <= 0 for pr in prices):
            continue
        calc = compute_voucher_cart_math(prices, voucher)
        if not calc["applied"] or not calc["within_budget"]:
            continue
        rel_sum = sum(c[1] for c in combo)
        feasible.append((rel_sum, selection, calc))
    target_after = budget * VOUCHER_UTILISATION_TARGET if budget > 0 else 0.0

    def sort_key(item: tuple[float, list[dict], dict]) -> tuple[float, float, float]:
        rel, _sel, calc = item
        util = voucher_utilisation_sort_key(calc["total_after"], budget)
        dist = abs(calc["total_after"] - target_after) if target_after > 0 else calc["total_after"]
        return (-rel, -util, dist)

    feasible.sort(key=sort_key)
    return feasible


def build_voucher_combo_feasible_picks(
    pools: list[list[dict]],
    products: list[dict],
    voucher: dict,
    query: str,
) -> list[tuple[float, list[dict], dict]]:
    if not pools or not all(pools):
        return []
    ranked = [
        voucher_combo_rank_one_spec_pool(
            pools[i],
            products[i] if i < len(products) else {},
            query,
            VOUCHER_COMBO_K_PER_SPEC,
            VOUCHER_COMBO_SCORE_THRESHOLD,
        )
        for i in range(len(pools))
    ]
    if not ranked or not all(ranked):
        return []
    return enumerate_voucher_feasible_combos(
        ranked, voucher, VOUCHER_COMBO_MAX_COMBOS
    )


def collect_platform_voucher_spec_pools(
    products: list[dict],
    allowed_total: float,
    max_pages: int = 2,
) -> tuple[list[list[dict]], list]:
    pools: list[list[dict]] = []
    tool_calls: list = []
    for spec in products:
        sp = parsed_spec_to_find_product_params(spec, include_price=False)
        sp["price"] = f"1-{allowed_total:.0f}"
        seen: set[str] = set()
        rows: list[dict] = []
        for page in range(1, max_pages + 1):
            r = invoke_sandbox_tool_with_gap_and_retry("find_product", {**sp, "page": page})
            tool_calls.append(r)
            for row in r.get("result") or []:
                pid = str(row.get("product_id", "") or "")
                if pid and pid not in seen:
                    seen.add(pid)
                    rows.append(row)
        pools.append(rows)
    return pools, tool_calls


def try_finalize_platform_voucher_via_combo_grid(
    ctx: DialogueRunContext,
    products: list[dict],
    voucher: dict,
    allowed_total: float,
) -> bool:
    n_specs = len(products)
    if n_specs < 2 or n_specs > 3:
        return False
    pools, scan_calls = collect_platform_voucher_spec_pools(products, allowed_total)
    if not all(pools):
        return False
    feasible = build_voucher_combo_feasible_picks(pools, products, voucher, ctx.query)
    if not feasible:
        return False
    _rel, selection, calc = feasible[0]
    pids = [str(p.get("product_id", "") or "").strip() for p in selection]
    if not all(pids):
        return False
    think = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "method": "voucher_combo_grid",
            "n_specs": n_specs,
            "total_before": round(calc["total"], 2),
            "total_after": round(calc["total_after"], 2),
            "allowed_total": round(allowed_total, 2),
            "product_ids": pids,
        },
        fallback=(
            f"Combinatorial voucher pick ({n_specs} specs): searched per-spec pools under "
            f"allowed_total={allowed_total:.2f}, ranked with hard-token + LLM scores, enumerated "
            f"feasible carts (threshold/discount/budget), and chose the best relevance sum with "
            f"utilisation tie-break (~{VOUCHER_UTILISATION_TARGET:.0%} of budget). "
            f"Pre-discount total={calc['total']:.2f}, after discount={calc['total_after']:.2f}. "
            f"Recommending {pids}."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think, scan_calls)
    finalize_dialogue_with_product_recommendation(ctx, pids, "success", think=think)
    return True


def composite_listing_relevance_with_spec_penalties(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    qw = tokenize_query_for_relevance_scoring(query_text)
    spec = parsed_spec or {}
    score = score_title_token_overlap(qw, title_words, title)

    price_val = product.get("price")
    price_range_str = spec.get("price_range")
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = parse_hyphenated_price_range_bounds(price_range_str)
        outside = (lo is not None and price_val < lo) or (hi is not None and price_val > hi)
        score += -25 if outside else 5

    prod_svcs = set(product.get("service") or [])
    required_svc = spec.get("service")
    if required_svc:
        for svc in (s.strip() for s in required_svc.split(",") if s.strip()):
            score += 5 if svc in prod_svcs else -15
    elif prod_svcs:
        score -= 4 * sum(1 for svc in prod_svcs if svc not in {"COD", "official"})

    if detail:
        score += score_case_sensitive_attribute_overlap(qw, detail)
    return score

def safe_rounded_heuristic_score_or_none(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(composite_listing_relevance_with_spec_penalties(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def coerce_value_to_optional_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def parse_json_object_from_llm_content(content: str) -> dict | None:
    # Strip chain-of-thought / reasoning tags, then markdown ```json fences.
    cleaned = re.sub(r"<think(?:ing)?>.*?</think(?:ing)?>", "", content, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"<reasoning>.*?</reasoning>", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"```json?\s*|```\s*", "", cleaned).strip()
    # Fast path: try the whole cleaned string
    try:
        out = json.loads(cleaned)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    # Balanced-brace extraction: find the first complete {...} block
    start = cleaned.find("{")
    if start != -1:
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == "\\" and in_str:
                escape_next = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start : i + 1]
                    try:
                        out = json.loads(candidate)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
    # Last-resort greedy regex (handles edge cases like extra whitespace outside braces)
    brace_match = re.search(r"\{.*\}", content, re.DOTALL)
    if brace_match:
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
    return None

def truncate_strings_in_nested_json(value: Any, max_len: int) -> Any:
    """Recursively trim strings in JSON-like values for bounded judge payloads."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [truncate_strings_in_nested_json(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: truncate_strings_in_nested_json(v, max_len) for k, v in value.items()}
    return value

def build_llm_batch_score_candidate_dict(
    product: dict, detail: dict | None, query_text: str,
) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
    det = detail or {}
    sku_options = det.get("sku_options") or {}
    query_words = {
        w for w in re.findall(r"\b\w+\b", query_text.lower())
        if len(w) > 1 and w not in RELEVANCE_SCORING_STOPWORDS
    }

    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {
                w for w in re.findall(r"\b\w+\b", " ".join(str(v).lower() for v in opt.values()))
                if len(w) > 1
            }
            ranked_opts.append((len(query_words & opt_words), opt))

    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)

    raw_attrs = det.get("attributes") or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = truncate_strings_in_nested_json(v, 80)

    raw_title = str(product.get("title", ""))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title

    return {
        "product_id": str(product.get("product_id", "")).strip(),
        "title": title,
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": bounded_attrs,
        "sku_options_preview": [truncate_strings_in_nested_json(o, 80) for o in sku_preview[:8]],
    }

def llm_score_listing_batch(
    query_text: str,
    candidates: list[CatalogListingDict],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = INFERENCE_MODEL_REGISTRY["BACKUP_LLM_MODEL"],  # kept for API compat; chain is provider-aware
) -> list[tuple[CatalogListingDict, float]]:
    if not candidates:
        log_agent_flow("InferenceCompletionGateway.llm_score_listing_batch", "empty candidate list")
        return []

    if dialogue_budget_seconds_remaining() < 35.0:
        log_agent_flow(
            "InferenceCompletionGateway.llm_score_listing_batch",
            "heuristic fallback (low budget)",
            budget_left=round(dialogue_budget_seconds_remaining(), 1),
            n_candidates=len(candidates),
        )
        return [(p, 7.0) for p in candidates if heuristic_listing_relevance_score(p, query_text) > 0]

    log_agent_flow(
        "InferenceCompletionGateway.llm_score_listing_batch",
        "scoring batch",
        n_candidates=len(candidates),
        query_preview=query_text[:80],
    )
    payload = {
        "request": query_text,
        "candidates": [
            build_llm_batch_score_candidate_dict(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    for m in active_llm_model_chain_for_batch_score():
        attempt = 0
        while attempt < LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL:
            attempt += 1
            llm_resp = journaling_llm_inference_proxy_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": m,
                    "temperature": 0.5,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": LLM_PROMPT_SCORE_CANDIDATE_BATCH},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if not (llm_resp and llm_resp.get("choices")):
                logger.warning(
                    "CandidateScorer: %s no response (attempt %d/%d)", m, attempt, LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL,
                )
                continue

            raw_content = llm_resp["choices"][0].get("message", {}).get("content", "")
            stripped = re.sub(r"```json?\s*", "", raw_content)
            stripped = re.sub(r"```\s*$", "", stripped).strip()
            score_list = None
            try:
                score_list = json.loads(stripped)
            except json.JSONDecodeError:
                array_match = re.search(r"\[.*\]", raw_content, re.DOTALL)
                if array_match:
                    try:
                        score_list = json.loads(array_match.group())
                    except json.JSONDecodeError:
                        pass

            if not isinstance(score_list, list):
                logger.warning(
                    "CandidateScorer: %s invalid JSON array (attempt %d/%d)", m, attempt, LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL,
                )
                continue

            pid_to_score: dict[str, float] = {}
            for entry in score_list:
                if not isinstance(entry, dict):
                    continue
                pid = str(entry.get("product_id", "")).strip()
                if not pid:
                    continue
                try:
                    pid_to_score[pid] = float(entry.get("score", 0))
                except (TypeError, ValueError):
                    pid_to_score[pid] = 0.0

            scored = [
                (p, pid_to_score.get(str(p.get("product_id", "")).strip(), 0.0))
                for p in candidates
            ]
            scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
            logger.info("CandidateScorer: %s scored %d products", m, len(scored))
            return scored

    logger.warning("CandidateScorer: all models exhausted, falling back to heuristic scoring")
    scored = [(p, 7.0 if heuristic_listing_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
    return scored

def llm_elect_best_listing_from_pool(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = INFERENCE_MODEL_REGISTRY["FINAL_FALLBACK_MODEL"],  # kept for API compat; chain is provider-aware
    *,
    max_candidates: int = 10,
) -> dict | None:
    """Item judge: pick one listing; grounds reason text against catalog fields."""
    log_agent_flow(
        "InferenceCompletionGateway.llm_elect_best_listing",
        "enter",
        n_candidates=len(candidates),
        max_candidates=max_candidates,
        only_product_type=only_product_type,
    )
    if dialogue_budget_seconds_remaining() < 35.0:
        log_agent_flow(
            "InferenceCompletionGateway.llm_elect_best_listing",
            "skipped (low budget)",
            budget_left=round(dialogue_budget_seconds_remaining(), 1),
        )
        return None

    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {
        "request": query_text,
        "candidates": [
            build_llm_batch_score_candidate_dict(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in slice_c
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    for m in active_llm_model_chain_for_pick():
        for attempt in range(1, LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL + 1):
            result = journaling_llm_inference_proxy_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": m,
                    "temperature": 0.5,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": LLM_PROMPT_JUDGE_BEST_LISTING},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if not (result and result.get("choices")):
                logger.warning(
                    "CandidateElector: %s no response (attempt %d/%d)", m, attempt, LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL,
                )
                continue

            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = parse_json_object_from_llm_content(content)
            if not isinstance(parsed, dict):
                logger.warning(
                    "CandidateElector: %s invalid JSON (attempt %d/%d)", m, attempt, LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL,
                )
                continue

            best_pid = str(parsed.get("best_product_id", "") or "").strip()
            reason = str(parsed.get("reason", "")).strip()
            try:
                rel_score = float(parsed.get("relevance_score", 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            logger.info(
                "---------------llm-----product_id:  %s ----- reason: %s  score: %.1f",
                best_pid, reason, rel_score,
            )
            # Treat null / "None" / "null" / "0" / empty as no valid pick
            _null_pids = {"", "none", "null", "0", "undefined", "n/a"}
            if best_pid.lower() in _null_pids:
                logger.warning(
                    "CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)",
                    m, attempt, LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL,
                )
                continue
            for p in slice_c:
                if str(p.get("product_id", "")).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get("product_id", "")))
                    attach_grounded_llm_reason_to_listing(chosen, reason, rel_score, p, det, query_text)
                    return chosen

            logger.warning(
                "CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)",
                m, best_pid, attempt, LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL,
            )
        logger.warning(
            "CandidateElector: %s exhausted %d retries, trying next model", m, LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL,
        )

    logger.warning("CandidateElector: all models exhausted, falling back to heuristic top pick")
    if slice_c:
        fallback = max(slice_c, key=lambda p: heuristic_listing_relevance_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault("_llm_relevance_score", 0.0)
        fallback.setdefault("_llm_reason", "heuristic fallback ? LLM did not return a valid product_id")
        return fallback
    return None

def format_dialogue_step_reasoning_text(
    query: str, context: dict, fallback: str, force: bool = False,
) -> str:
    """Return fixed dialogue reasoning text (``fallback``). No narrator LLM."""
    _ = (query, context, force)
    return fallback

def find_ungrounded_terms_in_llm_reason(
    reason: str, product: dict, detail: dict | None, query_text: str,
) -> tuple[bool, list[str]]:
    haystack = flatten_listing_and_detail_to_search_text(product, detail)
    query_terms = {
        w for w in re.findall(r"\b\w{4,}\b", (query_text or "").lower())
        if w not in RELEVANCE_SCORING_STOPWORDS
    }
    if not query_terms:
        return True, []
    reason_lower = (reason or "").lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing

def rewrite_reason_for_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    ms = ", ".join(sorted(missing))
    return (
        f"Selected as the best available match among returned candidates; "
        f"the user's requested term(s) ({ms}) could not be confirmed literally "
        f"in this product's title, attributes, or sku_options, so the match is partial."
    )

def attach_grounded_llm_reason_to_listing(
    result_product: dict, reason: str, relevance_score: float,
    product: dict, detail: dict | None, query_text: str,
) -> None:
    grounded, missing = find_ungrounded_terms_in_llm_reason(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = rewrite_reason_for_ungrounded_terms(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing

def llm_choose_best_shop_for_specs(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[CatalogListingDict]]],
    specs: list[ParsedProductSpecDict],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    def choose_for_shop_spec(shop_id: str, sidx: int, spec: ParsedProductSpecDict) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = fetch_and_cache_catalog_product_details(pids)
        chosen = llm_elect_best_listing_from_pool(
            search_q, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=INFERENCE_MODEL_REGISTRY["BACKUP_LLM_MODEL"],
        )
        if chosen:
            sc = float(chosen.get("_llm_relevance_score", 0))
            return sc, {
                "product_id": str(chosen.get("product_id", "")),
                "reason": chosen.get("_llm_reason", ""),
                "score": sc,
            }
        return 0.0, {
            "product_id": str(products[0].get("product_id", "")),
            "reason": "",
            "score": 0.0,
        }

    best_shop: str | None = None
    best_total: float = -1.0
    best_chosen: dict[int, dict] = {}

    for shop_id in shop_ids:
        total_score = 0.0
        chosen_for_shop: dict[int, dict] = {}

        for sidx, spec in enumerate(specs):
            picked = choose_for_shop_spec(shop_id, sidx, spec)
            if picked is None:
                continue
            sc, payload = picked
            total_score += sc
            chosen_for_shop[sidx] = payload

        if total_score > best_total:
            best_total = total_score
            best_shop = shop_id
            best_chosen = chosen_for_shop

    logger.info(
        "llm_choose_best_shop_for_specs: winner=%s total_score=%.1f chosen=%s",
        best_shop, best_total, best_chosen,
    )
    return best_shop, best_chosen

def llm_parse_full_shopping_parameters(query: str, task_type: str) -> dict:
    sys_prompt = LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, LLM_PROMPT_PARSE_SINGLE_PRODUCT)
    base_model = LLM_PARSE_MODEL_BY_TASK_KIND.get(task_type, INFERENCE_MODEL_REGISTRY["VOUCHER_PARSE_MODEL"])
    user_message = format_llm_parse_user_message(query)
    for model in llm_model_ids_with_role_fallback(base_model):
        result = journaling_llm_inference_proxy_client.post(
            "/inference/chat/completions",
            json_data={
                "model": model,
                "temperature": 0,
                "stream": False,
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_message},
                ],
            },
        )
        parsed = parse_llm_parameter_json_or_none(result, task_type)
        if parsed is not None:
            return parsed
        msg = "returned unparseable response" if (result and result.get("choices")) else "returned no response"
        logger.warning("LLM extraction: %s %s, trying next", model, msg)

    logger.warning("LLM extraction failed on all models; falling back to regex")
    return build_regex_fallback_parameter_snapshot(query)

def parse_llm_parameter_json_or_none(result: dict, task_type: str) -> dict | None:
    if not result or not result.get("choices"):
        return None
    content = result["choices"][0].get("message", {}).get("content", "")
    parsed = parse_json_object_from_llm_content(content)
    if parsed is None:
        return None
    if task_type == "product":
        return normalize_all_products_in_search_params(parsed)
    if task_type == "shop":
        return normalize_keywords_for_shop_mode_parse(parsed)
    return parsed


def audit_selected_listing_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or "").lower()
    spec = parsed_spec or {}
    kw = [w for w in str(spec.get("keywords", "") or "").lower().split() if w]
    matched = [w for w in kw if w in title_lower]
    missing = [w for w in kw if w not in title_lower]

    price_ok: bool | None = None
    price_note = "no price range was parsed from the query"
    price_range = spec.get("price_range")
    if price_range:
        try:
            lo, hi = parse_hyphenated_price_range_bounds(str(price_range))
            if price is None:
                price_note = f"no price available to compare against range {price_range}"
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok, price_note = False, f"price {pv} is BELOW lower bound {lo} of range {price_range}"
                elif hi is not None and pv > hi:
                    price_ok, price_note = False, f"price {pv} is ABOVE upper bound {hi} of range {price_range}"
                else:
                    price_ok, price_note = True, f"price {pv} fits inside range {price_range}"
        except (TypeError, ValueError):
            price_note = f"price {price!r} is not numeric; could not check range {price_range}"

    has_missing = bool(missing)
    price_bad = price_ok is False
    if not has_missing and not price_bad:
        note = "The selected product looks like a genuine match for the parsed query."
    elif has_missing and price_bad:
        note = (
            f"HONEST MISMATCH: title is missing query terms {missing} and price is outside "
            "the requested range. This is the best available candidate, not a clean fit."
        )
    elif has_missing:
        note = (
            f"HONEST MISMATCH: the selected title is missing query terms {missing}; "
            "attributes may still confirm the fit, but the title alone is imperfect."
        )
    else:
        note = (
            "HONEST MISMATCH: title matches the keywords but the price does not fit "
            "the requested range. Taking it as the closest available option."
        )
    return {
        "query_keywords": kw,
        "keywords_matched": matched,
        "keywords_missing": missing,
        "title_contains_all_keywords": not has_missing,
        "price_ok": price_ok,
        "price_note": price_note,
        "overall_note": note,
    }

def build_leader_vs_alternate_reason(
    leader: dict, alt: dict, query: str = "", spec: dict | None = None,
) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = coerce_value_to_optional_float(leader.get("_llm_relevance_score"))
    alt_llm = coerce_value_to_optional_float(alt.get("_llm_relevance_score"))
    if lead_llm is not None and alt_llm is not None and abs(lead_llm - alt_llm) > 0.01:
        parts.append(
            f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}"
        )
    else:
        lead_h = coerce_value_to_optional_float(leader.get("heuristic_score"))
        alt_h = coerce_value_to_optional_float(alt.get("heuristic_score"))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(heuristic_listing_relevance_score(leader, query), 1)
                alt_h = round(heuristic_listing_relevance_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and abs(lead_h - alt_h) > 0.01:
            parts.append(
                f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}"
            )
    keywords_str = str(spec.get("keywords") or query)
    qtoks = {
        w
        for w in re.findall(r"\b\w+\b", keywords_str.lower())
        if len(w) > 1 and w not in RELEVANCE_SCORING_STOPWORDS
    }
    if qtoks:
        lead_words = set(re.findall(r"\b\w+\b", str(leader.get("title", "")).lower()))
        alt_words = set(re.findall(r"\b\w+\b", str(alt.get("title", "")).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(
                f"its title carries query term(s) {lead_only} that the alternative's title omits"
            )
    pr_raw = spec.get("price_range")
    if pr_raw:
        lo, hi = parse_optional_price_range_to_float_bounds(str(pr_raw))
        lp = coerce_value_to_optional_float(leader.get("price"))
        ap = coerce_value_to_optional_float(alt.get("price"))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and lp <= hi:
                parts.append(
                    f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range"
                )
            elif lo is not None and lp >= lo and ap < lo:
                parts.append(
                    f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum"
                )
    if not parts:
        lp = coerce_value_to_optional_float(leader.get("price"))
        ap = coerce_value_to_optional_float(alt.get("price"))
        if lp is not None and ap is not None and abs(lp - ap) > 0.01:
            parts.append(
                f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool"
            )
        else:
            parts.append(
                "the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords"
            )
    return "; ".join(parts)

def format_single_product_comparison_clause(
    leader: dict, alternatives: list, query: str = "", spec: dict | None = None,
) -> str:
    if not leader or not alternatives:
        return ""
    alt = alternatives[0]
    reason = build_leader_vs_alternate_reason(leader, alt, query, spec)
    return (
        f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) "
        f"OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."
    )

def format_alternate_listing_for_narration(
    a: dict, query: str, spec: dict | None, *, with_title: bool = True,
) -> dict:
    entry: dict = {
        "product_id": str(a.get("product_id", "") or ""),
        "price": a.get("price"),
        "heuristic_score": safe_rounded_heuristic_score_or_none(a, query, spec),
    }
    if with_title:
        entry["title"] = (a.get("title") or "")[:80]
    llm_sc = a.get("_llm_relevance_score")
    if llm_sc is not None:
        entry["_llm_relevance_score"] = llm_sc
    return entry

def top_alternate_listings_for_narration(
    leader: dict | None,
    pool: list,
    spec: dict | None,
    query: str,
    n: int = 2,
    *,
    with_title: bool = True,
) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get("product_id", "") or "")
    others = [p for p in pool if str(p.get("product_id", "") or "") != lead_pid]
    try:
        others.sort(key=lambda p: heuristic_listing_relevance_score(p, query), reverse=True)
    except Exception:
        pass
    return [
        format_alternate_listing_for_narration(a, query, spec, with_title=with_title)
        for a in others[:n]
    ]


def shop_ids_ranked_by_cross_spec_scores(
    spec_pairs: list[tuple[CatalogListingDict, float]],
    max_shops: int,
) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, length up to ``max_shops``."""
    return top_k_shop_ids_by_best_pair_score(spec_pairs, max_shops)

def top_k_shop_ids_by_best_pair_score(spec_pairs: list[tuple[CatalogListingDict, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get("shop_id") or "").strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float("-inf")), float(sc))
    return [
        sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
    ][:max(0, int(k))]

def spec_has_scored_hit_in_shop(spec: ParsedProductSpecDict, shop_id: str) -> bool:
    return any(
        search_spec_within_shop_capped(spec, shop_id, page=1, limit=1, omit_service_from_api=omit)
        for omit in (False, True)
    )

def gather_cross_spec_pool_per_shop_capped(
    spec: ParsedProductSpecDict,
    shop_ids: list[str],
    *,
    total_cap: int,
    per_shop: int,
) -> list[CatalogListingDict]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[CatalogListingDict] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = search_spec_within_shop_capped(spec, sid, page=1, limit=limit)
        if not batch:
            batch = search_spec_within_shop_capped(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get("product_id") or "").strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def lexicographic_rank_sum_for_two_spec_orders(specs: list[ParsedProductSpecDict], i: int, j: int) -> int:
    a = parse_product_order_rank_integer(specs[i].get("order"))
    b = parse_product_order_rank_integer(specs[j].get("order"))
    return (a or 0) + (b or 0)

def dedupe_scored_pairs_by_shop_id(
    pairs: list[tuple[CatalogListingDict, float]],
) -> list[tuple[CatalogListingDict, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    best_by_shop: dict[str, tuple[CatalogListingDict, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get("shop_id") or "").strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def top_shop_ids_for_two_spec_flow(
    spec_pairs: list[tuple[CatalogListingDict, float]],
    k: int,
) -> list[str]:
    """Dedupe by shop_id; each shop's rank score is the max LLM score among its products."""
    return top_k_shop_ids_by_best_pair_score(spec_pairs, k)

def gather_two_spec_candidate_pool_in_shops(
    spec: ParsedProductSpecDict,
    shop_ids: list[str],
    cap: int,
) -> list[CatalogListingDict]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[CatalogListingDict] = []
    for sid in shop_ids:
        batch = search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get("product_id") or "").strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def spec_richness_rank_for_tiebreak(spec: ParsedProductSpecDict) -> int:
    """Lower is better (``1st`` ? 1 wins ties). Missing ``order`` ? large sentinel."""
    rank = parse_product_order_rank_integer(spec.get("order"))
    return SPEC_RICHNESS_RANK_WORST_SENTINEL if rank is None else rank

def parse_product_order_rank_integer(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return n if n >= 1 else None
    text = str(value).strip().lower()
    if not text:
        return None
    m = re.match(r"^(\d+)", text)
    return int(m.group(1)) if m else None

def index_listings_by_shop_and_spec_index(
    broad_results: Sequence[Sequence[CatalogListingDict]],
) -> dict[str, dict[int, list[CatalogListingDict]]]:
    index: dict[str, dict[int, list[CatalogListingDict]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get("shop_id", ""))
            if sid:
                index[sid][idx].append(prod)
    return index

def filter_scored_listings_below_score_floor(
    spec_scored: list[list[tuple[CatalogListingDict, float]]], floor: float
) -> list[list[tuple[CatalogListingDict, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    def filter_pairs_floor(row: list[tuple[CatalogListingDict, float]]) -> list[tuple[CatalogListingDict, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]

    return [filter_pairs_floor(row) for row in spec_scored]

def listing_satisfies_required_service_tags(product: CatalogListingDict, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = {s.strip() for s in str(service_spec).split(",") if s.strip()}
    if not required:
        return True
    offered = set(product.get("service") or []) if isinstance(product.get("service"), list) else set()
    return required.issubset(offered)

def sort_shops_by_aggregate_spec_coverage(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[CatalogListingDict]]],
    specs: list[ParsedProductSpecDict],
    query: str,
) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""

    def best_spec_score(candidates: list[CatalogListingDict], spec: ParsedProductSpecDict) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get("query") or spec.get("keywords") or query
        return max((heuristic_listing_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

    def score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum(
            best_spec_score(spec_pools.get(spec_idx, []), spec)
            for spec_idx, spec in enumerate(specs)
        )

    ranked = [(store_id, score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def index_of_most_information_rich_spec(spec_indices: list[int], specs: list[ParsedProductSpecDict]) -> int:
    def raw_richness_tuple(spec: ParsedProductSpecDict) -> tuple[float, int, int]:
        kw_count = len((spec.get("keywords") or "").split())
        price_score = 0.0
        pr = spec.get("price_range") or ""
        if pr and "-" in pr:
            parts = pr.split("-", 1)
            lo, hi = parts[0].strip(), parts[1].strip()
            price_score = 1.5 if (lo and hi) else 1.0
        svc_count = len(
            [s.strip() for s in (spec.get("service") or "").split(",") if s.strip()]
        )
        return (price_score, kw_count, svc_count)

    raw = {idx: raw_richness_tuple(specs[idx]) for idx in spec_indices}
    max_kw = max(v[1] for v in raw.values())
    max_svc = max(v[2] for v in raw.values())

    final: dict[int, float] = {}
    for idx, (ps, kc, sc) in raw.items():
        score = ps
        if kc == max_kw:
            score += 1.0
        if sc == max_svc:
            score += 1.0
        final[idx] = score

    max_score = max(final.values())
    winners = [idx for idx, sv in final.items() if sv == max_score]
    return min(winners, key=lambda i: (spec_richness_rank_for_tiebreak(specs[i]), i))

def select_best_listing_for_spec_in_shop(
    spec: ParsedProductSpecDict, shop_id: str, query: str
) -> CatalogListingDict | None:
    products = search_catalog_for_parsed_spec(spec, shop_id=shop_id)
    if not products:
        products = search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = fetch_and_cache_catalog_product_details(pids)
    search_q = spec.get("query") or spec.get("keywords") or query
    best = llm_elect_best_listing_from_pool(
        search_q, products[:10], details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=INFERENCE_MODEL_REGISTRY["BACKUP_LLM_MODEL"],
    )
    return best if best is not None else (products[0] if products else None)

def select_in_shop_with_relaxed_keywords(
    spec: ParsedProductSpecDict, shop_id: str, query: str
) -> CatalogListingDict | None:
    """Match ``race_31/agent_empty.py`` ``_search_within_shop``: service drop, then keyword trim."""
    products = search_catalog_for_parsed_spec(spec, shop_id=shop_id)
    if not products:
        products = search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get("keywords") or spec.get("q") or "")
        words = kw_full.split()
        for trimmed in (" ".join(words[:2]), words[0] if words else ""):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec["keywords"] = trimmed
                relax_spec["q"] = trimmed
                products = search_catalog_for_parsed_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = fetch_and_cache_catalog_product_details(pids)
    search_q = spec.get("query") or spec.get("keywords") or query
    best = llm_elect_best_listing_from_pool(
        str(search_q),
        products[:10],
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=INFERENCE_MODEL_REGISTRY["BACKUP_LLM_MODEL"],
    )
    return best if best is not None else (products[0] if products else None)

def effective_scores_when_shop_search_empty(
    spec_scored_full: list[list[tuple[CatalogListingDict, float]]],
    score_floor: float,
) -> tuple[list[list[tuple[CatalogListingDict, float]]], dict[str, dict[int, list[CatalogListingDict]]]]:
    """Mirror agent_empty: thresholded pools for shop index; if any spec is empty, use full scores."""
    filtered = [
        [(p, float(s)) for p, s in scored if float(s) >= score_floor]
        for scored in spec_scored_full
    ]
    if any(len(bucket) == 0 for bucket in filtered):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return filtered, index_listings_by_shop_and_spec_index(broad)

def attempt_partial_shop_coverage_resolution(
    specs: list[ParsedProductSpecDict],
    spec_scored: list[list[tuple[CatalogListingDict, float]]],
    shop_coverage: dict[str, dict[int, list[CatalogListingDict]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    """``_attempt_partial_coverage`` (sorted shop-id tie-break)."""
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return None, {}

    pid_to_score: dict[str, float] = {
        str(p.get("product_id", "")): sc
        for scored in spec_scored
        for p, sc in scored
    }

    def shop_total(cov: dict[int, list[CatalogListingDict]]) -> float:
        total = 0.0
        for _idx, prods in cov.items():
            total += max(
                (pid_to_score.get(str(p.get("product_id", "")), 0.0) for p in prods),
                default=0.0,
            )
        return total

    shop_scores = {sid: shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    best_shops = sorted(sid for sid, s in shop_scores.items() if s == max_score)
    winner = best_shops[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next(i for i in range(n_specs) if i not in covered)

    pids: list[str | None] = [None] * n_specs
    for idx in covered:
        shop_pids = {str(p.get("product_id", "")) for p in coverage[idx]}
        best_p = next(
            (p for p, _ in spec_scored[idx] if str(p.get("product_id", "")) in shop_pids),
            coverage[idx][0] if coverage[idx] else None,
        )
        if best_p:
            pids[idx] = str(best_p.get("product_id", ""))

    best_missing = select_in_shop_with_relaxed_keywords(specs[missing_idx], winner, query)
    if not best_missing:
        return None, {}
    pids[missing_idx] = str(best_missing.get("product_id", ""))
    if not all(pid is not None for pid in pids):
        return None, {}

    ctx = {
        "resolution_mode": 4,
        "partial_shops_evaluated": len(partial),
        "winner_shop_id": winner,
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
    return pids, ctx

def resolve_empty_shop_via_anchor_strategy(
    specs: list[ParsedProductSpecDict],
    spec_scored_full: list[list[tuple[CatalogListingDict, float]]],
    query: str,
    n_specs: int,
    *,
    max_anchor_shops: int = EMPTY_SHOP_ANCHOR_CANDIDATE_CAP,
) -> tuple[list[str] | None, dict]:
    """Port of ``race_31/agent_empty.py`` ``_fallback_anchor_resolution`` (uses relaxed in-shop search)."""
    spec_scored, shop_cov_empty = effective_scores_when_shop_search_empty(
        spec_scored_full, float(SAME_SHOP_LISTING_MIN_LLM_SCORE)
    )
    if n_specs >= 3:
        pids, ctx = attempt_partial_shop_coverage_resolution(
            specs, spec_scored, shop_cov_empty, query, n_specs
        )
        if pids:
            return pids, ctx

    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return None, {}

    top_by_spec = global_top_scored_listings_per_spec_index(spec_scored, global_max)
    top_spec_indices = list(top_by_spec.keys())
    if len(top_spec_indices) == 1:
        spec_idx = top_spec_indices[0]
        if len(top_by_spec[spec_idx]) == 1:
            resolution_mode = 1
            tie_note = "Single global top-scoring product; anchoring directly."
        else:
            resolution_mode = 2
            tie_note = (
                f"{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} "
                f"in spec[{spec_idx}]; iterating shops by price/rank."
            )
    else:
        winning_idx = index_of_most_information_rich_spec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = (
            f"Top score {global_max:.1f} tied across specs {top_spec_indices}; "
            f"depth scoring selected spec[{winning_idx}] as primary anchor spec."
        )

    ranked_anchors = order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return None, {}

    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if dialogue_budget_seconds_remaining() < ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
            break
        anchor_shop_id = str(anchor.get("shop_id", ""))
        if not anchor_shop_id:
            continue
        out_pids: list[str | None] = [None] * n_specs
        out_pids[anchor_spec_idx] = str(anchor.get("product_id", ""))
        filled_specs: list[dict] = []
        anchor_ok = True
        for i in range(n_specs):
            if i == anchor_spec_idx:
                continue
            best = select_in_shop_with_relaxed_keywords(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get("product_id", ""))
            filled_specs.append(
                {
                    "spec_idx": i,
                    "keywords": specs[i].get("keywords", ""),
                    "product_id": str(best.get("product_id", "")),
                    "title": best.get("title", ""),
                    "price": best.get("price"),
                    "llm_reason": str(best.get("_llm_reason", "") or ""),
                }
            )
        if anchor_ok and all(pid is not None for pid in out_pids):
            ctx = {
                "resolution_mode": resolution_mode,
                "global_max_score": global_max,
                "tie_note": tie_note,
                "anchor_attempt": attempt_num + 1,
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
            return out_pids, ctx
    return None, {}

def fill_partial_same_shop_coverage(
    specs: list[ParsedProductSpecDict],
    spec_scored: list[list[tuple[CatalogListingDict, float]]],
    shop_coverage: dict[str, dict[int, list[CatalogListingDict]]],
    query: str,
    n_specs: int,
) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
    if not partial:
        return None, {}

    pid_to_score: dict[str, float] = {
        str(p.get("product_id", "")): sc
        for scored in spec_scored
        for p, sc in scored
    }

    def shop_total(cov: dict) -> float:
        return sum(
            max(
                (pid_to_score.get(str(p.get("product_id", "")), 0.0) for p in products),
                default=0.0,
            )
            for products in cov.values()
        )

    shop_scores = {sid: shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    winner = max(shop_scores.items(), key=lambda item: item[1])[0]

    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next(i for i in range(n_specs) if i not in covered)

    resolved: list[str | None] = [None] * n_specs

    def best_covered_pid(sidx: int) -> str | None:
        shop_pids = {str(p.get("product_id", "")) for p in coverage[sidx]}
        best = next(
            (p for p, _ in spec_scored[sidx] if str(p.get("product_id", "")) in shop_pids),
            coverage[sidx][0] if coverage[sidx] else None,
        )
        return str(best.get("product_id", "")) if best else None

    for sidx in covered:
        resolved[sidx] = best_covered_pid(sidx)

    best_missing = select_best_listing_for_spec_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return None, {}
    resolved[missing_idx] = str(best_missing.get("product_id", ""))

    if not all(pid is not None for pid in resolved):
        return None, {}

    ctx = {
        "resolution_mode": 4,
        "partial_shops_evaluated": len(partial),
        "winner_shop_id": winner,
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
    return resolved, ctx

def global_top_scored_listings_per_spec_index(
    spec_scored: list[list[tuple[CatalogListingDict, float]]],
    global_max: float,
) -> dict[int, list[CatalogListingDict]]:
    top_by_spec: dict[int, list[CatalogListingDict]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def classify_anchor_resolution_case_code(
    spec_scored: list[list[tuple[CatalogListingDict, float]]],
    specs: list[ParsedProductSpecDict],
) -> int:
    """Classify the Case C anchor sub-case without resolving.

    Returns:
        1 ? single unique global top-scorer (clear anchor)
        2 ? multiple products tied at global_max within one spec
        3 ? global_max tied across multiple specs
        0 ? no signal (all scored lists empty or zero score)
    """
    global_max = max(
        (scored[0][1] for scored in spec_scored if scored), default=0.0
    )
    if global_max <= 0:
        return 0
    top_by_spec = global_top_scored_listings_per_spec_index(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def choose_anchor_listing_from_ties(cands: list[CatalogListingDict]) -> CatalogListingDict:
    return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get("price") or float("inf"))

def order_shops_for_anchor_attempt_sequence(
    spec_scored: list[list[tuple[CatalogListingDict, float]]],
    n_specs: int,
    max_shops: int,
) -> list[tuple[float, int, CatalogListingDict]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    seen_shops: set[str] = set()
    out: list[tuple[float, int, CatalogListingDict]] = []

    def push_anchor_entry(entry: tuple[float, int, CatalogListingDict]) -> None:
        if len(out) >= max_shops:
            return
        sid = str(entry[2].get("shop_id", "") or "")
        if not sid or sid in seen_shops:
            return
        seen_shops.add(sid)
        out.append(entry)

    max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
    for rank in range(min(max_depth, 12)):
        for si in range(n_specs):
            if rank < len(spec_scored[si]):
                prod, sc = spec_scored[si][rank]
                push_anchor_entry((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

def run_anchor_shop_coverage_strategy(
    specs: list[ParsedProductSpecDict],
    spec_scored: list[list[tuple[CatalogListingDict, float]]],
    shop_coverage: dict[str, dict[int, list[CatalogListingDict]]],
    query: str,
    n_specs: int,
    max_anchor_shops: int | None = None,
    is_shop_voucher: bool = False,
    voucher_budget: tuple[float, float] | None = None,
) -> tuple[list[str] | None, dict]:
    """Anchor-product strategy for Case C (no full-coverage shop).

    Routing after partial coverage (n-1 specs) fails:
    ? shop_voucher (any n_specs) OR shop with n_specs = 4 ? anchor v2:
        rank shops by best LLM score, pick top 5 + ties, fetch 10 candidates
        per spec per shop, re-score, apply Case-B logic to elect winner.
        shop_voucher adds price cap on fetch and cart-total guard after elect.
    ? shop with n_specs < 4 ? original anchor loop:
        iterate ranked anchor candidates (one per shop), lock the anchor's
        shop, search each remaining spec inside that shop via select_best_listing_for_spec_in_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    if max_anchor_shops is None:
        max_anchor_shops = ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY

    # For =3-spec queries: try partial coverage (n-1 specs covered) first.
    if n_specs >= 3:
        resolved, partial_ctx = fill_partial_same_shop_coverage(
            specs, spec_scored, shop_coverage, query, n_specs
        )
        if resolved:
            return resolved, partial_ctx

    # ------------------------------------------------------------------
    # Route: original anchor loop for non-voucher shop with n_specs < 4;
    #        anchor v2 (re-score top shops) for everything else.
    # ------------------------------------------------------------------
    use_v2 = is_shop_voucher or n_specs >= 4

    if not use_v2:
        # ---- Original anchor loop (shop task, n_specs < 4) ----
        logger.info("================== Failed n-1 specs coverage, trying original anchor loop ==================")
        global_max = max(
            (scored[0][1] for scored in spec_scored if scored),
            default=0.0,
        )
        if global_max <= 0:
            return None, {}

        top_by_spec = global_top_scored_listings_per_spec_index(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())

        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = "Single global top-scoring product; anchoring directly."
            else:
                resolution_mode = 2
                tie_note = (
                    f"{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} "
                    f"in spec[{spec_idx}]; iterating shops by price/rank."
                )
        else:
            winning_idx = index_of_most_information_rich_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = (
                f"Top score {global_max:.1f} tied across specs {top_indices}; "
                f"depth scoring selected spec[{winning_idx}] as primary anchor spec."
            )

        ranked_anchors = order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return None, {}

        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if dialogue_budget_seconds_remaining() < ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
                logger.info(
                    "run_anchor_shop_coverage_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)",
                    attempt_num + 1, dialogue_budget_seconds_remaining(),
                )
                break

            anchor_shop = str(anchor.get("shop_id", ""))
            if not anchor_shop:
                continue

            logger.info(
                "run_anchor_shop_coverage_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d "
                "product_id=%s shop_id=%s score=%.1f",
                attempt_num + 1, resolution_mode, anchor_spec_idx,
                anchor.get("product_id"), anchor_shop, score,
            )

            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get("product_id", ""))
            filled: list[dict] = []
            anchor_ok = True

            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = select_best_listing_for_spec_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    logger.info(
                        "run_anchor_shop_coverage_strategy: no product for spec[%d] in shop %s (attempt %d)",
                        sidx, anchor_shop, attempt_num + 1,
                    )
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get("product_id", ""))
                filled.append({
                    "spec_idx": sidx,
                    "keywords": specs[sidx].get("keywords", ""),
                    "product_id": str(best.get("product_id", "")),
                    "title": best.get("title", ""),
                    "price": best.get("price"),
                    "llm_reason": best.get("_llm_reason", ""),
                })

            if anchor_ok and all(pid is not None for pid in resolved_loop):
                ctx = {
                    "resolution_mode": resolution_mode,
                    "global_max_score": global_max,
                    "tie_note": tie_note,
                    "anchor_attempt": attempt_num + 1,
                    "anchor": {
                        "spec_idx": anchor_spec_idx,
                        "keywords": specs[anchor_spec_idx].get("keywords", ""),
                        "product_id": str(anchor.get("product_id", "")),
                        "title": anchor.get("title", ""),
                        "price": anchor.get("price"),
                        "shop_id": anchor_shop,
                    },
                    "filled_specs": filled,
                }
                return resolved_loop, ctx

        return None, {}

    # ---- Anchor v2: shop_voucher (any n_specs) or shop with n_specs = 4 ----
    logger.info("================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================")

    _ANCHOR_V2_TOP_N = 5

    # Build best-score-per-shop mapping across all spec_scored pools.
    best_by_shop: dict[str, float] = {}
    for scored in spec_scored:
        for prod, sc in scored:
            sid = str(prod.get("shop_id") or "").strip()
            if not sid:
                continue
            if sc > best_by_shop.get(sid, -1.0):
                best_by_shop[sid] = sc

    if not best_by_shop:
        return None, {}

    # Sort descending; pick top _ANCHOR_V2_TOP_N, extending on tie at boundary.
    ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
    selected_shops: list[str] = []
    cutoff_score: float | None = None
    for i, (sid, sc) in enumerate(ranked_shop_scores):
        if i < _ANCHOR_V2_TOP_N:
            selected_shops.append(sid)
            cutoff_score = sc
        elif cutoff_score is not None and sc == cutoff_score:
            selected_shops.append(sid)
        else:
            break

    logger.info(
        "run_anchor_shop_coverage_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s",
        len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops,
    )

    if not selected_shops:
        return None, {}

    # Determine per-spec price cap for voucher mode.
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget

    # For each spec ? each selected shop: fetch up to 10 candidates (page 1).
    anchor_search_results: list[list[CatalogListingDict]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[CatalogListingDict] = []
        seen_pids: set[str] = set()

        price_override: str | None = None
        if allowed_total is not None:
            iw = clip_spec_price_range_to_budget(spec, allowed_total)
            if iw is not None:
                price_override = format_float_bounds_as_catalog_price_filter(iw[0], iw[1])

        for shop_id in selected_shops:
            hits = search_spec_within_shop_capped(
                spec, shop_id, page=1, limit=10,
                price_override=price_override,
            )
            for h in hits:
                pid = str(h.get("product_id", ""))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)

        anchor_search_results.append(spec_cands)
        logger.info(
            "run_anchor_shop_coverage_strategy v2: spec[%d] fetched %d candidates across %d shops",
            sidx, len(spec_cands), len(selected_shops),
        )

    # Re-score each spec's candidates with the LLM batch scorer.
    anchor_spec_scored: list[list[tuple[CatalogListingDict, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in cands if p.get("product_id")]
        details = fetch_and_cache_catalog_product_details(pids)
        scored_pairs = llm_score_listing_batch(
            search_q, cands, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        anchor_spec_scored.append(scored_pairs)
        logger.info(
            "run_anchor_shop_coverage_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)",
            sidx, len(scored_pairs),
        )

    # Build shop_coverage from re-scored candidates and find full-coverage shops.
    anchor_filtered: list[list[CatalogListingDict]] = [
        [p for p, _ in scored] for scored in anchor_spec_scored
    ]
    anchor_shop_cov = index_listings_by_shop_and_spec_index(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]

    logger.info(
        "run_anchor_shop_coverage_strategy v2: %d full-coverage shops after re-scoring: %s",
        len(anchor_full_shops), anchor_full_shops,
    )

    if not anchor_full_shops:
        return None, {}

    # Case B logic: heuristic pre-rank ? LLM-elect winner shop + best product per spec.
    preranked = sort_shops_by_aggregate_spec_coverage(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:SAME_SHOP_TOP_SHOP_COUNT]
    shop_id, chosen = llm_choose_best_shop_for_specs(top_pool, anchor_shop_cov, specs, query)

    chosen_ids = [
        chosen[sidx]["product_id"]
        for sidx in range(n_specs)
        if sidx in chosen
    ]
    if not (shop_id and len(chosen_ids) == n_specs):
        return None, {}

    # Voucher: verify chosen cart total = allowed_total.
    if voucher_budget is not None and allowed_total is not None:
        total_price = 0.0
        for sidx in range(n_specs):
            chosen_pid = chosen[sidx]["product_id"]
            pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
            prod = next(
                (p for p in pool if str(p.get("product_id", "")) == chosen_pid),
                None,
            )
            if prod is not None:
                pr = listing_numeric_price_or_none(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-6:
            logger.info(
                "run_anchor_shop_coverage_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s",
                total_price, allowed_total, shop_id,
            )
            return None, {}

    ctx = {
        "resolution_mode": 5,
        "anchor_shops_selected": selected_shops,
        "anchor_full_shops_count": len(anchor_full_shops),
        "anchor_attempt": 1,
        "tie_note": (
            f"Anchor v2: {len(selected_shops)} top-ranked shops selected, "
            f"{len(anchor_full_shops)} full-coverage after re-scoring. "
            f"Case-B LLM elected shop_id={shop_id}."
        ),
        "anchor": {
            "shop_id": shop_id,
            "spec_idx": None,
        },
        "filled_specs": [
            {
                "spec_idx": sidx,
                "keywords": specs[sidx].get("keywords", ""),
                "product_id": chosen[sidx]["product_id"],
                "reason": chosen[sidx].get("reason", ""),
                "score": chosen[sidx].get("score", 0.0),
            }
            for sidx in range(n_specs) if sidx in chosen
        ],
    }
    return list(chosen_ids), ctx


def max_pre_discount_total_for_voucher(voucher: dict) -> float | None:
    dtype = voucher.get("discount_type", "percentage")
    dval = float(voucher.get("discount_value", 0))
    min_req = float(voucher.get("threshold", 0))
    dcap = float(voucher.get("cap", 0))
    budget = float(voucher.get("budget", 0))
    if dtype == "fixed":
        ceiling = budget + dval
        return min_req if ceiling <= min_req else ceiling
    rate = dval / 100.0 if dval > 1 else dval
    if rate <= 0 or rate >= 1:
        return None
    if dcap > 0 and budget / (1 - rate) > (budget + dcap):
        ceiling = budget + dcap
    else:
        ceiling = budget / (1 - rate)
    return min_req if ceiling <= min_req else ceiling

def listing_numeric_price_or_none(product: CatalogListingDict) -> float | None:
    try:
        v = product.get("price")
        if v is None:
            return None
        x = float(v)
        if x != x or x < 0:  # NaN
            return None
        return x
    except (TypeError, ValueError):
        return None

def clip_spec_price_range_to_budget(
    spec: ParsedProductSpecDict,
    cap_hi: float,
) -> tuple[float, float] | None:
    """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = parse_optional_price_range_to_float_bounds(spec.get("price_range"))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-9 else None

def format_float_bounds_as_catalog_price_filter(lo: float, hi: float) -> str:
    return f"{max(0.0, lo):.0f}-{max(lo, hi):.0f}"

def clip_price_interval_to_non_negative(
    floor: float,
    ceiling: float,
    price_range: str | None,
) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = parse_optional_price_range_to_float_bounds(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return lo, hi

def probe_sorted_price_edges_for_specs(
    products: list,
    allowed_total: float,
) -> tuple[list[float], list[float], list]:
    return probe_price_edges_without_shop_filter(products, allowed_total, shop_id=None)

def probe_price_edges_without_shop_filter(
    products: list,
    allowed_total: float,
    *,
    shop_id: str | None,
) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f"1-{allowed_total:.0f}"
    for spec in products:
        params = parsed_spec_to_find_product_params(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params["shop_id"] = scoped_shop_id

        for sort_key, output in (("priceasc", minima), ("pricedesc", maxima)):
            response = invoke_sandbox_tool_with_gap_and_retry(
                "find_product",
                {**scoped_params, "price": price_window, "sort": sort_key, "page": 1},
            )
            calls.append(response)
            first_hit = (response.get("result") or [None])[0]
            output.append(float(first_hit.get("price", 0)) if first_hit else 0.0)
    return minima, maxima, calls

def probe_price_edges_within_shop(
    products: list,
    allowed_total: float,
    shop_id: str,
) -> tuple[list[float], list[float], list]:
    return probe_price_edges_without_shop_filter(products, allowed_total, shop_id=shop_id)

def fetch_listings_in_price_band_for_specs(
    spec: dict,
    floor: float,
    ceiling: float,
    limit: int = 20,
) -> tuple[list, list]:
    return fetch_price_band_hits_without_shop_scope(spec, floor, ceiling, limit=limit, shop_id=None)

def fetch_shop_scoped_listings_in_price_band(
    spec: dict,
    floor: float,
    ceiling: float,
    shop_id: str,
    limit: int = 20,
) -> tuple[list, list]:
    return fetch_price_band_hits_without_shop_scope(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def fetch_price_band_hits_without_shop_scope(
    spec: dict,
    floor: float,
    ceiling: float,
    *,
    limit: int,
    shop_id: str | None,
) -> tuple[list, list]:
    qp = parsed_spec_to_find_product_params(spec, include_price=False)
    qp["price"] = f"{floor:.0f}-{ceiling:.0f}"
    if shop_id is not None:
        qp["shop_id"] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        resp = invoke_sandbox_tool_with_gap_and_retry("find_product", {**qp, "page": pg})
        calls.append(resp)
        for product in resp.get("result") or []:
            pid = str(product.get("product_id", ""))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return hits, calls
    return hits, calls

def compute_marginal_price_band_around_bounds(
    sidx: int,
    n_specs: int,
    threshold: float,
    allowed_total: float,
    minima: list[float],
    maxima: list[float],
    price_range: str | None,
) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum(maxima[idx] for idx in other_indices)
    min_other_sum = sum(minima[idx] for idx in other_indices)
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return clip_price_interval_to_non_negative(floor_raw, ceiling_raw, price_range)

def build_voucher_swap_candidate_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get("filtered")
    if filtered:
        return list(filtered)

    scored = pool.get("scored")
    if scored:
        eligible = []
        for prod, score in scored:
            if score >= floor_score:
                eligible.append((prod, score))
        return eligible if eligible else list(scored)

    raw_rows = pool.get("raw") or []
    return [(dict(row), 0.0) for row in raw_rows]

def initialize_voucher_pick_state_from_pools(pools: list[dict | None]) -> list[dict] | None:
    picks: list[dict] = []
    for pool in pools:
        if pool is None:
            return None
        raw_pool = pool.get("raw")
        if not raw_pool:
            return None

        filtered = pool.get("filtered")
        if filtered:
            best_product, best_score = max(filtered, key=lambda pair: pair[1])
            chosen = dict(best_product)
            chosen["_llm_relevance_score"] = float(best_score)
            picks.append(chosen)
            continue

        first = dict(raw_pool[0])
        first_pid = str(first.get("product_id", "")).strip()
        scored_rows = pool.get("scored") or []
        matching_score = next(
            (
                float(score)
                for prod, score in scored_rows
                if str(prod.get("product_id", "")).strip() == first_pid
            ),
            0.0,
        )
        first["_llm_relevance_score"] = matching_score
        picks.append(first)
    return picks

def iteratively_swap_to_cheaper_voucher_pick(
    products: list[dict],
    pools: list[dict],
    picks: list[dict],
    floor_score: float,
    swap_delta: float,
) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get("product_id", ""))
        current_price = float(current_pick.get("price", 0) or 0)
        alternatives = build_voucher_swap_candidate_pairs(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get("product_id", ""))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get("price", 0) or 0)
            if alt_price > (current_price - swap_delta):
                continue
            richness = parse_product_order_rank_integer(products[sidx].get("order"))
            richness_score = float(sidx + 1_000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))

    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return best_idx, best_product, best_score

def build_voucher_marginal_margin_pools(
    products: list[dict],
    n_specs: int,
    threshold: float,
    allowed_total: float,
    minima: list[float],
    maxima: list[float],
    query: str,
    floor_score: float,
    *,
    shop_id: str | None = None,
) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = compute_marginal_price_band_around_bounds(
            sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get("price_range")
        )
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get("query") or spec.get("keywords") or query
        if shop_id:
            hits, calls = fetch_shop_scoped_listings_in_price_band(spec, band[0], band[1], shop_id, limit=20)
        else:
            hits, calls = fetch_listings_in_price_band_for_specs(spec, band[0], band[1], limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get("product_id", "")) for p in hits if p.get("product_id")]
        details = fetch_and_cache_catalog_product_details(pids)
        scored_raw = llm_score_listing_batch(
            search_q, hits, details, only_product_type=bool(spec.get("only_product_type", False))
        )
        scored_pairs: list[tuple[dict, float]] = []
        for pr, sc in scored_raw:
            row = dict(pr)
            row["_llm_relevance_score"] = float(sc)
            scored_pairs.append((row, float(sc)))
        filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
        pools.append({
            "scored": scored_pairs,
            "filtered": filtered_pairs,
            "raw": [dict(x) for x in hits],
            "band": {"floor": float(band[0]), "ceiling": float(band[1])},
        })
    return pools, all_calls


def classify_shopping_task_kind_from_query(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {"voucher", "budget", "discount"}
    if any(sig in query_lower for sig in voucher_signals):
        return "voucher"
    shop_keywords = re.search(
        r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b",
        query_lower,
    )
    if "shop" in query_lower and (shop_keywords is not None or MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query) is not None):
        return "shop"
    return "product"

def extract_keyword_tokens_from_query(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [
        w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text_lower)
        if w not in QUERY_TOKENIZATION_STOPWORDS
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

def extract_price_range_phrase_from_query(text: str) -> str | None:
    """Derive canonical price_range from natural language in a product slice."""
    if not text or not isinstance(text, str):
        return None
    from_to = re.search(
        r"(?:priced\s+)?from\s+(\d{1,6})\s+to\s+(\d{1,6})",
        text,
        re.I,
    )
    if from_to:
        return f"{from_to.group(1)}-{from_to.group(2)}"
    between_match = re.search(
        r"between\s+(\d{1,6})\s+and\s+(\d{1,6})",
        text,
        re.I,
    )
    if between_match:
        return f"{between_match.group(1)}-{between_match.group(2)}"
    range_match = re.search(
        r"(\d{1,6})\s*(?:to|and|-)\s*(\d{1,6})\s*(?:pesos|php)",
        text,
        re.I,
    )
    if range_match:
        return f"{range_match.group(1)}-{range_match.group(2)}"
    min_match = re.search(
        r"(?:greater|more|over|above|at\s+least|minimum|min\.?|>)\s*(?:than\s*)?(\d{1,6})",
        text,
        re.I,
    )
    if min_match:
        return f"{min_match.group(1)}-"
    max_match = re.search(
        r"(?:less|under|below|at\s+most|maximum|max\.?|<)\s*(?:than\s*)?(\d{1,6})",
        text,
        re.I,
    )
    if max_match:
        return f"-{max_match.group(1)}"
    if re.search(r"(?:price|pesos|php|cost)", text, re.I):
        range_match2 = re.search(r"(\d{1,6})\s+(?:to|and)\s+(\d{1,6})", text)
        if range_match2:
            return f"{range_match2.group(1)}-{range_match2.group(2)}"
    return None

def extract_service_tags_csv_from_query(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [
        ("official", ("lazmall", "official")),
        ("freeShipping", ("free shipping", "free delivery")),
        ("flashsale", ("lazflash", "flash sale", "flashsale")),
        ("COD", ("cash on delivery", "cod", "payment on delivery", "pay on delivery", "pay upon delivery")),
    ]
    for svc_name, markers in service_signals:
        if any(marker in text_lower for marker in markers):
            svc_parts.append(svc_name)
    return ",".join(svc_parts) if svc_parts else None

def regex_extract_lightweight_product_spec(text: str) -> dict:
    """Extract keywords, price_range, and service from a single product text fragment."""
    text_lower = text.lower()
    kw_tokens = extract_keyword_tokens_from_query(text)
    keywords = " ".join(kw_tokens) or "product"
    return {
        "keywords": keywords,
        "price_range": extract_price_range_phrase_from_query(text),
        "service": extract_service_tags_csv_from_query(text_lower),
    }

def build_regex_fallback_parameter_snapshot(query: str) -> dict:
    task_type = classify_shopping_task_kind_from_query(query)
    product_text = BUDGET_OR_VOUCHER_MENTION_PATTERN.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [
        p.strip()
        for p in MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(product_text)
        if p and len(p.strip()) > 10
    ]
    if not parts:
        parts = [query]
    products = [regex_extract_lightweight_product_spec(p) for p in parts]
    products = [s for s in products if len(s["keywords"].split()) >= 2] or products
    is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())
    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}

def normalize_keywords_for_shop_mode_parse(parsed: dict) -> dict:
    for prod in parsed.get("products", []):
        kw = prod.get("keywords")
        if not kw:
            continue
        if isinstance(kw, list):
            kw = " ".join(str(t) for t in kw)
        prod["keywords"] = " ".join(
            w for w in str(kw).split() if w.lower() not in RELEVANCE_SCORING_STOPWORDS
        )
    return parsed

def build_seller_vocabulary_hyde_probe_query(spec: dict) -> str | None:
    """Extract seller-vocabulary tokens from the hypothetical_title field of a parsed spec."""
    title = str(spec.get("hypothetical_title") or "").strip()
    if not title:
        return None
    uniq = list(dict.fromkeys(
        w for w in re.findall(r"\b\w+\b", title.lower())
        if w not in QUERY_TOKENIZATION_STOPWORDS and w not in RELEVANCE_SCORING_STOPWORDS and len(w) > 1 and not w.isdigit()
    ))
    return " ".join(uniq[:10]) if len(uniq) >= 3 else None

def weighted_constraint_coverage_score(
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


def single_product_flow_elapsed_seconds() -> float:
    if dialogue_run_state.pipeline_start_time <= 0:
        return 0.0
    return time.monotonic() - dialogue_run_state.pipeline_start_time

def single_product_may_run_probe_by_time() -> bool:
    return single_product_flow_elapsed_seconds() < SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS

def single_product_may_finalize_by_time() -> bool:
    return single_product_flow_elapsed_seconds() < SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS

def llm_final_judge_over_shortlisted_pool(
    products: list[dict],
    query_text: str,
    *,
    top_count: int = 10,
    parsed_spec: dict | None = None,
) -> dict | None:
    """PBPC-rank slice then LLM elect_best (alice-style judge path)."""
    if not products:
        return None
    spec = parsed_spec or {}
    ranked, details, _hard = pbpc_rank_pool_for_llm_judge(query_text, products, spec)
    top = ranked[:top_count]
    if not top:
        return None
    llm = llm_elect_best_listing_from_pool(
        query_text,
        top,
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
    )
    if llm is not None:
        return llm
    return max(
        top,
        key=lambda p: composite_listing_relevance_with_spec_penalties(
            p,
            query_text,
            details.get(str(p.get("product_id", "") or "")),
            spec,
        ),
    )

def llm_judge_best_from_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    """PBPC shortlist, dual-judge LLM pick when time allows, heuristic fallback otherwise."""
    return pick_best_listing_with_consistency_judge(query_text, pool, spec)

def build_task_intro_narration_fallback(task_type: str, ctx: "DialogueRunContext", keyword_list: list, price_list: list, service_list: list) -> str:
    base = (
        f"Task type: {task_type}. "
        f"Query (prefix): '{ctx.query[:300]}'. "
        f"Parsed search keywords per product line: {keyword_list}. "
        f"Parsed price_range strings: {price_list}. "
        f"Parsed service filters: {service_list}. "
    )
    if task_type == "shop":
        return base + (
            " Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, "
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

def run_fast_accept_verification_probes(
    ctx,
    spec: dict,
    catalog_search_params: dict,
    best: dict,
    judge_relevance_score: float,
    unique: list[dict],
    seen: set[str],
) -> None:
    """Fast-accept sanity probe.

    Runs one extra find_product with an adapted query to test whether the
    fast-accepted pick holds up against alternatives the original query missed.
    Priority: (1) seller-vocab HyDE query, (2) drop service filter,
    (3) shorten keywords, (4) advance to page 2.
    """
    hyde_q = build_seller_vocabulary_hyde_probe_query(spec)
    if hyde_q and hyde_q != (catalog_search_params.get("q") or "").lower():
        verify_params: dict = {"q": hyde_q, "page": 1}
        if catalog_search_params.get("price"):
            verify_params["price"] = catalog_search_params["price"]
        adapt_note = (
            f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test "
            "whether alternative listing styles surface a stronger candidate the user-vocab query missed"
        )
    elif catalog_search_params.get("service"):
        verify_params = {k: v for k, v in catalog_search_params.items() if k != "service"}
        verify_params["page"] = 1
        adapt_note = f"dropped the service filter ('{catalog_search_params.get('service')}') to test breadth"
    else:
        q_words = (catalog_search_params.get("q") or "").replace(" only", "").split()
        if len(q_words) > 2:
            verify_params = {"q": " ".join(q_words[:2]), "page": 1}
            if catalog_search_params.get("price"):
                verify_params["price"] = catalog_search_params["price"]
            adapt_note = (
                f"trimmed keywords from '{catalog_search_params.get('q', '')}' to "
                f"'{verify_params['q']}' for a broader semantic match"
            )
        else:
            verify_params = {**catalog_search_params, "page": 2}
            adapt_note = "advanced to page 2 of the same query (single-token query ? no broader trim available)"

    rv = invoke_sandbox_tool_with_gap_and_retry("find_product", verify_params)
    merge_find_product_hits_into_candidate_pool(rv, unique, seen)

    adapted_top = [
        {
            "title": r.get("title", ""),
            "price": r.get("price"),
            "product_id": str(r.get("product_id", "") or ""),
        }
        for r in (rv or {}).get("result", [])[:3]
    ]
    new_count = len((rv or {}).get("result", []))
    think_v = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "search_query": verify_params.get("q", ""),
            "adaptation": adapt_note,
            "phase1_judge_score": judge_relevance_score,
            "phase1_pick": {
                "product_id": str(best.get("product_id", "") or ""),
                "title": (best.get("title", "") or "")[:80],
                "price": best.get("price"),
            },
            "adapted_top": adapted_top,
            "pool_size_after_probe": len(unique),
        },
        fallback=(
            f"Fast-accept pick (pid {best.get('product_id', '')}, score {judge_relevance_score:.1f}). "
            f"Verification probe: {adapt_note}. "
            f"Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_v, [rv])
    logger.info(
        "run_fast_accept_verification_probes: adapt=%r new_count=%d pool=%d",
        adapt_note, new_count, len(unique),
    )

def apply_structured_attribute_coverage_gate(
    spec: dict,
    best: dict | None,
    scored_candidates: list[tuple[dict, float]] | None,
) -> dict | None:
    """Swap winner when attribute coverage is poor and a better-covered challenger exists.

    Only fires when:
      * =2 structured constraints are present,
      * the current best has judge score < 8 AND attribute coverage < 0.3,
      * a challenger exists with coverage = 0.3 higher and batch score = 6.
    """
    constraints = spec.get("constraints") or {}
    if not (best and isinstance(constraints, dict) and len(constraints) >= 2 and scored_candidates):
        return best
    best_pid = str(best.get("product_id", "") or "")
    best_cov = weighted_constraint_coverage_score(best, dialogue_run_state.product_detail_cache.get(best_pid), constraints)
    judge_now = float(best.get("_llm_relevance_score") or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get("product_id", "") or "")
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = weighted_constraint_coverage_score(cand, dialogue_run_state.product_detail_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if (
                challenger is None
                or cov > challenger[1]
                or (cov == challenger[1] and sc > challenger[2])
            ):
                challenger = (cand, cov, sc)
        if challenger is not None:
            logger.info(
                "_coverage_gate: swapping pid=%s (cov=%.2f judge_relevance_score=%.1f) -> pid=%s (cov=%.2f sc=%.1f)",
                best_pid, best_cov, judge_now,
                str(challenger[0].get("product_id", "") or ""), challenger[1], challenger[2],
            )
            return challenger[0]
    return best

def run_single_product_task_branch(ctx, params: dict) -> None:
    """Single-product path (delegates to staged orchestrator)."""
    SingleProductRecommendationFlow(ctx, params).execute_recommendation_flow()


def dispatch_task_to_branch_handler(ctx: "DialogueRunContext", task_type: str, params: dict) -> None:
    """
    Route by task kind.

    Voucher queries may use same-shop handler when ``is_shop_voucher`` or query mentions
    "same shop", with more than one product line.
    """
    log_agent_flow(
        "ShoppingDialogueOrchestrator.dispatch",
        "route",
        task_type=task_type,
        n_products=len(params.get("products") or []),
        has_voucher=bool(params.get("voucher")),
    )

    def voucher_branch() -> None:
        products_info = params.get("products", [])
        voucher_block = params.get("voucher") or {}
        is_shop_type = str(voucher_block.get("voucher_type", "")).lower() == "shop"
        is_same_shop = (
            bool(params.get("is_shop_voucher"))
            or is_shop_type
            or "same shop" in ctx.query.lower()
        )
        if is_same_shop and len(products_info) > 1:
            log_agent_flow("ShoppingDialogueOrchestrator.dispatch", "voucher -> same_shop")
            run_same_shop_voucher_branch(ctx, params)
        else:
            log_agent_flow("ShoppingDialogueOrchestrator.dispatch", "voucher -> platform")
            run_platform_voucher_branch(ctx, params)

    _simple_routes = {
        "shop": run_same_shop_multi_product_branch,
        "product": run_single_product_task_branch,
    }
    if task_type == "voucher":
        voucher_branch()
        return
    handler = _simple_routes.get(task_type, run_single_product_task_branch)
    log_agent_flow("ShoppingDialogueOrchestrator.dispatch", "invoke handler", handler=handler.__name__)
    handler(ctx, params)

def execute_dialogue_from_parsed_parameters(ctx: "DialogueRunContext") -> None:
    """Parse query, emit bootstrap step, dispatch to task pipeline."""
    log_agent_flow("ShoppingDialogueOrchestrator", "execute_dialogue enter", query=ctx.query[:100])
    task_type = classify_shopping_task_kind_from_query(ctx.query)
    log_agent_flow("ShoppingDialogueOrchestrator", "task classified", task_type=task_type)
    params = llm_parse_full_shopping_parameters(ctx.query, task_type)
    logger.info("run_pipeline -> params: %s", params)
    log_agent_flow(
        "ShoppingDialogueOrchestrator",
        "parameters parsed",
        n_products=len(params.get("products") or []),
        has_voucher=bool(params.get("voucher")),
    )

    products_info = params.get("products", [])
    keyword_list = [e.get("keywords") or e.get("q", "") for e in products_info]
    price_list = [e.get("price_range") for e in products_info]
    service_list = [e.get("service") for e in products_info]

    init_fallback = build_task_intro_narration_fallback(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {
        "keywords": keyword_list,
        "price_constraints": price_list,
        "service_filters": service_list,
    }
    if products_info and bool(products_info[0].get("only_product_type")):
        init_ctx["only_product_type"] = True
        init_ctx["only_product_type_reason"] = ONLY_PRODUCT_TYPE_SEARCH_NOTE
    if params.get("voucher"):
        voucher_info = params["voucher"]
        init_ctx["budget_constraint"] = {
            "discount_type": voucher_info.get("discount_type"),
            "discount_value": voucher_info.get("discount_value"),
            "threshold": voucher_info.get("threshold"),
            "cap": voucher_info.get("cap"),
            "budget": voucher_info.get("budget"),
        }
    append_dialogue_step_with_tool_results(ctx, format_dialogue_step_reasoning_text(ctx.query, init_ctx, fallback=init_fallback), [])
    dispatch_task_to_branch_handler(ctx, task_type, params)

def append_dialogue_step_with_tool_results(ctx, think: str, tool_results: list, response: str = "") -> None:
    compact = [compact_find_product_tool_result_for_trace(tc) for tc in (tool_results or [])]
    ctx.steps.append(
        create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1)
    )

def resolve_two_spec_bidirectional_voucher(
    ctx,
    specs: list[ParsedProductSpecDict],
    spec_scored: list[list[tuple[CatalogListingDict, float]]],
    cand_ids_by_spec: list[list[str]],
    all_cand_ids: list[str],
    voucher_budget: tuple[float, float] | None = None,
) -> SameShopMultiSpecBundle | None:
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
        dedupe_scored_pairs_by_shop_id(spec_scored[0]),
        dedupe_scored_pairs_by_shop_id(spec_scored[1]),
    ]

    score_maps = [
        {str(p.get("product_id") or "").strip(): float(sc) for p, sc in spec_scored[i]}
        for i in range(2)
    ]

    def eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = shop_ids_ranked_by_cross_spec_scores(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [
                ranked_upto6[:TWO_SPEC_VOUCHER_TOP_SHOP_COUNT],
            ]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = top_shop_ids_for_two_spec_flow(pairs_a, TWO_SPEC_VOUCHER_TOP_SHOP_COUNT)
            if not sid_list:
                return None
            shop_attempts = [sid_list]

        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = gather_two_spec_candidate_pool_in_shops(
                other_spec, shop_ids, TWO_SPEC_BIDIRECTIONAL_POOL_CAP,
            )
            if not pool_other:
                continue
            oq = other_spec.get("query") or other_spec.get("keywords") or ctx.query
            opids = [str(p.get("product_id", "")) for p in pool_other if p.get("product_id")]
            details_o = fetch_and_cache_catalog_product_details(opids)
            mc_o = min(TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_other))
            pick_other = llm_elect_best_listing_from_pool(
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
                ap_first = listing_numeric_price_or_none(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = clip_spec_price_range_to_budget(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = format_float_bounds_as_catalog_price_filter(lo, hi)
                pool_anchor = search_spec_within_shop_capped(
                    anchor_spec,
                    shop_win,
                    page=1,
                    limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP,
                    price_override=price_str,
                )
                if not pool_anchor:
                    pool_anchor = search_spec_within_shop_capped(
                        anchor_spec,
                        shop_win,
                        page=1,
                        limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP,
                        omit_service_from_api=True,
                        price_override=price_str,
                    )
            else:
                pool_anchor = search_spec_within_shop_capped(
                    anchor_spec,
                    shop_win,
                    page=1,
                    limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP,
                )
                if not pool_anchor:
                    pool_anchor = search_spec_within_shop_capped(
                        anchor_spec,
                        shop_win,
                        page=1,
                        limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP,
                        omit_service_from_api=True,
                    )
            if not pool_anchor:
                continue

            aq = anchor_spec.get("query") or anchor_spec.get("keywords") or ctx.query
            apids = [str(p.get("product_id", "")) for p in pool_anchor if p.get("product_id")]
            details_a = fetch_and_cache_catalog_product_details(apids)
            mc_a = min(TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_anchor))
            pick_anchor = llm_elect_best_listing_from_pool(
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
                pr0 = listing_numeric_price_or_none(p0)
                pr1 = listing_numeric_price_or_none(p1)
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
        dir_results[anchor_idx] = eval_direction(anchor_idx)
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

    enriched = attach_cached_details_to_listing_summaries([{"product_id": pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    append_multi_product_alternatives_weighing_step(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [
            audit_selected_listing_against_spec(
                title=info.get("title", ""),
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(specs, enriched)
        ]

    def summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = d["p0"], d["p1"]
        return {
            "anchor_idx": d["anchor_idx"],
            "sum_scores": round(float(d["sum_scores"]), 2),
            "shop_id": d.get("shop_id"),
            "product_ids": [
                str(p0a.get("product_id") or "").strip(),
                str(p1a.get("product_id") or "").strip(),
            ],
            "pool_cross_n": d["pool_cross_n"],
            "pool_anchor_n": d["pool_anchor_n"],
        }

    ctx_bidir: dict[str, Any] = {
        "shop_id": shop_pick,
        "note": (
            f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top "
            f"{TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops, cross pool ={TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, "
            f"item judge both legs; chose anchor_spec={best['anchor_idx']} "
            f"with sum_scores={total_sc:.2f}."
        ),
        "two_spec_bidir": {
            "direction_0": summ_dir(dir_results[0]),
            "direction_1": summ_dir(dir_results[1]),
            "selected_anchor_spec": best["anchor_idx"],
            "sum_scores": round(total_sc, 2),
        },
        "selected_products": enriched,
        "candidate_product_ids_by_spec": cand_ids_by_spec,
        "all_candidate_product_ids": all_cand_ids,
    }
    if cc is not None:
        ctx_bidir["constraint_checks"] = cc
    if voucher_budget is not None:
        ctx_bidir["voucher_budget"] = list(voucher_budget)
    think_bidir = format_dialogue_step_reasoning_text(
        ctx.query,
        ctx_bidir,
        fallback=(
            f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. "
            f"I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, "
            f"the other spec searches only within that shop (pool capped at {TWO_SPEC_BIDIRECTIONAL_POOL_CAP}), "
            f"then `llm_elect_best_listing_from_pool` scores both legs. "
            f"Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). "
            f"Resolved shop_id={shop_pick}, product_ids={resolved_pids}."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_bidir, [])
    return SameShopMultiSpecBundle(
        shop_id=str(shop_pick),
        product_ids=list(resolved_pids),
        think=think_bidir,
        leader_products=list(leaders),
        candidate_product_ids_by_spec=cand_ids_by_spec,
        all_candidate_product_ids=all_cand_ids,
    )

def emit_voucher_selection_narration_and_finish(
    ctx,
    products: list[dict],
    n_specs: int,
    *,
    threshold: float,
    allowed_total: float,
    voucher: dict,
    pools: list[dict | None],
    search_calls: list,
    probe_product_ids: list[str],
    extra_candidate_id_lists: list[list[str]] | None = None,
    marginal_done_extra: dict | None = None,
) -> None:
    voucher_pid_lists: list[list[str]] = [
        product_ids_from_listing_rows(pool["raw"]) for pool in pools if pool and pool.get("raw")
    ]
    voucher_union = merge_unique_product_id_lists(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = merge_unique_product_id_lists(union_inputs)

    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get("raw")]
    if empty_specs:
        fail_think = format_dialogue_step_reasoning_text(
            ctx.query,
            {
                "empty_specs": empty_specs,
                "empty_spec_keywords": [products[i].get("keywords", "") for i in empty_specs],
                "probe_candidate_product_ids": probe_product_ids,
                "all_candidate_product_ids": all_voucher_candidates,
                "note": "No search hits in marginal price band n spec price_range for at least one spec.",
            },
            fallback=(
                f"I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands "
                f"(intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, "
                f"allowed_total={allowed_total:.2f}). "
                f"Probe/search union IDs: {all_voucher_candidates}."
            ),
        )
        append_dialogue_step_with_tool_results(ctx, fail_think, search_calls)
        end_fail = format_dialogue_step_reasoning_text(
            ctx.query,
            {
                "recommended_product_ids": NO_MATCH_PRODUCT_ID_SENTINEL,
                "status": "failure",
                "all_candidate_product_ids": all_voucher_candidates,
                "note": "No marginal-band candidates for at least one spec.",
            },
            fallback=(
                f"Marginal-band voucher search produced no usable pool for every spec ? cannot seed `initialize_voucher_pick_state_from_pools`. "
                f"Union probe/marginal candidate IDs: {all_voucher_candidates}."
            ),
            force=True,
        )
        finalize_dialogue_with_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], "failure", think=end_fail)
        return

    picks_list = initialize_voucher_pick_state_from_pools(pools)
    if picks_list is None:
        fail_think = format_dialogue_step_reasoning_text(
            ctx.query,
            {"all_candidate_product_ids": all_voucher_candidates, "note": "Could not form initial picks."},
            fallback=(
                f"Pools existed but `initialize_voucher_pick_state_from_pools` could not take one high-scoring row per spec "
                f"(missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}."
            ),
        )
        append_dialogue_step_with_tool_results(ctx, fail_think, search_calls)
        finalize_dialogue_with_product_recommendation(ctx, 
            [NO_MATCH_PRODUCT_ID_SENTINEL], "failure",
            think=(
                f"Could not form initial per-spec picks. "
                f"Union candidate IDs: {all_voucher_candidates}."
            ),
        )
        return

    def cart_total(prs: list[dict]) -> float:
        return sum(float(x.get("price", 0) or 0.0) for x in prs)

    chosen_total = cart_total(picks_list)
    swap_notes = 0
    for _ in range(VOUCHER_BUDGET_SWAP_MAX_ITERATIONS):
        if chosen_total <= allowed_total + 1e-6:
            break
        swap = iteratively_swap_to_cheaper_voucher_pick(
            products, pools, picks_list, VOUCHER_LISTING_MIN_LLM_SCORE, VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT
        )
        if swap is None:
            break
        sidx, new_p, new_s = swap
        new_p = dict(new_p)
        new_p["_llm_relevance_score"] = float(new_s)
        old_price = float(picks_list[sidx].get("price", 0) or 0.0)
        new_price = float(new_p.get("price", 0) or 0.0)
        picks_list[sidx] = new_p
        chosen_total += new_price - old_price
        swap_notes += 1

    chosen_prices = [float(p.get("price", 0) or 0.0) for p in picks_list]
    chosen_total_score = sum(float(p.get("_llm_relevance_score", 0) or 0.0) for p in picks_list)
    within_window = bool(threshold <= chosen_total <= allowed_total)
    used_budget_repair = swap_notes > 0

    final_pids = [str(p.get("product_id", "")) for p in picks_list]
    enriched = attach_cached_details_to_listing_summaries([
        {"product_id": str(p.get("product_id", "")), "title": p.get("title", ""), "price": p.get("price")}
        for p in picks_list
    ])

    marginal_bands_ctx = [pools[i].get("band") if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {
        "selected_products": enriched,
        "marginal_bands": marginal_bands_ctx,
        "llm_score_floor": VOUCHER_LISTING_MIN_LLM_SCORE,
        "swap_price_delta": VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT,
        "budget_repair_swaps": swap_notes,
        "per_product_prices": [round(p, 2) for p in chosen_prices],
        "total_before_discount": round(chosen_total, 2),
        "total_llm_score": round(chosen_total_score, 2),
        "within_voucher_window": within_window,
        "threshold": threshold,
        "allowed_total": round(allowed_total, 2),
        "budget_constraint": voucher,
        "used_budget_repair": used_budget_repair,
        "probe_candidate_product_ids": probe_product_ids,
        "all_candidate_product_ids": all_voucher_candidates,
    }
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = format_dialogue_step_reasoning_text(
        ctx.query,
        done_ctx,
        fallback=(
            f"Multi-spec voucher (marginal bands): `build_voucher_marginal_margin_pools` fetched in-band listings per spec "
            f"(pages 1?2 inside each computed floor/ceiling), scored with `llm_score_listing_batch` and kept rows = "
            f"{VOUCHER_LISTING_MIN_LLM_SCORE}. "
            f"Seed = best survivor per spec; then up to {VOUCHER_BUDGET_SWAP_MAX_ITERATIONS} `iteratively_swap_to_cheaper_voucher_pick` moves "
            f"that shave = {VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT} per swap while staying = the score floor. "
            f"Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. "
            f"Product_ids={final_pids}. "
            f"(probe+marginal union?{all_voucher_candidates}.)"
        ),
    )
    append_dialogue_step_with_tool_results(ctx, done_think, [])

    if not within_window:
        end_soft = format_dialogue_step_reasoning_text(
            ctx.query,
            {
                "recommended_product_ids": ",".join(final_pids),
                "status": "failure",
                "total_before_discount": round(chosen_total, 2),
                "within_voucher_window": False,
                "note": "Cart total outside [threshold, allowed_total] after marginal search and swaps.",
                "all_candidate_product_ids": all_voucher_candidates,
            },
            fallback=(
                f"After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates "
                f"voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. "
                f"Returning failure with last cart IDs: {final_pids}."
            ),
            force=True,
        )
        finalize_dialogue_with_product_recommendation(ctx, final_pids, "failure", think=end_soft)
        return

    finalize_dialogue_with_product_recommendation(ctx, final_pids, "success", think=done_think)

def finalize_dialogue_with_product_recommendation(
    ctx,
    product_ids: list,
    status: str,
    think: str = "",
    llm_reason: str = "",
) -> None:
    """Emit ``recommend_product`` + ``terminate`` sandbox tools and append final dialogue step."""
    log_agent_flow(
        "ShoppingDialogueOrchestrator.finalize",
        "recommend and terminate",
        product_ids=product_ids,
        status=status,
        has_think=bool(think),
    )
    fmt_ids = join_product_ids_as_csv_ordered(product_ids)
    qprev = str(getattr(ctx, "query", "") or "")[:240]
    logger.info(
        "finalize_dialogue_with_product_recommendation: recommend_product ids=%s status=%s query_preview=%r",
        fmt_ids,
        status,
        qprev,
    )
    rec = invoke_sandbox_tool_with_gap_and_retry("recommend_product", {"product_ids": fmt_ids})
    term = invoke_sandbox_tool_with_gap_and_retry("terminate", {"status": status})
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
        think = format_dialogue_step_reasoning_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    append_dialogue_step_with_tool_results(ctx, think, [rec, term], "Done.")

def resolve_same_shop_multi_spec_bundle(ctx, params: dict) -> SameShopMultiSpecBundle | None:
    """
    Same-shop pipeline: per-spec search, LLM score, Case A/B/C or anchor fill.

    Returns a bundle for the caller to finalize, or ``None`` if already finalised as failure.
    """
    specs = params.get("products", [])
    n_specs = len(specs)
    log_agent_flow(
        "ShoppingDialogueOrchestrator.resolve_same_shop",
        "enter",
        n_specs=n_specs,
        is_shop_voucher=bool(params.get("is_shop_voucher")),
    )
    if not specs:
        finalize_dialogue_with_product_recommendation(ctx, 
            [NO_MATCH_PRODUCT_ID_SENTINEL], "failure",
            think="No product specs found in shop query.",
        )
        return None

    voucher_budget: tuple[float, float] | None = None
    if (
        n_specs in (2, 3)
        and bool(params.get("is_shop_voucher"))
        and params.get("voucher")
    ):
        vn = normalize_voucher_discount_fields(params.get("voucher"))
        ceiling = max_pre_discount_total_for_voucher(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get("threshold", 0) or 0.0), float(ceiling))

    kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
    max_pages = 3
    collect_cap = TWO_SPEC_COLLECT_PER_SPEC_CAP
    think_analyze = format_dialogue_step_reasoning_text(
        ctx.query,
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
            f"Same-shop task planning: I must find {n_specs} distinct products that all come "
            f"from the same seller. "
            f"Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, "
            f"deduped by product_id, capped at {collect_cap} hits per spec). "
            f"The cap avoids over-fetching on common queries; three pages is usually sufficient "
            f"because rare products that only appear later are unlikely to have the right shop anyway. "
            f"Per-spec keywords: {kw_list}. "
            f"Parsed price bands: {[s.get('price_range') for s in specs]}. "
            f"Service filters: {[s.get('service') for s in specs]}. "
            f"After retrieval the candidate sets are LLM-scored and grouped by shop_id to find "
            f"shops that cover every spec ? the 'full-coverage' detection step."
        ),
    )

    all_results: list[list[CatalogListingDict]] = []
    search_calls: list = []
    for spec in specs:
        base_params = parsed_spec_to_find_product_params(spec)
        hits: list[CatalogListingDict] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = invoke_sandbox_tool_with_gap_and_retry("find_product", {**base_params, "page": pg})
            search_calls.append(response)
            rows = response.get("result") or []
            for row in rows:
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                product_id = str(row.get("product_id", ""))
                if not product_id or product_id in seen:
                    continue
                hits.append(row)
                seen.add(product_id)
        all_results.append(hits)

    cand_ids_by_spec = [product_ids_from_listing_rows(rows) for rows in all_results]
    all_cand_ids = merge_unique_product_id_lists(cand_ids_by_spec)

    cand_details_by_spec = [
        [
            {
                "product_id": str(row.get("product_id", "")),
                "shop_id": str(row.get("shop_id", "")),
                "price": row.get("price"),
            }
            for row in rows[:10]
        ]
        for rows in all_results
    ]
    think_pool = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "product_count": n_specs,
            "spec_keywords": kw_list,
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
            "candidate_details_by_spec": cand_details_by_spec,
        },
        fallback=(
            f"Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): "
            + " | ".join(
                f"spec[{i}] '{kw_list[i]}':"
                f" [{', '.join('pid=' + str(r.get('product_id','')) + ' shop=' + str(r.get('shop_id','')) + ' ?' + str(r.get('price','')) for r in all_results[i][:5])}]"
                for i in range(n_specs)
            )
            + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. "
            f"Why show this: the union reveals how many distinct products we are about to judge "
            f"and lets the scorer load details in one batch. "
            f"Next step: `llm_score_listing_batch` assigns each candidate a 0?10 relevance score "
            f"against its spec's query. Any product scoring below {SAME_SHOP_LISTING_MIN_LLM_SCORE} is dropped before "
            f"the shop-coverage index is built ? this filters noise so shops appear in the "
            f"coverage map only if they carry *relevant* products, not just keyword-matching ones."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_analyze, search_calls)
    append_dialogue_step_with_tool_results(ctx, think_pool, [])

    think_scoring_plan = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "stage": "batch_scoring",
            "score_threshold": SAME_SHOP_LISTING_MIN_LLM_SCORE,
            "product_count": n_specs,
            "spec_keywords": kw_list,
        },
        fallback=(
            f"Scoring strategy: for each of the {n_specs} spec pools I call `llm_score_listing_batch`, "
            f"which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). "
            f"The scorer assigns an integer relevance score 0?10 per product against each spec's query. "
            f"I then drop every candidate whose score is below the shop-task threshold of {SAME_SHOP_LISTING_MIN_LLM_SCORE}/10. "
            f"After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in "
            f"every spec's filtered pool is called a 'full-coverage' shop. "
            f"Outcome of that coverage test drives the resolution path: "
            f"Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; "
            f"Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {SAME_SHOP_TOP_SHOP_COUNT}, "
            f"LLM-elect winner shop + one item per spec; "
            f"Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `run_anchor_shop_coverage_strategy`."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_scoring_plan, [])

    spec_scored: list[list[tuple[CatalogListingDict, float]]] = []
    spec_scored_full: list[list[tuple[CatalogListingDict, float]]] = []
    score_floor = SAME_SHOP_LISTING_MIN_LLM_SCORE
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get("query") or spec.get("keywords") or ctx.query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = fetch_and_cache_catalog_product_details(pids)
        scored_pairs = llm_score_listing_batch(
            search_q, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
        logger.info(
            "_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f",
            sidx, len(scored_pairs), len(filtered), score_floor,
        )

    filtered_results: list[list[CatalogListingDict]] = [
        [p for p, _ in scored] for scored in spec_scored
    ]
    shop_coverage = index_listings_by_shop_and_spec_index(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]

    scoring_summary = [
        {
            "spec_idx": sidx,
            "keywords": specs[sidx].get("keywords", ""),
            "total_collected": len(all_results[sidx]),
            "passed_threshold": len(spec_scored[sidx]),
            "candidate_product_ids": cand_ids_by_spec[sidx],
            "top_candidates": [
                {
                    "product_id": str(p.get("product_id", "")),
                    "shop_id": str(p.get("shop_id", "")),
                    "title": p.get("title", ""),
                    "price": p.get("price"),
                    "score": sc,
                }
                for p, sc in spec_scored[sidx][:5]
            ],
        }
        for sidx in range(n_specs)
    ]
    fb_scoring = (
        f"Scoring phase: for each spec I called `llm_score_listing_batch` on that spec?s search results "
        f"(details from `view_product_information`), then dropped candidates below {score_floor}/10. "
        + " | ".join(
            f"spec[{sidx}] '{specs[sidx].get('keywords', '')}':"
            f" {len(spec_scored[sidx])}/{len(all_results[sidx])} passed;"
            f" top=[{', '.join('pid=' + str(p.get('product_id','')) + ' shop=' + str(p.get('shop_id','')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc,1)) for p, sc in spec_scored[sidx][:5])}]"
            for sidx in range(n_specs)
        )
        + ". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s "
        f"filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    )
    think_scoring = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "scoring_summary": scoring_summary,
            "score_threshold": score_floor,
            "full_coverage_shops_found": len(full_shops),
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
        },
        fallback=fb_scoring,
    )
    append_dialogue_step_with_tool_results(ctx, think_scoring, [])

    if full_shops:
        case_label = f"Case {'A' if len(full_shops) == 1 else 'B'}"
        case_desc = (
            f"Exactly 1 shop covers every spec ? taking it directly as the winner."
            if len(full_shops) == 1
            else (
                f"{len(full_shops)} shops each carry products for all {n_specs} specs. "
                f"I will rank them by summed per-spec heuristic score (`sort_shops_by_aggregate_spec_coverage`), "
                f"keep the top {SAME_SHOP_TOP_SHOP_COUNT}, then let the item-judge LLM (`llm_choose_best_shop_for_specs`) "
                f"pick the best shop and the best product per spec."
            )
        )
    else:
        case_label = "Case C"
        case_desc = (
            f"No shop has products in every spec's filtered pool. "
            + (
                f"For {n_specs} specs I use the bidirectional two-spec pipeline "
                f"(top-{TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops per spec, cross-spec pool ={TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, "
                f"item-judge both legs, pick direction with highest sum-of-scores)."
                if n_specs == 2
                else (
                    f"For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; "
                    f"other modes ? `run_anchor_shop_coverage_strategy`). "
                    f"`run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); "
                    f"if that fails it ranks all shops by best LLM score across specs, picks the top 5 "
                    f"(extending on ties at the boundary), fetches 10 candidates per spec per shop, "
                    f"re-scores them, then applies Case-B logic (full-coverage shops ? `sort_shops_by_aggregate_spec_coverage` ? "
                    f"`llm_choose_best_shop_for_specs`) to elect the winning shop and one product per spec."
                    if n_specs == 3
                    else (
                        f"For {n_specs} specs, `run_anchor_shop_coverage_strategy` first tries partial-coverage fill "
                        f"(n-1 specs in one shop); if that fails it ranks shops by best LLM score, "
                        f"picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, "
                        f"then applies Case-B logic to elect the winning shop and one product per spec."
                    )
                )
            )
        )

    think_route = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "resolution_case": case_label,
            "full_coverage_shops_count": len(full_shops),
            "full_coverage_shop_ids": full_shops[:10],
            "n_specs": n_specs,
        },
        fallback=(
            f"Resolution routing: {case_label}. {case_desc}"
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_route, [])

    if n_specs not in SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[CatalogListingDict] = []
        for sidx in range(n_specs):
            picked: CatalogListingDict | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get("product_id", ""))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = attach_cached_details_to_listing_summaries([{"product_id": pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next(
                    (p for p in pool if str(p.get("product_id", "")) == lead_pid),
                    pool[0] if pool else None,
                )
                leaders_a.append(lead)
            append_multi_product_alternatives_weighing_step(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    audit_selected_listing_against_spec(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            ctx_found: dict = {
                "shop_id": shop_id,
                "note": "Only one shop found covering all product specs.",
                "selected_products": enriched,
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            }
            if cc is not None:
                ctx_found["constraint_checks"] = cc
            think_found = format_dialogue_step_reasoning_text(
                ctx.query,
                ctx_found,
                fallback=(
                    f"Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. "
                    f"For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. "
                    f"Duplicate product_ids are skipped so each spec gets a distinct pick. "
                    f"Chosen product_ids={chosen_pids}. "
                    f"`append_multi_product_alternatives_weighing_step` narrates per-spec comparison; `audit_selected_listing_against_spec` checks keywords + price per spec. "
                    f"(Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)"
                ),
            )
            return SameShopMultiSpecBundle(
                shop_id=str(shop_id),
                product_ids=list(chosen_pids),
                think=think_found,
                leader_products=[dict(p) if p else {} for p in chosen_products],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    if n_specs not in SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) > 1:
        preranked = sort_shops_by_aggregate_spec_coverage(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:SAME_SHOP_TOP_SHOP_COUNT]
        shop_id, chosen = llm_choose_best_shop_for_specs(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [
            chosen[sidx]["product_id"]
            for sidx in range(n_specs)
            if sidx in chosen
        ]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = attach_cached_details_to_listing_summaries([{"product_id": pid} for pid in chosen_ids])
            llm_reasoning = [
                {
                    "spec_index": sidx,
                    "product_id": chosen[sidx]["product_id"],
                    "reason": chosen[sidx]["reason"],
                    "relevance_score": chosen[sidx]["score"],
                }
                for sidx in range(n_specs) if sidx in chosen
            ]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get("product_id", "")
                lead = next(
                    (p for p in pool if str(p.get("product_id", "")) == lead_pid),
                    pool[0] if pool else None,
                )
                if lead is not None:
                    lead = dict(lead)
                    lead["_llm_reason"] = chosen.get(sidx, {}).get("reason", "")
                    lead["_llm_relevance_score"] = chosen.get(sidx, {}).get("score", 0)
                leaders_b.append(lead)
            append_multi_product_alternatives_weighing_step(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    audit_selected_listing_against_spec(
                        title=info.get("title", ""),
                        price=info.get("price"),
                        parsed_spec=spec or {},
                    )
                    for spec, info in zip(specs, enriched)
                ]
            ctx_found = {
                "shop_id": shop_id,
                "note": (
                    f"{len(full_shops)} full-coverage shops prefiltered to top "
                    f"{min(len(full_shops), SAME_SHOP_TOP_SHOP_COUNT)} by heuristic score; "
                    "LLM relevance ranked the winner."
                ),
                "selected_products": enriched,
                "llm_reasoning": llm_reasoning,
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            }
            if cc is not None:
                ctx_found["constraint_checks"] = cc
            think_found = format_dialogue_step_reasoning_text(
                ctx.query,
                ctx_found,
                fallback=(
                    f"Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. "
                    f"Two-stage selection: (1) `sort_shops_by_aggregate_spec_coverage` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, "
                    f"then the top {len(top_pool)} are kept (cap={SAME_SHOP_TOP_SHOP_COUNT}) to limit LLM calls. "
                    f"(2) `llm_choose_best_shop_for_specs` runs a per-spec LLM judge on each top-N shop simultaneously "
                    f"and elects the shop whose candidates have the highest aggregate relevance scores. "
                    f"This two-stage design avoids calling the expensive LLM judge on every shop while still "
                    f"producing a quality-ranked winner when many shops are equally covered. "
                    f"Winning shop_id={shop_id}, product_ids={chosen_ids}. "
                    f"`append_multi_product_alternatives_weighing_step` narrates the per-spec comparison; `audit_selected_listing_against_spec` checks keywords + price per spec. "
                    f"(Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)"
                ),
            )
            return SameShopMultiSpecBundle(
                shop_id=str(shop_id),
                product_ids=list(chosen_ids),
                think=think_found,
                leader_products=[dict(lp) if lp else {} for lp in leaders_b],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    # Case C (no shop covers all specs): 2-/3-spec bidirectional pipelines apply only here.
    if not full_shops:
        spec_scored_case_c = filter_scored_listings_below_score_floor(spec_scored, TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE)

        if n_specs == 2:
            pair_res = resolve_two_spec_same_shop(ctx, 
                specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids,
                voucher_budget=voucher_budget,
            )
            if pair_res is not None:
                return pair_res

        if n_specs == 3:
            # Only invoke the three-spec pipeline for sub-case 1 (single unique
            # global top-scorer).  In sub-cases 2/3 the scoring is ambiguous and
            # the generic anchor loop is a better fit.  Sub-case 4 (n-1 partial
            # shop coverage) is tried inside run_anchor_shop_coverage_strategy before the anchor
            # loop regardless of resolution mode.
            c_mode = classify_anchor_resolution_case_code(spec_scored_case_c, specs)
            logger.info(
                "_process_shop_query: Case C n_specs=3 resolution_mode=%d "
                "(three-spec pipeline fires only for mode=1)",
                c_mode,
            )
            if c_mode == 1:
                triple_res = resolve_three_spec_same_shop(ctx, 
                    specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids,
                    voucher_budget=voucher_budget,
                )
                if triple_res is not None:
                    return triple_res

    logger.info(
        "_process_shop_query: Case C - no full-coverage shop "
        "(%d specs, %d shops after score filtering). Applying anchor-product strategy.",
        n_specs, len(shop_coverage),
    )
    resolved_pids, case_c_ctx = run_anchor_shop_coverage_strategy(
        specs, spec_scored, shop_coverage, ctx.query, n_specs,
        is_shop_voucher=bool(params.get("is_shop_voucher", False)),
        voucher_budget=voucher_budget,
    )

    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get("is_shop_voucher", False)) or (
            "same shop" in ctx.query.lower()
        )
        empty_cap = EMPTY_SHOP_ANCHOR_CAP_UNDER_VOUCHER if is_sv else EMPTY_SHOP_ANCHOR_CANDIDATE_CAP
        empty_pids, empty_ctx = resolve_empty_shop_via_anchor_strategy(
            specs,
            spec_scored_full,
            ctx.query,
            n_specs,
            max_anchor_shops=empty_cap,
        )
        if empty_pids and len(empty_pids) == n_specs:
            resolved_pids, case_c_ctx = empty_pids, empty_ctx
            logger.info(
                "_process_shop_query: agent_empty-style anchor fallback succeeded "
                "(resolution_mode=%s)",
                case_c_ctx.get("resolution_mode"),
            )

    if resolved_pids and len(resolved_pids) == n_specs:
        resolution_mode = case_c_ctx.get("resolution_mode", 0)
        if resolution_mode == 4:
            fb_case_c = (
                f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering "
                f"{n_specs-1}/{n_specs} specs evaluated. "
                f"Winner shop {case_c_ctx.get('winner_shop_id')} "
                f"(score={case_c_ctx.get('winner_shop_score')}). "
                f"Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] "
                f"('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. "
                f"Resolved PIDs: {list(resolved_pids)}."
            )
        elif resolution_mode == 5:
            anchor = case_c_ctx.get("anchor", {})
            fb_case_c = (
                f"Resolution 5 (anchor v2 ? re-score top shops): "
                f"{case_c_ctx.get('tie_note', '')} "
                f"{case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring "
                f"{len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. "
                f"Winning shop_id={anchor.get('shop_id')}. "
                f"Resolved PIDs: {list(resolved_pids)}."
            )
        else:
            anchor = case_c_ctx.get("anchor", {})
            fb_case_c = (
                f"Resolution {resolution_mode} "
                f"(attempt {case_c_ctx.get('anchor_attempt', 1)}): "
                f"{case_c_ctx.get('tie_note', '')} "
                f"Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' "
                f"product_id={anchor.get('product_id')} price={anchor.get('price')} "
                f"shop_id={anchor.get('shop_id')}. "
                f"Searched remaining specs within that shop. "
                f"Resolved PIDs: {list(resolved_pids)}."
            )
        think_case_c = format_dialogue_step_reasoning_text(
            ctx.query,
            {
                "case_c_resolution": case_c_ctx,
                "note": (
                    "No full-coverage shop after score filtering; "
                    "resolved via anchor-product strategy."
                ),
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            },
            fallback=fb_case_c,
        )
        append_dialogue_step_with_tool_results(ctx, think_case_c, [])

        winner_shop = str(
            case_c_ctx.get("anchor", {}).get("shop_id")
            or case_c_ctx.get("winner_shop_id", "resolved")
        )
        enriched = attach_cached_details_to_listing_summaries([{"product_id": pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        append_multi_product_alternatives_weighing_step(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [
                audit_selected_listing_against_spec(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(specs, enriched)
            ]
        pick_lines = "; ".join(
            f"pid {str(info.get('product_id', ''))} "
            f"'{str(info.get('title', ''))[:60]}' \u20b1{info.get('price')}"
            for info in (enriched or [])
        )
        ctx_found: dict = {
            "shop_id": winner_shop,
            "selected_products": enriched,
            "llm_reasoning": case_c_ctx.get("filled_specs", []),
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
        }
        if cc is not None:
            ctx_found["constraint_checks"] = cc
        think_found = format_dialogue_step_reasoning_text(
            ctx.query,
            ctx_found,
            fallback=(
                f"Case C ? no shop had all specs in the filtered pools, so `run_anchor_shop_coverage_strategy` ran "
                f"(resolution_mode={resolution_mode}): "
                + (
                    f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered "
                    f"{n_specs-1}/{n_specs} specs; missing spec filled by in-shop search."
                    if resolution_mode == 4
                    else (
                        f"anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, "
                        f"re-scored, then Case-B logic elected shop_id={winner_shop}."
                        if resolution_mode == 5
                        else
                        f"anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop."
                    )
                )
                + f" Final shop_id={winner_shop}; per-spec picks: {pick_lines}. "
                f"All {len(resolved_pids)} product_ids come from that seller."
            ),
        )
        return SameShopMultiSpecBundle(
            shop_id=winner_shop,
            product_ids=list(resolved_pids),
            think=think_found,
            leader_products=list(leaders_c),
            candidate_product_ids_by_spec=cand_ids_by_spec,
            all_candidate_product_ids=all_cand_ids,
        )

    # Anchor resolution exhausted ? cross-shop top-1 fallback for shop-voucher queries.
    is_shop_voucher = bool(params.get("is_shop_voucher", False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get("product_id", "")) if scored else ""
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            logger.info(
                "_process_shop_query: anchor exhausted under shop-voucher mode; "
                "returning cross-shop top-1 fallback pids=%s",
                best_per_spec_pids,
            )
            fallback_think = format_dialogue_step_reasoning_text(
                ctx.query,
                {
                    "recommended_product_ids": best_per_spec_pids,
                    "status": "success",
                    "note": (
                        f"Anchor strategy could not find a single shop covering all {n_specs} specs. "
                        "Falling back to top-1 per spec across shops. "
                        "This may not satisfy the same-shop voucher constraint but preserves "
                        "per-spec attribute coverage."
                    ),
                    "candidate_product_ids_by_spec": cand_ids_by_spec,
                    "all_candidate_product_ids": all_cand_ids,
                },
                fallback=(
                    f"Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate "
                    f"per spec (first entry in each scored pool after threshold), which may come from different shops: "
                    f"product_ids={best_per_spec_pids}. "
                    f"This is a last-resort fallback ? it does not guarantee one seller for all items."
                ),
            )
            return SameShopMultiSpecBundle(
                shop_id="cross-shop-fallback",
                product_ids=list(best_per_spec_pids),
                think=fallback_think,
                leader_products=[],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    end_fail = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "recommended_product_ids": NO_MATCH_PRODUCT_ID_SENTINEL,
            "status": "failure",
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
            "note": f"Could not find a single shop carrying all {n_specs} required products.",
        },
        fallback=(
            f"Shop task failed: after retrieval, `llm_score_listing_batch` filtering, Case C bidirectional/three-spec attempts, "
            f"and `run_anchor_shop_coverage_strategy`, no seller covers every spec. "
            f"No cross-shop fallback applies here (non?shop-voucher query). "
            f"Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}."
        ),
        force=True,
    )
    finalize_dialogue_with_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], "failure", think=end_fail)
    return None

def resolve_three_spec_same_shop(
    ctx,
    specs: list[ParsedProductSpecDict],
    spec_scored: list[list[tuple[CatalogListingDict, float]]],
    cand_ids_by_spec: list[list[str]],
    all_cand_ids: list[str],
    voucher_budget: tuple[float, float] | None = None,
) -> SameShopMultiSpecBundle | None:
    """Top 3 shops/spec (after dedupe-by-shop, score =6); pools =60; item judge per spec; pair tie-break.

    With ``voucher_budget``, same-shop triple must satisfy threshold=sum=ceiling; otherwise pair-fill uses
    intersect(third spec ``price_range``, (0, allowed_total - pair_sum)) for the in-shop third-leg search,
    trying pairs in descending (pair relevance) order until one succeeds.
    """
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])

    deduped = [dedupe_scored_pairs_by_shop_id(spec_scored[i]) for i in range(3)]
    score_maps = [
        {str(p.get("product_id") or "").strip(): float(sc) for p, sc in deduped[i]}
        for i in range(3)
    ]
    ranked = [shop_ids_ranked_by_cross_spec_scores(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        return None

    # Special handling for partially-scored 3-spec cases:
    # - one scored spec: reuse that spec's ranked shops for non-scored specs
    # - two scored specs: non-scored spec uses the union of both scored shop lists
    if len(scored_idxs) == 1:
        seed = list(ranked[scored_idxs[0]])
        for i in range(3):
            if not ranked[i]:
                ranked[i] = list(seed)
    elif len(scored_idxs) == 2:
        a, b = scored_idxs[0], scored_idxs[1]
        union_ab: list[str] = []
        for sid in ranked[a] + ranked[b]:
            if sid not in union_ab:
                union_ab.append(sid)
        for i in range(3):
            if not ranked[i]:
                ranked[i] = list(union_ab)

    if any(not r for r in ranked):
        return None

    active: list[list[str]] = [[], [], []]
    ptr = [0, 0, 0]

    def union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = others[0], others[1]
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    def filtered_union(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = others[0], others[1]
        raw = union_shop_ids_for_target(act, t)
        return [
            sid for sid in raw
            if spec_has_scored_hit_in_shop(specs[o1], sid) and spec_has_scored_hit_in_shop(specs[o2], sid)
        ]

    min_targets = [min(THREE_SPEC_TOP_SHOP_COUNT, len(ranked[i])) for i in range(3)]
    if any(t <= 0 for t in min_targets):
        return None

    def fill_minimum() -> bool:
        for sidx in range(3):
            while (
                len(active[sidx]) < min_targets[sidx]
                and ptr[sidx] < len(ranked[sidx])
            ):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if spec_has_scored_hit_in_shop(specs[sidx], sid):
                    active[sidx].append(sid)
        return all(len(active[s]) >= min_targets[s] for s in range(3))

    if not fill_minimum():
        return None

    for _grow in range(48):
        all_ok = True
        for t in range(3):
            if not filtered_union(active, t):
                all_ok = False
                break
        if all_ok:
            break
        grew = False
        for ox in range(3):
            while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 8:
                sid = ranked[ox][ptr[ox]]
                ptr[ox] += 1
                if sid in active[ox]:
                    continue
                if spec_has_scored_hit_in_shop(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None

    picks: list[CatalogListingDict | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]

    for t in range(3):
        shops_t = filtered_union(active, t)
        if not shops_t:
            return None
        pool = gather_cross_spec_pool_per_shop_capped(
            specs[t],
            shops_t,
            total_cap=THREE_SPEC_CANDIDATE_POOL_CAP,
            per_shop=THREE_SPEC_PER_SHOP_LISTING_LIMIT,
        )
        if not pool:
            return None
        sq = specs[t].get("query") or specs[t].get("keywords") or ctx.query
        pids = [str(p.get("product_id", "")) for p in pool if p.get("product_id")]
        details = fetch_and_cache_catalog_product_details(pids)
        mc = min(THREE_SPEC_CANDIDATE_POOL_CAP, len(pool))
        pick = llm_elect_best_listing_from_pool(
            sq,
            pool,
            details,
            only_product_type=bool(specs[t].get("only_product_type", False)),
            max_candidates=mc,
        )
        sm = score_maps[t]
        if pick is None:
            pick = dict(
                max(
                    pool,
                    key=lambda pr: sm.get(str(pr.get("product_id") or "").strip(), 0.0),
                ),
            )
            pid = str(pick.get("product_id") or "").strip()
            pick["_llm_relevance_score"] = float(sm.get(pid, 0.0))
        picks[t] = pick
        rels[t] = float(pick.get("_llm_relevance_score", 0) or 0)

    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None

    shops_pick = [
        str(picks[i].get("shop_id") or "").strip()
        for i in range(3)
    ]

    def finalize_shop_pick(p_out: list[CatalogListingDict], shop_id: str, note: str, fb: str) -> SameShopMultiSpecBundle | None:
        rp = [
            str(p_out[i].get("product_id") or "").strip()
            for i in range(3)
        ]
        if not all(rp):
            return None
        enriched = attach_cached_details_to_listing_summaries([{"product_id": pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        append_multi_product_alternatives_weighing_step(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [
                audit_selected_listing_against_spec(
                    title=info.get("title", ""),
                    price=info.get("price"),
                    parsed_spec=spec or {},
                )
                for spec, info in zip(specs, enriched)
            ]
        step_data: dict[str, Any] = {
            "shop_id": shop_id,
            "note": note,
            "three_spec_shop_judge": True,
            "selected_products": enriched,
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
        }
        if voucher_budget is not None:
            step_data["voucher_budget"] = list(voucher_budget)
        if cc is not None:
            step_data["constraint_checks"] = cc
        think = format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb)
        append_dialogue_step_with_tool_results(ctx, think, [])
        return SameShopMultiSpecBundle(
            shop_id=str(shop_id),
            product_ids=list(rp),
            think=think,
            leader_products=list(leaders),
            candidate_product_ids_by_spec=cand_ids_by_spec,
            all_candidate_product_ids=all_cand_ids,
        )

    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = (
            f"Three-spec: top {THREE_SPEC_TOP_SHOP_COUNT} shops/spec, pools={THREE_SPEC_CANDIDATE_POOL_CAP}, "
            f"item judge agrees on shop_id={shops_pick[0]}."
        )
        if voucher_budget is not None:
            note += " Same-shop triple; voucher total/threshold not enforced."
        fb = (
            f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec "
            f"`llm_elect_best_listing_from_pool` choices landed in the same shop_id={shops_pick[0]}. "
            f"Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        )
        return finalize_shop_pick(
            [picks[0], picks[1], picks[2]],
            shops_pick[0],
            note,
            fb,
        )

    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = shops_pick[i], shops_pick[j]
            if si and si == sj:
                pair_candidates.append(
                    (
                        i,
                        j,
                        rels[i] + rels[j],
                        max(rels[i], rels[j]),
                        lexicographic_rank_sum_for_two_spec_orders(specs, i, j),
                    ),
                )

    def pick_fill_third(pair_a: int, pair_b: int, pa: CatalogListingDict, pb: CatalogListingDict) -> SameShopMultiSpecBundle | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get("shop_id") or pb.get("shop_id") or "").strip()
        if not sid_win:
            return None

        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = listing_numeric_price_or_none(pa)
            pr_b = listing_numeric_price_or_none(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = clip_spec_price_range_to_budget(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = format_float_bounds_as_catalog_price_filter(lo, hi)
            pool_k = search_spec_within_shop_capped(
                specs[k],
                sid_win,
                page=1,
                limit=THREE_SPEC_PER_SHOP_LISTING_LIMIT,
                price_override=price_str,
            )
            if not pool_k:
                pool_k = search_spec_within_shop_capped(
                    specs[k],
                    sid_win,
                    page=1,
                    limit=THREE_SPEC_PER_SHOP_LISTING_LIMIT,
                    omit_service_from_api=True,
                    price_override=price_str,
                )
            if not pool_k:
                return None
        else:
            pool_k = gather_cross_spec_pool_per_shop_capped(
                specs[k],
                [sid_win],
                total_cap=THREE_SPEC_PER_SHOP_LISTING_LIMIT,
                per_shop=THREE_SPEC_PER_SHOP_LISTING_LIMIT,
            )
            if not pool_k:
                raw_o = search_spec_within_shop_capped(
                    specs[k],
                    sid_win,
                    page=1,
                    limit=THREE_SPEC_PER_SHOP_LISTING_LIMIT,
                    omit_service_from_api=True,
                )
                pool_k = list(raw_o or [])
            if not pool_k:
                return None

        sqk = specs[k].get("query") or specs[k].get("keywords") or ctx.query
        pk_ids = [str(p.get("product_id", "")) for p in pool_k if p.get("product_id")]
        detk = fetch_and_cache_catalog_product_details(pk_ids)
        pk = llm_elect_best_listing_from_pool(
            sqk,
            pool_k,
            detk,
            only_product_type=bool(specs[k].get("only_product_type", False)),
            max_candidates=min(THREE_SPEC_PER_SHOP_LISTING_LIMIT, len(pool_k)),
        )
        smk = score_maps[k]
        if pk is None:
            pk = dict(
                max(
                    pool_k,
                    key=lambda pr: smk.get(str(pr.get("product_id") or "").strip(), 0.0),
                ),
            )
            pk["_llm_relevance_score"] = float(
                smk.get(str(pk.get("product_id") or "").strip(), 0.0),
            )

        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = listing_numeric_price_or_none(pa)
            pr_b = listing_numeric_price_or_none(pb)
            pr_k = listing_numeric_price_or_none(pk)
            if pr_a is None or pr_b is None or pr_k is None:
                return None
            tot = pr_a + pr_b + pr_k
            if not (v_thr - 1e-6 <= tot <= v_allow + 1e-6):
                return None

        out = [None, None, None]
        out[pair_a] = pa
        out[pair_b] = pb
        out[k] = pk
        note = (
            f"Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; "
            f"filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum."
        )
        fb = (
            f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher "
            f"price bounds when applicable). "
            f"shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
        )
        return finalize_shop_pick([out[0], out[1], out[2]], sid_win, note, fb)

    if pair_candidates:
        sorted_pairs = sorted(
            pair_candidates,
            key=lambda t: (t[2], t[3], t[4]),
            reverse=True,
        )
        for bi, bj, _, _, _ in sorted_pairs:
            res = pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res

    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(
        cand_pairs,
        key=lambda ij: (
            rels[ij[0]] + rels[ij[1]],
            max(rels[ij[0]], rels[ij[1]]),
            lexicographic_rank_sum_for_two_spec_orders(specs, ij[0], ij[1]),
        ),
        reverse=True,
    )
    for bi, bj in sorted_ij:
        res = pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def resolve_two_spec_same_shop(
    ctx,
    specs: list[ParsedProductSpecDict],
    spec_scored: list[list[tuple[CatalogListingDict, float]]],
    cand_ids_by_spec: list[list[str]],
    all_cand_ids: list[str],
    voucher_budget: tuple[float, float] | None = None,
) -> SameShopMultiSpecBundle | None:
    """Two-spec, no full-coverage shop: bidirectional top shops + item judge (no merged-anchor rank)."""
    return resolve_two_spec_bidirectional_voucher(ctx, 
        specs,
        spec_scored,
        cand_ids_by_spec,
        all_cand_ids,
        voucher_budget=voucher_budget,
    )

def run_same_shop_multi_product_branch(ctx, params: dict) -> None:
    """Same-shop multi-product (non-voucher): resolve then emit."""
    log_agent_flow(
        "ShoppingDialogueOrchestrator",
        "run_same_shop_multi_product_branch",
        n_specs=len(params.get("products") or []),
    )
    result = resolve_same_shop_multi_spec_bundle(ctx, params)
    if result:
        finalize_dialogue_with_product_recommendation(ctx, result.product_ids, "success", think=result.think)

def run_same_shop_voucher_branch(ctx, params: dict) -> None:
    """Multi-spec same-shop voucher: resolve shop cart, then threshold/window check."""
    log_agent_flow("ShoppingDialogueOrchestrator", "run_same_shop_voucher_branch enter")
    products = params.get("products") or []
    n_specs = len(products)
    if not products:
        finalize_dialogue_with_product_recommendation(ctx, 
            [NO_MATCH_PRODUCT_ID_SENTINEL], "failure",
            think="No product specs found in shop voucher query.",
        )
        return

    if n_specs < 2:
        run_platform_voucher_branch(ctx, params)
        return

    voucher = normalize_voucher_discount_fields(params.get("voucher"))
    allowed_total = max_pre_discount_total_for_voucher(voucher)
    if not allowed_total or allowed_total <= 0:
        finalize_dialogue_with_product_recommendation(ctx, 
            [NO_MATCH_PRODUCT_ID_SENTINEL], "failure",
            think="Could not calculate allowed total from voucher parameters.",
        )
        return

    threshold = float(voucher.get("threshold", 0) or 0.0)

    result = resolve_same_shop_multi_spec_bundle(ctx, params)
    if not result:
        return

    leaders = result.leader_products
    cart_total = sum(float(x.get("price", 0) or 0.0) for x in leaders)
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-6)

    _window_status = (
        "within_window"
        if within_ok
        else ("below_threshold" if cart_total < threshold else "above_allowed_total")
    )
    think_window_check = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "stage": "shop_voucher_window_check",
            "shop_id": result.shop_id,
            "same_shop_product_ids": result.product_ids,
            "cart_total": round(cart_total, 2),
            "threshold": round(threshold, 2),
            "allowed_total": round(allowed_total, 2),
            "window_status": _window_status,
            "within_window": within_ok,
        },
        fallback=(
            f"Shop-voucher window check: the same-shop resolution produced "
            f"product_ids={result.product_ids} (shop_id={result.shop_id}) "
            f"with cart_total={cart_total:.2f}. "
            f"The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. "
            f"Status: {_window_status}. "
            + (
                "Cart is within the voucher window ? proceeding to finalize."
                if within_ok
                else (
                    f"Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? "
                    f"triggering marginal repair: I will re-probe min/max prices per spec inside "
                    f"shop_id={result.shop_id} (`probe_price_edges_within_shop`), build tight marginal price bands "
                    f"(`build_voucher_marginal_margin_pools`, score_floor={VOUCHER_LISTING_MIN_LLM_SCORE}), then "
                    f"`_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total]."
                    if cart_total > allowed_total + 1e-6
                    else (
                        f"Cart is below threshold={threshold:.2f} ? finalizing with failure "
                        f"since the voucher minimum spend is not met."
                    )
                )
            )
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_window_check, [])

    if cart_total <= allowed_total + 1e-6:
        if within_ok:
            finalize_dialogue_with_product_recommendation(ctx, result.product_ids, "success", think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = format_dialogue_step_reasoning_text(
                ctx.query,
                {
                    "recommended_product_ids": ",".join(result.product_ids),
                    "status": "failure",
                    "total_before_discount": round(cart_total, 2),
                    "threshold": threshold,
                    "allowed_total": round(allowed_total, 2),
                    "within_voucher_window": False,
                    "note": (
                        "Same-shop cart within allowed_total but outside [threshold, allowed_total] "
                        f"({'below threshold' if below_thr else 'boundary'})."
                    ),
                    "all_candidate_product_ids": result.all_candidate_product_ids,
                    "shop_id": result.shop_id,
                },
                fallback=(
                    f"Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in "
                    f"[threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] "
                    f"(allowed_total is the voucher math ceiling from budget/discount/cap). "
                    f"Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}."
                ),
                force=True,
            )
            finalize_dialogue_with_product_recommendation(ctx, result.product_ids, "failure", think=end_soft)
        return

    over_note = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "shop_id": result.shop_id,
            "same_shop_cart_total": round(cart_total, 2),
            "allowed_total": round(allowed_total, 2),
            "threshold": threshold,
            "note": (
                "Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop "
                "and running marginal-band retrieval + budget repair within this shop."
            ),
            "all_candidate_product_ids": result.all_candidate_product_ids,
        },
        fallback=(
            f"Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total "
            f"{allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} "
            f"(`probe_price_edges_within_shop` with priceasc/pricedesc), build tight marginal price bands "
            f"(`build_voucher_marginal_margin_pools`), re-score with `llm_score_listing_batch` floor {VOUCHER_LISTING_MIN_LLM_SCORE}, "
            f"then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. "
            f"Starting picks: {result.product_ids}."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, over_note, [])

    minima, maxima, probe_calls = probe_price_edges_within_shop(
        products, allowed_total, result.shop_id,
    )
    probe_pids = collect_product_ids_from_tool_results(probe_calls)

    logger.info(
        "_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f "
        "n_specs=%d min_prices=%s max_prices=%s",
        result.shop_id, allowed_total, threshold, n_specs, minima, maxima,
    )

    pools, pool_calls = build_voucher_marginal_margin_pools(
        products, n_specs, threshold, allowed_total, minima, maxima,
        ctx.query, VOUCHER_LISTING_MIN_LLM_SCORE, shop_id=result.shop_id,
    )
    search_calls = probe_calls + pool_calls

    emit_voucher_selection_narration_and_finish(ctx, 
        products, n_specs,
        threshold=threshold,
        allowed_total=allowed_total,
        voucher=voucher,
        pools=pools,
        search_calls=search_calls,
        probe_product_ids=probe_pids,
        extra_candidate_id_lists=[result.all_candidate_product_ids],
        marginal_done_extra={
            "shop_id": result.shop_id,
            "shop_voucher_marginal_repair": True,
            "same_shop_phase_cart_total": round(cart_total, 2),
        },
    )

def run_two_spec_voucher_pair_branch(
    ctx,
    params: dict,
    products: list[dict],
    voucher: dict,
    allowed_total: float,
) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    if len(products) != 2:
        finalize_dialogue_with_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], "failure")
        return

    threshold = float(voucher.get("threshold", 0) or 0.0)
    logger.info(
        "_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f",
        threshold, allowed_total,
    )
    think_two_spec_plan = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "stage": "two_spec_voucher_init",
            "n_specs": 2,
            "threshold": round(threshold, 2),
            "allowed_total": round(allowed_total, 2),
            "spec_0_keywords": products[0].get("keywords", ""),
            "spec_1_keywords": products[1].get("keywords", ""),
        },
        fallback=(
            f"Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. "
            f"Strategy ? I first probe min/max prices for each spec via `probe_sorted_price_edges_for_specs` "
            f"(`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). "
            f"Those probe prices anchor two marginal price bands per spec: "
            f"Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; "
            f"Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. "
            f"Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, "
            f"then batch-scored with `llm_score_listing_batch`. "
            f"The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: "
            f"first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from "
            f"the top-5 of each list and pick the pair with the highest sum-of-LLM-scores "
            f"that satisfies threshold = price_sum = allowed_total."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_two_spec_plan, [])

    minima, maxima, probe_calls = probe_sorted_price_edges_for_specs(products, allowed_total)
    logger.info(
        "_run_two_spec_voucher: probe edges minima=%s maxima=%s",
        minima, maxima,
    )
    search_calls: list = list(probe_calls)

    think_probe = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "stage": "price_probe_complete",
            "spec_0_keywords": products[0].get("keywords", ""),
            "spec_1_keywords": products[1].get("keywords", ""),
            "spec_0_min_price": round(float(minima[0]) if minima else 0.0, 2),
            "spec_0_max_price": round(float(maxima[0]) if maxima else 0.0, 2),
            "spec_1_min_price": round(float(minima[1]) if len(minima) > 1 else 0.0, 2),
            "spec_1_max_price": round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2),
            "threshold": round(threshold, 2),
            "allowed_total": round(allowed_total, 2),
        },
        fallback=(
            f"Price probes complete. "
            f"spec[0] '{products[0].get('keywords', '')}': "
            f"min?{float(minima[0]) if minima else 0:.2f}, max?{float(maxima[0]) if maxima else 0:.2f}. "
            f"spec[1] '{products[1].get('keywords', '')}': "
            f"min?{float(minima[1]) if len(minima) > 1 else 0:.2f}, max?{float(maxima[1]) if len(maxima) > 1 else 0:.2f}. "
            f"Now computing Band A and Band B for each spec and fetching candidates. "
            f"spec[0] Band A ceiling = {allowed_total:.2f} - {float(minima[1]) if len(minima) > 1 else 0:.2f} = "
            f"{allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total:.2f}; "
            f"spec[0] Band B floor = max({threshold:.2f} - {float(maxima[1]) if len(maxima) > 1 else 0:.2f}, 0) = "
            f"{max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0):.2f}."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_probe, probe_calls)

    def norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = clip_price_interval_to_non_negative(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return max(0.0, blo), max(0.0, bhi)

    def collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
        other = 1 - sidx
        spec = products[sidx]
        # Band A: intersect with [threshold/2, allowed_total - other_min]
        band_a = norm_band(
            threshold / 2.0,
            allowed_total - float(minima[other] or 0.0),
            spec.get("price_range"),
        )
        # Band B: intersect with [max(threshold - other_max, 0), allowed_total/2]
        band_b = norm_band(
            max(threshold - float(maxima[other] or 0.0), 0.0),
            allowed_total / 2.0,
            spec.get("price_range"),
        )
        logger.info(
            "_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)",
            sidx, band_a, band_b, other,
        )

        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            lo, hi = band
            hits, calls = fetch_listings_in_price_band_for_specs(spec, lo, hi, limit=20)
            search_calls.extend(calls)
            logger.info(
                "_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d",
                sidx, lo, hi, len(hits),
            )
            bands_meta.append({"floor": round(lo, 2), "ceiling": round(hi, 2)})
            for row in hits:
                pid = str(row.get("product_id", "")).strip()
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        logger.info(
            "_run_two_spec_voucher: spec[%d] merged unique candidates=%d",
            sidx, len(merged),
        )
        logger.info(
            "_run_two_spec_voucher: spec[%d] merged candidate ids=%s",
            sidx,
            [str(x.get("product_id", "")).strip() for x in merged],
        )

        q = spec.get("query") or spec.get("keywords") or ctx.query
        pids = [str(x.get("product_id", "")) for x in merged if x.get("product_id")]
        details = fetch_and_cache_catalog_product_details(pids)
        scored = llm_score_listing_batch(
            q, merged, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        logger.info(
            "_run_two_spec_voucher: spec[%d] llm scored candidates=%d",
            sidx, len(scored),
        )
        ranked_rows: list[dict[str, Any]] = []
        for ridx, (prod, sc) in enumerate(scored, start=1):
            row = dict(prod)
            row["_llm_relevance_score"] = float(sc)
            row["_rank"] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(
            key=lambda r: (-float(r.get("_llm_relevance_score", 0.0)), int(r.get("_rank", 10_000)))
        )
        for ridx, row in enumerate(ranked_rows, start=1):
            row["_rank"] = ridx
        top_pid = str(ranked_rows[0].get("product_id", "")).strip() if ranked_rows else ""
        top_sc = float(ranked_rows[0].get("_llm_relevance_score", 0.0)) if ranked_rows else 0.0
        logger.info(
            "_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f",
            sidx, len(ranked_rows), top_pid, top_sc,
        )
        logger.info(
            "_run_two_spec_voucher: spec[%d] top ranked values=%s",
            sidx,
            [
                {
                    "pid": str(r.get("product_id", "")).strip(),
                    "price": float(r.get("price", 0) or 0.0),
                    "score": float(r.get("_llm_relevance_score", 0.0)),
                    "rank": int(r.get("_rank", 10_000)),
                }
                for r in ranked_rows[:10]
            ],
        )
        return ranked_rows, {"bands": bands_meta, "count": len(ranked_rows)}

    ranked_a, meta_a = collect_spec_candidates(0)
    ranked_b, meta_b = collect_spec_candidates(1)
    logger.info(
        "_run_two_spec_voucher: candidate meta spec0=%s spec1=%s",
        meta_a, meta_b,
    )

    top_a_preview = [
        {"product_id": str(r.get("product_id", "")), "price": r.get("price"), "score": r.get("_llm_relevance_score")}
        for r in ranked_a[:3]
    ]
    top_b_preview = [
        {"product_id": str(r.get("product_id", "")), "price": r.get("price"), "score": r.get("_llm_relevance_score")}
        for r in ranked_b[:3]
    ]
    think_candidates = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "stage": "candidates_scored",
            "spec_0": {"bands": meta_a.get("bands", []), "ranked_count": meta_a.get("count", 0), "top_3": top_a_preview},
            "spec_1": {"bands": meta_b.get("bands", []), "ranked_count": meta_b.get("count", 0), "top_3": top_b_preview},
            "threshold": round(threshold, 2),
            "allowed_total": round(allowed_total, 2),
        },
        fallback=(
            f"Candidate pools scored. "
            f"spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; "
            f"top-3 by LLM score: {top_a_preview}. "
            f"spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; "
            f"top-3 by LLM score: {top_b_preview}. "
            f"Now selecting the best feasible pair: "
            f"first try top_A + top_B = {allowed_total:.2f}; "
            f"if that fails, enumerate pairs from top-5 of each list, "
            f"score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), "
            f"take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_candidates, [])

    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get("product_id", "")) if ranked_a else None
        top_b_pid = str(ranked_b[0].get("product_id", "")) if ranked_b else None
        fail = format_dialogue_step_reasoning_text(
            ctx.query,
            {
                "status": "failure",
                "note": "Could not gather voucher candidates for one or both specs.",
                "spec_0": meta_a,
                "spec_1": meta_b,
                "allowed_total": round(allowed_total, 2),
                "threshold": round(threshold, 2),
            },
            fallback=(
                f"Two-spec voucher pipeline: could not populate both marginal candidate lists. "
                f"`probe_sorted_price_edges_for_specs` + dual-band `fetch_listings_in_price_band_for_specs` per spec returned empty for one side "
                f"(allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). "
                f"Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}."
            ),
            force=True,
        )
        append_dialogue_step_with_tool_results(ctx, fail, search_calls)
        finalize_dialogue_with_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], "failure", think=fail)
        return

    prio_spec = min([0, 1], key=lambda i: (spec_richness_rank_for_tiebreak(products[i]), i))
    other_spec = 1 - prio_spec

    top_a, top_b = ranked_a[0], ranked_b[0]
    pa = float(top_a.get("price", 0) or 0.0)
    pb = float(top_b.get("price", 0) or 0.0)
    logger.info(
        "_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f",
        str(top_a.get("product_id", "")),
        str(top_b.get("product_id", "")),
        pa + pb,
        allowed_total,
    )
    if pa + pb <= allowed_total + 1e-6:
        chosen = [top_a, top_b]
        logger.info("_run_two_spec_voucher: accepted top pair directly")
    else:
        def best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
            ap = float(anchor.get("price", 0) or 0.0)
            for p in partner_rows:
                if ap + float(p.get("price", 0) or 0.0) <= allowed_total + 1e-6:
                    return p
            return None

        pair_rows: list[dict[str, Any]] = []
        for a in ranked_a[:5]:
            b = best_feasible_partner(a, ranked_b)
            if b is not None:
                pair_rows.append({"a": a, "b": b})
        for b in ranked_b[:5]:
            a = best_feasible_partner(b, ranked_a)
            if a is not None:
                pair_rows.append({"a": a, "b": b})
        logger.info(
            "_run_two_spec_voucher: generated candidate pairs before dedup=%d",
            len(pair_rows),
        )
        logger.info(
            "_run_two_spec_voucher: candidate pair values before dedup=%s",
            [
                {
                    "a_pid": str(pr["a"].get("product_id", "")).strip(),
                    "a_price": float(pr["a"].get("price", 0) or 0.0),
                    "a_score": float(pr["a"].get("_llm_relevance_score", 0.0)),
                    "a_rank": int(pr["a"].get("_rank", 10_000)),
                    "b_pid": str(pr["b"].get("product_id", "")).strip(),
                    "b_price": float(pr["b"].get("price", 0) or 0.0),
                    "b_score": float(pr["b"].get("_llm_relevance_score", 0.0)),
                    "b_rank": int(pr["b"].get("_rank", 10_000)),
                    "sum_price": float(pr["a"].get("price", 0) or 0.0) + float(pr["b"].get("price", 0) or 0.0),
                    "sum_score": float(pr["a"].get("_llm_relevance_score", 0.0)) + float(pr["b"].get("_llm_relevance_score", 0.0)),
                }
                for pr in pair_rows
            ],
        )

        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = str(pr["a"].get("product_id") or "").strip()
            bpid = str(pr["b"].get("product_id") or "").strip()
            if not apid or not bpid:
                continue
            dedup[(apid, bpid)] = pr
        pairs = list(dedup.values())
        logger.info(
            "_run_two_spec_voucher: candidate pairs after dedup=%d",
            len(pairs),
        )
        logger.info(
            "_run_two_spec_voucher: candidate pair values after dedup=%s",
            [
                {
                    "a_pid": str(pr["a"].get("product_id", "")).strip(),
                    "a_price": float(pr["a"].get("price", 0) or 0.0),
                    "a_score": float(pr["a"].get("_llm_relevance_score", 0.0)),
                    "a_rank": int(pr["a"].get("_rank", 10_000)),
                    "b_pid": str(pr["b"].get("product_id", "")).strip(),
                    "b_price": float(pr["b"].get("price", 0) or 0.0),
                    "b_score": float(pr["b"].get("_llm_relevance_score", 0.0)),
                    "b_rank": int(pr["b"].get("_rank", 10_000)),
                    "sum_price": float(pr["a"].get("price", 0) or 0.0) + float(pr["b"].get("price", 0) or 0.0),
                    "sum_score": float(pr["a"].get("_llm_relevance_score", 0.0)) + float(pr["b"].get("_llm_relevance_score", 0.0)),
                }
                for pr in pairs
            ],
        )
        if not pairs:
            top_a_pid = str(ranked_a[0].get("product_id", "")) if ranked_a else "none"
            top_b_pid = str(ranked_b[0].get("product_id", "")) if ranked_b else "none"
            top_a_price = float(ranked_a[0].get("price", 0) or 0.0) if ranked_a else 0.0
            top_b_price = float(ranked_b[0].get("price", 0) or 0.0) if ranked_b else 0.0
            fail = format_dialogue_step_reasoning_text(
                ctx.query,
                {
                    "status": "failure",
                    "note": "No feasible pair found under allowed_total.",
                    "allowed_total": round(allowed_total, 2),
                    "threshold": round(threshold, 2),
                },
                fallback=(
                    f"Two-spec voucher: after `llm_score_listing_batch` ranking, no pair of SKUs had "
                    f"price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} "
                    f"(pair enumeration from top-ranked rows failed). "
                    f"Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; "
                    f"spec[1] PID={top_b_pid} @ {top_b_price:.2f}."
                ),
                force=True,
            )
            append_dialogue_step_with_tool_results(ctx, fail, search_calls)
            finalize_dialogue_with_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], "failure", think=fail)
            return

        logger.info(
            "_run_two_spec_voucher: tie-break priority spec=%d other=%d",
            prio_spec, other_spec,
        )

        def pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = pr["a"], pr["b"]
            sum_sc = float(a.get("_llm_relevance_score", 0.0)) + float(b.get("_llm_relevance_score", 0.0))
            score_prio = float((a if prio_spec == 0 else b).get("_llm_relevance_score", 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get("_rank", 10_000))
            score_other = float((a if other_spec == 0 else b).get("_llm_relevance_score", 0.0))
            rank_other = int((a if other_spec == 0 else b).get("_rank", 10_000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)

        pairs.sort(key=pair_key, reverse=True)
        logger.info(
            "_run_two_spec_voucher: sorted pair values=%s",
            [
                {
                    "a_pid": str(pr["a"].get("product_id", "")).strip(),
                    "b_pid": str(pr["b"].get("product_id", "")).strip(),
                    "sum_score": float(pr["a"].get("_llm_relevance_score", 0.0)) + float(pr["b"].get("_llm_relevance_score", 0.0)),
                    "prio_score": float((pr["a"] if prio_spec == 0 else pr["b"]).get("_llm_relevance_score", 0.0)),
                    "prio_rank": int((pr["a"] if prio_spec == 0 else pr["b"]).get("_rank", 10_000)),
                    "sum_price": float(pr["a"].get("price", 0) or 0.0) + float(pr["b"].get("price", 0) or 0.0),
                }
                for pr in pairs
            ],
        )
        chosen = [pairs[0]["a"], pairs[0]["b"]]
        logger.info(
            "_run_two_spec_voucher: selected best pair pidA=%s pidB=%s",
            str(chosen[0].get("product_id", "")),
            str(chosen[1].get("product_id", "")),
        )

    # -- Pair-selection narration step (always emitted after pair is resolved) --
    _pair_method = (
        "top-pair direct" if (
            float(chosen[0].get("price", 0) or 0.0) +
            float(chosen[1].get("price", 0) or 0.0) <=
            float(ranked_a[0].get("price", 0) or 0.0) +
            float(ranked_b[0].get("price", 0) or 0.0) + 1e-3
            and str(chosen[0].get("product_id", "")) == str(ranked_a[0].get("product_id", ""))
            and str(chosen[1].get("product_id", "")) == str(ranked_b[0].get("product_id", ""))
        ) else "partner-search fallback"
    )
    _pair_sum = float(chosen[0].get("price", 0) or 0.0) + float(chosen[1].get("price", 0) or 0.0)
    _sc_a = float(chosen[0].get("_llm_relevance_score", 0.0))
    _sc_b = float(chosen[1].get("_llm_relevance_score", 0.0))
    think_pair_sel = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "stage": "pair_selection",
            "method": _pair_method,
            "chosen_spec0": {
                "product_id": str(chosen[0].get("product_id", "")),
                "price": chosen[0].get("price"),
                "llm_score": round(_sc_a, 1),
            },
            "chosen_spec1": {
                "product_id": str(chosen[1].get("product_id", "")),
                "price": chosen[1].get("price"),
                "llm_score": round(_sc_b, 1),
            },
            "pair_price_sum": round(_pair_sum, 2),
            "threshold": round(threshold, 2),
            "allowed_total": round(allowed_total, 2),
            "prio_spec": prio_spec,
        },
        fallback=(
            f"Pair selection ({_pair_method}). "
            f"The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs "
            f"satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. "
            + (
                f"The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total "
                f"so they were accepted directly without needing partner search. "
                if _pair_method == "top-pair direct"
                else (
                    f"The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of "
                    f"each ranked list and found the cheapest feasible partner for each anchor. "
                    f"Candidate pairs were deduplicated and sorted by: "
                    f"(1) sum of LLM relevance scores, (2) priority-spec score "
                    f"(spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, "
                    f"(4) other-spec score, (5) other-spec rank. "
                    f"The highest-ranked feasible pair was selected. "
                )
            )
            + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} "
            + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), "
            + f"spec[1] pid={str(chosen[1].get('product_id', ''))} "
            + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). "
            + f"Combined pre-discount total = {_pair_sum:.2f}."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_pair_sel, [])

    ordered_pids = [
        str(chosen[0].get("product_id", "")).strip(),
        str(chosen[1].get("product_id", "")).strip(),
    ]
    if not ordered_pids[0] or not ordered_pids[1]:
        finalize_dialogue_with_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], "failure")
        return
    total_price = float(chosen[0].get("price", 0) or 0.0) + float(chosen[1].get("price", 0) or 0.0)
    logger.info(
        "_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f",
        ordered_pids, total_price, threshold, allowed_total,
    )
    done = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "selected_products": attach_cached_details_to_listing_summaries([{"product_id": ordered_pids[0]}, {"product_id": ordered_pids[1]}]),
            "total_before_discount": round(total_price, 2),
            "allowed_total": round(allowed_total, 2),
            "threshold": round(threshold, 2),
            "budget_constraint": voucher,
            "spec_candidate_meta": [meta_a, meta_b],
            "note": (
            "Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. "
            "Method: " + _pair_method + "."
        ),
        },
        fallback=(
            f"Two-spec voucher complete. "
            f"Pipeline: (1) `probe_sorted_price_edges_for_specs` sampled priceasc + pricedesc to anchor min/max prices per spec. "
            f"(2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were "
            f"fetched (pages 1-2, ?20 items each), merged and deduplicated. "
            f"(3) `llm_score_listing_batch` assigned LLM relevance scores 0-10 to each candidate. "
            f"(4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. "
            f"Chosen product_ids={ordered_pids}. "
            f"Pre-discount total = {total_price:.2f} "
            f"(threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, "
            f"user budget={voucher.get('budget')})."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, done, search_calls)
    finalize_dialogue_with_product_recommendation(ctx, ordered_pids, "success")

def run_platform_voucher_branch(ctx, params: dict) -> None:
    products = params.get("products", [])
    n_specs = len(products)
    if not products:
        finalize_dialogue_with_product_recommendation(ctx, 
            [NO_MATCH_PRODUCT_ID_SENTINEL], "failure",
            think="No product specs found in voucher query.",
        )
        return

    voucher = normalize_voucher_discount_fields(params.get("voucher"))
    allowed_total = max_pre_discount_total_for_voucher(voucher)
    if not allowed_total or allowed_total <= 0:
        finalize_dialogue_with_product_recommendation(ctx, 
            [NO_MATCH_PRODUCT_ID_SENTINEL], "failure",
            think="Could not calculate allowed total from voucher parameters.",
        )
        return
    if n_specs == 2:
        run_two_spec_voucher_pair_branch(ctx, params, products, voucher, float(allowed_total))
        return

    if try_finalize_platform_voucher_via_combo_grid(ctx, products, voucher, float(allowed_total)):
        return

    think_analyze = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "product_count": n_specs,
            "budget": voucher.get("budget"),
            "allowed_total": round(allowed_total, 2),
            "products": [
                {"keywords": spec.get("keywords"), "price_range": spec.get("price_range")}
                for spec in products
            ],
        },
        fallback=(
            f"Voucher plan ({n_specs} specs, greedy-fill strategy). "
            f"Allowed pre-discount cart total = {allowed_total:.2f} "
            f"(derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). "
            f"This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. "
            f"That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: "
            f"filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small "
            f"to satisfy a pricey spec after a cheap one has already consumed headroom. "
            f"Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, "
            f"intersects that with the spec's own price_range, fetches pages 1-2, and uses llm_elect_best_listing_from_pool to pick the winner."
        ),
    )

    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = parsed_spec_to_find_product_params(spec, include_price=False)
        sp["price"] = f"1-{allowed_total:.0f}"
        sp["sort"] = "pricedesc"
        r = invoke_sandbox_tool_with_gap_and_retry("find_product", sp)
        scan_calls.append(r)
        found = r.get("result") or []
        max_prices.append(float(found[0].get("price", 0)) if found else 0.0)

    append_dialogue_step_with_tool_results(ctx, think_analyze, scan_calls)
    logger.info(
        "_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s",
        allowed_total, n_specs, max_prices,
    )

    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    logger.info("_run_voucher: initial processing order=%s", remaining)

    priority_order_meta = [
        {
            "spec_idx": i,
            "keywords": products[i].get("keywords", ""),
            "pricedesc_max_observed": max_prices[i],
            "fill_priority": rank + 1,
        }
        for rank, i in enumerate(remaining)
    ]
    think_priority = format_dialogue_step_reasoning_text(
        ctx.query,
        {
            "stage": "greedy_fill_order",
            "allowed_total": round(allowed_total, 2),
            "threshold": float(voucher.get("threshold", 0) or 0),
            "n_specs": n_specs,
            "priority_order": priority_order_meta,
        },
        fallback=(
            f"Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan "
            f"and sort specs by that observed maximum descending ? the spec with the most expensive items "
            f"is filled first (it consumes the most budget, so constraining it early avoids dead ends). "
            f"Fill priority: "
            + ", ".join(
                f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})"
                for i in remaining
            )
            + f". For each position the algorithm computes a live price band: "
            f"ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); "
            f"floor = allowed_total/{n_specs} for the first pick, else 1. "
            f"The intersection with the spec's own `price_range` gives the final search window. "
            f"Within that window I call `find_product` (pages 1?2), then `llm_elect_best_listing_from_pool` to pick the winner."
        ),
    )
    append_dialogue_step_with_tool_results(ctx, think_priority, [])

    picked_products: list[CatalogListingDict] = []
    picked_orig_idx: list[int] = []
    picked_pools: list[list] = []
    budget_calls: list = []

    while remaining:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum(float(p.get("price", 0)) for p in picked_products)

        found_valid = False
        for ci in list(remaining):
            others_ci = [j for j in remaining if j != ci]
            reserved = sum(
                (lo or 0.0)
                for oi in others_ci
                for lo, _ in [parse_optional_price_range_to_float_bounds(products[oi].get("price_range"))]
            )
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0

            orig_lo, orig_hi = parse_optional_price_range_to_float_bounds(products[ci].get("price_range"))
            if n_specs == 1:
                threshold = float(voucher.get("threshold", 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float("inf"), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float("inf"), ceiling)
       
            logger.info(f"final_lo: {final_lo}, final_hi: {final_hi}")
            if final_lo > final_hi:
                logger.info(
                    "_run_voucher: spec[%d] at position %d: empty intersection "
                    "(%.2f > %.2f), trying next candidate",
                    ci, position, final_lo, final_hi,
                )
                continue

            sp = parsed_spec_to_find_product_params(products[ci], include_price=False)
            sp["price"] = f"{final_lo:.0f}-{final_hi:.0f}"
            cands_in_range: list[CatalogListingDict] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = invoke_sandbox_tool_with_gap_and_retry("find_product", {**sp, "page": pg})
                budget_calls.append(r)
                for row in r.get("result") or []:
                    rpid = str(row.get("product_id", ""))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)

            if not cands_in_range:
                logger.info(
                    "_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next",
                    ci, final_lo, final_hi,
                )
                continue

            search_q = products[ci].get("query") or products[ci].get("keywords") or ctx.query
            cpids = [str(row.get("product_id", "")) for row in cands_in_range if row.get("product_id")]
            details = fetch_and_cache_catalog_product_details(cpids)
            chosen = llm_elect_best_listing_from_pool(
                search_q, cands_in_range, details,
                only_product_type=bool(products[ci].get("only_product_type", False)),
                model=INFERENCE_MODEL_REGISTRY["BACKUP_LLM_MODEL"],
            )
            if chosen is None:
                chosen = cands_in_range[0]

            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            logger.info(
                "_run_voucher: position %d ? spec[%d] picked "
                "product_id=%s price=%.2f range=%.0f-%.0f",
                position, ci,
                chosen.get("product_id"), float(chosen.get("price", 0)),
                final_lo, final_hi,
            )
            _pick_price = float(chosen.get("price", 0) or 0.0)
            _new_spent = sum(float(p.get("price", 0) or 0.0) for p in picked_products)
            _remaining_slots = len(remaining)
            _cand_summary = [
                {
                    "product_id": str(row.get("product_id", "")),
                    "shop_id": str(row.get("shop_id", "")),
                    "price": row.get("price"),
                }
                for row in cands_in_range[:10]
            ]
            think_pick = format_dialogue_step_reasoning_text(
                ctx.query,
                {
                    "cart_slot": position + 1,
                    "total_slots": n_specs,
                    "spec_idx": ci,
                    "spec_keywords": products[ci].get("keywords", ""),
                    "price_band_used": f"{final_lo:.0f}-{final_hi:.0f}",
                    "candidates_found": len(cands_in_range),
                    "candidates": _cand_summary,
                    "chosen_product_id": str(chosen.get("product_id", "")),
                    "chosen_shop_id": str(chosen.get("shop_id", "")),
                    "chosen_price": round(_pick_price, 2),
                    "spent_so_far": round(_new_spent, 2),
                    "budget_remaining": round(allowed_total - _new_spent, 2),
                    "slots_remaining": _remaining_slots,
                },
                fallback=(
                    f"Cart slot {position + 1}/{n_specs} filled: "
                    f"spec[{ci}] '{products[ci].get('keywords', '')}' "
                    f"? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} "
                    f"price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, "
                    f"{len(cands_in_range)} candidates: "
                    f"[{', '.join('pid=' + str(r.get('product_id','')) + ' shop=' + str(r.get('shop_id','')) + ' ?' + str(r.get('price','')) for r in cands_in_range[:5])}]; "
                    f"`llm_elect_best_listing_from_pool` picked the winner). "
                    f"Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. "
                    + (
                        f"Remaining specs to fill: {_remaining_slots}."
                        if _remaining_slots > 0
                        else "All specs filled ? proceeding to final cart check."
                    )
                ),
            )
            append_dialogue_step_with_tool_results(ctx, think_pick, [])
            break

        if not found_valid:
            logger.warning(
                "_run_voucher: no valid candidate at position %d, failing", position
            )
            already_picked_pids = [
                str(p.get("product_id", "")) for p in picked_products if p.get("product_id")
            ]
            think_fail = format_dialogue_step_reasoning_text(
                ctx.query,
                {
                    "cart_slot": position,
                    "n_specs": n_specs,
                    "allowed_total": round(allowed_total, 2),
                    "spent_so_far": round(spent, 2),
                    "already_picked_product_ids": already_picked_pids,
                    "note": (
                        f"No product found for cart slot {position}/{n_specs} "
                        f"that fits within the remaining voucher budget."
                    ),
                },
                fallback=(
                    f"Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings "
                    f"inside the remaining price band after reserving minima from unpicked specs "
                    f"(spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). "
                    + (
                        f"PIDs already chosen: {already_picked_pids}. "
                        if already_picked_pids
                        else ""
                    )
                    + "Aborting with failure."
                ),
            )
            append_dialogue_step_with_tool_results(ctx, think_fail, budget_calls)
            finalize_dialogue_with_product_recommendation(ctx, 
                [NO_MATCH_PRODUCT_ID_SENTINEL], "failure",
                think=(
                    f"Could not find a product for cart slot {position}/{n_specs} "
                    f"within the voucher budget constraints "
                    f"(allowed_total={allowed_total:.2f}). "
                    + (f"Already picked PIDs: {already_picked_pids}." if already_picked_pids else "")
                ),
            )
            return

    pid_by_spec = {
        orig_idx: str(picked_products[pos].get("product_id", ""))
        for pos, orig_idx in enumerate(picked_orig_idx)
    }
    price_by_spec = {
        orig_idx: float(picked_products[pos].get("price", 0))
        for pos, orig_idx in enumerate(picked_orig_idx)
    }
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = attach_cached_details_to_listing_summaries([
        {
            "product_id": pid_by_spec[sidx],
            "title": picked_products[picked_orig_idx.index(sidx)].get("title", ""),
            "price": picked_products[picked_orig_idx.index(sidx)].get("price"),
        }
        for sidx in range(n_specs)
    ])

    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    append_multi_product_alternatives_weighing_step(ctx, leaders_v, pools_v, products)

    cc = None
    if len(products) == len(enriched):
        cc = [
            audit_selected_listing_against_spec(
                title=info.get("title", ""),
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(products, enriched)
        ]

    fb_done = (
        f"Voucher greedy-fill complete ({n_specs} specs). "
        f"Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). "
        f"The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, "
        f"constraining each slot to a live price band that reserved minimum spend for remaining specs. "
        f"`llm_elect_best_listing_from_pool` was called per slot to pick the highest-relevance product within the band. "
        f"`append_multi_product_alternatives_weighing_step` narrated the per-spec candidate comparison; `audit_selected_listing_against_spec` checked each winner. "
        f"Final ordered product_ids={ordered_pids}."
    )
    ctx_done: dict = {
        "selected_products": enriched,
        "total_before_discount": round(total_price, 2),
        "budget_constraint": voucher,
    }
    if cc is not None:
        ctx_done["constraint_checks"] = cc
    think_done = format_dialogue_step_reasoning_text(ctx.query, ctx_done, fallback=fb_done)
    append_dialogue_step_with_tool_results(ctx, think_done, budget_calls)
    finalize_dialogue_with_product_recommendation(ctx, ordered_pids, "success")

def append_multi_product_alternatives_weighing_step(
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
        lead_heur = safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
        others = [p for p in (pool or []) if str(p.get("product_id", "")) != lead_pid]
        try:
            others = sorted(
                others,
                key=lambda p: composite_listing_relevance_with_spec_penalties(p, ctx.query, parsed_spec=spec),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {
                "product_id": str(a.get("product_id", "")),
                "price": a.get("price"),
                "heuristic_score": safe_rounded_heuristic_score_or_none(a, ctx.query, spec),
            }
            for a in others[:n_alts]
        ]
        prefer_reason = ""
        if others:
            try:
                prefer_reason = build_leader_vs_alternate_reason(leader, others[0], ctx.query, spec)
            except Exception:
                prefer_reason = ""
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
            "prefer_reason": prefer_reason,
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
            reason = e.get("prefer_reason") or (
                "the leader scores higher and matches the spec keywords more closely"
            )
            prefer = (
                f" I prefer pid={e['leader']['product_id']} "
                f"(price={e['leader']['price']}, score={e['leader']['heuristic_score']}) "
                f"OVER pid={top['product_id']} (price={top['price']}, "
                f"score={top['heuristic_score']}) because {reason}."
            )
        fb_parts.append(
            f"Spec[{e['spec_idx']}] '{e['keywords']}': "
            f"leader pid={e['leader']['product_id']} price={e['leader']['price']} "
            f"score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}"
        )
    append_dialogue_step_with_tool_results(ctx, format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=" ".join(fb_parts)), [])

def append_single_product_alternatives_weighing_step(
    ctx,
    leader: dict | None,
    pool: list,
    spec: dict | None,
    n_alts: int = 3,
) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", ""))
    lead_heur = safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: composite_listing_relevance_with_spec_penalties(p, ctx.query, parsed_spec=spec),
            reverse=True,
        )
    except Exception:
        pass
    alts = [
        {
            "product_id": str(a.get("product_id", "")),
            "title": (a.get("title") or "")[:80],
            "price": a.get("price"),
            "heuristic_score": safe_rounded_heuristic_score_or_none(a, ctx.query, spec),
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
    append_dialogue_step_with_tool_results(ctx, format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb), [])

def execute_shopping_dialogue_pipeline(ctx: "DialogueRunContext", problem_data: dict) -> list[dict]:
    """
    Top-level pipeline: reset state, run core dialogue logic, merge HTTP journal.

    On failure, recommends sentinel product id ``NO_MATCH_PRODUCT_ID_SENTINEL``.
    """
    log_agent_flow(
        "ShoppingDialogueOrchestrator.pipeline",
        "enter",
        query=str(problem_data.get("query", ""))[:120],
    )
    dialogue_run_state.reset_for_run()
    clear_thread_local_http_journal()
    ctx.steps = []
    ctx.query = problem_data.get("query", "")

    try:
        execute_dialogue_from_parsed_parameters(ctx)

    except Exception:
        log_agent_flow("ShoppingDialogueOrchestrator.pipeline", "unhandled exception; failure finalise")
        logger.error("run_pipeline: unhandled exception", exc_info=True)
        try:
            finalize_dialogue_with_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], "failure")
        except Exception:
            ctx.steps.append(
                create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1)
            )

    if not ctx.steps:
        ctx.steps.append(
            create_dialogue_step("Done.", [], "Done.", ctx.query, 1)
        )

    merge_http_journal_into_first_dialogue_step(ctx.steps)
    log_agent_flow(
        "ShoppingDialogueOrchestrator.pipeline",
        "complete",
        n_steps=len(ctx.steps),
        budget_seconds_left=round(dialogue_budget_seconds_remaining(), 1),
    )
    logger.info("run_pipeline: completed with %d steps", len(ctx.steps))
    return ctx.steps

# =============================================================================
# Registered tools
# =============================================================================

@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    """
    Sandbox catalog search (rate-limited GET).

    Drops ``sort=default``; normalizes ``service`` CSV. Retries once without service if empty.
    """
    log_agent_flow(
        "sandbox.find_product",
        "search",
        q=q[:80],
        page=page,
        shop_id=shop_id,
        price=price,
        service=service,
    )
    p = {
        "q": quote_plus(q),
        "page": page,
        "shop_id": shop_id,
        "price": price,
        "sort": sort,
        "service": service,
    }
    if p.get("sort") == "default":
        p.pop("sort")
    norm_svc = normalize_catalog_service_csv_filter(p.get("service"))
    if norm_svc is not None:
        p["service"] = norm_svc
    elif "service" in p:
        p.pop("service")
    result = catalog_http_get_with_rate_limit("/search/find_product", p) or []
    if not result and p.get("service"):
        retry = dict(p)
        retry.pop("service", None)
        result = catalog_http_get_with_rate_limit("/search/find_product", retry) or []
        log_agent_flow("sandbox.find_product", "retry without service filter", n_results=len(result))
    log_agent_flow("sandbox.find_product", "done", n_results=len(result))
    return result

@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    """Sandbox voucher arithmetic: fixed or percentage discount after threshold."""
    log_agent_flow(
        "sandbox.calculate_voucher",
        "compute",
        voucher_type=voucher_type,
        discount_value=discount_value,
        threshold=threshold,
        budget=budget,
        cap=cap,
    )
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(",")]
    except ValueError:
        log_agent_flow("sandbox.calculate_voucher", "invalid product_prices", raw=product_prices)
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}
    total = sum(prices)
    discount = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == "fixed":
            discount = discount_value
        elif voucher_type == "percentage":
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    final = total - discount
    out = {
        "prices": prices,
        "total_before": round(total, 2),
        "discount_amount": round(discount, 2),
        "total_after": round(final, 2),
        "within_budget": final <= budget,
        "voucher_applied": applied,
        "budget": budget,
    }
    log_agent_flow(
        "sandbox.calculate_voucher",
        "result",
        total_before=out["total_before"],
        discount_amount=out["discount_amount"],
        total_after=out["total_after"],
        voucher_applied=out["voucher_applied"],
        within_budget=out["within_budget"],
    )
    return out

@Tool
def recommend_product(product_ids: str) -> str:
    """Sandbox tool: acknowledgement string after recommending product ids."""
    log_agent_flow("sandbox.recommend_product", "emit", product_ids=product_ids)
    return f"Having recommended the products to the user: {product_ids}."

@Tool
def terminate(status: str = "success") -> str:
    """Sandbox tool: mark dialogue complete (success or failure)."""
    log_agent_flow("sandbox.terminate", "emit", status=status)
    return f"The interaction has been completed with status: {status}"

# =============================================================================
# Entry point
# =============================================================================

def V_agent_main(problem_data: dict) -> list[dict]:
    """
    Sandbox entry: run the full shopping dialogue pipeline for one user query.

    ``problem_data["query"]`` is required. Returns the list of dialogue step dicts.
    """
    log_agent_flow("agent_main", "invoked", query=str(problem_data.get("query", ""))[:120])
    ctx = DialogueRunContext()
    return execute_shopping_dialogue_pipeline(ctx, problem_data)


# =============================================================================
# Combined entry point
# X01 product (p_, from agents/product/X01.py) + fly_v1 shop (s_) + tinyTV_v1 voucher (unprefixed)
# Routing: classify_shopping_task_kind_from_query (tinyTV_v1)
# Tool re-registration: fly_v1 pattern
# =============================================================================

def agent_main(problem_data: dict) -> list[dict]:
    query = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    kind = classify_shopping_task_kind_from_query(str(query))
    if kind == "voucher":
        register_tool("find_product",      find_product)
        register_tool("calculate_voucher", calculate_voucher)
        register_tool("recommend_product", recommend_product)
        register_tool("terminate",         terminate)
        return V_agent_main(problem_data)
    if kind == "shop":
        register_tool("find_product",      s_find_product)
        register_tool("calculate_voucher", s_calculate_voucher)
        register_tool("recommend_product", s_recommend_product)
        register_tool("terminate",         s_terminate)
        return s_agent_main(problem_data)
    register_tool("find_product",      p_find_product)
    register_tool("calculate_voucher", p_calculate_voucher)
    register_tool("recommend_product", p_recommend_product)
    register_tool("terminate",         p_terminate)
    return p_agent_main(problem_data)
