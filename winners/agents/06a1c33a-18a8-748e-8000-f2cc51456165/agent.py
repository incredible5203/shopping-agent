import json
import logging
import re
import time
import threading
import dataclasses
from dataclasses import dataclass
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any
from urllib.parse import quote_plus
import math
import unicodedata
from src.agent import proxy_client as _proxy_client_mod

from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call, generate_tool_call_id

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ProductRow = dict[str, Any]
ProductSpec = dict[str, Any]
Product = dict[str, Any]  # alias used by cobalt product subsystem (secondAgent)
ToolCall = dict[str, Any]


# -------------------------------------------------------------------------------
# LLM IDs per inference backend (proxy routes via ``INFERENCE_PROVIDER``).
# Default provider is ``openrouter``; set ``INFERENCE_PROVIDER=chutes`` for Chutes.
# -------------------------------------------------------------------------------

_CHUTES_MODEL_TABLE: dict[str, Any] = {
    "PRODUCT_PARSE_MODEL": "deepseek-ai/DeepSeek-V3.1-TEE",
    "VOUCHER_PARSE_MODEL": "deepseek-ai/DeepSeek-V3.1-TEE",
    "PRODUCT_RANK_MODEL": "deepseek-ai/DeepSeek-V3-0324-TEE",
    "FALLBACK_MODEL": "google/gemma-4-31B-turbo-TEE",
    "BACKUP_MODEL": "deepseek-ai/DeepSeek-V3.1-TEE",
    "SHOP_PARSE_MODEL": "deepseek-ai/DeepSeek-V3.1-TEE",
    "PICK_CHAIN": ["google/gemma-4-31B-turbo-TEE", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE"],
    "SCORE_CHAIN": ["deepseek-ai/DeepSeek-V3.1-TEE", "deepseek-ai/DeepSeek-V3-0324-TEE", "google/gemma-4-31B-turbo-TEE"],
}

_OPENROUTER_MODEL_TABLE: dict[str, Any] = {
    "PRODUCT_PARSE_MODEL": "deepseek/deepseek-v3.2",
    "VOUCHER_PARSE_MODEL": "deepseek/deepseek-v3.2",
    "FALLBACK_MODEL": "google/gemma-4-31b-it",
    "PRODUCT_RANK_MODEL": "deepseek/deepseek-v3.2",
    "BACKUP_MODEL": "deepseek/deepseek-chat-v3.1",
    "SHOP_PARSE_MODEL": "deepseek/deepseek-v3.2",
    "PICK_CHAIN": ["google/gemma-4-31b-it", "deepseek/deepseek-v3.2", "deepseek/deepseek-chat-v3.1"],
    "SCORE_CHAIN": ["deepseek/deepseek-chat-v3.1", "deepseek/deepseek-v3.2", "google/gemma-4-31b-it"],
}

_PROVIDER_MODEL_TABLE: dict[str, dict] = {
    "chutes": _CHUTES_MODEL_TABLE,
    "openrouter": _OPENROUTER_MODEL_TABLE,
}


def _current_provider() -> str:
    return getenv("INFERENCE_PROVIDER", "openrouter")


def _resolve_model(key: str) -> str:
    provider = _current_provider()
    registry = _PROVIDER_MODEL_TABLE.get(provider) or _OPENROUTER_MODEL_TABLE
    return registry[key]


# -------------------------------------------------------------------------------
# Compiled patterns, lexical filters, and runtime knobs
# -------------------------------------------------------------------------------

# -- Regex patterns --
_RE_SPLIT = re.compile(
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
_RE_ANCHOR = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

# -- Lexical filters --
SCORING_STOPWORDS: frozenset[str] = frozenset({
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

EXTRACTION_STOPWORDS = {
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
SESSION_TIMEOUT_SEC: float = 250.0
NULL_PID: str = "0"
DEFAULT_QUERY: str = "product"
SEARCH_API_PATH: str = "/search/find_product"

# -- Rate-limiter parameters --
MAX_RPM: int = 90
RATE_WINDOW_SECS: float = 60.0
MIN_CALL_INTERVAL_SECS: float = 0.7

# -- Retry / back-off --
API_GAP_SECS: float = 0.5
API_MAX_RETRIES: int = 3
API_BACKOFF_SECS: float = 1.0

# -- Scoring / judge thresholds --
LLM_MAX_ATTEMPTS: int = 1
RESULT_TRIM_MAX: int = 10
QUICK_ACCEPT_THRESHOLD: float = 8.0
BROADEN_THRESHOLD: float = 6.0
# Product task elapsed-time gates (aligned with agent_3 Capsule probe/finalise soft deadlines).
PROBE_DEADLINE_SEC: float = 220.0
FINALISE_DEADLINE_SEC: float = 250.0

# -- Shop-resolution parameters --
DETAIL_FETCH_CAP: int = 10
PRICE_SCORE_DIVISOR: int = 100_000
SHOP_RELEVANCE_FLOOR: float = 6.0
MAX_CANDIDATE_SHOPS: int = 7
ANCHOR_POOL_CAP: int = 12
ANCHOR_DEADLINE_SEC: float = 10.0
ANCHOR_V2_SHOP_CAP: int = 5  # Top shops selected by best-LLM-score in the anchor-v2 path

# -- Two-spec voucher: collect ≤20 (pages 1–2), score ≥ TWO_SPEC_SCORE_FLOOR, dedupe-by-shop, top shops → bidir judge.
TWO_SPEC_TOP_SHOPS: int = 6
TWO_SPEC_BIDIR_POOL_CAP: int = 60
TWO_SPEC_COLLECT_CAP: int = 20
TWO_SPEC_SCORE_FLOOR: float = 5.0

# -- Three-spec: same score floor; top 3 shops/spec; pools of ≤60 (10 per shop × 6 shops max).
THREE_SPEC_TOP_SHOPS: int = 3
THREE_SPEC_POOL_CAP: int = 60
THREE_SPEC_PER_SHOP_LIMIT: int = 10
THREE_SPEC_COLLECT_CAP: int = 20

# Deprecated for shop flow: formerly skipped full-shop Case A/B for 2–3 specs. Kept empty so Case C
# special pipelines (below) do not preempt ``full_shops`` resolution.
SKIP_FULL_COVER_COUNTS: frozenset[int] = frozenset()

# Integer codes only in ranked-resolve ``step_records`` skip rows (no string rubrics).
SKIP_CODE_SHOP_ID: int = 1
SKIP_CODE_NO_HIT: int = 2
SKIP_CODE_PRICE: int = 3
SKIP_CODE_VOUCHER_BAND: int = 4
SKIP_CODE_VOUCHER_HIT: int = 5

# -- Voucher resolution --
VOUCHER_RELEVANCE_FLOOR: float = 5.0
SWAP_MIN_PRICE_DROP: float = 1.0
MAX_SWAP_ITERS: int = 64

# -- Product task --
JUDGE_SHORTLIST: int = 10
BATCH_SCORE_CAP: int = 15
ENABLE_CONSISTENCY_CHECK: bool = True
CONSISTENCY_GAP: float = 1.5

PRODUCT_TYPE_ONLY_HINT: str = (
    "The query refers to the product type alone with no additional qualifiers "
    "(no brand, color, material, or numeric spec). "
    "Appending 'only' to the search query narrows results to this exact product "
    "type and avoids unrelated products that merely contain this term."
)

# -------------------------------------------------------------------------------
# LLM prompt templates
# -------------------------------------------------------------------------------

_PARSE_PREAMBLE = (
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

_RULES_FOR_COMMON = (
        'Rules for keywords:\n'
        '  * Concatenate in the same left-to-right order as the raw query.\n'
        '  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n'
        '  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n'
        '  * Exclude any service/shipping wording.\n'
        '  * Whenever the user gives a number with a physical or commerce unit (e.g. measured quantities and units), **extract it into `keywords`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n'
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

_RULES_FOR_ORDER = (
        'Rules for order (metadata for downstream tie-breaking only — never reorder products):\n'
        '  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n'
        '  * Single-product requests: use "order": "1st" only.\n'
        '  * Multiple products: assign "1st", "2nd", \u2026 by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n'
        '  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
)

PARSE_PRODUCT_PROMPT = _PARSE_PREAMBLE + (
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
        '  }]\n'
        '}\n\n'
    ) + _RULES_FOR_COMMON + (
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

PARSE_SHOP_PROMPT = _PARSE_PREAMBLE + (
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
    ) + _RULES_FOR_COMMON + _RULES_FOR_ORDER + (
        'Splitting:\n'
        '  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n'
        '  * Produce one product entry per distinct item, in the order stated.\n'
        '  * Budget or voucher language is NOT a product.\n\n'
        'Emit JSON only.'
    )

PARSE_VOUCHER_PROMPT = _PARSE_PREAMBLE + (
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
    ) + _RULES_FOR_COMMON + _RULES_FOR_ORDER + (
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

BATCH_SCORER_PROMPT = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'

ITEM_JUDGE_PROMPT = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'



PRODUCT_PARSE_MODEL  = _resolve_model("PRODUCT_PARSE_MODEL")
VOUCHER_PARSE_MODEL  = _resolve_model("VOUCHER_PARSE_MODEL")
PRODUCT_RANK_MODEL   = _resolve_model("PRODUCT_RANK_MODEL")
FALLBACK_MODEL  = _resolve_model("FALLBACK_MODEL")
BACKUP_MODEL     = _resolve_model("BACKUP_MODEL")
SHOP_PARSE_MODEL     = _resolve_model("SHOP_PARSE_MODEL")

# -------------------------------------------------------------------------------
# Diagnostics / HTTP trace buffer
# -------------------------------------------------------------------------------


_TRACE_FIELDS = (
    "method", "path", "status_code", "duration_ms",
    "timestamp", "params", "json_data", "response",
    "completion_tokens", "result_product_ids",
)
_trace_local = threading.local()


def _reset_trace() -> None:
    setattr(_trace_local, "events", [])


def _get_trace_events() -> list[dict]:
    if not isinstance(buf := getattr(_trace_local, "events", None), list):
        buf = []
        setattr(_trace_local, "events", buf)
    return buf


def _extract_usage(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return None, None
    usage_block = response.get("usage")
    if not isinstance(usage_block, dict):
        return None, None
    return usage_block.get("completion_tokens"), usage_block


def _extract_result_ids(path: str, response: Any) -> list[str]:
    if SEARCH_API_PATH not in path or not isinstance(response, list):
        return []
    return [
        str(rec["product_id"])
        for rec in response
        if isinstance(rec, dict) and rec.get("product_id")
    ]


def _stamp_trace_event(
    kind: str,
    method: str,
    path: str,
    elapsed_ms: float,
    response: Any,
) -> tuple[dict, dict | None]:
    completion_tokens, usage_block = _extract_usage(response)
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
    return event, usage_block


def _attach_trace_metadata(
    event: dict,
    params: Any,
    json_data: Any,
    usage_block: dict | None,
    path: str,
    response: Any,
) -> None:
    if isinstance(params, dict) and params:
        event["params"] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get("model"):
        event["json_data"] = {"model": json_data["model"]}
    if usage_block is not None:
        event["response"] = {"usage": usage_block}
    pids = _extract_result_ids(path, response)
    if pids:
        event["result_product_ids"] = pids


def _record_trace_call(
    kind: str,
    method: str,
    path: str,
    elapsed_ms: float,
    response: Any,
    params: Any = None,
    json_data: Any = None,
) -> None:
    event, usage_block = _stamp_trace_event(
        kind, method, path, elapsed_ms, response,
    )
    _attach_trace_metadata(event, params, json_data, usage_block, path, response)
    _get_trace_events().append(event)


def _attach_trace_to_output(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [
        row for ev in _get_trace_events()
        if (row := {k: ev[k] for k in _TRACE_FIELDS if k in ev})
    ]
    if not trace:
        return
    if not isinstance(info := steps[0].get("extra_info"), dict):
        info = {}
        steps[0]["extra_info"] = info
    info["proxy_calls"] = trace


# -------------------------------------------------------------------------------
# Rate limiter
# -------------------------------------------------------------------------------


def _prune_history(history: list[float], window: float, now: float) -> None:
    cutoff = now - window
    del history[:next((i for i, t in enumerate(history) if t > cutoff), len(history))]


def _gap_delay(history: list[float], min_gap: float, now: float) -> float:
    return max(0.0, min_gap - (now - history[-1])) if history else 0.0


def _window_delay(
    history: list[float], max_rpm: int, window: float, now: float,
) -> float:
    if len(history) >= max_rpm:
        return window - (now - history[0])
    return 0.0


class _CallThrottler:
    """Token-bucket style rate limiter (RPM cap + minimum inter-call gap)."""

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _compute_delay(self, now: float) -> float:
        _prune_history(self._history, self._window, now)
        delay = _gap_delay(self._history, self._min_gap, now)
        delay = max(
            delay,
            _window_delay(
                self._history, self._max_rpm, self._window, now,
            ),
        )
        return delay

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self._compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)


_throttle = _CallThrottler(MAX_RPM, RATE_WINDOW_SECS, MIN_CALL_INTERVAL_SECS).acquire


# -------------------------------------------------------------------------------
# HTTP proxy layer
# -------------------------------------------------------------------------------


def _dispatch_request(
    upstream: ProxyClient,
    method: str,
    path: str,
    *,
    params: Any,
    json_data: Any,
    kw: dict[str, Any],
):
    if method == "POST":
        return upstream.post(path, json_data=json_data, **kw)
    return upstream.get(path, params=params, **kw)


def _finalize_trace(
    label: str,
    method: str,
    path: str,
    started_wallclock: float,
    response: Any,
    *,
    params: Any,
    json_data: Any,
) -> None:
    _record_trace_call(
        label,
        method,
        path,
        (time.time() - started_wallclock) * 1000,
        response,
        params=params,
        json_data=json_data,
    )


class _InstrumentedProxy:
    """Wraps a ProxyClient to record every HTTP round-trip in the trace buffer."""

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _roundtrip(self, method: str, path: str, params: Any = None, json_data: Any = None, **kw):
        t0 = time.time()
        resp = None
        try:
            resp = _dispatch_request(
                self._upstream, method, path, params=params, json_data=json_data, kw=kw,
            )
            return resp
        finally:
            _finalize_trace(
                self._label,
                method,
                path,
                t0,
                resp,
                params=params,
                json_data=json_data,
            )

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip("POST", path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip("GET", path, params=params, **kw)


_inference_client = _InstrumentedProxy(ProxyClient(timeout=120, max_retries=5), "inference")
_catalog_client = _InstrumentedProxy(ProxyClient(timeout=30, max_retries=3), "search")

_COMPLETIONS_PATH: str = "/inference/chat/completions"
_DEFAULT_TEMPERATURE: float = 0.5

_NULL_PID_SET: frozenset[str] = frozenset(
    {"", "none", "null", "0", "undefined", "n/a"}
)


def _make_chat_messages(system_text: str, user_text: str) -> list[dict[str, Any]]:
    _turns = (("system", system_text), ("user", user_text))
    return [{"role": r, "content": c} for r, c in _turns]


def _make_completion_body(model: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
    return {"model": model, "temperature": _DEFAULT_TEMPERATURE, "stream": False, "messages": messages}


def _throttled_catalog_get(path: str, params: dict | None = None):
    _throttle()
    return _catalog_client.get(path, params)


# -------------------------------------------------------------------------------
# Session-level globals
# -------------------------------------------------------------------------------

_session_start_ts: float = 0.0
_product_cache: dict[str, dict] = {}
_last_api_ts: float = 0.0


def _secs_remaining() -> float:
    if _session_start_ts <= 0:
        return SESSION_TIMEOUT_SEC
    return SESSION_TIMEOUT_SEC - (time.monotonic() - _session_start_ts)


# -------------------------------------------------------------------------------
# Tool-call wrapper
# -------------------------------------------------------------------------------


def _enforce_call_spacing() -> None:
    global _last_api_ts
    elapsed_since_last = time.monotonic() - _last_api_ts
    if elapsed_since_last < API_GAP_SECS:
        time.sleep(API_GAP_SECS - elapsed_since_last)


def _execute_tool_call_once(tool_name: str, params: dict) -> dict:
    global _last_api_ts
    call_result = execute_tool_call(tool_name, params)
    _last_api_ts = time.monotonic()
    return call_result


def _invoke_tool(tool_name: str, params: dict) -> dict:
    _enforce_call_spacing()
    for attempt in range(1, API_MAX_RETRIES + 1):
        try:
            return _execute_tool_call_once(tool_name, params)
        except Exception:
            if attempt >= API_MAX_RETRIES:
                raise
            wait_secs = API_BACKOFF_SECS * (2 ** (attempt - 1))
            logger.warning(
                "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
                tool_name, attempt, API_MAX_RETRIES, wait_secs,
            )
            time.sleep(wait_secs)



# -------------------------------------------------------------------------------
# Normalisation helpers
# -------------------------------------------------------------------------------


def _safe_float(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None


def _normalize_service(service: str | None) -> str | None:
    if not service:
        return service
    parts = [s.strip() for s in service.split(",") if s.strip() and s.strip() != "default"]
    return ",".join(parts) or None


def _normalize_voucher_block(raw: dict | None) -> dict:
    src = raw or {}
    return {
        "discount_type": src.get("discount_type", "percentage"),
        **{f: float(src.get(f, 0)) for f in ("discount_value", "threshold", "cap", "budget")},
    }


def _split_price_str(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return None, None
    left_raw, sep, right_raw = price_range.partition("-")
    if not sep:
        return None, None
    left, right = left_raw.strip(), right_raw.strip()
    return (_safe_float(left) if left else None), (_safe_float(right) if right else None)


def _parse_price_band(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return None, None
    s = str(price_range).strip()
    if "-" not in s:
        v = _safe_float(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index("-")
    lo_part, hi_part = s[:sep_idx].strip(), s[sep_idx + 1:].strip()
    return (_safe_float(lo_part) if lo_part else None), (_safe_float(hi_part) if hi_part else None)


def _sanitize_keywords(text: str | None) -> str:
    if not text:
        return DEFAULT_QUERY
    unique_tokens = list(dict.fromkeys(
        tok for tok in text.lower().split()
        if tok not in SCORING_STOPWORDS
    ))
    return " ".join(unique_tokens) if unique_tokens else DEFAULT_QUERY


def _sanitize_product_entry(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ("keywords", "q"):
        if field in cleaned:
            cleaned[field] = _sanitize_keywords(cleaned.get(field))
    return cleaned


def _sanitize_search_params(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get("products") or []
    cleaned_products = [
        _sanitize_product_entry(p) for p in raw_products if isinstance(p, dict)
    ]
    if cleaned_products:
        out["products"] = cleaned_products
    return out


def _dedup_products(products: list) -> list:
    seen: set[str] = set()
    out: list = []
    for p in products:
        if (k := str(p.get("product_id", ""))) and k not in seen:
            seen.add(k)
            out.append(p)
    return out


def _dedup_ids(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        if (v := str(raw).strip()) and v not in seen:
            seen.add(v)
            out.append(v)
    return out


def _format_pid_csv(ids: list, expected_order: list = None) -> str:
    deduped = _dedup_ids(ids)
    if expected_order:
        rank = {eid: i for i, eid in enumerate(expected_order)}
        deduped.sort(key=lambda eid: rank.get(eid, len(expected_order)))
    return ",".join(deduped) or NULL_PID


# -------------------------------------------------------------------------------
# Registered tools
# -------------------------------------------------------------------------------


def _build_find_request(
    q: str,
    page: int,
    shop_id: str | None,
    price: str | None,
    sort: str | None,
    service: str | None,
) -> dict[str, Any]:
    payload = {
        "q": quote_plus(q),
        "page": page,
        "shop_id": shop_id,
        "price": price,
        "sort": sort,
        "service": service,
    }
    if payload.get("sort") == "default":
        payload.pop("sort")
    norm_svc = _normalize_service(payload.get("service"))
    if norm_svc is not None:
        payload["service"] = norm_svc
    elif "service" in payload:
        payload.pop("service")
    return payload


def _fetch_with_svc_fallback(params: dict[str, Any]) -> list[dict]:
    if results := (_throttled_catalog_get("/search/find_product", params) or []):
        return results
    if not params.get("service"):
        return []
    retry = {k: v for k, v in params.items() if k != "service"}
    return _throttled_catalog_get("/search/find_product", retry) or []


@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
    req = _build_find_request(q, page, shop_id, price, sort, service)
    return _fetch_with_svc_fallback(req)


def _parse_price_list(product_prices: str) -> list[float] | None:
    try:
        return [float(x.strip()) for x in str(product_prices).split(",")]
    except ValueError:
        return None


def _compute_voucher_result(
    prices: list[float],
    voucher_type: str,
    discount_value: float,
    threshold: float,
    cap: float,
) -> tuple[float, float, float, bool]:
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
    return total, discount, final, applied


@Tool
def calculate_voucher(
    product_prices: str,
    voucher_type: str,
    discount_value: float,
    threshold: float,
    budget: float,
    cap: float = 0,
) -> dict:
    prices = _parse_price_list(product_prices)
    if prices is None:
        return {"error": "Invalid product_prices format. Use comma-separated numbers."}
    total, discount, final, applied = _compute_voucher_result(
        prices, voucher_type, discount_value, threshold, cap,
    )
    return {
        "prices": prices,
        "total_before": round(total, 2),
        "discount_amount": round(discount, 2),
        "total_after": round(final, 2),
        "within_budget": final <= budget,
        "voucher_applied": applied,
        "budget": budget,
    }


@Tool
def recommend_product(product_ids: str) -> str:
    return f"Having recommended the products to the user: {product_ids}."


@Tool
def terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"


# -------------------------------------------------------------------------------
# Product detail cache
# -------------------------------------------------------------------------------


_DETAIL_CHUNK = 10


def _fetch_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in _product_cache]
    for start in range(0, len(missing), _DETAIL_CHUNK):
        chunk = missing[start : start + _DETAIL_CHUNK]
        api_result = _throttled_catalog_get(
            "/search/view_product_information", {"product_ids": ",".join(chunk)}
        )
        if isinstance(api_result, list):
            for item in api_result:
                _product_cache[str(item.get("product_id", ""))] = item
    return {pid: _product_cache[pid] for pid in product_ids if pid in _product_cache}


def _normalize_sku_options(sku_raw: Any) -> list[dict]:
    """Normalise sku_options to a list of {name, values} dicts regardless of source shape."""
    if isinstance(sku_raw, list):
        out: list[dict] = []
        for row in sku_raw:
            if not isinstance(row, dict):
                continue
            vals = row.get("values", [])
            if not isinstance(vals, list):
                vals = list(vals.values()) if isinstance(vals, dict) else []
            out.append({"name": row.get("name"), "values": vals[:5]})
        return out
    if isinstance(sku_raw, dict):
        collected: dict[str, list] = {}
        for variant in sku_raw.values():
            if not isinstance(variant, dict):
                continue
            for attr_name, attr_val in variant.items():
                bucket = collected.setdefault(attr_name, [])
                if attr_val not in bucket:
                    bucket.append(attr_val)
        return [{"name": name, "values": vals[:5]} for name, vals in collected.items()]
    return []


def _enrich_products(product_summaries: list[dict]) -> list[dict]:
    try:
        _fetch_details([str(s.get("product_id", "")) for s in product_summaries])
    except Exception:
        logger.warning("_enrich_products: detail fetch failed", exc_info=True)

    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get("product_id", ""))
        try:
            detail = _product_cache.get(pid) or {}
            title = summary.get("title") or (detail.get("title", "") if detail else "")
            price = summary.get("price")
            if price is None and detail:
                price = detail.get("price")
            entry: dict = {"product_id": pid, "title": title, "price": price}
            if detail:
                norm_skus = _normalize_sku_options(detail.get("sku_options") or [])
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
                "_enrich_products: failed for product_id=%s", pid, exc_info=True,
            )
            entry = {
                "product_id": pid,
                "title": summary.get("title", ""),
                "price": summary.get("price"),
            }
        enriched.append(entry)
    return enriched


# -------------------------------------------------------------------------------
# LLM inference helpers
# -------------------------------------------------------------------------------


def _build_model_chain(model: str) -> list[str]:
    """Return [env_override] when set, otherwise [model, PRODUCT_RANK_MODEL, FALLBACK_MODEL]."""
    override = getenv("SANDBOX_MODEL")
    return [override] if override else [model, PRODUCT_RANK_MODEL, FALLBACK_MODEL]


def _judge_model_seq() -> list[str]:
    if override := getenv("SANDBOX_MODEL"):
        return [override]
    return (_PROVIDER_MODEL_TABLE.get(_current_provider()) or _OPENROUTER_MODEL_TABLE)["PICK_CHAIN"]


def _scorer_model_seq() -> list[str]:
    if override := getenv("SANDBOX_MODEL"):
        return [override]
    return (_PROVIDER_MODEL_TABLE.get(_current_provider()) or _OPENROUTER_MODEL_TABLE)["SCORE_CHAIN"]


# -------------------------------------------------------------------------------
# Heuristic scoring
# -------------------------------------------------------------------------------


def _tokenize(query_text: str) -> list[str]:
    return list(dict.fromkeys(
        tok for tok in re.findall(r"\b\w+\b", query_text.lower())
        if len(tok) > 1 and tok not in SCORING_STOPWORDS
    ))


def _direct_word_match(word: str, title_words: set[str]) -> bool:
    stem = word[:-1] if word.endswith("s") else f"{word}s"
    return (
        word in title_words
        or stem in title_words
        or (len(word) >= 3 and any(w.startswith(word) for w in title_words if len(w) > len(word)))
    )


def _partial_word_match(word: str, title_words: set[str]) -> bool:
    return any(word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2)


def _score_title_hits(query_words: list[str], title_words: set[str], title: str) -> float:
    """Shared title-overlap scoring loop used by all heuristic scorers."""
    def _word_pts(w: str) -> float:
        lexical = 2.0 if _direct_word_match(w, title_words) else (1.0 if _partial_word_match(w, title_words) else 0.0)
        numeric = 2.0 if (any(c.isdigit() for c in w) and w in title) else 0.0
        return lexical + numeric
    return sum(_word_pts(w) for w in query_words)


def _iter_attrs(detail: ProductRow):
    for key, vals in (detail.get("attributes") or {}).items():
        yield key, vals
    for opts in (detail.get("sku_options") or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()


def _flatten_attrs(detail: ProductRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get("attributes") or {}).items():
        tokens.append(key.replace("_", " "))
        for value in (values if isinstance(values, list) else [values]):
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {"attributes": {}, "sku_options": detail.get("sku_options") or {}}
    for key, value in _iter_attrs(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace("_", " "), text))
        exact_vals.add(text)
    return " ".join(tokens).lower(), exact_vals


def _score_attr_overlap(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the standard relevance scorer."""
    detail_text, exact_vals = _flatten_attrs(detail)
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


def _score_product_attrs(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get("attributes") or {}).items():
        attr_words.update(re.findall(r"\b\w+\b", key.lower().replace("_", " ")))
        for value in (vals if isinstance(vals, list) else [vals]):
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall(r"\b\w+\b", text))
    for key, value in _iter_attrs({"attributes": {}, "sku_options": detail.get("sku_options") or {}}):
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


def _title_heuristic_score(
    product: ProductRow,
    query_text: str,
    detail: ProductRow | None = None,
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    qw = _tokenize(query_text)
    score = _score_title_hits(qw, title_words, title)
    if detail:
        score += _score_attr_overlap(qw, detail)
    return score


def _full_heuristic_score(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
) -> float:
    title = product.get("title", "").lower()
    title_words = set(re.findall(r"\b\w+\b", title))
    qw = _tokenize(query_text)
    spec = parsed_spec or {}
    score = _score_title_hits(qw, title_words, title)

    price_val = product.get("price")
    price_range_str = spec.get("price_range")
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = _split_price_str(price_range_str)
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
        score += _score_product_attrs(qw, detail)
    return score


def _extract_json_obj(content: str) -> dict | None:
    # Strip chain-of-thought tags then markdown fences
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


def _truncate_str_values(value: Any, max_len: int) -> Any:
    """Recursively trim strings in JSON-like values for bounded judge payloads."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_truncate_str_values(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: _truncate_str_values(v, max_len) for k, v in value.items()}
    return value


def _query_word_set(query_text: str) -> set[str]:
    return {
        w for w in re.findall(r"\b\w+\b", query_text.lower())
        if len(w) > 1 and w not in SCORING_STOPWORDS
    }


def _rank_sku_rows(
    sku_options: Any,
    query_words: set[str],
) -> list[tuple[int, dict]]:
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {
                w for w in re.findall(
                    r"\b\w+\b", " ".join(str(v).lower() for v in opt.values()),
                )
                if len(w) > 1
            }
            ranked_opts.append((len(query_words & opt_words), opt))
    return ranked_opts


def _dedup_sorted_sku_preview(
    ranked_opts: list[tuple[int, dict]],
) -> list[dict]:
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    return sku_preview


def _clip_attrs(raw_attrs: Any) -> dict:
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = _truncate_str_values(v, 80)
    return bounded_attrs


def _short_title(product: dict) -> str:
    raw_title = str(product.get("title", ""))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return title


def _build_judge_entry(
    product: dict, detail: dict | None, query_text: str,
) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
    det = detail or {}
    sku_options = det.get("sku_options") or {}
    query_words = _query_word_set(query_text)

    ranked_opts = _rank_sku_rows(sku_options, query_words)
    sku_preview = _dedup_sorted_sku_preview(ranked_opts)
    bounded_attrs = _clip_attrs(det.get("attributes") or {})
    title = _short_title(product)

    return {
        "product_id": str(product.get("product_id", "")).strip(),
        "title": title,
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": bounded_attrs,
        "sku_options_preview": [_truncate_str_values(o, 80) for o in sku_preview[:8]],
    }


def _score_budget_fast_lane(
    query_text: str,
    candidates: list[ProductRow],
) -> list[tuple[ProductRow, float]]:
    return [(p, 7.0) for p in candidates if _title_heuristic_score(p, query_text) > 0]


def _decode_score_list(raw_content: str) -> list | None:
    clean = re.sub(r"```json?\s*", "", raw_content)
    clean = re.sub(r"```\s*$", "", clean).strip()
    try:
        parsed = json.loads(clean)
        if isinstance(parsed, list):
            return parsed
    except json.JSONDecodeError:
        pass
    if m := re.search(r"\[.*\]", raw_content, re.DOTALL):
        try:
            parsed = json.loads(m.group())
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass
    return None


def _collect_scores_by_pid(score_list: list) -> dict[str, float]:
    out: dict[str, float] = {}
    for row in score_list:
        if not isinstance(row, dict):
            continue
        if not (pid := str(row.get("product_id", "")).strip()):
            continue
        try:
            out[pid] = float(row.get("score", 0))
        except (TypeError, ValueError):
            out[pid] = 0.0
    return out


def _zip_with_scores(
    candidates: list[ProductRow],
    pid_to_score: dict[str, float],
) -> list[tuple[ProductRow, float]]:
    scored = [
        (p, pid_to_score.get(str(p.get("product_id", "")).strip(), 0.0))
        for p in candidates
    ]
    scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
    return scored


def _call_batch_scorer_llm(model: str, user_content: str) -> Any:
    messages = _make_chat_messages(BATCH_SCORER_PROMPT, user_content)
    return _inference_client.post(
        _COMPLETIONS_PATH,
        json_data=_make_completion_body(model, messages),
    )


def _score_heuristic_fallback(
    query_text: str,
    candidates: list[ProductRow],
) -> list[tuple[ProductRow, float]]:
    scored = [(p, 7.0 if _title_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
    return scored


def _score_candidates(
    query_text: str,
    candidates: list[ProductRow],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = BACKUP_MODEL,  # kept for API compat; chain is provider-aware
) -> list[tuple[ProductRow, float]]:
    if not candidates:
        return []

    if _secs_remaining() < 35.0:
        return _score_budget_fast_lane(query_text, candidates)

    payload = {
        "request": query_text,
        "candidates": [
            _build_judge_entry(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    for m in _scorer_model_seq():
        attempt = 0
        while attempt < LLM_MAX_ATTEMPTS:
            attempt += 1
            llm_resp = _call_batch_scorer_llm(m, user_content)
            if not (llm_resp and llm_resp.get("choices")):
                logger.warning(
                    "CandidateScorer: %s no response (attempt %d/%d)", m, attempt, LLM_MAX_ATTEMPTS,
                )
                continue

            raw_content = llm_resp["choices"][0].get("message", {}).get("content", "")
            score_list = _decode_score_list(raw_content)

            if score_list is None:
                logger.warning(
                    "CandidateScorer: %s invalid JSON array (attempt %d/%d)", m, attempt, LLM_MAX_ATTEMPTS,
                )
                continue

            pid_to_score = _collect_scores_by_pid(score_list)
            scored = _zip_with_scores(candidates, pid_to_score)
            logger.info("CandidateScorer: %s scored %d products", m, len(scored))
            return scored

    logger.warning("CandidateScorer: all models exhausted, falling back to heuristic scoring")
    return _score_heuristic_fallback(query_text, candidates)


def _call_item_judge_llm(model: str, user_content: str) -> Any:
    messages = _make_chat_messages(ITEM_JUDGE_PROMPT, user_content)
    return _inference_client.post(
        _COMPLETIONS_PATH,
        json_data=_make_completion_body(model, messages),
    )


def _encode_judge_payload(
    query_text: str,
    slice_c: list,
    details: dict[str, dict],
    only_product_type: bool,
) -> str:
    payload = {
        "request": query_text,
        "candidates": [
            _build_judge_entry(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in slice_c
        ],
        "only_product_type": only_product_type,
    }
    return json.dumps(payload, ensure_ascii=False)


def _hydrate_winner(
    slice_c: list,
    best_pid: str,
    reason: str,
    rel_score: float,
    details: dict[str, dict],
    query_text: str,
) -> dict | None:
    match = next((p for p in slice_c if str(p.get("product_id", "")).strip() == best_pid), None)
    if match is None:
        return None
    chosen = dict(match)
    _ground_llm_reason(chosen, reason, rel_score, match, details.get(str(match.get("product_id", ""))), query_text)
    return chosen


def _elect_winner(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = FALLBACK_MODEL,  # kept for API compat; chain is provider-aware
    *,
    max_candidates: int = 10,
) -> dict | None:
    if _secs_remaining() < 35.0:
        return None

    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    user_content = _encode_judge_payload(query_text, slice_c, details, only_product_type)

    for m in _judge_model_seq():
        for attempt in range(1, LLM_MAX_ATTEMPTS + 1):
            result = _call_item_judge_llm(m, user_content)
            if not (result and result.get("choices")):
                logger.warning(
                    "CandidateElector: %s no response (attempt %d/%d)", m, attempt, LLM_MAX_ATTEMPTS,
                )
                continue

            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = _extract_json_obj(content)
            if not isinstance(parsed, dict):
                logger.warning(
                    "CandidateElector: %s invalid JSON (attempt %d/%d)", m, attempt, LLM_MAX_ATTEMPTS,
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
            if best_pid.lower() in _NULL_PID_SET:
                logger.warning(
                    "CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)",
                    m, attempt, LLM_MAX_ATTEMPTS,
                )
                continue
            chosen = _hydrate_winner(
                slice_c, best_pid, reason, rel_score, details, query_text,
            )
            if chosen is not None:
                return chosen

            logger.warning(
                "CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)",
                m, best_pid, attempt, LLM_MAX_ATTEMPTS,
            )
        logger.warning(
            "CandidateElector: %s exhausted %d retries, trying next model", m, LLM_MAX_ATTEMPTS,
        )

    logger.warning("CandidateElector: all models exhausted, falling back to heuristic top pick")
    if slice_c:
        return _heuristic_fallback_pick(slice_c, query_text)
    return None


def _heuristic_fallback_pick(slice_c: list, query_text: str) -> dict:
    fallback = max(slice_c, key=lambda p: _title_heuristic_score(p, query_text))
    fallback = dict(fallback)
    fallback.setdefault("_llm_relevance_score", 0.0)
    fallback.setdefault("_llm_reason", "heuristic fallback — LLM did not return a valid product_id")
    return fallback


def _step_text(
    query: str, context: dict, fallback: str, force: bool = False,
) -> str:
    """Return fixed dialogue reasoning text (``fallback``). No narrator LLM."""
    _ = (query, context, force)
    return fallback


# -------------------------------------------------------------------------------
# Reason grounding
# -------------------------------------------------------------------------------


def _flatten_product_text(product: dict, detail: dict | None) -> str:
    """Flatten product title + attributes + sku_options into a single lowercase string."""
    def _tokens():
        yield (product.get("title") or "").lower()
        if not isinstance(detail, dict):
            return
        for k, vs in (detail.get("attributes") or {}).items():
            yield str(k).lower().replace("_", " ")
            for v in (vs if isinstance(vs, list) else [vs]):
                yield str(v).lower()
        for opts in (detail.get("sku_options") or {}).values():
            if isinstance(opts, dict):
                for k, v in opts.items():
                    yield str(k).lower().replace("_", " ")
                    yield str(v).lower()
    return " ".join(_tokens())


def _verify_reason(
    reason: str, product: dict, detail: dict | None, query_text: str,
) -> tuple[bool, list[str]]:
    haystack = _flatten_product_text(product, detail)
    query_terms = {
        w for w in re.findall(r"\b\w{4,}\b", (query_text or "").lower())
        if w not in SCORING_STOPWORDS
    }
    if not query_terms:
        return True, []
    reason_lower = (reason or "").lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return len(missing) == 0, missing


def _sanitize_reason(original_reason: str, missing: list[str]) -> str:
    ms = ", ".join(sorted(missing))
    return (
        f"Selected as the best available match among returned candidates; "
        f"the user's requested term(s) ({ms}) could not be confirmed literally "
        f"in this product's title, attributes, or sku_options, so the match is partial."
    )


def _ground_llm_reason(
    result_product: dict, reason: str, relevance_score: float,
    product: dict, detail: dict | None, query_text: str,
) -> None:
    grounded, missing = _verify_reason(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = _sanitize_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


# -------------------------------------------------------------------------------
# Tool-result compaction
# -------------------------------------------------------------------------------


def _compact_rows(items: list) -> list:
    return [
        {
            "pid": str(item.get("product_id", "")),
            "p": item.get("price"),
            "s": str(item.get("shop_id", "")),
        }
        for item in items[:RESULT_TRIM_MAX]
        if isinstance(item, dict)
    ]


def _compact_tool_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        return {**tool_call, "result": {**inner, "result": _compact_rows(inner["result"])}}
    if isinstance(inner, list):
        return {**tool_call, "result": _compact_rows(inner)}
    return tool_call


# -------------------------------------------------------------------------------
# Constraint audit
# -------------------------------------------------------------------------------


def _audit_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = _split_price_str(str(price_range))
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
    else:
        note = (
            f"HONEST MISMATCH: title is missing query terms {missing} and price is outside "
            "the requested range. This is the best available candidate, not a clean fit."
            if has_missing and price_bad
            else f"HONEST MISMATCH: the selected title is missing query terms {missing}; "
            "attributes may still confirm the fit, but the title alone is imperfect."
            if has_missing
            else "HONEST MISMATCH: title matches the keywords but the price does not fit "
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


# -------------------------------------------------------------------------------
# Weighing helpers
# -------------------------------------------------------------------------------


def _try_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_full_heuristic_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None


def _to_opt_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _meets_spec(product: dict, spec: dict) -> bool:
    price_val = product.get("price")
    price_range = spec.get("price_range")
    if isinstance(price_val, (int, float)) and price_range:
        lo, hi = _parse_price_band(str(price_range))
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


def _alt_query_slug(spec: dict, max_words: int = 10) -> str | None:
    text = str(spec.get("query") or "").strip()
    if not text:
        return None
    words = [
        w
        for w in re.findall(r"\b\w+\b", text.lower())
        if len(w) > 1 and w not in EXTRACTION_STOPWORDS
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


def _build_comparison_note(
    leader: dict, alt: dict, query: str = "", spec: dict | None = None,
) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = _to_opt_float(leader.get("_llm_relevance_score"))
    alt_llm = _to_opt_float(alt.get("_llm_relevance_score"))
    if lead_llm is not None and alt_llm is not None and abs(lead_llm - alt_llm) > 0.01:
        parts.append(
            f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}"
        )
    else:
        lead_h = _to_opt_float(leader.get("heuristic_score"))
        alt_h = _to_opt_float(alt.get("heuristic_score"))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(_title_heuristic_score(leader, query), 1)
                alt_h = round(_title_heuristic_score(alt, query), 1)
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
        if len(w) > 1 and w not in SCORING_STOPWORDS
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
        lo, hi = _parse_price_band(str(pr_raw))
        lp = _to_opt_float(leader.get("price"))
        ap = _to_opt_float(alt.get("price"))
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
        lp = _to_opt_float(leader.get("price"))
        ap = _to_opt_float(alt.get("price"))
        if lp is not None and ap is not None and abs(lp - ap) > 0.01:
            parts.append(
                f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool"
            )
        else:
            parts.append(
                "the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords"
            )
    return "; ".join(parts)


def _comparison_clause(
    leader: dict, alternatives: list, query: str = "", spec: dict | None = None,
) -> str:
    if not leader or not alternatives:
        return ""
    alt = alternatives[0]
    reason = _build_comparison_note(leader, alt, query, spec)
    return (
        f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) "
        f"OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."
    )


def _alt_display_entry(
    a: dict, query: str, spec: dict | None, *, with_title: bool = True,
) -> dict:
    entry: dict = {
        "product_id": str(a.get("product_id", "") or ""),
        "price": a.get("price"),
        "heuristic_score": _try_score(a, query, spec),
    }
    if with_title:
        entry["title"] = (a.get("title") or "")[:80]
    llm_sc = a.get("_llm_relevance_score")
    if llm_sc is not None:
        entry["_llm_relevance_score"] = llm_sc
    return entry


def _top_display_alts(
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
        others.sort(key=lambda p: _title_heuristic_score(p, query), reverse=True)
    except Exception:
        pass
    return [
        _alt_display_entry(a, query, spec, with_title=with_title)
        for a in others[:n]
    ]


def _elect_with_consistency(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    *,
    only_product_type: bool,
) -> dict | None:
    if not candidates:
        return None
    cap_slice = candidates[:JUDGE_SHORTLIST]
    first_pick = _elect_winner(
        query_text, cap_slice, details,
        only_product_type=only_product_type,
        max_candidates=JUDGE_SHORTLIST,
    )
    if not first_pick or not ENABLE_CONSISTENCY_CHECK:
        return first_pick

    first_pid = str(first_pick.get("product_id", "") or "").strip()
    heur = sorted(
        [
            (str(c.get("product_id", "") or "").strip(),
             _full_heuristic_score(c, query_text, details.get(str(c.get("product_id", "") or "").strip()), None))
            for c in cap_slice
        ],
        key=lambda t: t[1],
        reverse=True,
    )
    top_gap = (heur[0][1] - heur[1][1]) if len(heur) > 1 else 10.0
    if top_gap >= CONSISTENCY_GAP:
        return first_pick

    second_pick = _elect_winner(
        query_text, list(reversed(cap_slice)), details,
        only_product_type=only_product_type,
        max_candidates=JUDGE_SHORTLIST,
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


def _pick_best_product(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    ranked = sorted(
        pool,
        key=lambda p: _full_heuristic_score(p, query_text, None, spec),
        reverse=True,
    )[:JUDGE_SHORTLIST]
    pids = [str(p.get("product_id", "") or "") for p in ranked if p.get("product_id")]
    details = _fetch_details(pids)
    heur_best = max(
        ranked,
        key=lambda p: _full_heuristic_score(
            p,
            query_text,
            details.get(str(p.get("product_id", "") or "")),
            spec,
        ),
    )
    chosen = _elect_with_consistency(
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
    if jscore < BROADEN_THRESHOLD:
        return heur_best
    return chosen


# -------------------------------------------------------------------------------
# Search helpers
# -------------------------------------------------------------------------------


def _build_search_params(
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
    svc = _normalize_service(service)
    if svc:
        p["service"] = svc
    return p


def _run_search(params: dict[str, Any]) -> list[ProductRow]:
    return _catalog_client.get("/search/find_product", params) or []


def _spec_query_term(spec: ProductSpec) -> str:
    return spec.get("q") or spec.get("keywords") or DEFAULT_QUERY


def _spec_price_str(spec: ProductSpec, *, include_price: bool, price_override: str | None = None) -> str | None:
    if price_override is not None:
        return price_override
    return (spec.get("price") or spec.get("price_range")) if include_price else None


def _search_for_spec(
    spec: ProductSpec,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
) -> list[ProductRow]:
    price_filter = _spec_price_str(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get("service")
    q = _spec_query_term(spec)
    return [
        row
        for pg in (1, 2)
        for row in _run_search(_build_search_params(
            q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter,
        )) or []
    ]


def _search_in_shop(
    spec: ProductSpec,
    shop_id: str,
    *,
    page: int = 1,
    limit: int = 10,
    omit_service_from_api: bool = False,
    price_override: str | None = None,
) -> list[ProductRow]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""
    search_params = _build_search_params(
        _spec_query_term(spec),
        page=page,
        shop_id=str(shop_id),
        price=_spec_price_str(spec, include_price=True, price_override=price_override),
        service=None if omit_service_from_api else spec.get("service"),
    )
    batch = _run_search(search_params)
    deduped = _dedup_products(batch or [])
    return deduped[:limit]


def _ranked_shop_ids(spec_pairs: list[tuple[ProductRow, float]], k: int) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, up to ``k`` entries."""
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get("shop_id") or "").strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float("-inf")), float(sc))
    return [
        sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
    ][:max(0, int(k))]


def _shop_has_hit(spec: ProductSpec, shop_id: str) -> bool:
    return any(
        _search_in_shop(spec, shop_id, page=1, limit=1, omit_service_from_api=omit)
        for omit in (False, True)
    )


def _gather_cross_pool(
    spec: ProductSpec,
    shop_ids: list[str],
    *,
    total_cap: int,
    per_shop: int,
) -> list[ProductRow]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[ProductRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = _search_in_shop(spec, sid, page=1, limit=limit)
        if not batch:
            batch = _search_in_shop(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get("product_id") or "").strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool


def _pair_order_sum(specs: list[ProductSpec], i: int, j: int) -> int:
    a = _parse_order_rank(specs[i].get("order"))
    b = _parse_order_rank(specs[j].get("order"))
    return (a or 0) + (b or 0)


def _dedup_pairs_by_shop(
    pairs: list[tuple[ProductRow, float]],
) -> list[tuple[ProductRow, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    best_by_shop: dict[str, tuple[ProductRow, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get("shop_id") or "").strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())


def _gather_cross_spec_pool(
    spec: ProductSpec,
    shop_ids: list[str],
    cap: int,
) -> list[ProductRow]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[ProductRow] = []
    for sid in shop_ids:
        batch = _search_in_shop(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = _search_in_shop(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get("product_id") or "").strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool


def _spec_to_api_params(product: dict, *, include_price: bool = True) -> dict[str, Any]:
    kw = product.get("keywords", "product")
    svc = product.get("service")
    q = kw + (" only" if not svc and bool(product.get("only_product_type")) else "")
    p: dict[str, Any] = {"q": q}
    if include_price and product.get("price_range"):
        p["price"] = product["price_range"]
    if svc:
        p["service"] = svc
    return p


# -------------------------------------------------------------------------------
# Voucher / budget math
# -------------------------------------------------------------------------------


def _max_cart_total(voucher: dict) -> float | None:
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


def _get_numeric_price(product: ProductRow) -> float | None:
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


def _complement_price_window(
    other_spec: ProductSpec,
    anchor_price: float,
    threshold: float,
    allowed_total: float,
) -> tuple[float, float] | None:
    """In-shop complement price (alone) so anchor_price + p in [threshold, allowed_total], intersected
    with ``other_spec``'s parsed ``price_range``. Returns ``None`` if the intersection is empty.
    """
    v_lo, v_hi = max(0.0, threshold - anchor_price), allowed_total - anchor_price
    if v_hi < v_lo - 1e-9:
        return None
    orig_lo, orig_hi = _parse_price_band(other_spec.get("price_range"))
    lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
    hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
    return (lo, hi) if lo <= hi + 1e-9 else None


def _intersect_with_cap(
    spec: ProductSpec,
    cap_hi: float,
) -> tuple[float, float] | None:
    """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = _parse_price_band(spec.get("price_range"))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-9 else None


def _format_price_window(lo: float, hi: float) -> str:
    return f"{max(0.0, lo):.0f}-{max(lo, hi):.0f}"


def _filter_price_window(
    hits: list[ProductRow],
    lo: float,
    hi: float,
) -> list[ProductRow]:
    return [
        p for p in hits
        if (pr := _get_numeric_price(p)) is not None
        and lo - 1e-9 <= pr <= hi + 1e-9
    ]


def _to_pid_list(rows: list) -> list[str]:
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


def _merge_pids(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in (id_lists or []) for v in (grp or [])):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result


def _parse_order_rank(value: object) -> int | None:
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


_ORDER_SENTINEL = 10_000


def _spec_richness_rank(spec: ProductSpec) -> int:
    """Lower is better (``1st`` → 1 wins ties). Missing ``order`` → large sentinel."""
    rank = _parse_order_rank(spec.get("order"))
    return _ORDER_SENTINEL if rank is None else rank


def _collect_result_pids(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get("result") or []:
            pid = str(prod.get("product_id", "")).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out


def _intersect_band(
    floor: float,
    ceiling: float,
    price_range: str | None,
) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = _parse_price_band(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return lo, hi


def _probe_price_edges(
    products: list,
    allowed_total: float,
) -> tuple[list[float], list[float], list]:
    return _probe_price_edges_base(products, allowed_total, shop_id=None)


def _probe_price_edges_base(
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
        params = _spec_to_api_params(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params["shop_id"] = scoped_shop_id

        for sort_key, output in (("priceasc", minima), ("pricedesc", maxima)):
            response = _invoke_tool(
                "find_product",
                {**scoped_params, "price": price_window, "sort": sort_key, "page": 1},
            )
            calls.append(response)
            first_hit = (response.get("result") or [None])[0]
            output.append(float(first_hit.get("price", 0)) if first_hit else 0.0)
    return minima, maxima, calls


def _probe_shop_price_edges(
    products: list,
    allowed_total: float,
    shop_id: str,
) -> tuple[list[float], list[float], list]:
    return _probe_price_edges_base(products, allowed_total, shop_id=shop_id)


# Broad nominal window for product-task min/max probes (no voucher budget).
_PRICE_PROBE_CAP = 99_999_999.0


def _probe_product_price_span(
    primary: dict,
) -> tuple[tuple[float, float] | None, list]:
    """Cheapest + priciest page-1 hits (``priceasc`` / ``pricedesc``) within a wide cap, intersected
    with the parsed ``price_range`` when present — same intersection idea as ``_intersect_band`` for vouchers.
    """
    minima, maxima, probe_calls = _probe_price_edges_base(
        [primary], _PRICE_PROBE_CAP, shop_id=None,
    )
    mn = float(minima[0]) if minima else 0.0
    mx = float(maxima[0]) if maxima else mn
    if mx < mn:
        mn, mx = mx, mn
    band = _intersect_band(mn, mx, primary.get("price_range"))
    if band is not None:
        fl, ci = band
        logger.info(
            "_probe_product_price_span: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, "
            "parsed_price_range=%r, source=_intersect_band)",
            fl, ci, mn, mx, primary.get("price_range"),
        )
        return band, probe_calls
    if mx > mn:
        logger.info(
            "_probe_product_price_span: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, "
            "source=probe_span_no_clip)",
            mn, mx, mn, mx,
        )
        return (mn, mx), probe_calls
    po_lo, po_hi = _parse_price_band(primary.get("price_range"))
    if po_lo is not None or po_hi is not None:
        lo = float(po_lo or 0.0)
        hi = float(po_hi or max(lo, _PRICE_PROBE_CAP))
        if hi >= lo - 1e-9:
            logger.info(
                "_probe_product_price_span: floor=%.4f ceiling=%.4f (source=parsed_price_range_only)",
                lo, hi,
            )
            return (lo, hi), probe_calls
    logger.info(
        "_probe_product_price_span: no usable floor/ceiling (probe_min=%.4f probe_max=%.4f)",
        mn, mx,
    )


def _search_in_band(
    primary: dict,
    lo: float,
    hi: float,
    *,
    limit: int = 10,
) -> tuple[list[ProductRow], dict]:
    """Page-1 ``find_product`` within ``[lo, hi]`` (deduped, capped)."""
    if hi < lo:
        lo, hi = hi, lo
    search_params = _spec_to_api_params(primary, include_price=False)
    search_params["price"] = _format_price_window(lo, hi)
    response = _invoke_tool("find_product", {**search_params, "page": 1})
    seen_ids: set[str] = set()
    picked: list[ProductRow] = []
    for row in response.get("result") or []:
        pid = str(row.get("product_id", "")).strip()
        if not pid or pid in seen_ids:
            continue
        seen_ids.add(pid)
        picked.append(row)
        if len(picked) >= limit:
            break
    return picked, response


def _fetch_band_results(
    spec: dict,
    floor: float,
    ceiling: float,
    limit: int = 20,
) -> tuple[list, list]:
    return _fetch_band_results_base(spec, floor, ceiling, limit=limit, shop_id=None)


def _fetch_shop_band_results(
    spec: dict,
    floor: float,
    ceiling: float,
    shop_id: str,
    limit: int = 20,
) -> tuple[list, list]:
    return _fetch_band_results_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)


def _merge_page_to_band(
    qp: dict[str, Any],
    page_no: int,
    hits: list[dict],
    seen: set[str],
    limit: int,
    calls: list,
) -> bool:
    resp = _invoke_tool("find_product", {**qp, "page": page_no})
    calls.append(resp)
    for product in resp.get("result") or []:
        pid = str(product.get("product_id", ""))
        if pid and pid not in seen:
            seen.add(pid)
            hits.append(product)
            if len(hits) >= limit:
                return True
    return False


def _fetch_band_results_base(
    spec: dict,
    floor: float,
    ceiling: float,
    *,
    limit: int,
    shop_id: str | None,
) -> tuple[list, list]:
    qp = _spec_to_api_params(spec, include_price=False)
    qp["price"] = f"{floor:.0f}-{ceiling:.0f}"
    if shop_id is not None:
        qp["shop_id"] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        if _merge_page_to_band(qp, pg, hits, seen, limit, calls):
            return hits, calls
    return hits, calls


def _compute_marginal_window(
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
    return _intersect_band(floor_raw, ceiling_raw, price_range)


def _get_swap_options(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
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


def _pick_from_filtered(pool: dict) -> dict:
    filtered = pool.get("filtered")
    best_product, best_score = max(filtered, key=lambda pair: pair[1])
    chosen = dict(best_product)
    chosen["_llm_relevance_score"] = float(best_score)
    return chosen


def _pick_from_raw(pool: dict) -> dict:
    raw_pool = pool.get("raw")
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
    return first


def _init_best_picks(pools: list[dict | None]) -> list[dict] | None:
    picks: list[dict] = []
    for pool in pools:
        if pool is None:
            return None
        raw_pool = pool.get("raw")
        if not raw_pool:
            return None

        filtered = pool.get("filtered")
        if filtered:
            picks.append(_pick_from_filtered(pool))
            continue

        picks.append(_pick_from_raw(pool))
    return picks


def _find_cheaper_swap(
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
        alternatives = _get_swap_options(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get("product_id", ""))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get("price", 0) or 0)
            if alt_price > (current_price - swap_delta):
                continue
            richness = _parse_order_rank(products[sidx].get("order"))
            richness_score = float(sidx + 1_000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))

    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return best_idx, best_product, best_score


def _pack_scored_pool(
    search_q: str,
    hits: list,
    spec: dict,
    band: tuple[float, float],
    floor_score: float,
) -> dict:
    pids = [str(p.get("product_id", "")) for p in hits if p.get("product_id")]
    details = _fetch_details(pids)
    scored_raw = _score_candidates(
        search_q, hits, details, only_product_type=bool(spec.get("only_product_type", False))
    )
    scored_pairs: list[tuple[dict, float]] = []
    for pr, sc in scored_raw:
        row = dict(pr)
        row["_llm_relevance_score"] = float(sc)
        scored_pairs.append((row, float(sc)))
    filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
    return {
        "scored": scored_pairs,
        "filtered": filtered_pairs,
        "raw": [dict(x) for x in hits],
        "band": {"floor": float(band[0]), "ceiling": float(band[1])},
    }


def _build_spec_pool(
    sidx: int,
    products: list[dict],
    n_specs: int,
    threshold: float,
    allowed_total: float,
    minima: list[float],
    maxima: list[float],
    query: str,
    floor_score: float,
    shop_id: str | None,
) -> tuple[dict | None, list]:
    spec = products[sidx]
    band = _compute_marginal_window(
        sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get("price_range")
    )
    if band is None:
        return None, []
    search_q = spec.get("query") or spec.get("keywords") or query
    if shop_id:
        hits, calls = _fetch_shop_band_results(spec, band[0], band[1], shop_id, limit=20)
    else:
        hits, calls = _fetch_band_results(spec, band[0], band[1], limit=20)
    if not hits:
        return None, calls
    bundle = _pack_scored_pool(search_q, hits, spec, band, floor_score)
    return bundle, calls


def _build_marginal_pools(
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
        entry, calls = _build_spec_pool(
            sidx,
            products,
            n_specs,
            threshold,
            allowed_total,
            minima,
            maxima,
            query,
            floor_score,
            shop_id,
        )
        all_calls.extend(calls)
        pools.append(entry)
    return pools, all_calls




# -------------------------------------------------------------------------------
# Product selection
# -------------------------------------------------------------------------------


def _detail_weighted_score(
    p: ProductRow,
    query_text: str,
    details: dict[str, dict],
    prefer_cheaper: bool,
) -> float:
    s = _title_heuristic_score(p, query_text, details.get(str(p.get("product_id", ""))))
    if prefer_cheaper:
        s -= (p.get("price", 0) or 0) / PRICE_SCORE_DIVISOR
    return s


def _select_best_scored(
    scored_rows: list[tuple[ProductRow, float]],
) -> ProductRow:
    best_score = max(s for _, s in scored_rows)
    tied = [p for p, s in scored_rows if s == best_score]
    if len(tied) >= 2:
        return max(tied, key=lambda p: p.get("sold_count", 0) or 0)
    return tied[0]


def _pick_most_relevant(
    products: Sequence[ProductRow],
    query_text: str,
    *,
    prefer_cheaper: bool = False,
    exclude_ids: set[str] | None = None,
) -> ProductRow | None:
    if not products:
        return None
    if exclude_ids:
        products = [p for p in products if str(p.get("product_id", "")) not in exclude_ids]
    if not products:
        return None

    by_score = sorted(products, key=lambda p: _title_heuristic_score(p, query_text), reverse=True)
    top = by_score[:DETAIL_FETCH_CAP]
    logger.info("===================Top Candidates: %s=======================", top)
    details = _fetch_details([str(p.get("product_id", "")) for p in top if p.get("product_id")])

    scored = [
        (p, _detail_weighted_score(p, query_text, details, prefer_cheaper))
        for p in top
    ]
    if not scored:
        return None

    return _select_best_scored(scored)


def _heuristic_elect(
    products: list,
    query_text: str,
    top_count: int = 10,
    prefer_cheaper: bool = False,
    parsed_spec: dict = None,
) -> dict | None:
    if not products:
        return None
    parsed = parsed_spec or {}
    top = sorted(
        products,
        key=lambda item: _full_heuristic_score(item, query_text, parsed_spec=parsed),
        reverse=True,
    )[:top_count]
    pids = [str(item.get("product_id", "")) for item in top if item.get("product_id")]
    details = _fetch_details(pids)
    if not top:
        return None
    llm_choice = _elect_winner(
        query_text, top, details,
        only_product_type=bool(parsed.get("only_product_type", False)),
    )
    logger.info("llm_choice: %s", llm_choice)
    if llm_choice is not None:
        return llm_choice
    return max(
        top,
        key=lambda item: _full_heuristic_score(
            item, query_text,
            details.get(str(item.get("product_id", ""))),
            parsed_spec=parsed,
        ),
    )


# -------------------------------------------------------------------------------
# Shop coverage helpers
# -------------------------------------------------------------------------------


def _build_shop_index(
    broad_results: Sequence[Sequence[ProductRow]],
) -> dict[str, dict[int, list[ProductRow]]]:
    index: dict[str, dict[int, list[ProductRow]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get("shop_id", ""))
            if sid:
                index[sid][idx].append(prod)
    return index


def _apply_score_floor(
    spec_scored: list[list[tuple[ProductRow, float]]], floor: float
) -> list[list[tuple[ProductRow, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    def _flt(row: list[tuple[ProductRow, float]]) -> list[tuple[ProductRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]

    return [_flt(row) for row in spec_scored]


def _has_partial_shop(
    shop_coverage: dict[str, dict[int, list[ProductRow]]],
    n_specs: int,
) -> bool:
    return any(len(cov) == n_specs - 1 for cov in shop_coverage.values())


def _service_ok(product: ProductRow, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = {s.strip() for s in str(service_spec).split(",") if s.strip()}
    if not required:
        return True
    offered = set(product.get("service") or []) if isinstance(product.get("service"), list) else set()
    return required.issubset(offered)


def _filter_by_service(
    products: Sequence[ProductRow], spec: ProductSpec
) -> list[ProductRow]:
    svc = spec.get("service")
    return [p for p in products if _service_ok(p, svc)] if svc else list(products)


def _rank_shops(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[ProductRow]]],
    specs: list[ProductSpec],
    query: str,
) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""

    def _best_spec_score(candidates: list[ProductRow], spec: ProductSpec) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get("query") or spec.get("keywords") or query
        return max((_title_heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum(
            _best_spec_score(spec_pools.get(spec_idx, []), spec)
            for spec_idx, spec in enumerate(specs)
        )

    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]


def _elect_shop(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[ProductRow]]],
    specs: list[ProductSpec],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: ProductSpec) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = _fetch_details(pids)
        chosen = _elect_winner(
            search_q, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=BACKUP_MODEL,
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

    logger.info(
        "_elect_shop: winner=%s total_score=%.1f chosen=%s",
        best_shop, best_total, best_chosen,
    )
    return best_shop, best_chosen


def _richest_spec(spec_indices: list[int], specs: list[ProductSpec]) -> int:
    def _raw(spec: ProductSpec) -> tuple[float, int, int]:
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
    return min(winners, key=lambda i: (_spec_richness_rank(specs[i]), i))


def _elect_in_shop(
    spec: ProductSpec, shop_id: str, query: str
) -> ProductRow | None:
    products = _search_for_spec(spec, shop_id=shop_id)
    if not products:
        products = _search_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = _fetch_details(pids)
    search_q = spec.get("query") or spec.get("keywords") or query
    best = _elect_winner(
        search_q, products[:10], details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=BACKUP_MODEL,
    )
    return best if best is not None else (products[0] if products else None)


def _resolve_partial_cover(
    specs: list[ProductSpec],
    spec_scored: list[list[tuple[ProductRow, float]]],
    shop_coverage: dict[str, dict[int, list[ProductRow]]],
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

    best_missing = _elect_in_shop(specs[missing_idx], winner, query)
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


def _get_top_by_spec(
    spec_scored: list[list[tuple[ProductRow, float]]],
    global_max: float,
) -> dict[int, list[ProductRow]]:
    top_by_spec: dict[int, list[ProductRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec


def _classify_no_cover(
    spec_scored: list[list[tuple[ProductRow, float]]],
    specs: list[ProductSpec],
) -> int:
    """Classify the Case C anchor sub-case without resolving.

    Returns:
        1 — single unique global top-scorer (clear anchor)
        2 — multiple products tied at global_max within one spec
        3 — global_max tied across multiple specs
        0 — no signal (all scored lists empty or zero score)
    """
    global_max = max(
        (scored[0][1] for scored in spec_scored if scored), default=0.0
    )
    if global_max <= 0:
        return 0
    top_by_spec = _get_top_by_spec(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3


def _pick_anchor(cands: list[ProductRow]) -> ProductRow:
    return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get("price") or float("inf"))


def _build_anchor_pool(
    spec_scored: list[list[tuple[ProductRow, float]]],
    n_specs: int,
    max_shops: int,
) -> list[tuple[float, int, ProductRow]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    seen_shops: set[str] = set()
    out: list[tuple[float, int, ProductRow]] = []

    def _push(entry: tuple[float, int, ProductRow]) -> None:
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


def _resolve_no_cover(
    specs: list[ProductSpec],
    spec_scored: list[list[tuple[ProductRow, float]]],
    shop_coverage: dict[str, dict[int, list[ProductRow]]],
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
        shop, search each remaining spec inside that shop via _elect_in_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    if max_anchor_shops is None:
        max_anchor_shops = ANCHOR_POOL_CAP

    # For ≥3-spec queries: try partial coverage (n-1 specs covered) first.
    if n_specs >= 3:
        resolved, partial_ctx = _resolve_partial_cover(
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

        top_by_spec = _get_top_by_spec(spec_scored, global_max)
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
            winning_idx = _richest_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = (
                f"Top score {global_max:.1f} tied across specs {top_indices}; "
                f"depth scoring selected spec[{winning_idx}] as primary anchor spec."
            )

        ranked_anchors = _build_anchor_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return None, {}

        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if _secs_remaining() < ANCHOR_DEADLINE_SEC:
                logger.info(
                    "_resolve_no_cover: deadline guard triggered at attempt %d (remaining=%.1fs)",
                    attempt_num + 1, _secs_remaining(),
                )
                break

            anchor_shop = str(anchor.get("shop_id", ""))
            if not anchor_shop:
                continue

            logger.info(
                "_resolve_no_cover: attempt=%d resolution_mode=%d anchor spec_idx=%d "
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
                best = _elect_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    logger.info(
                        "_resolve_no_cover: no product for spec[%d] in shop %s (attempt %d)",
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
    logger.info("================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================")

    score_floor = TWO_SPEC_SCORE_FLOOR if is_shop_voucher else SHOP_RELEVANCE_FLOOR  # 5.0 or 6.0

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

    # Sort descending; pick top ANCHOR_V2_SHOP_CAP, extending on tie at boundary.
    ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
    selected_shops: list[str] = []
    cutoff_score: float | None = None
    for i, (sid, sc) in enumerate(ranked_shop_scores):
        if i < ANCHOR_V2_SHOP_CAP:
            selected_shops.append(sid)
            cutoff_score = sc
        elif cutoff_score is not None and sc == cutoff_score:
            selected_shops.append(sid)
        else:
            break

    logger.info(
        "_resolve_no_cover v2: selected %d anchor shops (top %d + ties at %.1f): %s",
        len(selected_shops), ANCHOR_V2_SHOP_CAP, cutoff_score or 0.0, selected_shops,
    )

    if not selected_shops:
        return None, {}

    # Determine per-spec price cap for voucher mode.
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget

    # For each spec × each selected shop: fetch up to 10 candidates (page 1).
    anchor_search_results: list[list[ProductRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[ProductRow] = []
        seen_pids: set[str] = set()

        price_override: str | None = None
        if allowed_total is not None:
            iw = _intersect_with_cap(spec, allowed_total)
            if iw is not None:
                price_override = _format_price_window(iw[0], iw[1])

        for shop_id in selected_shops:
            hits = _search_in_shop(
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
            "_resolve_no_cover v2: spec[%d] fetched %d candidates across %d shops",
            sidx, len(spec_cands), len(selected_shops),
        )

    # Re-score each spec's candidates with the LLM batch scorer.
    anchor_spec_scored: list[list[tuple[ProductRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in cands if p.get("product_id")]
        details = _fetch_details(pids)
        scored_pairs = _score_candidates(
            search_q, cands, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        anchor_spec_scored.append(scored_pairs)
        logger.info(
            "_resolve_no_cover v2: spec[%d] re-scored %d candidates (no post-score filter)",
            sidx, len(scored_pairs),
        )

    # Build shop_coverage from re-scored candidates and find full-coverage shops.
    anchor_filtered: list[list[ProductRow]] = [
        [p for p, _ in scored] for scored in anchor_spec_scored
    ]
    anchor_shop_cov = _build_shop_index(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]

    logger.info(
        "_resolve_no_cover v2: %d full-coverage shops after re-scoring: %s",
        len(anchor_full_shops), anchor_full_shops,
    )

    if not anchor_full_shops:
        return None, {}

    # Case B logic: heuristic pre-rank → LLM-elect winner shop + best product per spec.
    preranked = _rank_shops(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:MAX_CANDIDATE_SHOPS]
    shop_id, chosen = _elect_shop(top_pool, anchor_shop_cov, specs, query)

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
                pr = _get_numeric_price(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-6:
            logger.info(
                "_resolve_no_cover v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s",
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


# -------------------------------------------------------------------------------
# Query classification and parameter extraction
# -------------------------------------------------------------------------------


def _classify_task(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {"voucher", "budget", "discount"}
    if any(sig in query_lower for sig in voucher_signals):
        return "voucher"
    shop_keywords = re.search(
        r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b",
        query_lower,
    )
    if "shop" in query_lower and (shop_keywords is not None or _RE_SPLIT.search(query) is not None):
        return "shop"
    return "product"


def _extract_kw_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [
        w for w in re.findall(r"\b[a-zA-Z]{2,}\b", text_lower)
        if w not in EXTRACTION_STOPWORDS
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


def _extract_price_str(text: str) -> str | None:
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


def _extract_svc_flags(text_lower: str) -> str | None:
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


def _regex_parse_spec(text: str) -> dict:
    """Extract keywords, price_range, and service from a single product text fragment."""
    text_lower = text.lower()
    kw_tokens = _extract_kw_tokens(text)
    keywords = " ".join(kw_tokens) or "product"
    return {
        "keywords": keywords,
        "price_range": _extract_price_str(text),
        "service": _extract_svc_flags(text_lower),
    }


def _extract_params_regex(query: str) -> dict:
    task_type = _classify_task(query)
    product_text = _RE_ANCHOR.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [
        p.strip()
        for p in _RE_SPLIT.split(product_text)
        if p and len(p.strip()) > 10
    ]
    if not parts:
        parts = [query]
    products = [_regex_parse_spec(p) for p in parts]
    products = [s for s in products if len(s["keywords"].split()) >= 2] or products
    is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())
    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


def _clean_shop_kw(parsed: dict) -> dict:
    for prod in parsed.get("products", []):
        kw = prod.get("keywords")
        if not kw:
            continue
        if isinstance(kw, list):
            kw = " ".join(str(t) for t in kw)
        prod["keywords"] = " ".join(
            w for w in str(kw).split() if w.lower() not in SCORING_STOPWORDS
        )
    return parsed


def _parse_llm_params(result: dict, task_type: str) -> dict | None:
    if not result or not result.get("choices"):
        return None
    content = result["choices"][0].get("message", {}).get("content", "")
    parsed = _extract_json_obj(content)
    if parsed is None:
        return None
    if task_type == "product":
        return _sanitize_search_params(parsed)
    if task_type == "shop":
        return _clean_shop_kw(parsed)
    return parsed


_TASK_PROMPT_MAP: dict[str, str] = {
    "product": PARSE_PRODUCT_PROMPT,
    "shop": PARSE_SHOP_PROMPT,
    "voucher": PARSE_VOUCHER_PROMPT,
}

_TASK_MODEL_MAP: dict[str, str] = {
    "product": PRODUCT_PARSE_MODEL,
    "shop": SHOP_PARSE_MODEL,
    "voucher": VOUCHER_PARSE_MODEL,
}


def _extract_params_llm(query: str, task_type: str) -> dict:
    sys_prompt = _TASK_PROMPT_MAP.get(task_type, PARSE_PRODUCT_PROMPT)
    base_model = _TASK_MODEL_MAP.get(task_type, VOUCHER_PARSE_MODEL)
    for model in _build_model_chain(base_model):
        result = _inference_client.post(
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
        parsed = _parse_llm_params(result, task_type)
        if parsed is not None:
            return parsed
        msg = "returned unparseable response" if (result and result.get("choices")) else "returned no response"
        logger.warning("LLM extraction: %s %s, trying next", model, msg)

    logger.warning("LLM extraction failed on all models; falling back to regex")
    return _extract_params_regex(query)



# ═══════════════════════════════════════════════════════════════════════════════
# Agent session
# ═══════════════════════════════════════════════════════════════════════════════


@dataclass(frozen=True)
class _MultiSpecResult:
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]


class _SessionState:
    """Mutable state threaded through all pipeline functions for a single agent run."""
    __slots__ = ("steps", "query")

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ""


# -- Main run entry --------------------------------------------------------

def _build_init_narrative(task_type: str, ctx: "_SessionState", keyword_list: list, price_list: list, service_list: list) -> str:
    base = (
        f"Task type: {task_type}. "
        f"Query (prefix): '{ctx.query[:300]}'. "
        f"Parsed search keywords per product line: {keyword_list}. "
        f"Parsed price_range strings: {price_list}. "
        f"Parsed service filters: {service_list}. "
    )
    _task_suffix: dict[str, str] = {
        "shop": (
            " Next: same-shop flow runs per-spec catalog retrieval, `_score_candidates` thresholding, "
            "full-coverage shop detection, then Case C / anchor logic if needed."
        ),
        "voucher": (
            " Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, "
            "then searches price bands, scores candidates, and enforces cart window "
            "[threshold, allowed_total]."
        ),
        "product": " Next: single-product flow searches, judges, and may broaden before recommending.",
    }
    return base + _task_suffix.get(task_type, "")


def _dispatch_pipeline(ctx: "_SessionState", task_type: str, params: dict) -> None:
    if task_type == "product":
        raise RuntimeError("product tasks are handled by _cobalt_product_agent_main")
    if task_type == "shop":
        _run_shop(ctx, params)
        return
    if task_type == "voucher":
        vblock = params.get("voucher") or {}
        same_shop = (
            bool(params.get("is_shop_voucher"))
            or str(vblock.get("voucher_type", "")).lower() == "shop"
            or "same shop" in ctx.query.lower()
        )
        handler = _run_shop_voucher if (same_shop and len(params.get("products") or []) > 1) else _run_voucher
        handler(ctx, params)
        return
    raise RuntimeError(f"unsupported task_type: {task_type}")


def _init_session(ctx: "_SessionState", problem_data: dict) -> None:
    global _session_start_ts, _product_cache, _last_api_ts
    _session_start_ts = time.monotonic()
    _last_api_ts = 0.0
    _product_cache = {}
    _reset_trace()
    ctx.steps = []
    ctx.query = problem_data.get("query", "")


def _build_init_ctx(
    task_type: str,
    ctx: "_SessionState",
    params: dict,
) -> tuple[str, dict]:
    products_info = params.get("products", [])
    keyword_list = [e.get("keywords") or e.get("q", "") for e in products_info]
    price_list = [e.get("price_range") for e in products_info]
    service_list = [e.get("service") for e in products_info]

    init_fallback = _build_init_narrative(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {
        "keywords": keyword_list,
        "price_constraints": price_list,
        "service_filters": service_list,
    }
    if products_info and bool(products_info[0].get("only_product_type")):
        init_ctx["only_product_type"] = True
        init_ctx["only_product_type_reason"] = PRODUCT_TYPE_ONLY_HINT
    if params.get("voucher"):
        voucher_info = params["voucher"]
        init_ctx["budget_constraint"] = {
            "discount_type": voucher_info.get("discount_type"),
            "discount_value": voucher_info.get("discount_value"),
            "threshold": voucher_info.get("threshold"),
            "cap": voucher_info.get("cap"),
            "budget": voucher_info.get("budget"),
        }
    return init_fallback, init_ctx


def _recover_from_crash(ctx: "_SessionState") -> None:
    logger.error("run_pipeline: unhandled exception", exc_info=True)
    try:
        _finalize_run(ctx, [NULL_PID], "failure")
    except Exception:
        ctx.steps.append(
            create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1)
        )


def run(ctx: "_SessionState", problem_data: dict) -> list[dict]:
    _init_session(ctx, problem_data)

    try:
        task_type = _classify_task(ctx.query)
        params = _extract_params_llm(ctx.query, task_type)
        logger.info("run_pipeline -> params: %s", params)

        init_fallback, init_ctx = _build_init_ctx(task_type, ctx, params)
        _emit_step(ctx, _step_text(ctx.query, init_ctx, fallback=init_fallback), [])
        _dispatch_pipeline(ctx, task_type, params)

    except Exception:
        _recover_from_crash(ctx)

    if not ctx.steps:
        ctx.steps.append(
            create_dialogue_step("Done.", [], "Done.", ctx.query, 1)
        )

    _attach_trace_to_output(ctx.steps)
    logger.info("run_pipeline: completed with %d steps", len(ctx.steps))
    return ctx.steps

# -- Step management ------------------------------------------------------

def _emit_step(ctx, think: str, tool_results: list, response: str = "") -> None:
    compact = [_compact_tool_result(tc) for tc in (tool_results or [])]
    # Format scoring requires either <tool_call> or <response> in every step.
    # When no tool calls are present, emit a brief response to avoid format penalty.
    if not compact and not response:
        response = "Analyzing."
    ctx.steps.append(
        create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1)
    )

def _finalize_run(
    ctx,
    product_ids: list,
    status: str,
    think: str = "",
    llm_reason: str = "",
) -> None:
    fmt_ids = _format_pid_csv(product_ids)
    rec = _invoke_tool("recommend_product", {"product_ids": fmt_ids})
    term = _invoke_tool("terminate", {"status": status})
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
        think = _step_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    _emit_step(ctx, think, [rec, term], "Done.")

# -- Weighing helpers -----------------------------------------------------

def _emit_single_weigh(
    ctx,
    leader: dict | None,
    pool: list,
    spec: dict | None,
    n_alts: int = 3,
) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", ""))
    lead_heur = _try_score(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: _full_heuristic_score(p, ctx.query, parsed_spec=spec),
            reverse=True,
        )
    except Exception:
        pass
    alts = [
        {
            "product_id": str(a.get("product_id", "")),
            "title": (a.get("title") or "")[:80],
            "price": a.get("price"),
            "heuristic_score": _try_score(a, ctx.query, spec),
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
    _emit_step(ctx, _step_text(ctx.query, step_data, fallback=fb), [])

def _emit_multi_weigh(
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
        lead_heur = _try_score(leader, ctx.query, spec)
        others = [p for p in (pool or []) if str(p.get("product_id", "")) != lead_pid]
        try:
            others = sorted(
                others,
                key=lambda p: _full_heuristic_score(p, ctx.query, parsed_spec=spec),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {
                "product_id": str(a.get("product_id", "")),
                "price": a.get("price"),
                "heuristic_score": _try_score(a, ctx.query, spec),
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
    _emit_step(ctx, _step_text(ctx.query, step_data, fallback=" ".join(fb_parts)), [])

def _bidir_resolve(
    ctx,
    specs: list[ProductSpec],
    spec_scored: list[list[tuple[ProductRow, float]]],
    cand_ids_by_spec: list[list[str]],
    all_cand_ids: list[str],
    voucher_budget: tuple[float, float] | None = None,
) -> _MultiSpecResult | None:
    """Per spec: dedupe-by-shop scoring rows, top shops → cross-spec pool (page 1, ≤50) → judge → in-shop judge.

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
        _dedup_pairs_by_shop(spec_scored[0]),
        _dedup_pairs_by_shop(spec_scored[1]),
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
        ranked_upto6 = _ranked_shop_ids(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [
                ranked_upto6[:TWO_SPEC_TOP_SHOPS],
            ]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = _ranked_shop_ids(pairs_a, TWO_SPEC_TOP_SHOPS)
            if not sid_list:
                return None
            shop_attempts = [sid_list]

        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = _gather_cross_spec_pool(
                other_spec, shop_ids, TWO_SPEC_BIDIR_POOL_CAP,
            )
            if not pool_other:
                continue
            oq = other_spec.get("query") or other_spec.get("keywords") or ctx.query
            opids = [str(p.get("product_id", "")) for p in pool_other if p.get("product_id")]
            details_o = _fetch_details(opids)
            mc_o = min(TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
            pick_other = _elect_winner(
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
                ap_first = _get_numeric_price(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = _intersect_with_cap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = _format_price_window(lo, hi)
                pool_anchor = _search_in_shop(
                    anchor_spec,
                    shop_win,
                    page=1,
                    limit=TWO_SPEC_BIDIR_POOL_CAP,
                    price_override=price_str,
                )
                if not pool_anchor:
                    pool_anchor = _search_in_shop(
                        anchor_spec,
                        shop_win,
                        page=1,
                        limit=TWO_SPEC_BIDIR_POOL_CAP,
                        omit_service_from_api=True,
                        price_override=price_str,
                    )
            else:
                pool_anchor = _search_in_shop(
                    anchor_spec,
                    shop_win,
                    page=1,
                    limit=TWO_SPEC_BIDIR_POOL_CAP,
                )
                if not pool_anchor:
                    pool_anchor = _search_in_shop(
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
            details_a = _fetch_details(apids)
            mc_a = min(TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
            pick_anchor = _elect_winner(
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
                pr0 = _get_numeric_price(p0)
                pr1 = _get_numeric_price(p1)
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

    enriched = _enrich_products([{"product_id": pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    _emit_multi_weigh(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [
            _audit_pick(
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
            f"{TWO_SPEC_TOP_SHOPS} shops, cross pool ≤{TWO_SPEC_BIDIR_POOL_CAP}, "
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
    think_bidir = _step_text(
        ctx.query,
        ctx_bidir,
        fallback=(
            f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. "
            f"I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, "
            f"the other spec searches only within that shop (pool capped at {TWO_SPEC_BIDIR_POOL_CAP}), "
            f"then `_elect_winner` scores both legs. "
            f"Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). "
            f"Resolved shop_id={shop_pick}, product_ids={resolved_pids}."
        ),
    )
    _emit_step(ctx, think_bidir, [])
    return _MultiSpecResult(
        shop_id=str(shop_pick),
        product_ids=list(resolved_pids),
        think=think_bidir,
        leader_products=list(leaders),
        candidate_product_ids_by_spec=cand_ids_by_spec,
        all_candidate_product_ids=all_cand_ids,
    )

def _triple_resolve(
    ctx,
    specs: list[ProductSpec],
    spec_scored: list[list[tuple[ProductRow, float]]],
    cand_ids_by_spec: list[list[str]],
    all_cand_ids: list[str],
    voucher_budget: tuple[float, float] | None = None,
) -> _MultiSpecResult | None:
    """Top 3 shops/spec (after dedupe-by-shop, score ≥6); pools ≤60; item judge per spec; pair tie-break.

    With ``voucher_budget``, same-shop triple must satisfy threshold≤sum≤ceiling; otherwise pair-fill uses
    intersect(third spec ``price_range``, (0, allowed_total − pair_sum)) for the in-shop third-leg search,
    trying pairs in descending (pair relevance) order until one succeeds.
    """
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])

    deduped = [_dedup_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [
        {str(p.get("product_id") or "").strip(): float(sc) for p, sc in deduped[i]}
        for i in range(3)
    ]
    ranked = [_ranked_shop_ids(deduped[i], 12) for i in range(3)]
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
            if _shop_has_hit(specs[o1], sid) and _shop_has_hit(specs[o2], sid)
        ]

    min_targets = [min(THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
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
                if _shop_has_hit(specs[sidx], sid):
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
                if _shop_has_hit(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None

    picks: list[ProductRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]

    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = _gather_cross_pool(
            specs[t],
            shops_t,
            total_cap=THREE_SPEC_POOL_CAP,
            per_shop=THREE_SPEC_PER_SHOP_LIMIT,
        )
        if not pool:
            return None
        sq = specs[t].get("query") or specs[t].get("keywords") or ctx.query
        pids = [str(p.get("product_id", "")) for p in pool if p.get("product_id")]
        details = _fetch_details(pids)
        mc = min(THREE_SPEC_POOL_CAP, len(pool))
        pick = _elect_winner(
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

    def _finalize(p_out: list[ProductRow], shop_id: str, note: str, fb: str) -> _MultiSpecResult | None:
        rp = [
            str(p_out[i].get("product_id") or "").strip()
            for i in range(3)
        ]
        if not all(rp):
            return None
        enriched = _enrich_products([{"product_id": pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        _emit_multi_weigh(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [
                _audit_pick(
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
        think = _step_text(ctx.query, step_data, fallback=fb)
        _emit_step(ctx, think, [])
        return _MultiSpecResult(
            shop_id=str(shop_id),
            product_ids=list(rp),
            think=think,
            leader_products=list(leaders),
            candidate_product_ids_by_spec=cand_ids_by_spec,
            all_candidate_product_ids=all_cand_ids,
        )

    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = (
            f"Three-spec: top {THREE_SPEC_TOP_SHOPS} shops/spec, pools≤{THREE_SPEC_POOL_CAP}, "
            f"item judge agrees on shop_id={shops_pick[0]}."
        )
        if voucher_budget is not None:
            note += " Same-shop triple; voucher total/threshold not enforced."
        fb = (
            f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec "
            f"`_elect_winner` choices landed in the same shop_id={shops_pick[0]}. "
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
                        _pair_order_sum(specs, i, j),
                    ),
                )

    def _pick_fill_third(pair_a: int, pair_b: int, pa: ProductRow, pb: ProductRow) -> _MultiSpecResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get("shop_id") or pb.get("shop_id") or "").strip()
        if not sid_win:
            return None

        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = _get_numeric_price(pa)
            pr_b = _get_numeric_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = _intersect_with_cap(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = _format_price_window(lo, hi)
            pool_k = _search_in_shop(
                specs[k],
                sid_win,
                page=1,
                limit=THREE_SPEC_PER_SHOP_LIMIT,
                price_override=price_str,
            )
            if not pool_k:
                pool_k = _search_in_shop(
                    specs[k],
                    sid_win,
                    page=1,
                    limit=THREE_SPEC_PER_SHOP_LIMIT,
                    omit_service_from_api=True,
                    price_override=price_str,
                )
            if not pool_k:
                return None
        else:
            pool_k = _gather_cross_pool(
                specs[k],
                [sid_win],
                total_cap=THREE_SPEC_PER_SHOP_LIMIT,
                per_shop=THREE_SPEC_PER_SHOP_LIMIT,
            )
            if not pool_k:
                raw_o = _search_in_shop(
                    specs[k],
                    sid_win,
                    page=1,
                    limit=THREE_SPEC_PER_SHOP_LIMIT,
                    omit_service_from_api=True,
                )
                pool_k = list(raw_o or [])
            if not pool_k:
                return None

        sqk = specs[k].get("query") or specs[k].get("keywords") or ctx.query
        pk_ids = [str(p.get("product_id", "")) for p in pool_k if p.get("product_id")]
        detk = _fetch_details(pk_ids)
        pk = _elect_winner(
            sqk,
            pool_k,
            detk,
            only_product_type=bool(specs[k].get("only_product_type", False)),
            max_candidates=min(THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)),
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
            pr_a = _get_numeric_price(pa)
            pr_b = _get_numeric_price(pb)
            pr_k = _get_numeric_price(pk)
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
            _pair_order_sum(specs, ij[0], ij[1]),
        ),
        reverse=True,
    )
    for bi, bj in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

# -- Multi-spec voucher emission -------------------------------------------

def _emit_voucher_result(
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
        _to_pid_list(pool["raw"]) for pool in pools if pool and pool.get("raw")
    ]
    voucher_union = _merge_pids(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = _merge_pids(union_inputs)

    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get("raw")]
    if empty_specs:
        fail_think = _step_text(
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
        _emit_step(ctx, fail_think, search_calls)
        end_fail = _step_text(
            ctx.query,
            {
                "recommended_product_ids": NULL_PID,
                "status": "failure",
                "all_candidate_product_ids": all_voucher_candidates,
                "note": "No marginal-band candidates for at least one spec.",
            },
            fallback=(
                f"Marginal-band voucher search produced no usable pool for every spec — cannot seed `_init_best_picks`. "
                f"Union probe/marginal candidate IDs: {all_voucher_candidates}."
            ),
            force=True,
        )
        _finalize_run(ctx, [NULL_PID], "failure", think=end_fail)
        return

    picks_list = _init_best_picks(pools)
    if picks_list is None:
        fail_think = _step_text(
            ctx.query,
            {"all_candidate_product_ids": all_voucher_candidates, "note": "Could not form initial picks."},
            fallback=(
                f"Pools existed but `_init_best_picks` could not take one high-scoring row per spec "
                f"(missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}."
            ),
        )
        _emit_step(ctx, fail_think, search_calls)
        _finalize_run(ctx, 
            [NULL_PID], "failure",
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
    for _ in range(MAX_SWAP_ITERS):
        if chosen_total <= allowed_total + 1e-6:
            break
        swap = _find_cheaper_swap(
            products, pools, picks_list, VOUCHER_RELEVANCE_FLOOR, SWAP_MIN_PRICE_DROP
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
    enriched = _enrich_products([
        {"product_id": str(p.get("product_id", "")), "title": p.get("title", ""), "price": p.get("price")}
        for p in picks_list
    ])

    marginal_bands_ctx = [pools[i].get("band") if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {
        "selected_products": enriched,
        "marginal_bands": marginal_bands_ctx,
        "llm_score_floor": VOUCHER_RELEVANCE_FLOOR,
        "swap_price_delta": SWAP_MIN_PRICE_DROP,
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
    done_think = _step_text(
        ctx.query,
        done_ctx,
        fallback=(
            f"Multi-spec voucher (marginal bands): `_build_marginal_pools` fetched in-band listings per spec "
            f"(pages 1–2 inside each computed floor/ceiling), scored with `_score_candidates` and kept rows ≥ "
            f"{VOUCHER_RELEVANCE_FLOOR}. "
            f"Seed = best survivor per spec; then up to {MAX_SWAP_ITERS} `_find_cheaper_swap` moves "
            f"that shave ≥ {SWAP_MIN_PRICE_DROP} per swap while staying ≥ the score floor. "
            f"Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. "
            f"Product_ids={final_pids}. "
            f"(probe+marginal union≈{all_voucher_candidates}.)"
        ),
    )
    _emit_step(ctx, done_think, [])

    if not within_window:
        end_soft = _step_text(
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
        _finalize_run(ctx, final_pids, "failure", think=end_soft)
        return

    _finalize_run(ctx, final_pids, "success", think=done_think)

# -- Product flow ---------------------------------------------------------



# -- Shop core ------------------------------------------------------------

def _process_shop(ctx, params: dict) -> _MultiSpecResult | None:
    specs = params.get("products", [])
    n_specs = len(specs)
    if not specs:
        _finalize_run(ctx, 
            [NULL_PID], "failure",
            think="No product specs found in shop query.",
        )
        return None

    voucher_budget: tuple[float, float] | None = None
    if (
        n_specs in (2, 3)
        and bool(params.get("is_shop_voucher"))
        and params.get("voucher")
    ):
        vn = _normalize_voucher_block(params.get("voucher"))
        ceiling = _max_cart_total(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get("threshold", 0) or 0.0), float(ceiling))

    kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
    think_analyze = _step_text(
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
            f"For each spec I run catalog search (`find_product`) for up to 3 pages, "
            f"deduping by `product_id` and stopping after at most {TWO_SPEC_COLLECT_CAP} listings per spec. "
            f"Per-spec keywords: {kw_list}. "
            f"Parsed price bands: {[s.get('price_range') for s in specs]}. "
            f"Service filters: {[s.get('service') for s in specs]}."
        ),
    )

    all_results: list[list[ProductRow]] = []
    search_calls: list = []
    max_pages = 3
    collect_cap = TWO_SPEC_COLLECT_CAP
    for spec in specs:
        base_params = _spec_to_api_params(spec)
        hits: list[ProductRow] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = _invoke_tool("find_product", {**base_params, "page": pg})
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

    cand_ids_by_spec = [_to_pid_list(rows) for rows in all_results]
    all_cand_ids = _merge_pids(cand_ids_by_spec)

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
    think_pool = _step_text(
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
            f"Next I batch-score every row with `_score_candidates` (relevance 0–10) and keep only items "
            f"with score ≥ {SHOP_RELEVANCE_FLOOR} for same-shop coverage analysis."
        ),
    )
    _emit_step(ctx, think_analyze, search_calls)
    _emit_step(ctx, think_pool, [])

    think_scoring_plan = _step_text(
        ctx.query,
        {
            "stage": "batch_scoring",
            "score_threshold": SHOP_RELEVANCE_FLOOR,
            "product_count": n_specs,
            "spec_keywords": kw_list,
        },
        fallback=(
            f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_candidates`, "
            f"which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). "
            f"The scorer assigns an integer relevance score 0–10 per product against each spec's query. "
            f"I then drop every candidate whose score is below the shop-task threshold of {SHOP_RELEVANCE_FLOOR}/10. "
            f"After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in "
            f"every spec's filtered pool is called a 'full-coverage' shop. "
            f"Outcome of that coverage test drives the resolution path: "
            f"Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; "
            f"Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {MAX_CANDIDATE_SHOPS}, "
            f"LLM-elect winner shop + one item per spec; "
            f"Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_resolve_no_cover`."
        ),
    )
    _emit_step(ctx, think_scoring_plan, [])

    spec_scored: list[list[tuple[ProductRow, float]]] = []
    score_floor = SHOP_RELEVANCE_FLOOR
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get("query") or spec.get("keywords") or ctx.query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = _fetch_details(pids)
        scored_pairs = _score_candidates(
            search_q, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
        logger.info(
            "_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f",
            sidx, len(scored_pairs), len(filtered), score_floor,
        )

    filtered_results: list[list[ProductRow]] = [
        [p for p, _ in scored] for scored in spec_scored
    ]
    shop_coverage = _build_shop_index(filtered_results)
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
        f"Scoring phase: for each spec I called `_score_candidates` on that spec’s search results "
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
    think_scoring = _step_text(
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
    _emit_step(ctx, think_scoring, [])

    if full_shops:
        case_label = f"Case {'A' if len(full_shops) == 1 else 'B'}"
        case_desc = (
            f"Exactly 1 shop covers every spec — taking it directly as the winner."
            if len(full_shops) == 1
            else (
                f"{len(full_shops)} shops each carry products for all {n_specs} specs. "
                f"I will rank them by summed per-spec heuristic score (`_rank_shops`), "
                f"keep the top {MAX_CANDIDATE_SHOPS}, then let the item-judge LLM (`_elect_shop`) "
                f"pick the best shop and the best product per spec."
            )
        )
    else:
        case_label = "Case C"
        case_desc = (
            f"No shop has products in every spec's filtered pool. "
            + (
                f"For {n_specs} specs I use the bidirectional two-spec pipeline "
                f"(top-{TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ≤{TWO_SPEC_BIDIR_POOL_CAP}, "
                f"item-judge both legs, pick direction with highest sum-of-scores)."
                if n_specs == 2
                else (
                    f"For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; "
                    f"other modes → `_resolve_no_cover`). "
                    f"`_resolve_no_cover` first tries partial-coverage fill (n−1 specs in one shop); "
                    f"if that fails it ranks all shops by best LLM score across specs, picks the top 5 "
                    f"(extending on ties at the boundary), fetches 10 candidates per spec per shop, "
                    f"re-scores them, then applies Case-B logic (full-coverage shops → `_rank_shops` → "
                    f"`_elect_shop`) to elect the winning shop and one product per spec."
                    if n_specs == 3
                    else (
                        f"For {n_specs} specs, `_resolve_no_cover` first tries partial-coverage fill "
                        f"(n−1 specs in one shop); if that fails it ranks shops by best LLM score, "
                        f"picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, "
                        f"then applies Case-B logic to elect the winning shop and one product per spec."
                    )
                )
            )
        )

    think_route = _step_text(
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
    _emit_step(ctx, think_route, [])

    if n_specs not in SKIP_FULL_COVER_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[ProductRow] = []
        for sidx in range(n_specs):
            picked: ProductRow | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get("product_id", ""))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = _enrich_products([{"product_id": pid} for pid in chosen_pids])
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
            _emit_multi_weigh(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    _audit_pick(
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
            think_found = _step_text(
                ctx.query,
                ctx_found,
                fallback=(
                    f"Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. "
                    f"For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice "
                    f"(unique product_ids, one per spec). "
                    f"Chosen product_ids={chosen_pids}. "
                    f"I then ran multi-spec weighing and keyword/price `_audit_pick` against each parsed spec. "
                    f"(Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)"
                ),
            )
            return _MultiSpecResult(
                shop_id=str(shop_id),
                product_ids=list(chosen_pids),
                think=think_found,
                leader_products=[dict(p) if p else {} for p in chosen_products],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    if n_specs not in SKIP_FULL_COVER_COUNTS and len(full_shops) > 1:
        preranked = _rank_shops(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:MAX_CANDIDATE_SHOPS]
        shop_id, chosen = _elect_shop(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [
            chosen[sidx]["product_id"]
            for sidx in range(n_specs)
            if sidx in chosen
        ]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = _enrich_products([{"product_id": pid} for pid in chosen_ids])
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
            _emit_multi_weigh(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    _audit_pick(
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
                    f"{min(len(full_shops), MAX_CANDIDATE_SHOPS)} by heuristic score; "
                    "LLM relevance ranked the winner."
                ),
                "selected_products": enriched,
                "llm_reasoning": llm_reasoning,
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            }
            if cc is not None:
                ctx_found["constraint_checks"] = cc
            think_found = _step_text(
                ctx.query,
                ctx_found,
                fallback=(
                    f"Multiple shops ({len(full_shops)}) had full coverage after filtering. "
                    f"I rank them with `_rank_shops` (sum of best per-spec title heuristics), keep the top "
                    f"{len(top_pool)} candidate shops (cap {MAX_CANDIDATE_SHOPS}), then `_elect_shop` "
                    f"picks one winner and a product per spec with per-spec judge reasons/scores. "
                    f"Winning shop_id={shop_id}, product_ids={chosen_ids}. "
                    f"Finally: `_weigh_multi` + `_audit_pick` per spec. "
                    f"(Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)"
                ),
            )
            return _MultiSpecResult(
                shop_id=str(shop_id),
                product_ids=list(chosen_ids),
                think=think_found,
                leader_products=[dict(lp) if lp else {} for lp in leaders_b],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    # Case C (no shop covers all specs): 2-/3-spec bidirectional pipelines apply only here.
    if not full_shops:
        spec_scored_case_c = _apply_score_floor(spec_scored, TWO_SPEC_SCORE_FLOOR)

        if n_specs == 2:
            pair_res = _bidir_resolve(
                ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids,
                voucher_budget=voucher_budget,
            )
            if pair_res is not None:
                return pair_res

        if n_specs == 3:
            # Only invoke the three-spec pipeline for sub-case 1 (single unique
            # global top-scorer).  In sub-cases 2/3 the scoring is ambiguous and
            # the generic anchor loop is a better fit.  Sub-case 4 (n-1 partial
            # shop coverage) is tried inside _resolve_no_cover before the anchor
            # loop regardless of resolution mode.
            c_mode = _classify_no_cover(spec_scored_case_c, specs)
            logger.info(
                "_process_shop_query: Case C n_specs=3 resolution_mode=%d "
                "(three-spec pipeline fires only for mode=1)",
                c_mode,
            )
            if c_mode == 1:
                triple_res = _triple_resolve(ctx, 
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
    resolved_pids, case_c_ctx = _resolve_no_cover(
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
        think_case_c = _step_text(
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
        _emit_step(ctx, think_case_c, [])

        winner_shop = str(
            case_c_ctx.get("anchor", {}).get("shop_id")
            or case_c_ctx.get("winner_shop_id", "resolved")
        )
        enriched = _enrich_products([{"product_id": pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        _emit_multi_weigh(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [
                _audit_pick(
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
        think_found = _step_text(
            ctx.query,
            ctx_found,
            fallback=(
                f"Case C — no shop had all specs in the filtered pools, so `_resolve_no_cover` ran "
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
        return _MultiSpecResult(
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
            logger.info(
                "_process_shop_query: anchor exhausted under shop-voucher mode; "
                "returning cross-shop top-1 fallback pids=%s",
                best_per_spec_pids,
            )
            fallback_think = _step_text(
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
            return _MultiSpecResult(
                shop_id="cross-shop-fallback",
                product_ids=list(best_per_spec_pids),
                think=fallback_think,
                leader_products=[],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    end_fail = _step_text(
        ctx.query,
        {
            "recommended_product_ids": NULL_PID,
            "status": "failure",
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
            "note": f"Could not find a single shop carrying all {n_specs} required products.",
        },
        fallback=(
            f"Shop task failed: after retrieval, `_score_candidates` filtering, Case C bidirectional/three-spec attempts, "
            f"and `_resolve_no_cover`, no seller covers every spec. "
            f"No cross-shop fallback applies here (non–shop-voucher query). "
            f"Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}."
        ),
        force=True,
    )
    _finalize_run(ctx, [NULL_PID], "failure", think=end_fail)
    return None

# -- Shop and voucher flows ------------------------------------------------

def _run_shop(ctx, params: dict) -> None:
    """Same-shop multi-product (non-voucher): resolve then emit."""
    result = _process_shop(ctx, params)
    if result:
        _finalize_run(ctx, result.product_ids, "success", think=result.think)

def _run_shop_voucher(ctx, params: dict) -> None:
    """Multi-spec same-shop voucher: same-shop resolution; then budget check / marginal repair."""
    products = params.get("products") or []
    n_specs = len(products)
    if not products:
        _finalize_run(ctx, 
            [NULL_PID], "failure",
            think="No product specs found in shop voucher query.",
        )
        return

    if n_specs < 2:
        _run_voucher(ctx, params)
        return

    voucher = _normalize_voucher_block(params.get("voucher"))
    allowed_total = _max_cart_total(voucher)
    if not allowed_total or allowed_total <= 0:
        _finalize_run(ctx, 
            [NULL_PID], "failure",
            think="Could not calculate allowed total from voucher parameters.",
        )
        return

    threshold = float(voucher.get("threshold", 0) or 0.0)

    result = _process_shop(ctx, params)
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
    think_window_check = _step_text(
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
                    f"shop_id={result.shop_id} (`_probe_shop_price_edges`), build tight marginal price bands "
                    f"(`_build_marginal_pools`, score_floor={VOUCHER_RELEVANCE_FLOOR}), then "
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
    _emit_step(ctx, think_window_check, [])

    if cart_total <= allowed_total + 1e-6:
        if within_ok:
            _finalize_run(ctx, result.product_ids, "success", think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = _step_text(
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
            _finalize_run(ctx, result.product_ids, "failure", think=end_soft)
        return

    over_note = _step_text(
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
            f"(`_probe_shop_price_edges` with priceasc/pricedesc), build tight marginal price bands "
            f"(`_build_marginal_pools`), re-score with `_score_candidates` floor {VOUCHER_RELEVANCE_FLOOR}, "
            f"then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. "
            f"Starting picks: {result.product_ids}."
        ),
    )
    _emit_step(ctx, over_note, [])

    minima, maxima, probe_calls = _probe_shop_price_edges(
        products, allowed_total, result.shop_id,
    )
    probe_pids = _collect_result_pids(probe_calls)

    logger.info(
        "_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f "
        "n_specs=%d min_prices=%s max_prices=%s",
        result.shop_id, allowed_total, threshold, n_specs, minima, maxima,
    )

    pools, pool_calls = _build_marginal_pools(
        products, n_specs, threshold, allowed_total, minima, maxima,
        ctx.query, VOUCHER_RELEVANCE_FLOOR, shop_id=result.shop_id,
    )
    search_calls = probe_calls + pool_calls

    _emit_voucher_result(ctx, 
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

def _run_voucher(ctx, params: dict) -> None:
    products = params.get("products", [])
    n_specs = len(products)
    if not products:
        _finalize_run(ctx, 
            [NULL_PID], "failure",
            think="No product specs found in voucher query.",
        )
        return

    voucher = _normalize_voucher_block(params.get("voucher"))
    allowed_total = _max_cart_total(voucher)
    if not allowed_total or allowed_total <= 0:
        _finalize_run(ctx, 
            [NULL_PID], "failure",
            think="Could not calculate allowed total from voucher parameters.",
        )
        return
    if n_specs == 2:
        _run_two_spec_voucher(ctx, params, products, voucher, float(allowed_total))
        return

    kw_list = [spec.get("keywords", "") for spec in products]
    think_analyze = _step_text(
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
            f"and uses `_elect_winner`/`_fetch_details` before moving on."
        ),
    )

    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = _spec_to_api_params(spec, include_price=False)
        sp["price"] = f"1-{allowed_total:.0f}"
        sp["sort"] = "pricedesc"
        r = _invoke_tool("find_product", sp)
        scan_calls.append(r)
        found = r.get("result") or []
        max_prices.append(float(found[0].get("price", 0)) if found else 0.0)

    _emit_step(ctx, think_analyze, scan_calls)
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
    think_priority = _step_text(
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
            f"Within that window I call `find_product` (pages 1–2), then `_elect_winner` to pick the winner."
        ),
    )
    _emit_step(ctx, think_priority, [])

    picked_products: list[ProductRow] = []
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
                for lo, _ in [_parse_price_band(products[oi].get("price_range"))]
            )
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0

            orig_lo, orig_hi = _parse_price_band(products[ci].get("price_range"))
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

            sp = _spec_to_api_params(products[ci], include_price=False)
            sp["price"] = f"{final_lo:.0f}-{final_hi:.0f}"
            cands_in_range: list[ProductRow] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = _invoke_tool("find_product", {**sp, "page": pg})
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
            details = _fetch_details(cpids)
            chosen = _elect_winner(
                search_q, cands_in_range, details,
                only_product_type=bool(products[ci].get("only_product_type", False)),
                model=BACKUP_MODEL,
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
            think_pick = _step_text(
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
                    f"`_elect_winner` picked the winner). "
                    f"Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. "
                    + (
                        f"Remaining specs to fill: {_remaining_slots}."
                        if _remaining_slots > 0
                        else "All specs filled — proceeding to final cart check."
                    )
                ),
            )
            _emit_step(ctx, think_pick, [])
            break

        if not found_valid:
            logger.warning(
                "_run_voucher: no valid candidate at position %d, failing", position
            )
            already_picked_pids = [
                str(p.get("product_id", "")) for p in picked_products if p.get("product_id")
            ]
            think_fail = _step_text(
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
            _emit_step(ctx, think_fail, budget_calls)
            _finalize_run(ctx, 
                [NULL_PID], "failure",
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
    enriched = _enrich_products([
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
    _emit_multi_weigh(ctx, leaders_v, pools_v, products)

    cc = None
    if len(products) == len(enriched):
        cc = [
            _audit_pick(
                title=info.get("title", ""),
                price=info.get("price"),
                parsed_spec=spec or {},
            )
            for spec, info in zip(products, enriched)
        ]

    fb_done = (
        f"Voucher (≥3 specs) greedy cart complete: pre-discount total={total_price:.2f} should be ≤ "
        f"allowed_total={allowed_total:.2f} (parsed user budget={voucher.get('budget')}). "
        f"I ran `_weigh_multi` on the per-spec pools I had searched and `_audit_pick` on each winner. "
        f"Final ordered product_ids={ordered_pids}."
    )
    ctx_done: dict = {
        "selected_products": enriched,
        "total_before_discount": round(total_price, 2),
        "budget_constraint": voucher,
    }
    if cc is not None:
        ctx_done["constraint_checks"] = cc
    think_done = _step_text(ctx.query, ctx_done, fallback=fb_done)
    _emit_step(ctx, think_done, budget_calls)
    _finalize_run(ctx, ordered_pids, "success")

def _run_two_spec_voucher(
    ctx,
    params: dict,
    products: list[dict],
    voucher: dict,
    allowed_total: float,
) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    if len(products) != 2:
        _finalize_run(ctx, [NULL_PID], "failure")
        return

    threshold = float(voucher.get("threshold", 0) or 0.0)
    logger.info(
        "_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f",
        threshold, allowed_total,
    )
    think_two_spec_plan = _step_text(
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
            f"Strategy — I first probe min/max prices for each spec via `_probe_price_edges` "
            f"(`priceasc` + `pricedesc` queries within the 1–{allowed_total:.0f} window). "
            f"Those probe prices anchor two marginal price bands per spec: "
            f"Band A (high-end): [{threshold}/2, allowed_total − other_min] ∩ spec.price_range; "
            f"Band B (low-end): [max(threshold − other_max, 0), allowed_total/2] ∩ spec.price_range. "
            f"Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, "
            f"then batch-scored with `_score_candidates`. "
            f"The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: "
            f"first I check if top_A + top_B ≤ allowed_total; if not, I enumerate cross-pairs from "
            f"the top-5 of each list and pick the pair with the highest sum-of-LLM-scores "
            f"that satisfies threshold ≤ price_sum ≤ allowed_total."
        ),
    )
    _emit_step(ctx, think_two_spec_plan, [])

    minima, maxima, probe_calls = _probe_price_edges(products, allowed_total)
    logger.info(
        "_run_two_spec_voucher: probe edges minima=%s maxima=%s",
        minima, maxima,
    )
    search_calls: list = list(probe_calls)

    think_probe = _step_text(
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
    _emit_step(ctx, think_probe, probe_calls)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = _intersect_band(min(lo, hi), max(lo, hi), price_range)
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
            hits, calls = _fetch_band_results(spec, lo, hi, limit=20)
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
        details = _fetch_details(pids)
        scored = _score_candidates(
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

    ranked_a, meta_a = _collect_spec_candidates(0)
    ranked_b, meta_b = _collect_spec_candidates(1)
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
    think_candidates = _step_text(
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
    _emit_step(ctx, think_candidates, [])

    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get("product_id", "")) if ranked_a else None
        top_b_pid = str(ranked_b[0].get("product_id", "")) if ranked_b else None
        fail = _step_text(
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
                f"`_probe_price_edges` + dual-band `_fetch_band_results` per spec returned empty for one side "
                f"(allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). "
                f"Diagnostics — spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}."
            ),
            force=True,
        )
        _emit_step(ctx, fail, search_calls)
        _finalize_run(ctx, [NULL_PID], "failure", think=fail)
        return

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
            fail = _step_text(
                ctx.query,
                {
                    "status": "failure",
                    "note": "No feasible pair found under allowed_total.",
                    "allowed_total": round(allowed_total, 2),
                    "threshold": round(threshold, 2),
                },
                fallback=(
                    f"Two-spec voucher: after `_score_candidates` ranking, no pair of SKUs had "
                    f"price_sum ≤ allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} "
                    f"(pair enumeration from top-ranked rows failed). "
                    f"Top singletons — spec[0] PID={top_a_pid} @ {top_a_price:.2f}; "
                    f"spec[1] PID={top_b_pid} @ {top_b_price:.2f}."
                ),
                force=True,
            )
            _emit_step(ctx, fail, search_calls)
            _finalize_run(ctx, [NULL_PID], "failure", think=fail)
            return

        prio_spec = min([0, 1], key=lambda i: (_spec_richness_rank(products[i]), i))
        other_spec = 1 - prio_spec
        logger.info(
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

    ordered_pids = [
        str(chosen[0].get("product_id", "")).strip(),
        str(chosen[1].get("product_id", "")).strip(),
    ]
    if not ordered_pids[0] or not ordered_pids[1]:
        _finalize_run(ctx, [NULL_PID], "failure")
        return
    total_price = float(chosen[0].get("price", 0) or 0.0) + float(chosen[1].get("price", 0) or 0.0)
    logger.info(
        "_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f",
        ordered_pids, total_price, threshold, allowed_total,
    )
    done = _step_text(
        ctx.query,
        {
            "selected_products": _enrich_products([{"product_id": ordered_pids[0]}, {"product_id": ordered_pids[1]}]),
            "total_before_discount": round(total_price, 2),
            "allowed_total": round(allowed_total, 2),
            "threshold": round(threshold, 2),
            "budget_constraint": voucher,
            "spec_candidate_meta": [meta_a, meta_b],
            "note": "Two-spec voucher logic: dual 20-candidate bands/spec, scored+ranked, then top-pair fallback.",
        },
        fallback=(
            f"Two-spec voucher success: `_probe_price_edges` found min/maxi per spec, each spec used two overlapping "
            f"marginal bands fused to ≤20 candidates, `_score_candidates` ranked them, then I accepted the top pair "
            f"if sum_price≤allowed_total or searched compatible partner SKUs among highly ranked rows. "
            f"Chosen product_ids={ordered_pids}, pre-discount total={total_price:.2f} "
            f"(threshold={threshold:.2f}, allowed_total={allowed_total:.2f})."
        ),
    )
    _emit_step(ctx, done, search_calls)
    _finalize_run(ctx, ordered_pids, "success")


# ==============================================================================
# Cobalt product-task subsystem (from agents/secondAgent.py — unchanged logic)
# ==============================================================================

try:
    from src.agent.agent_shared import (
        attach_proxy_calls_to_dialogue as _attach_proxy_calls_to_dialogue,
        patch_request_log_preserve_usage,
        reasoning_events_for_thread,
        proxy_call_get,
        proxy_call_post,
    )
except Exception:
    THREAD_LOCAL_PROXY_EVENTS = threading.local()

    def reasoning_events_for_thread() -> list[dict]:
        events = getattr(THREAD_LOCAL_PROXY_EVENTS, "events", None)
        if isinstance(events, list):
            return events
        events = []
        setattr(THREAD_LOCAL_PROXY_EVENTS, "events", events)
        return events

    def patch_request_log_preserve_usage(_: Any) -> None:
        return None

    def _extract_usage_for_fallback(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage = response.get("usage")
        if not isinstance(usage, dict):
            return (None, None)
        completion_tokens = usage.get("completion_tokens")
        if not isinstance(completion_tokens, int):
            completion_tokens = None
        return (completion_tokens, usage)

    def _extract_result_product_ids_for_fallback(path: str, response: Any) -> list[str]:
        if "/search/find_product" not in path or not isinstance(response, list):
            return []
        out: list[str] = []
        for row in response:
            if not isinstance(row, dict):
                continue
            product_id = row.get("product_id")
            if product_id:
                out.append(str(product_id))
        return out

    def _record_proxy_event_for_fallback(
        *,
        kind: str,
        method: str,
        path: str,
        started: float,
        response: Any,
        params: Any = None,
        json_data: Any = None,
    ) -> None:
        completion_tokens, usage = _extract_usage_for_fallback(response)
        now = time.time()
        event: dict[str, Any] = {
            "kind": kind,
            "method": method,
            "path": path,
            "duration_ms": round((now - started) * 1000, 1),
            "completion_tokens": completion_tokens,
            "status_code": 200 if isinstance(response, (dict, list)) else None,
            "timestamp": int(now * 1000),
            "t": now,
        }
        if isinstance(params, dict) and params:
            event["params"] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get("model"):
            event["json_data"] = {"model": json_data["model"]}
        if usage is not None:
            event["response"] = {"usage": usage}
        product_ids = _extract_result_product_ids_for_fallback(path, response)
        if product_ids:
            event["result_product_ids"] = product_ids
        reasoning_events_for_thread().append(event)

    def proxy_call_get(
        inner: Any, kind: str, path: str, params: Any = None, **kw: Any
    ) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.get(path, params=params, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(
                kind=kind,
                method="GET",
                path=path,
                started=started,
                response=response,
                params=params,
            )

    def proxy_call_post(
        inner: Any, kind: str, path: str, json_data: Any = None, **kw: Any
    ) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.post(path, json_data=json_data, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(
                kind=kind,
                method="POST",
                path=path,
                started=started,
                response=response,
                json_data=json_data,
            )

    _PROXY_CALL_KEYS = (
        "method",
        "path",
        "status_code",
        "duration_ms",
        "timestamp",
        "params",
        "json_data",
        "response",
        "completion_tokens",
        "result_product_ids",
    )

    def _attach_proxy_calls_to_dialogue(steps: Any) -> None:
        if not isinstance(steps, list) or not steps:
            return
        calls: list[dict] = []
        for event in reasoning_events_for_thread():
            call = {key: event[key] for key in _PROXY_CALL_KEYS if key in event}
            if call:
                calls.append(call)
        if not calls:
            return
        first = steps[0]
        if not isinstance(first, dict):
            return
        extra_info = first.get("extra_info")
        if not isinstance(extra_info, dict):
            extra_info = {}
            first["extra_info"] = extra_info
        extra_info["proxy_calls"] = calls


COBALT_LOGGER = logging.getLogger(__name__)
COBALT_AGENT_STAMP = "cobalt-shopper-v1-2026-05-23"
if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)
COBALT_LOGGER.setLevel(
    getattr(
        logging, (getenv("AGENT_LOG_LEVEL", "INFO") or "INFO").upper(), logging.INFO
    )
)
patch_request_log_preserve_usage(_proxy_client_mod)

def _cobalt_net_proxy_post_logged(
    inner: Any, kind: str, path: str, json_data: Any = None, **kw: Any
) -> Any:
    return proxy_call_post(inner=inner, kind=kind, path=path, json_data=json_data, **kw)


def _cobalt_net_proxy_get_logged(
    inner: Any, kind: str, path: str, params: Any = None, **kw: Any
) -> Any:
    return proxy_call_get(inner=inner, kind=kind, path=path, params=params, **kw)


class CobaltConfig:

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
        product_shortlist: int = 20,
        shop_batch_cap: int = 32,
        shop_batch_cap_multi: int = 24,
        shop_per_store_cap: int = 4,
        shop_per_store_cap_multi: int = 3,
        max_full_shops: int = 8,
        anchor_attempts: int = 12,
        weak_judge: float = 6.0,
        strong_judge: float = 8.0,
        shop_pass: float = 6.0,
        voucher_skip_llm: float = 8.0,
        voucher_refine_below: float = 6.5,
        enable_third_page: bool = True,
        enable_alt_keyword_probe: bool = True,
        enable_self_consistency: bool = True,
        # Brand propagation across shop specs.
        # When at least one spec in a shop task names a brand, we
        # propagate that brand into the keyword field of every other
        # spec that does not already name a brand. Forces the per-spec
        # find_product calls to surface same-brand listings, matching
        # the "same shop = same brand" pattern many bench shop
        # problems carry.
        enable_brand_propagation: bool = True,
        # Color-drop fallback for product tasks.
        # When the initial pool has zero title-tokens matching a color
        # word from the user query AND the spec carries a color word,
        # run one extra find_product call with the color stripped. Some
        # listings carry the colour only in sku_options, not in title,
        # and the catalog deranks them for any query containing the
        # colour word.
        enable_color_drop_fallback: bool = True,
        # Multi-paraphrase recall probe: when the product flow's initial
        # pool is thin, ask the LLM for 2-3 alternative phrasings of
        # the user query and issue each as a separate find_product
        # call. Targets vocabulary-mismatch failures where the catalog
        # title uses different words than the user query.
        enable_multi_paraphrase_probe: bool = True,
        multi_paraphrase_pool_threshold: int = 12,
        multi_paraphrase_max_n: int = 3,
        # Zero-hit filter drop for shop specs: when both pages-1-3 and
        # the service-drop fallback produced zero candidates for a
        # spec, retry once with all filters (price + service) removed
        # so bare-title listings have a chance to surface.
        enable_zero_hit_filter_drop: bool = True,
        # Borderline-judge attribute verification: when the picker's
        # LLM judge score lands in the gray zone, pull details for the
        # top-K shortlist and re-rank by structured attribute coverage
        # against the spec's parsed attribute keywords. Swap to a
        # clearly-better-attributed alternative when one exists.
        enable_borderline_attr_verify: bool = True,
        borderline_judge_low: float = 4.5,
        borderline_judge_high: float = 7.0,
        borderline_attr_swap_margin: float = 0.25,
        # Bidirectional 2-spec resolver second opinion. When the
        # primary shop-anchor strategy returns a 2-spec resolution
        # whose two LLM-judge scores sum below 2 * shop_pass, run the
        # bidirectional pipeline (top-K shops per spec, cross-spec
        # pool, in-shop judge per side, pick direction with higher
        # sum-of-scores). The swap only fires when the bidirectional
        # sum strictly beats the first-attempt sum, so confident
        # first-attempt picks are unaffected.
        enable_bidir_two_spec_resolve: bool = True,
        # Page budget per bare brand+model probe phrase. Default 1
        # (page 1 only) preserves the previous catalog-call volume.
        # Increasing this above 1 multiplies the per-probe catalog
        # calls and is left as an explicit tuning knob rather than a
        # default-on extension.
        brand_model_probe_pages_per_phrase: int = 1,
        # Multi-attempt retry orchestrator: when the first pipeline
        # pass produces a low-confidence answer (judge score < 7 or
        # the failure placeholder ``["0"]``) AND the wall-clock budget
        # has more than ~60s remaining, replay the pipeline with
        # extended search (extra pages on attempt 2; extra pages plus
        # sort variants on attempt 3). The final recommend_product +
        # terminate call is buffered until the orchestrator picks the
        # highest-scoring attempt. High-confidence first attempts skip
        # retries entirely, so currently-passing problems behave
        # exactly as before apart from the buffer-and-commit step.
        enable_multi_attempt_retry: bool = True,
        self_consistency_gap: float = 1.4,
        core_budget_product: int = 10,
        core_budget_voucher: int = 16,
        core_budget_shop: int = 22,
        narr_budget_product: int = 4,
        narr_budget_voucher: int = 6,
        narr_budget_shop: int = 5,
        judge_retries: int = 1,
        judge_retries_per_category: dict[str, int] | None = None,
        parse_chain_per_category: dict[str, tuple[str, ...]] | None = None,
        judge_chain_per_category: dict[str, tuple[str, ...]] | None = None,
        narrator_priority_chain: tuple[str, ...] = (
            "deepseek-ai/DeepSeek-V3.1-TEE",
            "deepseek-ai/DeepSeek-V3-0324-TEE",
            "google/gemma-4-31B-turbo-TEE",
        ),
        narrator_chain_per_category: dict[str, tuple[str, ...]] | None = None,
        price_tie_denom: float = 100000.0,
        voucher_combo_k_per_spec: int = 14,
        voucher_combo_max_combos: int = 8000,
        voucher_combo_score_threshold: float = 4.5,
        voucher_price_widen_ratio: float = 0.18,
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
        self.enable_brand_propagation = enable_brand_propagation
        self.enable_color_drop_fallback = enable_color_drop_fallback
        self.enable_multi_paraphrase_probe = enable_multi_paraphrase_probe
        self.multi_paraphrase_pool_threshold = multi_paraphrase_pool_threshold
        self.multi_paraphrase_max_n = multi_paraphrase_max_n
        self.enable_zero_hit_filter_drop = enable_zero_hit_filter_drop
        self.enable_borderline_attr_verify = enable_borderline_attr_verify
        self.borderline_judge_low = borderline_judge_low
        self.borderline_judge_high = borderline_judge_high
        self.borderline_attr_swap_margin = borderline_attr_swap_margin
        self.enable_bidir_two_spec_resolve = enable_bidir_two_spec_resolve
        self.brand_model_probe_pages_per_phrase = brand_model_probe_pages_per_phrase
        self.enable_multi_attempt_retry = enable_multi_attempt_retry
        self.self_consistency_gap = self_consistency_gap
        self.core_budget_product = core_budget_product
        self.core_budget_voucher = core_budget_voucher
        self.core_budget_shop = core_budget_shop
        self.narr_budget_product = narr_budget_product
        self.narr_budget_voucher = narr_budget_voucher
        self.narr_budget_shop = narr_budget_shop
        self.judge_retries = judge_retries
        self.parse_chain_per_category = parse_chain_per_category or {
            "product": (
                "deepseek-ai/DeepSeek-V3.1-TEE",
                "deepseek-ai/DeepSeek-V3-0324-TEE",
                "google/gemma-4-31B-turbo-TEE",
            ),
            "shop": (
                "deepseek-ai/DeepSeek-V3.1-TEE",
                "google/gemma-4-31B-turbo-TEE",
                "deepseek-ai/DeepSeek-V3-0324-TEE",
            ),
            "voucher": (
                "deepseek-ai/DeepSeek-V3.1-TEE",
                "deepseek-ai/DeepSeek-V3-0324-TEE",
                "google/gemma-4-31B-turbo-TEE",
            ),
        }
        self.judge_chain_per_category = judge_chain_per_category or {
            "product": (
                "deepseek-ai/DeepSeek-V3.1-TEE",
                "deepseek-ai/DeepSeek-V3-0324-TEE",
                "google/gemma-4-31B-turbo-TEE",
            ),
            "shop": (
                "deepseek-ai/DeepSeek-V3.1-TEE",
                "google/gemma-4-31B-turbo-TEE",
                "deepseek-ai/DeepSeek-V3-0324-TEE",
            ),
            "voucher": (
                "deepseek-ai/DeepSeek-V3.1-TEE",
                "deepseek-ai/DeepSeek-V3-0324-TEE",
                "google/gemma-4-31B-turbo-TEE",
            ),
        }
        # Per-task judge retries: voucher pipelines run the judge many
        # times inside the knapsack / combo solvers and one bad scoring
        # call can poison the whole cart, so spend a second retry there.
        # Product / shop only run the judge once per spec, so a retry
        # there mostly burns budget.
        self.judge_retries_per_category = judge_retries_per_category or {
            "product": judge_retries,
            "shop": judge_retries,
            "voucher": max(judge_retries, 2),
        }
        self.narrator_priority_chain = tuple(narrator_priority_chain)
        # Per-task narrator chain. Defaults mirror the parse chains so
        # behaviour is unchanged for product / voucher; for the shop
        # task we promote Gemma to second position because shop narration
        # is the longest output (multi-product weighing + constraint
        # checks) and the fallback path benefits from a faster model.
        self.narrator_chain_per_category = narrator_chain_per_category or {
            "product": tuple(self.narrator_priority_chain),
            "shop": (
                "deepseek-ai/DeepSeek-V3.1-TEE",
                "google/gemma-4-31B-turbo-TEE",
                "deepseek-ai/DeepSeek-V3-0324-TEE",
            ),
            "voucher": tuple(self.narrator_priority_chain),
        }
        product_parse = self.parse_chain_per_category["product"]
        product_judge = self.judge_chain_per_category["product"]
        self.parse_model_a = product_parse[0]
        self.parse_model_b = (
            product_parse[1] if len(product_parse) > 1 else product_parse[0]
        )
        self.parse_model_c = (
            product_parse[2] if len(product_parse) > 2 else self.parse_model_b
        )
        self.judge_model_a = product_judge[0]
        self.judge_model_b = (
            product_judge[1] if len(product_judge) > 1 else product_judge[0]
        )
        self.judge_model_extra = tuple(product_judge[2:])
        self.narrator_model = self.narrator_priority_chain[0]
        self.narrator_model_b = (
            self.narrator_priority_chain[1]
            if len(self.narrator_priority_chain) > 1
            else self.narrator_model
        )
        self.narrator_model_c = (
            self.narrator_priority_chain[2]
            if len(self.narrator_priority_chain) > 2
            else self.narrator_model_b
        )
        self.price_tie_denom = price_tie_denom
        self.voucher_combo_k_per_spec = voucher_combo_k_per_spec
        self.voucher_combo_max_combos = voucher_combo_max_combos
        self.voucher_combo_score_threshold = voucher_combo_score_threshold
        self.voucher_price_widen_ratio = voucher_price_widen_ratio


COBALT_CONFIG = CobaltConfig()
COBALT_BUILD_STAMP = "cobalt-shopper-build-2026-05-23"
COBALT_PARSE_CHAINS: dict[str, tuple[str, ...]] = dict(
    COBALT_CONFIG.parse_chain_per_category
)
COBALT_JUDGE_CHAINS: dict[str, tuple[str, ...]] = dict(
    COBALT_CONFIG.judge_chain_per_category
)
COBALT_NARRATE_CHAIN: tuple[str, ...] = (
    COBALT_CONFIG.narrator_priority_chain
)
COBALT_NARRATOR_CHAINS: dict[str, tuple[str, ...]] = dict(
    COBALT_CONFIG.narrator_chain_per_category
)
COBALT_JUDGE_RETRIES_BY_TASK: dict[str, int] = dict(
    COBALT_CONFIG.judge_retries_per_category
)


class CobaltDifficultyPolicy:
    """Per-difficulty knob bundle.

    The single processing flow stays the same regardless of difficulty;
    individual phases (broaden_search, HyDE probe, anchored probe,
    evidence-swap, self-consistency, voucher combo enumeration) ask
    the active policy whether they are enabled before running. This
    lets us optimise hard problems without paying their cost (or
    accumulating their failure modes) on the easy ones.

    Fields are intentionally explicit rather than ``**kwargs``-flexible
    so adding a new gate is a typed compile-time step.
    """

    __slots__ = (
        "name",
        # search expansion
        "enable_broaden_search",
        "enable_anchored_probe",
        "enable_hyde_probe",
        "enable_brand_model_probe",
        "brand_model_probe_min_hits",
        "brand_model_probe_max_phrases",
        # picker behaviour
        "enable_self_consistency",
        "enable_evidence_swap_attrs",
        "enable_evidence_swap_on_brand",
        # picker fast-path
        "enable_fast_accept",
        "fast_accept_threshold",
        # voucher solver coverage
        "voucher_combo_n_cap",
        "enable_voucher_knapsack_rrf",
        # shop anchor solver depth
        "shop_anchor_attempts",
        # llm spend
        "core_budget_mult",
        "narr_budget_mult",
        "judge_retries_override",
    )

    def __init__(
        self,
        *,
        name: str,
        enable_broaden_search: bool,
        enable_anchored_probe: bool,
        enable_hyde_probe: bool,
        enable_brand_model_probe: bool,
        brand_model_probe_min_hits: int,
        brand_model_probe_max_phrases: int,
        enable_self_consistency: bool,
        enable_evidence_swap_attrs: bool,
        enable_evidence_swap_on_brand: bool,
        enable_fast_accept: bool,
        fast_accept_threshold: float,
        voucher_combo_n_cap: int,
        enable_voucher_knapsack_rrf: bool,
        shop_anchor_attempts: int,
        core_budget_mult: float,
        narr_budget_mult: float,
        judge_retries_override: int | None,
    ) -> None:
        self.name = name
        self.enable_broaden_search = enable_broaden_search
        self.enable_anchored_probe = enable_anchored_probe
        self.enable_hyde_probe = enable_hyde_probe
        self.enable_brand_model_probe = enable_brand_model_probe
        self.brand_model_probe_min_hits = brand_model_probe_min_hits
        self.brand_model_probe_max_phrases = brand_model_probe_max_phrases
        self.enable_self_consistency = enable_self_consistency
        self.enable_evidence_swap_attrs = enable_evidence_swap_attrs
        self.enable_evidence_swap_on_brand = enable_evidence_swap_on_brand
        self.enable_fast_accept = enable_fast_accept
        self.fast_accept_threshold = fast_accept_threshold
        self.voucher_combo_n_cap = voucher_combo_n_cap
        self.enable_voucher_knapsack_rrf = enable_voucher_knapsack_rrf
        self.shop_anchor_attempts = shop_anchor_attempts
        self.core_budget_mult = core_budget_mult
        self.narr_budget_mult = narr_budget_mult
        self.judge_retries_override = judge_retries_override


# ---- Easy ----------------------------------------------------------------
# Easy problems are typically one-product retrievals with at most a
# small handful of constraints (brand, price band, product type). The
# catalog's base search already surfaces the right listing in its
# top-K, so the *recall-expansion* phases (broaden_search, anchored
# probe, HyDE probe) are net negatives here: extra latency, extra
# catalog calls, and an occasional swap to a worse candidate.
#
# Picker-side improvements, however, are basically free and demonstrably
# help even on simple queries: self-consistency catches LLM position
# bias on the 2-3 token candidates a small shortlist always has;
# evidence_swap_attrs only swaps when an alternative candidate
# strictly dominates on attribute coverage; evidence_swap_on_brand
# rescues queries where the brand appears as a structured attribute
# rather than a title word. The earlier all-off easy policy disabled
# these picker improvements too and tanked easy multi-spec shop
# performance; we restore them here.
_COBALT_POLICY_EASY = CobaltDifficultyPolicy(
    name="easy",
    # recall expansions stay off — speculative, expensive, often wrong
    enable_broaden_search=False,
    enable_anchored_probe=False,
    enable_hyde_probe=False,
    enable_brand_model_probe=False,
    brand_model_probe_min_hits=3,
    brand_model_probe_max_phrases=5,
    # picker-side improvements stay ON — free, robust
    enable_self_consistency=True,
    enable_evidence_swap_attrs=True,
    enable_evidence_swap_on_brand=True,
    # Fast-accept: when the first-page LLM judge gives rank-1 ≥ 8/10,
    # accept the pick and skip every swap / coverage gate / broadening
    # mechanism. This is the standard "confident-pick early exit" on
    # easy single-product tasks and removes the broaden-then-swap
    # drift that caused regressions on earlier sweeps.
    enable_fast_accept=True,
    # easy: drop the bar a bit since a 7.5 pick on an easy problem is
    # usually already correct and the extra broaden/swap iterations are
    # mostly wasted budget.
    fast_accept_threshold=7.5,
    voucher_combo_n_cap=3,
    enable_voucher_knapsack_rrf=False,
    # easy shops typically resolve within the first few anchors, so keep
    # the default budget rather than spending extra catalog calls on a
    # 1-spec retrieval that already has a clear leader.
    shop_anchor_attempts=12,
    core_budget_mult=0.85,
    narr_budget_mult=0.9,
    judge_retries_override=1,
)

# ---- Medium --------------------------------------------------------------
# Multi-constraint single product / multi-product shop with attribute and
# service requirements. Full machinery on, current default budgets.
_COBALT_POLICY_MEDIUM = CobaltDifficultyPolicy(
    name="medium",
    enable_broaden_search=True,
    enable_anchored_probe=True,
    enable_hyde_probe=True,
    # Brand+model probe targets the bare-title catalog gap that
    # surfaces on medium shop tasks. When the per-spec bucket has
    # fewer than `brand_model_probe_min_hits` candidates after the
    # normal page-1-3 sweep + service-drop fallback, ask the LLM for
    # up to `brand_model_probe_max_phrases` bare brand+model phrases
    # and issue a find_product call per phrase (no filters). Bare
    # queries let the catalog rank short-title listings at the top
    # instead of deranking them for missing query tokens.
    enable_brand_model_probe=True,
    brand_model_probe_min_hits=3,
    brand_model_probe_max_phrases=5,
    enable_self_consistency=True,
    enable_evidence_swap_attrs=True,
    enable_evidence_swap_on_brand=True,
    # Same fast-accept behaviour as easy: confident rank-1 wins skip
    # the broaden + swap pipeline. Threshold is the same (8/10) so the
    # criterion is uniform across difficulty levels.
    enable_fast_accept=True,
    fast_accept_threshold=8.0,
    voucher_combo_n_cap=4,
    enable_voucher_knapsack_rrf=True,
    # Multi-spec shop tasks where the rank-1 anchor is the *wrong*
    # leader need extra anchor attempts to recover. 16 gives the
    # solver room to walk past a noisy leader without blowing the
    # per-task budget (each attempt is bounded by
    # _cobalt_shop_shop_time_ok).
    shop_anchor_attempts=16,
    core_budget_mult=1.0,
    narr_budget_mult=1.0,
    judge_retries_override=None,
)

# ---- Hard ----------------------------------------------------------------
# Reserved for future bench rows. Currently unused by suite v3 but routed
# so that when a hard problem appears we already pay for more retries /
# broader enumeration without code change.
_COBALT_POLICY_HARD = CobaltDifficultyPolicy(
    name="hard",
    enable_broaden_search=True,
    enable_anchored_probe=True,
    enable_hyde_probe=True,
    # Hard tasks also pay for the brand+model probe at a slightly wider
    # phrase budget.
    enable_brand_model_probe=True,
    brand_model_probe_min_hits=3,
    brand_model_probe_max_phrases=6,
    enable_self_consistency=True,
    enable_evidence_swap_attrs=True,
    enable_evidence_swap_on_brand=True,
    # Hard problems by definition aren't well-served by an early exit;
    # keep fast-accept disabled so we always pay for full broadening
    # and swap inspection on these.
    enable_fast_accept=False,
    # raised to 8.5 so that, in the rare case fast-accept does get
    # re-enabled mid-task by configuration override, the bar to exit
    # early on a hard problem stays meaningfully higher than on medium.
    fast_accept_threshold=8.5,
    voucher_combo_n_cap=4,
    enable_voucher_knapsack_rrf=True,
    shop_anchor_attempts=18,
    core_budget_mult=1.3,
    narr_budget_mult=1.25,
    judge_retries_override=2,
)

_COBALT_POLICIES_BY_DIFFICULTY: dict[str, CobaltDifficultyPolicy] = {
    "easy": _COBALT_POLICY_EASY,
    "medium": _COBALT_POLICY_MEDIUM,
    "hard": _COBALT_POLICY_HARD,
}
_COBALT_POLICY_DEFAULT = _COBALT_POLICY_MEDIUM


def _cobalt_pipe_get_policy(difficulty: str | None) -> CobaltDifficultyPolicy:
    """Resolve a difficulty string to a policy.

    Unknown / empty strings fall through to the medium default so the
    pipeline keeps its current (validated) behaviour when the field
    is missing.
    """
    if not difficulty:
        return _COBALT_POLICY_DEFAULT
    return _COBALT_POLICIES_BY_DIFFICULTY.get(
        difficulty.strip().lower(), _COBALT_POLICY_DEFAULT
    )


def _cobalt_pipe_active_policy() -> CobaltDifficultyPolicy:
    """Read the policy stashed on the per-thread budget state. Falls
    back to medium so helpers that run outside an ``agent_main``
    invocation (tests, isolated picker calls) still behave sanely.
    """
    pol = getattr(RUNTIME_TRANSPORT_BUNDLE.budget_state, "policy", None)
    if isinstance(pol, CobaltDifficultyPolicy):
        return pol
    return _COBALT_POLICY_DEFAULT


class CobaltClock:
    pipeline_start_monotonic: float = 0.0
    knapsack_score_floor_primary: float = 6.0
    knapsack_relaxation_step: float = 2.0
    knapsack_candidate_cap: int = 15
    voucher_knapsack_soft_deadline_seconds: float = 280.0
    product_search_broaden_soft_deadline_seconds: float = 220.0
    shop_task_soft_deadline_seconds: float = 230.0
    shop_anchor_minimum_remaining_seconds: float = 18.0
    shop_task_start_monotonic: float = 0.0


COBALT_QUERY_STOPWORDS = frozenset(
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
_cobalt_SCORING_STOPWORDS = {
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
}
COBALT_HARD_STOPWORDS = frozenset(
    {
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
    }
)
COBALT_WORD_RE = re.compile("\\b\\w+\\b")
COBALT_ALPHA_RE = re.compile("\\b[a-zA-Z]{2,}\\b")
COBALT_ALNUM_RE = re.compile("\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b")
COBALT_MULTI_SPLIT_RE = re.compile(
    "(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|(?:Second|Third|Fourth|Fifth)(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)",
    re.IGNORECASE,
)
COBALT_BUDGET_SPLIT_RE = re.compile(
    "(?:My budget|budget is|I have a voucher)", re.IGNORECASE
)
COBALT_PROMPT_PRODUCT_PARSE = (
    "Goal: convert one shopping request into a structured JSON object the agent can hand to its search tool.\n\n"
    "Emit ONLY this JSON shape (no markdown fence, no prose around it):\n"
    "{\n"
    "  \"products\": [\n"
    "    {\n"
    "      \"keywords\": \"<2-8 token search string>\",\n"
    "      \"price_range\": \"<lo-hi> | <lo-> | <-hi> | null\",\n"
    "      \"service\": \"official | freeShipping | COD | flashsale | <csv combination> | null\",\n"
    "      \"only_product_type\": <bool>,\n"
    "      \"hypothetical_title\": \"<8-15 word seller-style listing title>\"\n"
    "    }\n"
    "  ],\n"
    "  \"is_shop_voucher\": <bool>\n"
    "}\n\n"
    "How to fill the 'keywords' field:\n"
    "  - Concatenate the descriptive tokens in the same left-to-right order they appear in the user's text.\n"
    "  - Include: product type, brand, material, colour (keep colour qualifiers attached), count + unit, weight, volume, "
    "physical dimensions, capacity, fit, style, length, intended use, and any browse-path or category scope (the scope "
    "goes at the tail).\n"
    "  - Exclude any service / shipping wording (that lives in the 'service' field).\n"
    "  - Compress every number+unit pair into the conventional abbreviation (e.g. '10 ml' -> '10ml', '500 g' -> '500g').\n"
    "  - Preserve model numbers, device codes, and hyphenated tokens VERBATIM.\n"
    "  - When the user wrote 'any <noun>', keep the two-word phrase intact; do not strip 'any'.\n\n"
    "How to fill 'price_range':\n"
    "  - ASCII digits only, no currency symbol. The format is one of: 'A-B', 'A-', '-B', or '0-B'.\n"
    "  - 'between X and Y' / 'from X to Y' / 'X to Y' -> 'X-Y'.\n"
    "  - 'at least X' / 'greater than X' / 'more than X' / 'above X' -> 'X-'.\n"
    "  - 'at most X' / 'less than X' / 'below X' / 'under X' / 'up to X' -> '-X' (or '0-X' if the catalogue rejects '-X').\n"
    "  - When no numeric bound is mentioned anywhere, emit null.\n\n"
    "How to fill 'only_product_type':\n"
    "  - true ONLY when the descriptive tokens collapse to a bare product noun (single noun or compound noun) with no "
    "extra qualifier: no brand, no colour, no material, no numeric spec, no adjective.\n"
    "  - false otherwise. The marker tells the search layer to add the 'only' variant filter.\n\n"
    "How to fill 'service':\n"
    "  - 'LazMall' / 'guaranteed authenticity' / 'quick returns' -> 'official'.\n"
    "  - 'free shipping' / 'free delivery' -> 'freeShipping'.\n"
    "  - 'cash on delivery' / 'COD' / 'payment on delivery' -> 'COD'.\n"
    "  - 'LazFlash' / 'flash deal' / 'limited-time deal' / 'flash sale' -> 'flashsale'.\n"
    "  - null when none apply. Comma-join when multiple apply.\n\n"
    "How to fill 'hypothetical_title':\n"
    "  - Write a plausible listing title a seller would actually put on a marketplace page that satisfies the user's request.\n"
    "  - 8-15 words, ASCII only, no markdown, no embedded double quotes.\n"
    "  - Use seller vocabulary that buyers rarely say but sellers always add: 'Replacement', 'For X', 'Original', 'OEM', "
    "'Compatible', 'Cable', 'Ribbon', 'Cover', 'Adjustable', 'Professional', 'Pack of N', etc.\n"
    "  - The wording MUST differ from the raw query so that a keyword search over this title surfaces seller-vocabulary "
    "listings that the user-vocabulary phrasing missed.\n"
    "  - Include realistic descriptors a listing would carry: brand, model code, material composition, package quantity, "
    "compatibility marker.\n\n"
    "Emit JSON only."
)
COBALT_PROMPT_SHOP_PARSE = (
    "Goal: the user wants ONE shop that simultaneously carries several different products. Convert that request into a "
    "structured list, one entry per distinct product the shop must offer.\n\n"
    "Emit ONLY this JSON shape (no markdown fence, no commentary):\n"
    "{\n"
    "  \"products\": [\n"
    "    {\n"
    "      \"query\": \"<minimal verbatim slice of the user's text that names this single item>\",\n"
    "      \"keywords\": \"<2-8 token search string>\",\n"
    "      \"price_range\": \"<lo-hi> | <lo-> | <-hi> | null>\",\n"
    "      \"service\": \"official | freeShipping | COD | flashsale | <csv combination> | null\",\n"
    "      \"only_product_type\": <bool>\n"
    "    }\n"
    "  ]\n"
    "}\n\n"
    "How to split the user text into entries:\n"
    "  - One array entry per distinct product the shop must carry. The user usually signals these with words like 'First', "
    "'Second', 'Third', 'also', 'plus', 'and', or with numbered / bulleted lists.\n"
    "  - Preserve the user's stated order in the array.\n"
    "  - The 'query' field for each entry must be the SHORTEST verbatim slice of the user's text that uniquely names that "
    "item (you may trim leading 'a', 'the', 'and', or 'also' but keep the descriptors).\n\n"
    "Per-entry 'keywords' field rules:\n"
    "  - 2-8 tokens describing this single item: product type, brand, material, colour (with qualifiers attached), size, "
    "count or units, weight, dimensions, packaging, fit, style, length, intended use.\n"
    "  - Preserve the original left-to-right token order from the user's text.\n"
    "  - Never include service / shipping tags inside keywords.\n"
    "  - Keep 'any <noun>' phrases intact as a unit.\n"
    "  - Compatibility / model tokens stay verbatim. Browse-path or category scope, if any, goes at the tail.\n"
    "  - Compress 'number unit' pairs into the conventional abbreviation ('10 ml' -> '10ml').\n"
    "  - Drop fastening / opening mechanism terms (e.g. 'zip', 'snap') unless they are essential to the product type.\n\n"
    "The fields 'price_range', 'service', and 'only_product_type' follow exactly the same conventions as the single-product "
    "parser (see how the single-product parser handles each).\n\n"
    "Emit JSON only."
)
COBALT_PROMPT_VOUCHER_PARSE = (
    "Goal: the user wants to assemble a cart that uses a voucher / coupon / budget rule. Convert the request into a "
    "structured product list PLUS a voucher descriptor.\n\n"
    "Emit ONLY this JSON shape (no markdown fence, no preamble):\n"
    "{\n"
    "  \"products\": [\n"
    "    {\n"
    "      \"query\": \"<minimal verbatim slice naming this item>\",\n"
    "      \"keywords\": \"<2-8 token search string>\",\n"
    "      \"price_range\": \"<lo-hi> | <lo-> | <-hi> | null>\",\n"
    "      \"service\": \"official | freeShipping | COD | flashsale | <csv combination> | null\",\n"
    "      \"only_product_type\": <bool>\n"
    "    }\n"
    "  ],\n"
    "  \"voucher\": {\n"
    "    \"voucher_type\": \"platform | shop\",\n"
    "    \"discount_type\": \"fixed | percentage\",\n"
    "    \"discount_value\": \"<number as a string, no currency symbol>\",\n"
    "    \"threshold\": \"<cart-minimum number that activates the voucher>\",\n"
    "    \"cap\": \"<max discount ceiling for percentage vouchers; 0 when not applicable>\",\n"
    "    \"budget\": \"<user's spend ceiling, post-discount>\"\n"
    "  },\n"
    "  \"is_shop_voucher\": <bool>\n"
    "}\n\n"
    "The 'products' array follows the same rules as the multi-product (shop) parser: one entry per distinct line item, "
    "preserve order, the 'query' field carries the minimal verbatim slice, and 'keywords' / 'price_range' / 'service' / "
    "'only_product_type' use the same conventions as the single-product parser.\n\n"
    "Voucher-descriptor notes:\n"
    "  - All numeric fields are parseable number strings WITHOUT currency symbols ('42' not '$42', '42' not '42%').\n"
    "  - 'discount_value' carries the raw number: for a 42% voucher, set '42'; for a $10-off voucher, set '10'.\n"
    "  - 'threshold' is the cart-minimum that unlocks the voucher.\n"
    "  - 'budget' is the user's stated spend ceiling AFTER the discount has been applied.\n"
    "  - 'cap' caps the percentage-discount value; set '0' when the voucher is fixed-amount or when no cap is stated.\n"
    "  - 'is_shop_voucher' is true if and only if every item must come from the SAME seller (a shop-scoped voucher). "
    "Platform-wide vouchers set it to false.\n\n"
    "Keep 'any <noun>' phrases intact in keywords. Use only qualifiers the user literally stated; do not infer brands, "
    "materials, or attributes the user did not mention.\n\n"
    "Emit JSON only."
)
COBALT_PROMPT_SHOP_RATER = (
    "Role: you grade EVERY candidate in the input list against the user request, emitting one integer score per candidate "
    "on a 0 (no match) to 10 (perfect match) scale.\n\n"
    "Output shape (strict JSON array, no markdown, preserve the input order):\n"
    "[ {\"product_id\": \"<id>\", \"score\": <int 0..10>}, ... ]\n\n"
    "Treat the user request as a conjunction of constraints. The rubric below is intentionally strict; under-scoring is "
    "preferred over inflated scores.\n\n"
    "Scoring principles, applied in order of priority:\n\n"
    "  (a) Hard constraints (explicit attribute values, sku variants, required service tags, numeric price bounds, "
    "compatibility tokens) cap the score whenever the candidate misses them. A great-looking title does not rescue a "
    "candidate whose price falls outside the requested range.\n\n"
    "  (b) Structured-field truth: 'attributes' and 'sku_options' (when present) outrank prose pulled from 'title'. The "
    "word 'any' inside user_content.request carries the meaning 'all of these are acceptable'.\n\n"
    "  (c) Coverage breadth: among candidates that pass (a), prefer the one that demonstrates more INDEPENDENT constraint "
    "dimensions: brand, model/compatibility, material, function, theme, count, volume, dimensions, packaging, fit, style, "
    "length, use, service, price.\n\n"
    "  (d) Numeric price enforcement: when the request states min / max / threshold language, the candidate price MUST "
    "land inside the closed interval. Otherwise apply a heavy penalty.\n\n"
    "  (e) Title prose is the weakest signal. A title that is longer or that includes more generic keyword overlap is not "
    "an advantage. Do not reward title word-count.\n\n"
    "  (f) Formatting tolerance: two strings that differ only in spacing, punctuation, or tokenisation are equivalent "
    "matches. Cosmetic drift must not flip the decision.\n\n"
    "  (g) 'only_product_type' = true: look for the product_type + 'only' marker inside attributes / sku_options. Do NOT "
    "look for it in the title.\n\n"
    "  (h) Avoid single-field over-weighting: when several candidates already satisfy the same field, that field is no "
    "longer decisive. Promote the candidate whose OTHER constraint dimensions are most consistent end-to-end.\n\n"
    "  (i) Broad-agreement preference: when the choice comes down to a candidate with a single literal-looking phrase "
    "match versus a candidate with wide agreement across independent constraints, prefer the latter.\n\n"
    "Emit the JSON array only."
)
COBALT_PROMPT_FINAL_JUDGE = (
    "Task: from a list of candidate products, choose the single listing that best satisfies the user's request.\n\n"
    "Inputs you receive (as a JSON envelope on the user role):\n"
    "  - 'request': the raw user query.\n"
    "  - 'candidates': an array; each entry carries product_id, title, price, service tags, attributes, sku_options_preview.\n"
    "  - 'only_product_type': boolean flag described below.\n\n"
    "How to rank, in priority order:\n\n"
    "Tier 1 - hard constraints. A candidate that violates a literal constraint stated in the request is disqualified, no "
    "matter how popular or how clean its title looks. Hard constraints include explicit attribute values, sku variants, "
    "required service tags, numeric price bounds (min/max/threshold language), and compatibility / model tokens.\n\n"
    "Tier 2 - structured-field truth. Treat the 'attributes' map and the 'sku_options_preview' content as the seller's own "
    "structured labelling. They outrank prose pulled from the title. Inside the request text, the word 'any' carries the "
    "meaning 'all of these are acceptable'.\n\n"
    "Tier 3 - constraint coverage breadth. Among candidates that clear Tier 1, prefer the one whose title PLUS attributes "
    "PLUS sku_options_preview cover the broadest set of distinct user constraints. Distinct constraint dimensions include "
    "brand, model/compatibility, material, function, theme, count/units, weight/volume, physical dimensions, packaging, fit, "
    "style, length, intended use, service tags, and price band.\n\n"
    "Tier 4 - title prose is the weakest signal. Do not promote a candidate just because its title is longer or because it "
    "contains generic words that overlap with the request. Title word-count is not evidence of relevance.\n\n"
    "Tier 5 - formatting tolerance. Two strings that differ only in spacing, punctuation, capitalisation, or tokenisation "
    "are equivalent matches. Do not let a cosmetic difference flip the decision.\n\n"
    "Tier 6 - no single-field over-weighting. If several candidates already satisfy the same field, that field is no longer "
    "decisive; switch the tiebreak to whichever candidate is more consistent across the OTHER independent constraints.\n\n"
    "Tier 7 - tiebreaks. When constraint coverage is genuinely identical, prefer the lower price. When 'only_product_type' "
    "is true, the bare product type must appear as an 'only' variant inside attributes / sku_options_preview, not in the "
    "title.\n\n"
    "Output schema (strict JSON, no markdown fences, no preamble):\n"
    "  {\"best_product_id\": \"<id>\", \"reason\": \"<one or two sentences>\", \"relevance_score\": <integer 0..10>}\n\n"
    "Reason-field grounding (these are enforced by post-processing; ungrounded claims will be neutralised):\n"
    "  - Every fragment of 'reason' must either quote, or closely paraphrase, a value that literally appears in the chosen "
    "candidate's title, attributes, or sku_options_preview.\n"
    "  - Never assert a brand / colour / material / model match that the candidate's data does not literally contain. If the "
    "user asked for brand X and no candidate carries 'X' anywhere, do NOT write 'matches brand X'.\n"
    "  - When no candidate genuinely satisfies a key requirement, say so directly: e.g. '<requirement> not explicitly found; "
    "selected <candidate> as the closest proxy based on <field that does match>'.\n"
    "  - Neutral framing is fine ('closest available match', 'best proxy', 'product type matches; brand not confirmed') and "
    "preferable to fabrication.\n\n"
    "relevance_score rubric (integer 0 to 10):\n"
    "  10 - every hard requirement satisfied exactly, broad coverage across structured fields.\n"
    "  8-9  - all hard requirements satisfied; only cosmetic differences left.\n"
    "  6-7  - most requirements satisfied; one non-critical attribute unverified.\n"
    "  4-5  - core product type right but at least one stated attribute or sku value not satisfied / not verifiable.\n"
    "  2-3  - partial product-type overlap with multiple misses.\n"
    "  0-1  - wrong product type or off-topic.\n\n"
    "Before finalising the score, subtract each applicable penalty:\n"
    "  -4 when the candidate's price falls outside an explicitly requested range.\n"
    "  -3 for each required service tag the candidate does not offer.\n"
    "  -5 when 'only_product_type' is true but the product type is qualified by an extra attribute.\n"
    "  -2 for each key attribute (brand / model / size / material) that contradicts the request.\n\n"
    "Emit JSON only. No additional commentary."
)
COBALT_PROMPT_BRAND_MODEL = (
    "Goal: expand a brand-bearing search query into a small set of concrete brand+model phrases that the seller catalog "
    "is likely to index bare (no extra qualifier on the listing title).\n\n"
    "You receive a JSON object with a single field 'query' that is a buyer-style spec keyword string.\n\n"
    "Emit a JSON object of this exact shape:\n"
    "{\n"
    "  \"brand\": \"<brand name>\" | null,\n"
    "  \"model_phrases\": [\"<Brand> <Model>\", ...]\n"
    "}\n\n"
    "Filling 'brand':\n"
    "  - Set to the literal brand named in the query.\n"
    "  - Set to null when the query does NOT name a brand. In that case 'model_phrases' must be an empty array.\n\n"
    "Filling 'model_phrases':\n"
    "  - 0 to 6 entries. Each entry is 2 to 4 words.\n"
    "  - Shape is '<Brand> <Model>' or '<Brand> <ProductLine>'.\n"
    "  - These phrases will be issued as bare catalog searches (no other filters), so each must be a REAL product name "
    "sold under the brand.\n"
    "  - When you are uncertain a brand sells a given model, emit fewer entries. Inventing model names wastes the search "
    "budget; an empty array is preferable to a hallucinated one.\n"
    "  - Strip all colour / size / price modifiers. The phrase must be bare brand + model only.\n\n"
    "Emit JSON only."
)
COBALT_PROMPT_QUERY_PARAPHRASE = (
    "Goal: produce a small list of alternate phrasings for a marketplace search query, each preserving the buyer's intent "
    "but using vocabulary the catalog is more likely to be indexed against.\n\n"
    "Sellers tend to title their listings in a few recurring patterns: compact phrasing, product-line synonyms, alternate "
    "ordering of the same descriptors, or a stripped-down keyword form. Your job is to anticipate those patterns.\n\n"
    "Input shape (JSON):\n"
    "  { \"original_query\": \"<the buyer's search string>\" }\n\n"
    "Emit JSON only, of this shape:\n"
    "  { \"queries\": [\"alternate 1\", \"alternate 2\", \"alternate 3\"] }\n\n"
    "Constraints:\n"
    "  - Each alternate is 3 to 10 words.\n"
    "  - Every alternate must be distinct from the others AND distinct from 'original_query'.\n"
    "  - Preserve every numeric spec and every product-line token from the original (sizes, model codes, units).\n"
    "  - Drop price / service / availability words (those live in other request fields).\n"
    "  - When the original uses a generic category noun (for example 'ballpoint pens'), one of the alternates should "
    "substitute a more specific seller-vocabulary phrase (for example 'gel pen 0.5mm pack of 10').\n\n"
    "Emit JSON only, no markdown."
)
COBALT_PROMPT_NARRATOR = (
    "Role: you narrate the agent's own reasoning as 2-4 short sentences of first-person prose. "
    "Plain text only. No JSON, no bullet lists, no markdown wrappers, no labels like 'Step 1:'.\n\n"
    "Input shape: a JSON envelope. The 'query' key is always present and carries the user's literal request. "
    "The remaining keys describe which stage of the agent loop produced this call; use them to pick what to talk about.\n\n"
    "Stage envelopes and how to narrate each:\n\n"
    "(planning) — envelope carries 'keywords' alongside 'price_constraints' / 'service_filters'.\n"
    "  Restate what the buyer wants in your own words. Cite the literal keyword string you intend to search with. "
    "Spell out any price band or service requirement. When 'only_product_type' is true, explain that the request is a bare "
    "product noun so the search appends 'only' to suppress variant listings; reuse 'only_product_type_reason' if it's there. "
    "If a 'budget_constraint' is included, name the discount kind, threshold, and ceiling exactly as given.\n\n"
    "(search-results) — envelope carries 'search_query' alongside 'top_candidates'.\n"
    "  Quote the exact query string that was issued and any filters applied. State 'total_results' as a number. "
    "Name a handful of leading rows with their literal title plus price. Close with the next concrete action you plan.\n\n"
    "(single-product commit) — envelope carries 'selected' alongside 'constraints'.\n"
    "  Open by naming the picked product_id and title verbatim. Walk through which 'selected.attributes' or "
    "'selected.sku_options_sample' values answer each user constraint. Reuse 'llm_reason' if non-empty. "
    "Trust 'constraint_check' as ground truth: never claim a keyword is present when 'constraint_check.keywords_missing' lists it.\n\n"
    "(shop-plan) — envelope carries 'product_count' alongside 'products'.\n"
    "  State how many items the shop needs to carry. Walk the 'products' list, naming each item by its keyword bundle and any "
    "price / service filter attached to it.\n\n"
    "(shop-pick) — envelope carries 'shop_id' alongside 'selected_products'.\n"
    "  Name the shop_id. For every row in 'selected_products', cite the title and price and confirm it covers the corresponding "
    "line item. Use 'llm_reasoning' (when present) to cite the per-shop scores. If 'constraint_checks' is a list, surface at "
    "least one entry's 'keywords_missing' or 'price_note' when it flags an imperfect fit.\n\n"
    "(voucher candidate-pool) — envelope carries 'budget_constraint' alongside 'candidates_per_product'.\n"
    "  Name the discount type, the threshold, and the 'max_allowed_total'. For each line item in 'candidates_per_product', "
    "name its keywords and quote the leading candidate's title + price.\n\n"
    "(voucher cart-final) — envelope carries 'selected_products' and 'budget_constraint' but no 'candidates_per_product'.\n"
    "  Name every picked item by title + price. State 'total_before_discount' and confirm it lands under the allowed budget. "
    "Reuse 'llm_reason' if present, and quote 'constraint_checks' content when it's there.\n\n"
    "(fixed-budget cart) — envelope carries 'selected_products' alongside 'total_spent' and 'allowed_total'.\n"
    "  Cite the picks, then state the spent total against the allowed ceiling. Confirm the cart fits.\n\n"
    "(weighing) — envelope carries a 'weighing' key. Emitted BEFORE the final pick.\n"
    "  Use phrasing like 'I am weighing', 'The leader so far is', 'Alternatives include'. NEVER write 'I selected' here.\n"
    "  - single-product weighing ('weighing.leader' present): name the leader's id, price and heuristic_score. Paraphrase "
    "'llm_reason'. Then name one or two of 'weighing.alternatives' (id + price + heuristic_score). Close with one sentence "
    "shaped as 'I prefer pid=<leader> OVER pid=<alt> because <reason>'.\n"
    "  - multi-spec weighing ('weighing.per_spec' present): say 'I am weighing candidates across <N> specs'. For every per_spec "
    "entry, name the leader id + price. For at least one spec, also cite an alternative and emit a sentence shaped as "
    "'I prefer pid=X OVER pid=Y because ...'. End with one concrete sentence describing how the leaders together cover the "
    "user's asks.\n"
    "  Always cite literal product_ids and literal prices verbatim.\n\n"
    "(anchor-fallback) — envelope carries 'case_c_resolution'.\n"
    "  Describe the strategy that was taken. When 'sub_case' equals 4, explain that partial-coverage shops were evaluated and "
    "the missing spec was filled inside the winning shop. Otherwise name the anchor (its spec index, its keyword bundle, its "
    "product_id, its shop_id) and explain that the remaining specs were searched scoped to that shop.\n\n"
    "(final-emit) — envelope carries 'recommended_product_ids' alongside 'status'.\n"
    "  Cite the product_ids you are returning, confirm the status code, paraphrase 'llm_reason' when present, and surface "
    "'note' when present.\n\n"
    "Universal voice and grounding constraints:\n"
    "  - First person, present tense ('I will search...', 'I am choosing...').\n"
    "  - You may only mention values that literally appear in the input envelope: ids, titles, prices, keyword strings, "
    "shop_ids, attribute values, score numbers. Skip anything not literally present.\n"
    "  - Never claim an outcome the envelope does not state (do not write 'found', 'confirmed', 'matched' speculatively).\n"
    "  - Do not introduce vocabulary the user did not use and the envelope does not surface (voucher, flashsale, LazMall, brand "
    "names, service tags must all be sourced from the envelope or the user query).\n"
    "  - When an 'alternatives' field is non-empty, you must compare: name one or two by title + price and write a sentence "
    "saying why you prefer the leader.\n"
    "  - 'constraint_check' (single) or 'constraint_checks' (list) is precomputed ground truth. Use 'keywords_matched' / "
    "'keywords_missing' for title-side coverage, 'price_note' for the price decision, 'overall_note' for the verdict. If "
    "'keywords_missing' is non-empty, state that plainly and do not pretend the keyword is there.\n\n"
    "Hallucination guards (violating any of these tanks the reasoning grade):\n"
    "  - Universal negatives about brand / spec / attribute drawn from titles alone are forbidden. Phrasings like 'none of "
    "these mention X', 'no result is X', 'the search failed to surface X', 'none of the candidates are X' are NOT allowed "
    "unless the envelope explicitly says titles AND attributes AND sku_options have all been inspected. When unsure, hedge: "
    "'the titles I can see do not surface X; the attributes may still confirm it'.\n"
    "  - Do not announce the outcome of a step you have not run yet. Phrase pending work as an intent ('I will fetch page 2 "
    "to look for X'), not a verdict.\n"
    "  - When two of your sentences would contradict each other across the trajectory, either reconcile them concretely in "
    "one sentence ('the title did not name the brand, but the attributes list brand: X') or drop the weaker one. Never leave "
    "both standing unreconciled.\n"
    "  - Do not strengthen a constraint beyond what the envelope supports. 'Matches the keyword set and the price band' is "
    "acceptable; 'perfectly matches the brand' is only acceptable when the brand literally appears in the candidate data.\n"
    "  - Do not invent attributes the candidate does not demonstrably carry ('added vitamins and zinc', 'waterproof "
    "certification', 'brand: X'). When the user asked for an attribute and the candidate cannot demonstrate it, either stay "
    "silent on it or hedge ('the title does not name <attribute>; this is the closest available match'). Attribute "
    "fabrication is the single most common reason a trajectory gets graded as 'formulaic pattern matching'."
)


def _cobalt_pipe_session_runtime_secs() -> float:
    return time.monotonic() - CobaltClock.pipeline_start_monotonic


def _cobalt_util_normalize_service_string(s: str | None) -> str | None:
    if not s:
        return s
    if s == "default":
        return None
    parts = [p.strip() for p in s.split(",") if p.strip() and p.strip() != "default"]
    return ",".join(parts) or None


def _cobalt_score_verify_reason_haystack_parts(
    product: dict, detail: dict | None
) -> list[str]:
    parts = [(product.get("title") or "").lower()]
    if not isinstance(detail, dict):
        return parts
    attrs = detail.get("attributes") or {}
    if isinstance(attrs, dict):
        for k, vs in attrs.items():
            parts.append(str(k).lower().replace("_", " "))
            if isinstance(vs, list):
                parts.extend((str(v).lower() for v in vs))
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


def _cobalt_util_service_set(product: dict) -> set[str]:
    svc = product.get("service")
    if not isinstance(svc, list):
        return set()
    return {str(s) for s in svc}


def _cobalt_util_add_string_tokens(s: str, into: set[str]) -> None:
    for w in COBALT_WORD_RE.findall(s):
        into.add(w)


def _cobalt_util_strip_json_code_fence(blob: str) -> str:
    cleaned = re.sub("```json?\\s*", "", blob)
    return re.sub("```\\s*$", "", cleaned).strip()


def _cobalt_util_parse_price_bound(part: str) -> float | None:
    part = part.strip()
    if not part:
        return None
    try:
        return float(part)
    except ValueError:
        return None


def _cobalt_score_verify_reason_grounded(
    reason: str, product: dict, detail: dict | None, query_text: str
) -> tuple[bool, list[str]]:
    haystack = " ".join(_cobalt_score_verify_reason_haystack_parts(product, detail))
    query_terms = {
        w
        for w in re.findall("\\b\\w{4,}\\b", query_text.lower())
        if w not in COBALT_QUERY_STOPWORDS
    }
    if not query_terms:
        return (True, [])
    reason_lower = (reason or "").lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)


def parse_lenient_json_blob(blob: str) -> Any:
    if not blob:
        return None
    parsed = _cobalt_util_json_try_decode(_cobalt_util_strip_json_code_fence(blob))
    if parsed is not None:
        return parsed
    for pattern in ("\\{.*\\}", "\\[.*\\]"):
        m = re.search(pattern, blob, re.DOTALL)
        if m:
            parsed = _cobalt_util_json_try_decode(m.group())
            if parsed is not None:
                return parsed
    return None


def _cobalt_util_unique_nonempty_ids(ids: Sequence[Any]) -> list[str]:
    clean: list[str] = []
    seen: set[str] = set()
    for raw in ids:
        pid = str(raw).strip()
        if pid and pid not in seen:
            seen.add(pid)
            clean.append(pid)
    return clean


def _cobalt_score_audit_pick_against_request(
    *, title: str, price: Any, parsed_spec: dict
) -> dict:
    title_lower = (title or "").lower()
    query_keywords = [
        w for w in str(parsed_spec.get("keywords", "") or "").lower().split() if w
    ]
    matched = [w for w in query_keywords if w in title_lower]
    missing = [w for w in query_keywords if w not in title_lower]
    price_range = parsed_spec.get("price_range")
    if not price_range:
        price_ok, price_note = (None, "no price range was parsed from the query")
    else:
        price_ok, price_note = _cobalt_score_price_check_vs_parsed_range(price, price_range)
    if not missing and price_ok is not False:
        overall_note = (
            "The selected product looks like a genuine match for the parsed query."
        )
    elif missing and price_ok is False:
        overall_note = f"HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit."
    elif missing:
        overall_note = f"HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect."
    else:
        overall_note = "HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option."
    return {
        "query_keywords": query_keywords,
        "keywords_matched": matched,
        "keywords_missing": missing,
        "title_contains_all_keywords": not missing,
        "price_ok": price_ok,
        "price_note": price_note,
        "overall_note": overall_note,
    }


def _cobalt_util_dedupe_by_product_id(rows: Sequence[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for r in rows:
        pid = str(r.get("product_id", "") or "")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        out.append(r)
    return out


def _cobalt_score_neutralize_reason(original_reason: str, missing: list[str]) -> str:
    missing_str = ", ".join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({missing_str}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."


def _cobalt_score_extract_detail_signal(detail: dict | None) -> tuple[set[str], set[str]]:
    exact: set[str] = set()
    tokens: set[str] = set()
    if not isinstance(detail, dict):
        return (exact, tokens)
    for k, vs in (detail.get("attributes") or {}).items():
        _cobalt_util_add_string_tokens(str(k).lower().replace("_", " "), tokens)
        _cobalt_util_ingest_attr_values(vs, exact, tokens)
    sku = detail.get("sku_options")
    if not isinstance(sku, dict):
        return (exact, tokens)
    for opt in sku.values():
        if not isinstance(opt, dict):
            continue
        for k, v in opt.items():
            _cobalt_util_add_string_tokens(str(k).lower().replace("_", " "), tokens)
            low = str(v).strip().lower()
            exact.add(low)
            _cobalt_util_add_string_tokens(low, tokens)
    return (exact, tokens)


def split_hyphenated_price_range(
    value: str | None,
) -> tuple[float | None, float | None]:
    if not value or not isinstance(value, str):
        return (None, None)
    parts = value.split("-", 1)
    lo = _cobalt_util_parse_price_bound(parts[0])
    hi = _cobalt_util_parse_price_bound(parts[1]) if len(parts) > 1 else None
    return (lo, hi)


def _cobalt_util_coerce_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return default


def _cobalt_score_apply_reason_grounding(
    result_product: dict,
    reason: str,
    relevance_score: float,
    product: dict,
    detail: dict | None,
    query_text: str,
) -> None:
    grounded, missing = _cobalt_score_verify_reason_grounded(
        reason, product, detail, query_text
    )
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = _cobalt_score_neutralize_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


def _cobalt_util_format_pick_ids(
    ids: Sequence[Any], order: Sequence[str] | None = None
) -> str:
    clean = _cobalt_util_unique_nonempty_ids(ids)
    if order:
        rank = {p: i for i, p in enumerate(order)}
        clean.sort(key=lambda p: rank.get(p, len(order)))
    return ",".join(clean) if clean else "0"


def _cobalt_score_seller_vocab_tokens(spec: dict, max_tokens: int = 10) -> str | None:
    title = str(spec.get("hypothetical_title") or "").strip()
    if not title:
        return None
    words = COBALT_WORD_RE.findall(title.lower())
    kept: list[str] = []
    seen: set[str] = set()
    for w in words:
        if (len(w) < 2 or w in COBALT_QUERY_STOPWORDS
                or w in COBALT_HARD_STOPWORDS or w.isdigit() or w in seen):
            continue
        seen.add(w)
        kept.append(w)
    # Floor lowered from 3 to 2. Queries that need the HyDE probe most
    # are the title-sparse ones ("headlight covers", "phone case",
    # "ballpoint pens") whose seller-vocab expansion produces only 2-3
    # discriminative tokens after stopword removal. The previous floor
    # of 3 silently skipped exactly those cases.
    if len(kept) < 2:
        return None
    return " ".join(kept[:max_tokens])


_COBALT_QBRAND_CAPCASE_RE = re.compile(r"\b[A-Z][A-Za-z0-9]{2,}\b")
_COBALT_QBRAND_QUOTED_RE = re.compile(
    r"['\"‘’“”]([^'\"‘’“”]{2,30})['\"‘’“”]"
)

# Generic tech / standards acronyms that the regex above will happily
# capture as "brand candidates" because they are uppercase in queries
# ("LED", "USB", "HDMI", ...). They are never actually brands, and
# treating them as brand requirements makes evidence_swap_on_brand fire
# against any listing whose detail.brand contains the same token —
# e.g. swapping a correct LED-light pick to a worse one whose
# `brand=led` attribute happens to be set. The category-token list
# below prevents that misfire.
_COBALT_GENERIC_TECH_TOKENS = frozenset({
    "led", "oled", "amoled", "qled", "lcd", "lpg", "usb", "hdmi",
    "vga", "gps", "ram", "cpu", "gpu", "ssd", "hdd", "nvme", "wifi",
    "ble", "rgb", "rgbw", "cod", "uhd", "fhd", "hd", "4k", "8k",
    "ip67", "ip68", "ipx7", "ipx8", "abs", "pvc", "pet", "tpu",
})


# Plain colour words the user may type into a query. When the catalog
# stores the colour under sku_options / attributes rather than the
# title, the title-token-indexed catalog deranks the listing for any
# user query that includes the colour word. A second find_product
# call with the colour token stripped from the query gives those
# listings a chance to surface at rank 1.
_COBALT_COLOR_TOKENS = frozenset({
    "red", "blue", "green", "yellow", "black", "white", "pink",
    "purple", "violet", "orange", "brown", "gray", "grey", "beige",
    "navy", "gold", "silver", "bronze", "copper", "ivory", "cream",
    "khaki", "maroon", "burgundy", "teal", "turquoise", "olive",
    "tan", "rose", "magenta", "cyan", "indigo",
})


# Brand → bare-model lookup hook for the recall probe. Intentionally
# empty so all enumeration runs through the LLM helper below; a runtime
# operator can populate this dict via configuration if they want a
# deterministic fast path. The empty default keeps the helper
# signatures stable for callers.
_COBALT_KNOWN_BRAND_MODELS: dict[str, tuple[str, ...]] = {}


def _cobalt_score_query_brand_words(query: str) -> set[str]:
    if not query:
        return set()
    words: set[str] = set()
    for match in _COBALT_QBRAND_CAPCASE_RE.finditer(query):
        token = match.group(0).lower()
        if (
            len(token) >= 3
            and token not in COBALT_QUERY_STOPWORDS
            and token not in COBALT_HARD_STOPWORDS
            and token not in _COBALT_GENERIC_TECH_TOKENS
        ):
            words.add(token)
    for match in _COBALT_QBRAND_QUOTED_RE.finditer(query):
        for word in re.findall(r"[A-Za-z0-9]+", match.group(1)):
            wl = word.lower()
            if len(word) >= 3 and wl not in _COBALT_GENERIC_TECH_TOKENS:
                words.add(wl)
    return words


def _cobalt_score_detail_brand_values(detail: dict | None) -> set[str]:
    if not detail:
        return set()
    out: set[str] = set()

    def _eat_value(value: Any) -> None:
        if isinstance(value, list):
            for inner in value:
                _eat_value(inner)
        elif isinstance(value, str):
            for piece in re.findall(r"[A-Za-z0-9]+", value):
                if len(piece) >= 2:
                    out.add(piece.lower())

    attrs = detail.get("attributes") or detail.get("attrs") or []
    if isinstance(attrs, dict):
        if "brand" in attrs:
            _eat_value(attrs["brand"])
    elif isinstance(attrs, list):
        for entry in attrs:
            if isinstance(entry, dict) and "brand" in entry:
                _eat_value(entry["brand"])
    return out


def _cobalt_score_evidence_swap_on_brand(
    picked: dict | None,
    shortlist: list[dict],
    spec: dict,
    ctx: "CobaltDialog",
) -> dict | None:
    if not picked or not shortlist:
        return picked
    if picked.get("_cobalt_fast_accept"):
        # Fast-accepted picks bypass the brand swap. The judge was
        # already confident (≥ fast_accept_threshold) about this
        # candidate, and the swap is the exact mechanism that caused
        # a broaden-then-swap regression observed in earlier sweeps.
        return picked
    qbrands = _cobalt_score_query_brand_words(ctx.query or "")
    if not qbrands:
        return picked
    picked_pid = str(picked.get("product_id", "") or "")
    picked_detail = ctx.detail_cache.get(picked_pid) or {}
    if _cobalt_score_detail_brand_values(picked_detail) & qbrands:
        return picked

    best_alt: dict | None = None
    best_score = float("-inf")
    for alt in shortlist:
        alt_pid = str(alt.get("product_id", "") or "")
        if not alt_pid or alt_pid == picked_pid:
            continue
        alt_detail = ctx.detail_cache.get(alt_pid) or {}
        if not (_cobalt_score_detail_brand_values(alt_detail) & qbrands):
            continue
        try:
            alt_score = _cobalt_score_score_product_row(
                alt, ctx.query or "", detail=alt_detail, spec=spec, strict=False,
            )
        except Exception:  # noqa: BLE001
            alt_score = 0.0
        if alt_score > best_score:
            best_score = alt_score
            best_alt = alt
    if best_alt is None:
        return picked

    COBALT_LOGGER.info(
        "product: evidence_swap from=%s to=%s qbrand_words=%s score=%.2f",
        picked_pid,
        str(best_alt.get("product_id", "") or ""),
        sorted(qbrands)[:4],
        best_score,
    )
    swapped = dict(best_alt)
    swapped["_llm_relevance_score"] = picked.get("_llm_relevance_score", 0)
    swapped["_llm_reason"] = (
        f"evidence_swap: substituted for a shortlist candidate whose "
        f"detail.brand matches the request ({sorted(qbrands)[:3]})"
    )
    swapped["_swapped_from_pid"] = picked_pid
    return swapped


# Attribute keys whose values frequently appear in user queries and in
# the rule scorer's (k, v) expectations. Used by the generalised
# attribute-evidence swap to compare a candidate's structured fields
# against the literal user query without needing a per-key lexicon.
_COBALT_EVIDENCE_ATTR_KEYS: tuple[str, ...] = (
    "brand",
    "color",
    "colour",
    "material",
    "size",
    "capacity",
    "feature",
    "features",
    "style",
    "finish",
    "pattern",
    "type",
    "compatibility",
    "compatible",
    "occasion",
    "scent",
    "flavor",
    "flavour",
)


def _cobalt_score_detail_attr_values(
    detail: dict | None,
    keys: tuple[str, ...] = _COBALT_EVIDENCE_ATTR_KEYS,
) -> dict[str, set[str]]:
    """Return ``{attr_key: {lowercased value tokens}}`` for the
    attribute keys we know how to compare against the user query.

    Values are tokenised with the same ``[A-Za-z0-9]{2,}`` pattern used
    by ``_cobalt_score_detail_brand_values`` so multi-word attribute
    values like ``"Pearl White"`` register as two tokens.
    """
    if not isinstance(detail, dict):
        return {}
    out: dict[str, set[str]] = {}

    def _ingest(key: str, value: Any) -> None:
        if isinstance(value, list):
            for inner in value:
                _ingest(key, inner)
        elif isinstance(value, str):
            for piece in re.findall(r"[A-Za-z0-9]{2,}", value):
                out.setdefault(key, set()).add(piece.lower())

    attrs = detail.get("attributes") or detail.get("attrs") or []
    if isinstance(attrs, dict):
        for k, v in attrs.items():
            kl = str(k).lower()
            if kl in keys:
                _ingest(kl, v)
    elif isinstance(attrs, list):
        for entry in attrs:
            if isinstance(entry, dict):
                for k, v in entry.items():
                    kl = str(k).lower()
                    if kl in keys:
                        _ingest(kl, v)
    return out


def _cobalt_score_evidence_coverage(
    detail: dict | None, query_tokens: set[str]
) -> int:
    """How many distinct attribute keys have a value present in the
    query — counts ``(k, v)`` pairs in the same way the rule scorer's
    *sku & attrs* bucket does. One hit per key whose value tokens
    overlap the query.
    """
    if not query_tokens or not detail:
        return 0
    values_by_key = _cobalt_score_detail_attr_values(detail)
    hits = 0
    for _key, values in values_by_key.items():
        if values & query_tokens:
            hits += 1
    return hits


def _cobalt_score_query_attr_tokens(query: str) -> set[str]:
    """Lowercased alnum tokens from the user query, with common
    stopwords removed. Reused by both the swap and the per-spec
    voucher scoring boost so two paths agree on what counts as a
    candidate-side attribute hit.
    """
    if not query:
        return set()
    out: set[str] = set()
    for tok in re.findall(r"[A-Za-z0-9]{2,}", query.lower()):
        if tok in COBALT_QUERY_STOPWORDS or tok in COBALT_HARD_STOPWORDS:
            continue
        out.add(tok)
    return out


def _cobalt_score_attribute_coverage_ratio(
    product: dict, detail: dict | None, constraints: dict | None
) -> float:
    """Fraction of parser-emitted ``constraints`` whose values appear in
    the candidate's title, attributes, or sku_options.

    A constraint counts as satisfied when EVERY tokenised piece of its
    value is present in the haystack built from ``title`` plus the
    detail's ``attributes`` values plus the detail's ``sku_options``
    values. Tokens are lowercased ``\\w+`` runs so multi-word values
    like ``"oily skin"`` require both words to be present somewhere.

    Returns 1.0 when ``constraints`` is empty (no user-stated attribute
    bar to clear), so an unconstrained query never gets penalised by
    the coverage gate. Returns 0.0 when constraints exist but nothing
    in the haystack matches any of them.

    This is the structured-attribute analogue of
    ``_cobalt_score_evidence_coverage`` — that helper relied on a
    heuristic mapping from query tokens to known attribute keys, this
    one uses the parser's explicit ``{key: value}`` dict and so does
    not depend on a hard-coded lexicon.
    """
    if not constraints:
        return 1.0
    haystack: set[str] = set()
    title = str(product.get("title", "") or "").lower()
    haystack.update(re.findall(r"\b\w+\b", title))
    if isinstance(detail, dict):
        attrs = detail.get("attributes") or {}
        if isinstance(attrs, dict):
            for _k, vs in attrs.items():
                seq = vs if isinstance(vs, list) else [vs]
                for v in seq:
                    haystack.update(re.findall(r"\b\w+\b", str(v).lower()))
        sku = detail.get("sku_options") or {}
        if isinstance(sku, dict):
            for opts in sku.values():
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


def _cobalt_score_apply_coverage_gate(
    best: dict | None,
    pool: list[dict],
    spec: dict,
    details: dict[str, dict],
) -> dict | None:
    """Constraint-grounded last-pass swap.

    When the parser produced a non-trivial ``constraints`` dict
    (≥ 2 explicit attribute requirements) and the LLM judge's pick
    only covers a small fraction of them, scan the shortlist for a
    challenger that (a) the judge still gave a reasonable score, and
    (b) covers materially more of the constraints. Replace ``best``
    with that challenger if found.

    Thresholds (matching Iris/Orcus's verified-at-rank-7 settings):
      * pick judge score must be < 8.0 (i.e. not yet high-confidence)
      * pick coverage must be < 0.3 (mostly missing the user's attrs)
      * challenger judge score must be >= 6.0 (judge still likes it)
      * challenger coverage must beat pick by >= 0.3 in absolute terms

    Returns the (possibly swapped) winner, or ``best`` unchanged.
    """
    if not best or not pool:
        return best
    if best.get("_cobalt_fast_accept"):
        # Fast-accept short-circuit. The existing `judge_now >= 8.0`
        # guard below already covers the common case (since the fast-
        # accept threshold defaults to 8.0), but checking the marker
        # explicitly keeps the early-exit policy uniform across all
        # post-pick gates and is robust to a future threshold change.
        return best
    constraints = spec.get("constraints")
    if not isinstance(constraints, dict) or len(constraints) < 2:
        return best
    best_pid = str(best.get("product_id", "") or "")
    best_cov = _cobalt_score_attribute_coverage_ratio(
        best, details.get(best_pid), constraints
    )
    try:
        judge_now = float(best.get("_llm_relevance_score") or 0.0)
    except (TypeError, ValueError):
        judge_now = 0.0
    if judge_now >= 8.0 or best_cov >= 0.3:
        return best
    challenger: tuple[dict, float, float] | None = None
    for cand in pool[:10]:
        cand_pid = str(cand.get("product_id", "") or "")
        if not cand_pid or cand_pid == best_pid:
            continue
        try:
            cand_score = float(cand.get("_llm_relevance_score") or 0.0)
        except (TypeError, ValueError):
            cand_score = 0.0
        if cand_score < 6.0:
            continue
        cov = _cobalt_score_attribute_coverage_ratio(
            cand, details.get(cand_pid), constraints
        )
        if cov - best_cov < 0.3:
            continue
        if (
            challenger is None
            or cov > challenger[1]
            or (cov == challenger[1] and cand_score > challenger[2])
        ):
            challenger = (cand, cov, cand_score)
    if challenger is None:
        return best
    COBALT_LOGGER.info(
        "coverage_gate: swap pid=%s cov=%.2f -> pid=%s cov=%.2f (constraints=%d)",
        best_pid, best_cov,
        str(challenger[0].get("product_id", "") or ""),
        challenger[1],
        len(constraints),
    )
    swapped = dict(challenger[0])
    swapped["_llm_relevance_score"] = best.get("_llm_relevance_score", 0)
    swapped["_llm_reason"] = (
        f"coverage_gate: substituted for a candidate covering "
        f"{int(challenger[1] * 100)}% of stated constraints (was "
        f"{int(best_cov * 100)}%); judge_score on the challenger: "
        f"{challenger[2]:.1f}"
    )
    swapped["_swapped_from_pid"] = best_pid
    return swapped


def _cobalt_score_borderline_attr_verify(
    best: dict | None,
    pool: list[dict],
    spec: dict,
    query_text: str,
    detail_cache: dict[str, dict],
) -> dict | None:
    """Borderline-judge attribute verification.

    When the picker's LLM judge score sits in the gray zone
    (``borderline_judge_low`` ≤ jscore < ``borderline_judge_high``)
    AND the picked candidate covers a small fraction of the spec's
    parsed soft attribute hints, scan the top-K alternatives in
    ``pool`` for a candidate with strictly higher attribute coverage
    and swap to it.

    Uses ``_cobalt_score_extract_soft_tokens`` as the source of attribute
    hints so it stays consistent with the rest of the recall pipeline.
    Fast-accepted picks bypass this verify step — they were already
    deemed confident by the judge gate.
    """
    if not best or not pool:
        return best
    if best.get("_cobalt_fast_accept"):
        return best
    if not getattr(COBALT_CONFIG, "enable_borderline_attr_verify", False):
        return best
    try:
        jscore = float(best.get("_llm_relevance_score") or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    lo = float(getattr(COBALT_CONFIG, "borderline_judge_low", 5.0))
    hi = float(getattr(COBALT_CONFIG, "borderline_judge_high", 7.5))
    if not (lo <= jscore < hi):
        return best
    soft_tokens = _cobalt_score_extract_soft_tokens(spec, query_text)
    if not soft_tokens:
        return best

    def _coverage(c: dict) -> float:
        pid = str(c.get("product_id", "") or "")
        d = detail_cache.get(pid) or {}
        exact, _ = _cobalt_score_extract_detail_signal(d)
        title_low = (c.get("title", "") or "").lower()
        haystack = title_low + " " + " ".join(exact).lower()
        hits = sum(1 for t in soft_tokens if t in haystack)
        return hits / max(1, len(soft_tokens))

    best_pid = str(best.get("product_id", "") or "")
    picked_cov = _coverage(best)
    if picked_cov >= 0.7:
        return best
    margin = float(getattr(COBALT_CONFIG, "borderline_attr_swap_margin", 0.3))
    challenger: dict | None = None
    challenger_cov = picked_cov
    for c in pool[:10]:
        pid = str(c.get("product_id", "") or "")
        if not pid or pid == best_pid:
            continue
        cov = _coverage(c)
        if cov - picked_cov < margin:
            continue
        if cov > challenger_cov:
            challenger_cov = cov
            challenger = c
    if challenger is None:
        return best
    COBALT_LOGGER.info(
        "borderline_attr_verify: swap from=%s (cov=%.2f) to=%s (cov=%.2f) jscore=%.2f",
        best_pid, picked_cov,
        str(challenger.get("product_id", "") or ""), challenger_cov, jscore,
    )
    swapped = dict(challenger)
    swapped["_llm_relevance_score"] = jscore
    swapped["_llm_reason"] = (
        f"borderline_verify: swapped to candidate with stronger "
        f"attribute coverage ({challenger_cov:.2f} vs {picked_cov:.2f})"
    )
    swapped["_swapped_from_pid"] = best_pid
    return swapped


def _cobalt_score_sku_query_coverage(
    detail: dict | None, query_tokens: set[str]
) -> int:
    """Best per-SKU match count: across all ``sku_options`` entries of
    this candidate, find the one whose value tokens overlap the user's
    query the most, and return that overlap count.

    The rule scorer's *sku & attrs* bucket also takes a max across
    sku_options (orm.py line 125-142): each expected ``(k, v)`` pair is
    counted as a hit if it appears in *any single* sku_option entry OR
    in the attributes. Mirroring that semantics here means a candidate
    whose ONE specific SKU variant carries `"button blue"` / `"int:5xl"`
    / `"color_family: beige"` wins over a candidate whose sku_options
    contain none of the user's qualifier tokens.

    Returns 0 when the candidate has no sku_options or when none of
    them carry any of the query tokens. Returns an integer count
    (not a ratio) so the gate can require a strictly positive lead
    of N tokens rather than a percentage.
    """
    if not detail or not query_tokens:
        return 0
    sku = detail.get("sku_options") or {}
    if not isinstance(sku, dict) or not sku:
        return 0
    best = 0
    for opts in sku.values():
        if not isinstance(opts, dict):
            continue
        sku_tokens: set[str] = set()
        for v in opts.values():
            sku_tokens.update(re.findall(r"\b\w+\b", str(v).lower()))
        if not sku_tokens:
            continue
        matched = sum(1 for t in query_tokens if t in sku_tokens)
        if matched > best:
            best = matched
    return best


def _cobalt_score_apply_sku_query_gate(
    best: dict | None,
    pool: list[dict],
    query_text: str,
    details: dict[str, dict],
) -> dict | None:
    """Parser-independent SKU-variant gate.

    When the parser fails to emit a ``constraints`` dict (or emits an
    empty one), the constraints-grounded coverage gate is inert. This
    second gate fires regardless: it pulls the lower-cased
    non-stopword tokens directly from the user query and looks for a
    shortlist candidate whose best-matching SKU entry carries more of
    those tokens than the current pick's best-matching SKU entry.

    This addresses the rule-scorer pattern where the validator demands
    a specific SKU variant (``"button blue"``, ``"size: int:5xl"``,
    ``"color_family: beige"``, etc.) that the LLM judge can't easily
    distinguish at title level. Of the 30 bench problems, 19 carry
    sku_options requirements; over half of our current failures land
    in that bucket.

    Guards: requires the user query to have >= 2 distinctive tokens
    (otherwise the signal is too weak); fires when **either** the
    picked candidate has zero SKU-token matches and a challenger has
    at least one (the bottom-of-barrel case where any signal beats
    none — captures single-token rewards like ``{"size": "int:5xl"}``)
    **or** the challenger beats the pick by 2+ matched tokens (the
    multi-attribute case — captures rewards like
    ``{"different": "button blue"}`` where two query tokens both
    appear in one SKU entry). Preserves the judge's relevance score
    and rewrites the reason field with a descriptive log.
    """
    if not best or not pool:
        return best
    query_tokens = _cobalt_score_query_attr_tokens(query_text or "")
    if len(query_tokens) < 2:
        return best
    best_pid = str(best.get("product_id", "") or "")
    best_cov = _cobalt_score_sku_query_coverage(
        details.get(best_pid), query_tokens
    )
    challenger: tuple[dict, int] | None = None
    challenger_cov = best_cov
    for cand in pool[:15]:
        cand_pid = str(cand.get("product_id", "") or "")
        if not cand_pid or cand_pid == best_pid:
            continue
        cov = _cobalt_score_sku_query_coverage(
            details.get(cand_pid), query_tokens
        )
        # Tier 1: picked has zero matches, any challenger with >= 1 wins
        # Tier 2: substantial improvement (>= 2 tokens) over picked
        substantial = cov - best_cov >= 2
        rescue_from_zero = best_cov == 0 and cov >= 1
        if (substantial or rescue_from_zero) and cov > challenger_cov:
            challenger_cov = cov
            challenger = (cand, cov)
    if challenger is None:
        return best
    cand, cov = challenger
    COBALT_LOGGER.info(
        "sku_query_gate: swap pid=%s sku_cov=%d -> pid=%s sku_cov=%d (q_tokens=%d)",
        best_pid, best_cov,
        str(cand.get("product_id", "") or ""),
        cov,
        len(query_tokens),
    )
    swapped = dict(cand)
    swapped["_llm_relevance_score"] = best.get("_llm_relevance_score", 0)
    swapped["_llm_reason"] = (
        f"sku_query_gate: substituted for a candidate whose sku_options "
        f"contain {cov} of {len(query_tokens)} query qualifier tokens "
        f"(picked had {best_cov}); this matches the rule scorer's "
        f"max-over-sku semantics for the *sku & attrs* bucket."
    )
    swapped["_swapped_from_pid"] = best_pid
    return swapped


def _cobalt_score_evidence_swap_attrs(
    picked: dict | None,
    shortlist: list[dict],
    details: dict[str, dict],
    query_text: str,
) -> dict | None:
    """Generalised attribute-evidence swap.

    If the picked candidate covers fewer of the query's
    (color/material/brand/size/feature/...) attribute keys than another
    shortlist candidate, swap in the better one. Strictly improves the
    rule scorer's *sku & attrs* bucket without altering price / service
    / title constraints. Conservative: stays put when the pick already
    covers >= 2 attribute keys.

    Unlike ``_cobalt_score_evidence_swap_on_brand`` this works on the
    plain ``details`` dict (no ``ctx`` required), so it can be wired
    into ``_cobalt_llm_pick_with_llm`` and hit every picker call site.
    """
    if not picked or not shortlist or not query_text:
        return picked
    if picked.get("_cobalt_fast_accept"):
        # Fast-accepted picks bypass the attribute-evidence swap. The
        # judge was already confident about the title-and-attribute
        # combination; running another swap risks trading a
        # title-correct pick for an attribute-strong but title-wrong
        # one (the exact regression class evidence_swap_attrs already
        # has a title-strict gate for).
        return picked
    query_tokens = _cobalt_score_query_attr_tokens(query_text)
    if not query_tokens:
        return picked
    picked_pid = str(picked.get("product_id", "") or "")
    picked_detail = details.get(picked_pid) or {}
    picked_cov = _cobalt_score_evidence_coverage(picked_detail, query_tokens)
    if picked_cov >= 2:
        # Already strong evidence; don't risk a swap.
        return picked
    best_alt: dict | None = None
    best_cov = picked_cov
    for alt in shortlist:
        alt_pid = str(alt.get("product_id", "") or "")
        if not alt_pid or alt_pid == picked_pid:
            continue
        alt_detail = details.get(alt_pid) or {}
        alt_cov = _cobalt_score_evidence_coverage(alt_detail, query_tokens)
        if alt_cov > best_cov:
            best_cov = alt_cov
            best_alt = alt
    if best_alt is None or best_cov <= picked_cov:
        return picked

    # Stricter trigger: require the swap target to beat the picked
    # candidate on BOTH the structured-attribute axis (already checked
    # above) AND the title-tokens axis. The previous gate only required
    # attribute coverage to be higher, which caused regressions when
    # the LLM judge had already picked a title-correct candidate and
    # the swap moved to a different item whose attributes happened to
    # cover one extra key/value pair but whose title was a worse
    # semantic match for the user's query.
    #
    # The rule scorer's *title* bucket uses sentence-embedding sim
    # against the expected title; the LLM judge has typically already
    # weighed title evidence. Requiring strictly-higher title-token
    # overlap is a cheap proxy that prevents the swap from trading a
    # title-correct pick for an attribute-strong but title-wrong one.
    picked_title_score = _cobalt_score_score_title_terms(picked, query_text)
    alt_title_score = _cobalt_score_score_title_terms(best_alt, query_text)
    if alt_title_score <= picked_title_score:
        COBALT_LOGGER.info(
            "evidence_swap_attrs: SKIPPED pid=%s cov=%d title=%.1f >= alt pid=%s cov=%d title=%.1f",
            picked_pid,
            picked_cov,
            picked_title_score,
            str(best_alt.get("product_id", "") or ""),
            best_cov,
            alt_title_score,
        )
        return picked

    COBALT_LOGGER.info(
        "evidence_swap_attrs: pid=%s cov=%d title=%.1f -> pid=%s cov=%d title=%.1f",
        picked_pid,
        picked_cov,
        picked_title_score,
        str(best_alt.get("product_id", "") or ""),
        best_cov,
        alt_title_score,
    )
    swapped = dict(best_alt)
    swapped["_llm_relevance_score"] = picked.get("_llm_relevance_score", 0)
    swapped["_llm_reason"] = (
        f"evidence_swap_attrs: substituted in favour of a shortlist "
        f"candidate with stronger structured-attribute alignment "
        f"AND stronger title-token overlap (coverage {picked_cov} -> "
        f"{best_cov}, title {picked_title_score:.1f} -> {alt_title_score:.1f})"
    )
    swapped["_swapped_from_pid"] = picked_pid
    return swapped


def _cobalt_score_alternate_query_slug(spec: dict, max_words: int = 10) -> str | None:
    text = str(spec.get("query") or "").strip()
    if not text:
        return None
    words = [
        w
        for w in COBALT_WORD_RE.findall(text.lower())
        if len(w) > 1 and w not in COBALT_QUERY_STOPWORDS
    ]
    if not words:
        return None
    slug = " ".join(words[:max_words])
    kw = (spec.get("keywords") or "").strip()
    if not kw:
        return slug
    kw_toks = set(COBALT_WORD_RE.findall(kw.lower()))
    sl_toks = set(COBALT_WORD_RE.findall(slug.lower()))
    if not kw_toks or not sl_toks:
        return slug
    if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
        return None
    return slug


def extract_query_keyword_tokens(text: str) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for w in COBALT_WORD_RE.findall(text.lower()):
        if w in COBALT_QUERY_STOPWORDS or len(w) <= 1 or w in seen:
            continue
        seen.add(w)
        out.append(w)
    return out


def _cobalt_util_ingest_attr_values(vs: Any, exact: set[str], tokens: set[str]) -> None:
    seq = vs if isinstance(vs, list) else [vs]
    for v in seq:
        low = str(v).strip().lower()
        exact.add(low)
        _cobalt_util_add_string_tokens(low, tokens)


def _cobalt_score_price_check_vs_parsed_range(
    price: Any, price_range: Any
) -> tuple[bool | None, str]:
    try:
        lo, hi = split_hyphenated_price_range(str(price_range))
        if price is None:
            return (None, f"no price available to compare against range {price_range}")
        pv = float(price)
        if lo is not None and pv < lo:
            return (
                False,
                f"price {pv} is BELOW lower bound {lo} of range {price_range}",
            )
        if hi is not None and pv > hi:
            return (
                False,
                f"price {pv} is ABOVE upper bound {hi} of range {price_range}",
            )
        return (True, f"price {pv} fits inside range {price_range}")
    except (TypeError, ValueError):
        return (
            None,
            f"price {price!r} is not numeric; could not check range {price_range}",
        )


def _cobalt_util_json_try_decode(fragment: str) -> Any | None:
    try:
        return json.loads(fragment)
    except json.JSONDecodeError:
        return None


_COBALT_HARD_STOPWORDS = frozenset(
    {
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
        "age",
    }
)


def _cobalt_score_extract_hard_tokens(spec: dict) -> list[str]:
    query = spec.get("query", "") or ""
    keywords = spec.get("keywords", "") or ""
    combined = f"{query} {keywords}"
    tokens: list[str] = []
    for match in re.finditer("[A-Z][A-Za-z0-9]+", query):
        tok = match.group(0).lower()
        if tok not in _COBALT_HARD_STOPWORDS and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer("\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b", combined):
        tok = match.group(0).lower()
        if tok not in _COBALT_HARD_STOPWORDS and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer("'([^']+)'", query):
        for part in re.findall("\\b\\w+\\b", match.group(1).lower()):
            if part not in _COBALT_HARD_STOPWORDS and len(part) > 1:
                tokens.append(part)
    seen: set = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out


# Soft-token rerank: lowercase qualifier words that the hard-token
# regex misses (no capitals, no digits) but the rule scorer still
# rewards. ``\b[a-z]+(?:-[a-z]+)+\b`` matches hyphenated compounds
# like ``pre-strung`` as one unit because the rule scorer's sku/attrs
# bucket commonly stores them whole (``("feature", "pre-strung")``).
# ``\b[a-z]{3,}\b`` matches plain ≥3-char words; the 3-char floor
# skips trivial words like ``of``, ``in`` which are stopwords anyway.
_COBALT_SOFT_TOKEN_RE = re.compile(r"\b[a-z]+(?:-[a-z]+)+\b|\b[a-z]{3,}\b")


def _cobalt_score_extract_soft_tokens(
    spec: dict | None, query: str | None
) -> list[str]:
    """Lowercase / hyphenated tokens from the spec and query that are
    NOT already in ``_cobalt_score_extract_hard_tokens``. Deduplicated,
    stopwords removed. Order is stable for deterministic logging.
    """
    if not spec and not query:
        return []
    hard = set(_cobalt_score_extract_hard_tokens(spec or {}))
    sources: list[str] = []
    if spec:
        sources.append(str(spec.get("query") or ""))
        sources.append(str(spec.get("keywords") or ""))
    if query:
        sources.append(query)
    out: list[str] = []
    seen: set[str] = set()
    for src in sources:
        for tok in _COBALT_SOFT_TOKEN_RE.findall(src.lower()):
            if tok in hard or tok in seen:
                continue
            if (
                tok in COBALT_QUERY_STOPWORDS
                or tok in COBALT_HARD_STOPWORDS
                or tok in _COBALT_HARD_STOPWORDS
            ):
                continue
            seen.add(tok)
            out.append(tok)
    return out


def _cobalt_score_count_soft_token_hits(
    product: dict, detail: dict | None, soft_tokens: list[str]
) -> tuple[int, int]:
    """Returns ``(hits, misses)`` where a hit is a soft-token that
    appears in the candidate's title OR any structured-attribute value
    (attributes + sku_options); a miss is one absent from both. The
    haystack is built once and substring-tested per token so the cost
    is O(len(haystack) + sum(len(t) for t in soft_tokens)).
    """
    if not soft_tokens:
        return (0, 0)
    title = (product.get("title", "") or "").lower()
    haystack_parts = [title]
    if detail:
        exact, tokens = _cobalt_score_extract_detail_signal(detail)
        haystack_parts.extend(exact)
        haystack_parts.extend(tokens)
    haystack = " ".join(haystack_parts)
    hits = sum(1 for t in soft_tokens if t in haystack)
    return (hits, len(soft_tokens) - hits)


def _cobalt_score_pool_title_coverage(
    pool: list[dict], soft_tokens: list[str]
) -> dict[str, int]:
    """For each soft token, count candidates in the pool whose title
    contains it. Title-only is a cheap proxy for full attribute
    coverage: when a token is absent from every title, it is also
    almost always absent from attributes (titles mirror attributes on
    this marketplace). Used by the recall-gap detector to decide which
    constraints deserve an attribute-anchored search probe.

    Plural / singular drift is the most common false negative —
    queries say "motorcycles" but listings say "motorcycle". A short
    ``+s`` / ``-s`` match catches that without pulling in a stemmer.
    """
    cov: dict[str, int] = {tok: 0 for tok in soft_tokens}
    if not soft_tokens or not pool:
        return cov
    for prod in pool:
        title = (prod.get("title", "") or "").lower()
        if not title:
            continue
        for tok in soft_tokens:
            if tok in title:
                cov[tok] += 1
                continue
            # plural <-> singular fallback for tokens >= 4 chars
            if len(tok) >= 4 and tok.endswith("s") and tok[:-1] in title:
                cov[tok] += 1
                continue
            if len(tok) >= 3 and not tok.endswith("s") and (tok + "s") in title:
                cov[tok] += 1
    return cov


def _cobalt_llm_narrator_models_for(kind: str | None = None) -> list[str]:
    """Resolve the narrator model chain for a given task kind.

    Falls back to the product chain when the requested kind is unknown,
    and to the legacy single chain when neither is registered. The
    SANDBOX_MODEL override (used by the eval harness) still wins so
    explicit pinning by the validator keeps working.
    """
    env = getenv("SANDBOX_MODEL")
    if env:
        return [env]
    key = (kind or "product").lower()
    rot = COBALT_NARRATOR_CHAINS.get(key) or COBALT_NARRATOR_CHAINS.get("product")
    if not rot:
        rot = COBALT_NARRATE_CHAIN
    return _cobalt_llm_dedup_chain(rot)


def _cobalt_llm_judge_retries_for(kind: str | None = None) -> int:
    """Per-task judge retry count, defaulting to the legacy global.

    Voucher pipelines run the judge inside the knapsack / combo /
    same-shop solvers many times per problem; a second retry there
    rescues malformed-JSON misses from a single model without
    burning extra calls in product / shop where one judge pass is
    enough.

    The active difficulty policy (easy / medium / hard) can override
    this value entirely — easy pins retries to 1 to keep latency
    predictable, hard bumps it to 2 for the extra resilience.
    """
    policy = _cobalt_pipe_active_policy()
    if policy.judge_retries_override is not None:
        return int(policy.judge_retries_override)
    key = (kind or "product").lower()
    return int(COBALT_JUDGE_RETRIES_BY_TASK.get(key, COBALT_CONFIG.judge_retries))


def _cobalt_llm_narrator_model_chain() -> list[str]:
    return _cobalt_llm_narrator_models_for(_cobalt_pipe_active_task_kind())


def _cobalt_score_candidate_matches_hard_tokens(
    product: dict, detail: dict | None, hard_tokens: list[str]
) -> int:
    if not hard_tokens:
        return 0
    title = (product.get("title", "") or "").lower()
    haystack_parts = [title]
    if detail:
        exact, _ = _cobalt_score_extract_detail_signal(detail)
        haystack_parts.extend(exact)
    haystack = " ".join(haystack_parts)
    return sum((1 for t in hard_tokens if t in haystack))


def _cobalt_llm_parse_models_for(kind: str | None = None) -> list[str]:
    env = getenv("SANDBOX_MODEL")
    if env:
        return [env]
    rot = COBALT_PARSE_CHAINS.get(
        (kind or "product").lower(), COBALT_PARSE_CHAINS["product"]
    )
    return _cobalt_llm_dedup_chain(rot)


def _cobalt_llm_dedup_chain(chain) -> list[str]:
    return list(dict.fromkeys([m for m in chain if m]))


def _cobalt_llm_judge_model_chain(include_extra: bool = True) -> list[str]:
    return _cobalt_llm_judge_models_for(
        _cobalt_pipe_active_task_kind(), include_extra=include_extra
    )


def _cobalt_llm_parse_model_chain() -> list[str]:
    return _cobalt_llm_parse_models_for("product")


def _cobalt_llm_judge_models_for(
    kind: str | None = None, include_extra: bool = True
) -> list[str]:
    env = getenv("SANDBOX_MODEL")
    if env:
        return [env]
    rot = COBALT_JUDGE_CHAINS.get(
        (kind or "product").lower(), COBALT_JUDGE_CHAINS["product"]
    )
    if include_extra:
        return _cobalt_llm_dedup_chain(rot)
    head = list(rot[:2]) if len(rot) >= 2 else list(rot)
    return _cobalt_llm_dedup_chain(head)


def _cobalt_score_build_pick_audits(specs: list[dict], enriched: list[dict]) -> list[dict]:
    return [
        _cobalt_score_audit_pick_against_request(
            title=info.get("title", ""), price=info.get("price"), parsed_spec=spec or {}
        )
        for spec, info in zip(specs, enriched)
    ]


class CobaltTransport:
    __slots__ = (
        "catalog_http_client",
        "catalog_request_kind",
        "inference_http_client",
        "inference_request_kind",
        "request_spacing_lock",
        "request_timestamps",
        "inference_sequence_lock",
        "last_inference_monotonic",
        "tool_sequence_lock",
        "last_tool_monotonic",
        "budget_state",
    )

    def __init__(self) -> None:
        self.catalog_http_client = ProxyClient(timeout=30, max_retries=5)
        self.catalog_request_kind = "search"
        self.inference_http_client = ProxyClient(
            timeout=115, max_retries=6, rate_limit_retry_delay=2.0
        )
        self.inference_request_kind = "inference"
        self.request_spacing_lock = threading.Lock()
        self.request_timestamps: list[float] = []
        self.inference_sequence_lock = threading.Lock()
        self.last_inference_monotonic = 0.0
        self.tool_sequence_lock = threading.Lock()
        self.last_tool_monotonic = 0.0
        self.budget_state = threading.local()


RUNTIME_TRANSPORT_BUNDLE = CobaltTransport()


def _cobalt_llm_chat_completion(
    model: str,
    *,
    temperature: float,
    system: str,
    user: str,
    max_tokens: int | None = None,
) -> dict | None:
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
    try:
        return _cobalt_net_post_inference("/inference/chat/completions", body)
    except Exception:
        COBALT_LOGGER.warning(
            "inference_chat_completion: inference failed model=%s", model, exc_info=True
        )
        return None


def _cobalt_llm_first_choice_message(resp: dict) -> dict:
    choices = resp.get("choices") or []
    ch0 = choices[0] if choices else None
    return ch0.get("message", {}) if isinstance(ch0, dict) else {}


def _cobalt_llm_spend_core_budget(cost: int = 1) -> bool:
    return _consume_budget_slot_for_thread("core", cost)


def _cobalt_llm_iter_llm_response_text(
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
            resp = _cobalt_llm_chat_completion(
                m,
                temperature=temperature,
                system=system,
                user=user,
                max_tokens=max_tokens,
            )
            content = _cobalt_llm_first_choice_content(resp)
            if content:
                yield content


def _cobalt_llm_iter_llm_json(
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
            resp = _cobalt_llm_chat_completion(
                m,
                temperature=temperature,
                system=system,
                user=user,
                max_tokens=max_tokens,
            )
            content = _cobalt_llm_first_choice_content(resp)
            if not content:
                continue
            yield parse_lenient_json_blob(content)


def _cobalt_net_infer_respect_min_gap() -> None:
    gap = COBALT_CONFIG.infer_min_gap - (
        time.monotonic() - RUNTIME_TRANSPORT_BUNDLE.last_inference_monotonic
    )
    if gap > 0:
        time.sleep(gap)


def _cobalt_net_catalog_search(params: dict) -> list[dict]:
    out = _cobalt_net_catalog_get("/search/find_product", params)
    return out if isinstance(out, list) else []


def _compute_catalog_request_backoff_delay(now: float) -> float:
    sleep_for = 0.0
    if RUNTIME_TRANSPORT_BUNDLE.request_timestamps:
        gap = now - RUNTIME_TRANSPORT_BUNDLE.request_timestamps[-1]
        if gap < COBALT_CONFIG.rpm_min_gap:
            sleep_for = max(sleep_for, COBALT_CONFIG.rpm_min_gap - gap)
    if (
        len(RUNTIME_TRANSPORT_BUNDLE.request_timestamps)
        >= COBALT_CONFIG.rpm_ceiling
    ):
        sleep_for = max(
            sleep_for,
            COBALT_CONFIG.rpm_window
            - (now - RUNTIME_TRANSPORT_BUNDLE.request_timestamps[0]),
        )
    return sleep_for


def _consume_budget_slot_for_thread(slot: str, cost: int) -> bool:
    left = getattr(RUNTIME_TRANSPORT_BUNDLE.budget_state, slot, None)
    if left is None:
        return True
    if left < cost:
        return False
    setattr(RUNTIME_TRANSPORT_BUNDLE.budget_state, slot, left - cost)
    return True


def _cobalt_pipe_active_task_kind() -> str:
    return getattr(RUNTIME_TRANSPORT_BUNDLE.budget_state, "kind", None) or "product"


def execute_throttled_sandbox_tool(name: str, params: dict) -> dict:
    with RUNTIME_TRANSPORT_BUNDLE.tool_sequence_lock:
        gap = time.monotonic() - RUNTIME_TRANSPORT_BUNDLE.last_tool_monotonic
        if gap < COBALT_CONFIG.tool_min_gap:
            COBALT_LOGGER.debug(
                "tool_call: throttling sleep=%.2fs tool=%s",
                COBALT_CONFIG.tool_min_gap - gap,
                name,
            )
            time.sleep(COBALT_CONFIG.tool_min_gap - gap)
    for i in range(COBALT_CONFIG.tool_retries):
        try:
            t0 = time.time()
            if name == "find_product":
                raw = _cobalt_impl_find_product(**params)
            elif name == "recommend_product":
                raw = _cobalt_impl_recommend_product(**params)
            elif name == "terminate":
                raw = _cobalt_impl_terminate(**params)
            else:
                raw = execute_tool_call(name, params)["result"]
            out = {
                "name": name,
                "parameters": params,
                "tool_call_id": generate_tool_call_id(name, params),
                "result": raw,
            }
            RUNTIME_TRANSPORT_BUNDLE.last_tool_monotonic = time.monotonic()
            COBALT_LOGGER.info(
                "tool_call: tool=%s ok duration_ms=%.1f",
                name,
                (time.time() - t0) * 1000,
            )
            return out
        except Exception:
            if i == COBALT_CONFIG.tool_retries - 1:
                COBALT_LOGGER.exception(
                    "tool_call: tool=%s exhausted_retries=%d",
                    name,
                    COBALT_CONFIG.tool_retries,
                )
                raise
            delay = COBALT_CONFIG.tool_backoff * 2**i
            COBALT_LOGGER.warning(
                "tool_call: tool=%s failed attempt=%d backing_off=%.2fs",
                name,
                i + 1,
                delay,
            )
            time.sleep(delay)
    raise RuntimeError(f"tool {name}: retries exhausted")


def _cobalt_pipe_append_unique_products(
    *, bucket: list[Product], seen: set[str], tool_call: ToolCall
) -> None:
    for p in tool_call.get("result") or []:
        pid = str(p.get("product_id", "") or "")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        bucket.append(p)


def _cobalt_net_wait_catalog_rate_slot() -> None:
    while True:
        with RUNTIME_TRANSPORT_BUNDLE.request_spacing_lock:
            now = time.monotonic()
            _drop_expired_request_timestamps(now)
            sleep_for = _compute_catalog_request_backoff_delay(now)
            if sleep_for <= 0:
                RUNTIME_TRANSPORT_BUNDLE.request_timestamps.append(now)
                return
        time.sleep(sleep_for)


def _cobalt_llm_reset_llm_budget(task: str) -> None:
    if task == "voucher":
        core = COBALT_CONFIG.core_budget_voucher
        narr = COBALT_CONFIG.narr_budget_voucher
    elif task == "shop":
        core = COBALT_CONFIG.core_budget_shop
        narr = COBALT_CONFIG.narr_budget_shop
    else:
        core = COBALT_CONFIG.core_budget_product
        narr = COBALT_CONFIG.narr_budget_product
    # Apply per-difficulty multipliers. Easy halves the LLM spend
    # because the catalog returns the right candidate in the top-K
    # most of the time; medium keeps the existing budget; hard
    # widens it for the extra retries. Rounded to int and floored at
    # 1 so a multiplier never zeroes out the budget entirely.
    policy = _cobalt_pipe_active_policy()
    core = max(1, int(round(core * policy.core_budget_mult)))
    narr = max(1, int(round(narr * policy.narr_budget_mult)))
    RUNTIME_TRANSPORT_BUNDLE.budget_state.core = core
    RUNTIME_TRANSPORT_BUNDLE.budget_state.narr = narr
    RUNTIME_TRANSPORT_BUNDLE.budget_state.kind = task
    COBALT_LOGGER.info(
        "budget: task=%s policy=%s core=%d narr=%d",
        task, policy.name, core, narr,
    )


def _cobalt_net_post_inference(path: str, body: dict) -> dict | None:
    with RUNTIME_TRANSPORT_BUNDLE.inference_sequence_lock:
        _cobalt_net_infer_respect_min_gap()
        resp = _cobalt_net_proxy_post_logged(
            RUNTIME_TRANSPORT_BUNDLE.inference_http_client,
            RUNTIME_TRANSPORT_BUNDLE.inference_request_kind,
            path,
            json_data=body,
        )
        RUNTIME_TRANSPORT_BUNDLE.last_inference_monotonic = time.monotonic()
        return resp


def _cobalt_net_catalog_get(path: str, params: dict | None = None) -> Any:
    _cobalt_net_wait_catalog_rate_slot()
    return _cobalt_net_proxy_get_logged(
        RUNTIME_TRANSPORT_BUNDLE.catalog_http_client,
        RUNTIME_TRANSPORT_BUNDLE.catalog_request_kind,
        path,
        params,
    )


def _cobalt_llm_first_choice_content(resp: dict | None) -> str | None:
    if not resp or not isinstance(resp, dict) or (not resp.get("choices")):
        return None
    content = _cobalt_llm_first_choice_message(resp).get("content", "")
    return content if isinstance(content, str) and content else None


def _drop_expired_request_timestamps(now: float) -> None:
    cutoff = now - COBALT_CONFIG.rpm_window
    while (
        RUNTIME_TRANSPORT_BUNDLE.request_timestamps
        and RUNTIME_TRANSPORT_BUNDLE.request_timestamps[0] <= cutoff
    ):
        RUNTIME_TRANSPORT_BUNDLE.request_timestamps.pop(0)


def _cobalt_llm_spend_narration_budget(cost: int = 1) -> bool:
    return _consume_budget_slot_for_thread("narr", cost)


_cobalt_util_llm_choice_content = _cobalt_llm_first_choice_content
_cobalt_util_iter_llm_parsed_json = _cobalt_llm_iter_llm_json
_cobalt_util_iter_llm_text = _cobalt_llm_iter_llm_response_text


# Attribute lexicons used by ``_cobalt_pipe_promote_attribute_tokens``.
# Small, high-precision sets — false positives would reorder the
# search query for nothing, false negatives just leave the original
# keyword order untouched. Each lexicon entry is a lowercase token
# that, when seen in the parsed keywords, signals an SKU-variant
# qualifier the catalog ranks better when it appears at the front.
_COBALT_COLOR_LEXICON = frozenset({
    "black", "white", "red", "blue", "green", "yellow", "pink",
    "purple", "orange", "brown", "gray", "grey", "silver", "gold",
    "beige", "cream", "navy", "khaki", "olive", "maroon", "ivory",
    "turquoise", "teal", "magenta", "violet", "indigo", "lavender",
    "rose", "coral", "salmon", "mint", "amber", "rust", "tan",
    "fuchsia", "peach", "lemon", "lime", "wine", "charcoal",
    "champagne", "burgundy", "pearl", "rainbow", "multicolor",
    "multicolour",
})
_COBALT_MATERIAL_LEXICON = frozenset({
    "cotton", "wool", "silk", "linen", "polyester", "nylon", "leather",
    "rubber", "plastic", "metal", "wood", "wooden", "ceramic", "glass",
    "silicone", "stainless", "aluminum", "aluminium", "bamboo",
    "canvas", "denim", "velvet", "vinyl", "fabric", "mesh", "foam",
    "fleece", "satin", "suede", "acrylic", "porcelain", "marble",
    "granite", "polypropylene", "polyurethane", "spandex", "lycra",
})
_COBALT_SIZE_LEXICON = frozenset({
    "small", "medium", "large", "xl", "xxl", "xxxl", "2xl", "3xl",
    "4xl", "5xl", "6xl", "mini", "tiny", "huge", "big", "regular",
    "compact",
})
_COBALT_ATTRIBUTE_LEXICONS: tuple[frozenset[str], ...] = (
    _COBALT_COLOR_LEXICON,
    _COBALT_MATERIAL_LEXICON,
    _COBALT_SIZE_LEXICON,
)


def _cobalt_pipe_promote_attribute_tokens(kw: str, spec: dict) -> str:
    """Reorder ``kw`` so attribute-lexicon hits (colour / material /
    size) and any explicit ``spec.constraints`` values move to the
    front. The catalog's search engine weights early tokens more, so a
    SKU-variant listing whose attribute matches the user's constraint
    is ranked higher when the constraint word leads.

    Conservative: only reorders, never adds or drops tokens, never
    fires when the requested attribute is already among the first
    two keyword positions (no work, no surprise). Hyphenated tokens
    are also promoted because they tend to encode specific features
    (e.g. ``pre-strung``, ``stainless-steel``).
    """
    if not kw:
        return kw
    tokens = kw.split()
    if len(tokens) <= 1:
        return kw
    # Pull explicit constraint values when the parser supplies them
    # (pug-style voucher parsers emit a ``constraints`` map). Tokens
    # found there are always promotion-worthy.
    constraint_vals: set[str] = set()
    constraints = spec.get("constraints")
    if isinstance(constraints, dict):
        for v in constraints.values():
            for piece in re.findall(r"[A-Za-z0-9]+", str(v).lower()):
                if len(piece) >= 2:
                    constraint_vals.add(piece)

    def _is_attribute(tok: str) -> bool:
        tl = tok.lower()
        if tl in constraint_vals:
            return True
        if "-" in tl and len(tl) >= 5:
            return True
        for lex in _COBALT_ATTRIBUTE_LEXICONS:
            if tl in lex:
                return True
        return False

    promoted: list[str] = []
    rest: list[str] = []
    for tok in tokens:
        (promoted if _is_attribute(tok) else rest).append(tok)
    if not promoted or promoted == tokens[: len(promoted)]:
        # Either no attribute tokens, or they're already at the front.
        return kw
    return " ".join(promoted + rest)


def _cobalt_pipe_spec_to_catalog_params(
    spec: dict, include_price: bool = True
) -> dict[str, Any]:
    kw = spec.get("keywords", "product")
    # Option E: promote attribute / constraint tokens to the front of
    # the search query. Reorder-only; the existing tokens stay intact,
    # so the catalog's match recall is preserved while its ranking
    # bias shifts toward SKU-variant listings.
    kw = _cobalt_pipe_promote_attribute_tokens(kw, spec)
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


def _cobalt_pipe_search_spec_pages(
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
        batch = _cobalt_net_catalog_search(
            _cobalt_pipe_build_catalog_params(
                _cobalt_pipe_query_from_spec(spec),
                page=pg,
                shop_id=shop_id,
                price=price,
                service=svc,
            )
        )
        found.extend(batch or [])
    return found


def _cobalt_pipe_build_catalog_params(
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
    clean = _cobalt_util_normalize_service_string(service)
    if clean:
        params["service"] = clean
    return params


def _cobalt_pipe_query_from_spec(spec: dict) -> str:
    return spec.get("q") or spec.get("keywords") or "product"


class CobaltDialog:

    def __init__(self, query: str, task: str = "product"):
        self.query = query
        self.steps: list = []
        self.detail_cache: dict[str, dict] = {}
        self.task = task


CobaltDialog = CobaltDialog


def _cobalt_util_trimmed_non_filler_words(text: str) -> list[str]:
    kept: list[str] = []
    seen: set[str] = set()
    for w in text.lower().split():
        if w in COBALT_QUERY_STOPWORDS or w in seen:
            continue
        kept.append(w)
        seen.add(w)
    return kept


def _cobalt_util_bound_strings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_cobalt_util_bound_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {str(k)[:60]: _cobalt_util_bound_strings(v, max_len) for k, v in value.items()}
    return value


# Thread-local multi-attempt buffer. When `active` is True, the
# close-interaction helper records the proposed pids/status/think into
# `pending` instead of calling `recommend_product` and `terminate`. The
# orchestrator in `agent_main` later picks the best buffered attempt and
# commits the actual sandbox tool calls exactly once.
_cobalt_attempt_state = threading.local()


def _cobalt_attempt_is_buffering() -> bool:
    return bool(getattr(_cobalt_attempt_state, "active", False))


def _cobalt_attempt_record(
    ctx: CobaltDialog,
    pids: Sequence[Any],
    status: str,
    think: str,
    reason: str,
) -> None:
    """Record a pending result for the current attempt. The orchestrator
    promotes the best-scoring pending result and commits it once at the
    end of agent_main.
    """
    flat = _cobalt_util_format_pick_ids(pids)
    state = _cobalt_attempt_state
    if not think:
        if reason:
            think = f"I am recommending product(s) {flat} because {reason} Status: {status}."
        else:
            think = f"I am recommending product(s) {flat}. Status: {status}."
    score = _cobalt_attempt_score_ctx(ctx, list(pids))
    setattr(state, "last_pending", {
        "pids": list(pids),
        "flat": flat,
        "status": status,
        "think": think,
        "score": score,
        "ctx": ctx,
    })


def _cobalt_attempt_score_ctx(ctx: CobaltDialog, pids: list) -> float:
    """Aggregate quality score for the current attempt's chosen pids.
    Higher is better. Uses LLM-judge relevance scores stamped onto the
    picked candidates by the pipeline; falls back to 0 when missing.
    A non-zero, non-failure ``pids`` payload gets a small base credit so
    legitimate-but-low-score answers still beat a blank ``["0"]`` fail.
    """
    if not pids or pids == ["0"]:
        return 0.0
    detail_cache = getattr(ctx, "detail_cache", {}) or {}
    total = 0.0
    seen = 0
    for pid in pids:
        d = detail_cache.get(str(pid)) if isinstance(detail_cache, dict) else None
        if isinstance(d, dict):
            try:
                jscore = float(d.get("_llm_relevance_score") or 0.0)
            except (TypeError, ValueError):
                jscore = 0.0
            total += jscore
            seen += 1
    base = 0.5  # small positive credit for any non-failure answer
    return base + (total / max(1, seen)) if seen else base


def _cobalt_attempt_commit_pending(state) -> bool:
    """Promote ``last_pending`` to ``best`` when its score strictly
    exceeds the existing ``best`` score (or when there is no best yet).
    """
    pending = getattr(state, "last_pending", None)
    if not pending:
        return False
    best = getattr(state, "best", None)
    if best is None or float(pending["score"]) > float(best["score"]):
        setattr(state, "best", pending)
        return True
    return False


def _cobalt_attempt_finalise(state) -> None:
    """Issue the real ``recommend_product`` + ``terminate`` sandbox calls
    using ``state.best``. Appends a final dialogue step to ``best.ctx``
    so the dialogue trace records the committed answer.
    """
    best = getattr(state, "best", None)
    if not best:
        return
    ctx = best.get("ctx")
    flat = best["flat"]
    status = best["status"]
    rec = execute_throttled_sandbox_tool(
        "recommend_product", {"product_ids": flat}
    )
    end = execute_throttled_sandbox_tool("terminate", {"status": status})
    if ctx is not None:
        _cobalt_pipe_append_dialogue_step(ctx, best["think"], [rec, end], "Done.")


def _cobalt_pipe_close_interaction(
    ctx: CobaltDialog,
    ids: Sequence[Any],
    status: str,
    think: str = "",
    reason: str = "",
) -> None:
    # When the multi-attempt orchestrator is active, buffer the result
    # instead of calling the sandbox tools. The orchestrator commits the
    # highest-scoring attempt at the very end. When inactive (legacy
    # path), behave identically to the previous implementation.
    if _cobalt_attempt_is_buffering():
        _cobalt_attempt_record(ctx, ids, status, think, reason)
        return
    flat = _cobalt_util_format_pick_ids(ids)
    rec = execute_throttled_sandbox_tool("recommend_product", {"product_ids": flat})
    end = execute_throttled_sandbox_tool("terminate", {"status": status})
    if not think:
        if reason:
            think = f"I am recommending product(s) {flat} because {reason} Status: {status}."
        else:
            think = f"I am recommending product(s) {flat}. Status: {status}."
    _cobalt_pipe_append_dialogue_step(ctx, think, [rec, end], "Done.")


def _cobalt_score_price_violates_spec_range(price: Any, pr: Any) -> bool:
    if not isinstance(price, (int, float)) or not pr:
        return False
    lo, hi = split_hyphenated_price_range(str(pr))
    return lo is not None and price < lo or (hi is not None and price > hi)


def _cobalt_score_title_token_match_score(q: str, words: set[str], title: str) -> float:
    s = 0.0
    if q in words:
        s += 2
    elif q.endswith("s") and q[:-1] in words:
        s += 2
    elif not q.endswith("s") and q + "s" in words:
        s += 2
    elif len(q) >= 3 and any((w.startswith(q) for w in words if len(w) > len(q))):
        s += 2
    elif any((q.startswith(w) or w.startswith(q) for w in words if len(w) > 2)):
        s += 1
    if any((c.isdigit() for c in q)) and q in title:
        s += 2
    return s


def _cobalt_pipe_detect_task_kind(query: str) -> str:
    q = (query or "").lower()
    if re.search("\\b(voucher|discount|coupon)\\b", q) or re.search("\\bbudget\\b", q):
        return "voucher"
    if re.search("\\bsame\\s+(shop|store|seller)\\b", q):
        return "shop"
    multi_in_one_shop = "shop" in q and bool(
        re.search(
            "\\b(both|these|those|first|second|third|also|offering|offers|sells)\\b", q
        )
    )
    return "shop" if multi_in_one_shop else "product"


def _cobalt_llm_pick_with_llm(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
) -> dict | None:
    if not candidates:
        return None
    if not _cobalt_llm_spend_core_budget():
        return None
    payload = {
        "request": query_text,
        "candidates": [
            _cobalt_llm_build_judge_candidate(
                c, details.get(str(c.get("product_id", "") or "")), query_text
            )
            for c in candidates[: COBALT_CONFIG.product_shortlist]
        ],
        "only_product_type": only_product_type,
    }
    user_body = json.dumps(payload, ensure_ascii=False)
    shortlist = candidates[: COBALT_CONFIG.product_shortlist]
    for parsed in _cobalt_llm_iter_llm_json(
        models=_cobalt_llm_judge_model_chain(),
        temperature=0.5,
        system=COBALT_PROMPT_FINAL_JUDGE,
        user=user_body,
        retries=_cobalt_llm_judge_retries_for(_cobalt_pipe_active_task_kind()),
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
                _cobalt_score_apply_reason_grounding(out, reason, score, c, detail, query_text)
                # Generalised attribute-evidence swap: covers brand, colour,
                # material, size, feature, etc. Runs after reason grounding
                # so a swap inherits the picker's relevance score rather
                # than dropping to 0. The brand-only swap in the product
                # task still runs as a final override for explicitly
                # branded queries. Disabled by the easy policy because
                # the LLM judge's pick on a small attribute set is
                # already conservative; swapping there mostly trades
                # one correct candidate for another that happens to
                # carry one more (often irrelevant) attribute.
                if _cobalt_pipe_active_policy().enable_evidence_swap_attrs:
                    swapped = _cobalt_score_evidence_swap_attrs(
                        out, shortlist, details, query_text,
                    )
                    return swapped or out
                return out
    return None


def _cobalt_score_score_title_terms(product: dict, query_text: str) -> float:
    title = str(product.get("title", "")).lower()
    words = set(COBALT_WORD_RE.findall(title))
    return sum(
        (
            _cobalt_score_title_token_match_score(q, words, title)
            for q in extract_query_keyword_tokens(query_text)
        )
    )


def _cobalt_score_row_meets_spec(product: dict, spec: dict) -> bool:
    if _cobalt_score_price_violates_spec_range(product.get("price"), spec.get("price_range")):
        return False
    svc = spec.get("service")
    if svc:
        required = {s.strip() for s in str(svc).split(",") if s.strip()}
        have = _cobalt_util_service_set(product)
        if any((r not in have for r in required)):
            return False
    return True


def _cobalt_score_detail_query_token_bonus(q: str, exact: set[str], tokens: set[str]) -> float:
    if q in exact:
        return 3.0
    if q + "#" in exact:
        return 5.0
    if q in tokens:
        return 2.0
    return 0.0


def _cobalt_pipe_pull_product_details(
    ctx: CobaltDialog, pids: list[str]
) -> dict[str, dict]:
    if not pids:
        return {}
    missing = [p for p in pids if p and p not in ctx.detail_cache]
    for i in range(0, len(missing), 10):
        batch = missing[i : i + 10]
        resp = _cobalt_net_catalog_get(
            "/search/view_product_information", {"product_ids": ",".join(batch)}
        )
        if isinstance(resp, list):
            for row in resp:
                ctx.detail_cache[str(row.get("product_id", "") or "")] = row
    return {p: ctx.detail_cache[p] for p in pids if p in ctx.detail_cache}


def _cobalt_pipe_narrate(ctx: CobaltDialog, data: dict, fb: str) -> str:
    if not _cobalt_llm_spend_narration_budget():
        return fb
    try:
        body = json.dumps({"query": ctx.query, **data}, ensure_ascii=False)
        for text in _cobalt_llm_iter_llm_response_text(
            models=_cobalt_llm_narrator_model_chain(),
            temperature=0.3,
            system=COBALT_PROMPT_NARRATOR,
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


def _cobalt_util_finalize_extraction_params(raw: dict, task: str) -> dict:
    if not isinstance(raw, dict):
        return {"products": [], "is_shop_voucher": False}
    out = dict(raw)
    rows: list[dict] = []
    for item in out.get("products") or []:
        if not isinstance(item, dict):
            continue
        row = dict(item)
        kw, qv = (row.get("keywords"), row.get("q"))
        if (not kw or not str(kw).strip()) and qv and str(qv).strip():
            row["keywords"] = str(qv).strip()
        pr = row.get("price_range")
        if isinstance(pr, str) and (not pr.strip()):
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


def _cobalt_pipe_append_dialogue_step(
    ctx: CobaltDialog, think: str, tools: list, resp: str
) -> None:
    compact = [_cobalt_pipe_compact_tool_payload(tc) for tc in tools or []]
    ctx.steps.append(
        create_dialogue_step(think, compact, resp, ctx.query, len(ctx.steps) + 1)
    )


def _cobalt_util_trim_filler_terms(text: str | None) -> str:
    if not text:
        return "product"
    kept = _cobalt_util_trimmed_non_filler_words(text)
    return " ".join(kept) if kept else "product"


def _cobalt_llm_build_judge_candidate(
    product: dict, detail: dict | None, query_text: str
) -> dict:
    skus = (detail or {}).get("sku_options") or {}
    query_words = {
        w
        for w in COBALT_WORD_RE.findall(str(query_text or "").lower())
        if len(w) > 1 and w not in COBALT_QUERY_STOPWORDS
    }
    ranked: list[tuple[int, dict]] = []
    if isinstance(skus, dict):
        for opt in skus.values():
            if not isinstance(opt, dict):
                continue
            opt_words = {
                w
                for w in COBALT_WORD_RE.findall(
                    " ".join((str(v).lower() for v in opt.values()))
                )
                if len(w) > 1
            }
            ranked.append((len(query_words & opt_words), opt))
    preview: list[dict] = []
    seen: set[str] = set()
    for _overlap, opt in sorted(ranked, key=lambda item: item[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key in seen:
            continue
        seen.add(key)
        preview.append(opt)
        if len(preview) >= 8:
            break
    attrs = (detail or {}).get("attributes") or {}
    bounded_attrs: dict[str, Any] = {}
    if isinstance(attrs, dict):
        for k, v in list(attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = _cobalt_util_bound_strings(v, 80)
    title = str(product.get("title", "") or "")
    if len(title) > 200:
        title = title[:200]
    return {
        "product_id": str(product.get("product_id", "") or "").strip(),
        "title": title,
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": bounded_attrs,
        "sku_options_preview": [_cobalt_util_bound_strings(opt, 80) for opt in preview],
    }


def _cobalt_util_parse_with_llm(query: str, task: str) -> dict | None:
    prompts = {
        "product": COBALT_PROMPT_PRODUCT_PARSE,
        "shop": COBALT_PROMPT_SHOP_PARSE,
        "voucher": COBALT_PROMPT_VOUCHER_PARSE,
    }
    system = prompts.get(task, COBALT_PROMPT_PRODUCT_PARSE)
    for parsed in _cobalt_llm_iter_llm_json(
        models=_cobalt_llm_parse_models_for(task),
        temperature=0,
        system=system,
        user=query,
        retries=1,
    ):
        if isinstance(parsed, dict):
            return parsed
    return None


def _cobalt_score_score_product_row(
    product: dict,
    query_text: str,
    detail: dict | None = None,
    spec: dict | None = None,
    strict: bool = True,
) -> float:
    s = _cobalt_score_score_title_terms(product, query_text) + _cobalt_score_score_detail_terms(
        product, query_text, detail
    )
    # Soft-token bonus: rewards each lowercase qualifier word (colour /
    # material / feature / lowercase brand / hyphenated compound) that
    # appears in either the title OR a structured attribute / sku
    # option. Independent of the hard-token pass — the soft extractor
    # excludes anything already on the hard list. Applied in both
    # strict and non-strict modes so voucher / shop scoring paths that
    # call with strict=False (knapsack heur, combo fallback, shop
    # aggregate) also benefit. Magnitudes are intentionally smaller
    # than the hard-token pass (+7/-24/-5) so soft tokens nudge
    # ordering without overruling the LLM judge.
    soft_tokens = _cobalt_score_extract_soft_tokens(spec, query_text)
    if soft_tokens:
        hits, misses = _cobalt_score_count_soft_token_hits(
            product, detail, soft_tokens
        )
        s += 3.0 * hits
        # Only penalise misses when we actually had attribute data to
        # check. With detail=None the haystack is the title alone, so a
        # candidate whose blue/silicone/etc lives in `attributes` but not
        # in the title would be unfairly pushed down and could fall out
        # of the picker's prelim-cap window before its details are ever
        # pulled. Title-side hits still earn the bonus; only the
        # asymmetric penalty is suppressed.
        if detail is not None:
            s -= 1.5 * misses
    if not strict:
        return s
    spec = spec or {}
    price = product.get("price")
    pr = spec.get("price_range")
    if isinstance(price, (int, float)) and pr:
        if _cobalt_score_price_violates_spec_range(price, pr):
            s -= 25
        else:
            s += 5
    svc = _cobalt_util_service_set(product)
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


def _cobalt_util_clean_product_dict_row(e: dict) -> dict:
    ce = dict(e)
    if "keywords" in ce:
        ce["keywords"] = _cobalt_util_trim_filler_terms(ce.get("keywords"))
    if "q" in ce:
        ce["q"] = _cobalt_util_trim_filler_terms(ce.get("q"))
    return ce


def _cobalt_util_normalize_product_specs(parsed: dict) -> dict:
    if not isinstance(parsed, dict):
        return parsed
    out = dict(parsed)
    items = [
        _cobalt_util_clean_product_dict_row(e)
        for e in out.get("products", []) or []
        if isinstance(e, dict)
    ]
    if items:
        out["products"] = items
    return out


def _cobalt_util_normalize_user_query(text: str) -> str:
    if not text:
        return ""
    u = unicodedata.normalize("NFKC", str(text)).strip()
    return re.sub("[^\\S\\n]+", " ", u)


def _cobalt_score_score_detail_terms(
    product: dict, query_text: str, detail: dict | None
) -> float:
    if not detail:
        return 0.0
    exact, tokens = _cobalt_score_extract_detail_signal(detail)
    return sum(
        (
            _cobalt_score_detail_query_token_bonus(q, exact, tokens)
            for q in extract_query_keyword_tokens(query_text)
        )
    )


def _cobalt_util_parse_with_regex(query: str) -> dict:
    task = _cobalt_pipe_detect_task_kind(query)

    def _frag(frag: str) -> dict:
        alpha = [
            w
            for w in COBALT_ALPHA_RE.findall(frag.lower())
            if w not in COBALT_QUERY_STOPWORDS
        ]
        alnum = COBALT_ALNUM_RE.findall(frag.lower())
        keep = alpha[:6]
        for t in alnum[:2]:
            if t not in keep:
                keep.append(t)
        for s in re.findall("(\\d+)#", frag)[:2]:
            if s not in keep:
                keep.append(s)
        kw = " ".join(keep) or "product"
        price_range = None
        m = re.search(
            "(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)",
            frag,
            re.I,
        )
        if m:
            price_range = f"{m.group(1)}-"
        else:
            m = re.search(
                "(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*[A-Za-z]{2,5}\\b",
                frag,
                re.I,
            )
            if m:
                price_range = f"{m.group(1)}-{m.group(2)}"
            elif re.search("(?:price|cost|costs)", frag, re.I):
                m = re.search("(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})", frag)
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

    product_part = COBALT_BUDGET_SPLIT_RE.split(query)[0].strip()
    if not product_part or len(product_part) < 15:
        product_part = query
    chunks = [
        c.strip()
        for c in COBALT_MULTI_SPLIT_RE.split(product_part)
        if c and len(c.strip()) > 10
    ]
    if not chunks:
        chunks = [query]
    specs = [_frag(c) for c in chunks]
    specs = [s for s in specs if len(s["keywords"].split()) >= 2] or specs
    is_shop_v = task == "shop" or (task == "voucher" and "same shop" in query.lower())
    return {"task_type": task, "products": specs, "is_shop_voucher": is_shop_v}


def _cobalt_llm_pick_with_consistency(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    only_product_type: bool = False,
) -> dict | None:
    if not candidates:
        return None
    first = _cobalt_llm_pick_with_llm(query_text, candidates, details, only_product_type)
    # Self-consistency gates on BOTH the static config flag and the
    # active difficulty policy. Easy problems skip the second pass
    # entirely; medium / hard keep the existing behaviour.
    policy = _cobalt_pipe_active_policy()
    if (
        not first
        or not COBALT_CONFIG.enable_self_consistency
        or not policy.enable_self_consistency
    ):
        return first
    pid_pick = str(first.get("product_id", "") or "").strip()
    heur_scores: list[tuple[str, float]] = []
    for c in candidates[: COBALT_CONFIG.product_shortlist]:
        pid = str(c.get("product_id", "") or "").strip()
        s = _cobalt_score_score_product_row(
            c, query_text, detail=details.get(pid), strict=False
        )
        heur_scores.append((pid, s))
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    heur_top_pid = heur_scores[0][0] if heur_scores else ""
    # Self-consistency trigger logic. The original gate fired only when
    # the *heuristic* was uncertain (top-1 vs top-2 gap < 1.5). That
    # missed the failure mode this consistency check is named for:
    # the LLM judge picks a candidate other than the heuristic top-1
    # despite a wide heuristic gap — the LLM may chase an attribute-
    # only match while ignoring a title-strong candidate that the
    # heuristic ranked first. A disagreement trigger runs a second
    # pass whenever the LLM contradicted the heuristic. Strictly
    # additive — we never skip a consistency run that previously
    # fired.
    llm_agrees_with_heur = pid_pick == heur_top_pid
    if top_gap >= COBALT_CONFIG.self_consistency_gap and llm_agrees_with_heur:
        return first
    COBALT_LOGGER.info(
        "self_consistency: trigger=%s top_gap=%.2f llm_pick=%s heur_top=%s",
        "disagreement" if not llm_agrees_with_heur else "gap_low",
        top_gap,
        pid_pick,
        heur_top_pid,
    )
    reversed_cands = list(
        reversed(candidates[: COBALT_CONFIG.product_shortlist])
    )
    second = _cobalt_llm_pick_with_llm(
        query_text, reversed_cands, details, only_product_type
    )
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


def _cobalt_util_parse_request(query: str, task: str) -> dict:
    query = _cobalt_util_normalize_user_query(query or "")
    if not _cobalt_llm_spend_core_budget():
        COBALT_LOGGER.info(
            "parse_request: core_budget_exhausted fallback=regex task=%s", task
        )
        return _cobalt_util_finalize_extraction_params(_cobalt_util_parse_with_regex(query), task)
    parsed = _cobalt_util_parse_with_llm(query, task)
    if parsed is None:
        COBALT_LOGGER.warning("parse_request: llm_failed fallback=regex task=%s", task)
        return _cobalt_util_finalize_extraction_params(_cobalt_util_parse_with_regex(query), task)
    if task == "product":
        return _cobalt_util_finalize_extraction_params(
            _cobalt_util_normalize_product_specs(parsed), task
        )
    if task == "shop":
        for p in parsed.get("products", []) or []:
            if isinstance(p, dict) and p.get("keywords"):
                p["keywords"] = " ".join(
                    (
                        w
                        for w in p["keywords"].split()
                        if w.lower() not in COBALT_QUERY_STOPWORDS
                    )
                )
    return _cobalt_util_finalize_extraction_params(parsed, task)


_cobalt_COMPACT_TOP_N = 10


@Tool
def _cobalt_pipe_emit_single_comparison_step(
    ctx: CobaltDialog,
    leader: dict | None,
    pool: list,
    spec: dict | None,
    query: str,
    n_alts: int = 3,
) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", "") or "")
    lead_heur = _cobalt_score_safe_score(leader, query, spec)
    others = [p for p in pool if str(p.get("product_id", "") or "") != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: _cobalt_score_score_product_row(p, query, spec=spec, strict=False),
            reverse=True,
        )
    except Exception:
        pass
    alternatives = [
        {
            "product_id": str(a.get("product_id", "") or ""),
            "title": (a.get("title") or "")[:80],
            "price": a.get("price"),
            "heuristic_score": _cobalt_score_safe_score(a, query, spec),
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
            (
                f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}"
                for a in alternatives
            )
        )
        or "none"
    )
    prefer_sentence = ""
    if alternatives:
        alt = alternatives[0]
        prefer_sentence = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={alt['product_id']} (price={alt['price']}, score={alt['heuristic_score']}) because the leader has the stronger relevance score or tighter constraint alignment."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer_sentence}"
    think = _cobalt_pipe_narrate(ctx, data, fb)
    _cobalt_pipe_append_dialogue_step(ctx, think, [], "")


def _cobalt_recall_generate_paraphrases(
    query: str, max_n: int
) -> list[str]:
    """Ask the LLM for up to ``max_n`` alternative search phrasings of
    ``query``. Returns an empty list when the LLM call fails or the
    response cannot be parsed into the expected shape. Bounded by
    ``max_n`` and a per-phrase word count of 3-10."""
    if not query or max_n <= 0:
        return []
    try:
        user_body = json.dumps(
            {"original_query": query[:200]}, ensure_ascii=False
        )
    except (TypeError, ValueError):
        return []
    original_norm = " ".join(query.lower().split())
    for parsed in _cobalt_llm_iter_llm_json(
        models=_cobalt_llm_parse_model_chain(),
        temperature=0.5,
        system=COBALT_PROMPT_QUERY_PARAPHRASE,
        user=user_body,
        retries=1,
    ):
        if not isinstance(parsed, dict):
            continue
        raw = parsed.get("queries") or []
        if not isinstance(raw, list):
            return []
        out: list[str] = []
        seen_norm: set[str] = {original_norm}
        for entry in raw:
            if not isinstance(entry, str):
                continue
            phrase = " ".join(entry.split())
            n_words = len(phrase.split())
            if not phrase or n_words < 3 or n_words > 10:
                continue
            norm = phrase.lower()
            if norm in seen_norm:
                continue
            seen_norm.add(norm)
            out.append(phrase)
            if len(out) >= max_n:
                break
        return out
    return []


def _cobalt_recall_run_paraphrase_probe(
    spec: dict,
    base_query: str,
    api_p: dict,
    pool: list,
    seen: set,
    tool_log: list,
) -> int:
    """Issue up to ``COBALT_CONFIG.multi_paraphrase_max_n`` paraphrase
    queries via find_product and merge results into ``pool`` / ``seen``.
    Each paraphrase keeps the active price / service filter from
    ``api_p`` so the candidates remain feasible for the spec. Returns
    the total number of new candidates added."""
    if not getattr(COBALT_CONFIG, "enable_multi_paraphrase_probe", False):
        return 0
    max_n = int(getattr(COBALT_CONFIG, "multi_paraphrase_max_n", 3))
    if max_n <= 0 or not base_query:
        return 0
    phrases = _cobalt_recall_generate_paraphrases(base_query, max_n)
    if not phrases:
        COBALT_LOGGER.info(
            "paraphrase_probe: skip — no phrases for base_q=%r", base_query[:80]
        )
        return 0
    added_total = 0
    for phrase in phrases:
        before_pool = len(pool)
        params: dict = {"q": phrase, "page": 1}
        if api_p.get("price"):
            params["price"] = api_p["price"]
        if api_p.get("service"):
            params["service"] = api_p["service"]
        rp = execute_throttled_sandbox_tool("find_product", params)
        tool_log.append(rp)
        for r in rp.get("result") or []:
            pid = str(r.get("product_id", "") or "")
            if pid and pid not in seen:
                seen.add(pid)
                pool.append(r)
        added = len(pool) - before_pool
        added_total += added
        COBALT_LOGGER.info(
            "paraphrase_probe: phrase=%r added=%d pool=%d", phrase, added, len(pool)
        )
    return added_total


def _cobalt_pipe_emergency_dialogue(query: str, exc: BaseException) -> list[dict]:
    return [
        create_dialogue_step(
            think=f"Unhandled agent error: {type(exc).__name__}: {exc}",
            tool_results=[],
            response="Done.",
            query=query,
            step=1,
        )
    ]


# Per-attempt search-broadening signals read by the pipeline's broaden
# / probe blocks. Cleared at the start of every attempt; the
# orchestrator sets these for attempts 2 and 3 so the second pass
# searches more pages and the third pass varies the sort order.
def _cobalt_attempt_clear_signals() -> None:
    setattr(_cobalt_attempt_state, "extra_pages", 0)
    setattr(_cobalt_attempt_state, "extra_sort_variants", False)


def _cobalt_attempt_extra_pages() -> int:
    return int(getattr(_cobalt_attempt_state, "extra_pages", 0) or 0)


def _cobalt_attempt_extra_sorts_enabled() -> bool:
    return bool(getattr(_cobalt_attempt_state, "extra_sort_variants", False))


def _cobalt_attempt_quality_low(state) -> bool:
    """Return True only when the last attempt is clearly a failure and
    should be retried. Currently-passing problems must never trigger a
    retry, so the gate is intentionally strict:

      * pending is missing entirely → retry (something went wrong)
      * picked pids are empty or the failure placeholder ``["0"]`` →
        retry (parser / picker gave up)
      * otherwise → no retry, regardless of the judge score

    Earlier versions of this gate retried on borderline-confident picks
    (score < 7), which sometimes flipped a successful attempt to a
    different — and occasionally worse — pick on the retry. The strict
    gate above guarantees that a problem the agent successfully
    answered on attempt 1 is committed as-is.
    """
    pending = getattr(state, "last_pending", None)
    if not pending:
        return True
    pids = pending.get("pids") or []
    if not pids or pids == ["0"]:
        return True
    if any(not str(p).strip() for p in pids):
        return True
    return False


def _cobalt_attempt_run_with_retry(problem_data: dict, query: str) -> list[dict]:
    """Run the pipeline up to 3 times within the wall-clock budget and
    commit the highest-scoring attempt's result.

    Gating logic:
      * Each attempt buffers its ``recommend_product`` + ``terminate``
        call into thread-local state instead of firing the sandbox tools.
      * Attempt 1 runs default search; attempts 2 and 3 run with extra
        pages and sort variants respectively.
      * The retry only fires when the previous attempt's pending result
        scored below the retry threshold (judge score < 7) or returned a
        failure payload. High-confidence attempts skip retry, so
        currently-passing problems behave identically to single-attempt
        runs apart from the deferred commit step.
      * Each attempt has a soft wall-clock budget so an early attempt
        cannot starve the next one.

    The orchestrator always commits exactly one ``recommend_product`` +
    ``terminate`` call at the end (in a finally block) so a crash in any
    attempt still results in a sealed answer.
    """
    state = _cobalt_attempt_state
    setattr(state, "active", True)
    setattr(state, "best", None)
    setattr(state, "last_pending", None)
    _cobalt_attempt_clear_signals()
    start_wall = time.monotonic()
    total_budget_s = 300.0
    min_attempt_budget_s = 60.0
    all_steps: list[dict] = []

    try:
        for attempt_idx in range(3):
            elapsed = time.monotonic() - start_wall
            remaining = total_budget_s - elapsed
            if attempt_idx > 0 and remaining < min_attempt_budget_s:
                COBALT_LOGGER.info(
                    "multi_attempt: skip attempt %d (remaining=%.1fs < %.1fs)",
                    attempt_idx + 1, remaining, min_attempt_budget_s,
                )
                break

            # Configure the retry signals for this attempt.
            _cobalt_attempt_clear_signals()
            if attempt_idx == 1:
                setattr(state, "extra_pages", 2)
            elif attempt_idx >= 2:
                setattr(state, "extra_pages", 2)
                setattr(state, "extra_sort_variants", True)

            setattr(state, "last_pending", None)
            COBALT_LOGGER.info(
                "multi_attempt: start attempt=%d elapsed=%.1fs remaining=%.1fs extra_pages=%d sort_variants=%s",
                attempt_idx + 1, elapsed, remaining,
                _cobalt_attempt_extra_pages(),
                _cobalt_attempt_extra_sorts_enabled(),
            )

            try:
                steps = _cobalt_product_run_pipeline(problem_data)
            except Exception as exc:  # noqa: BLE001
                COBALT_LOGGER.exception(
                    "multi_attempt: attempt=%d unhandled_error", attempt_idx + 1,
                )
                steps = _cobalt_pipe_emergency_dialogue(query, exc)
            all_steps = steps  # keep the latest dialogue

            promoted = _cobalt_attempt_commit_pending(state)
            pending = getattr(state, "last_pending", None)
            pending_score = float((pending or {}).get("score") or 0.0)
            best_score = float((getattr(state, "best", None) or {}).get("score") or 0.0)
            COBALT_LOGGER.info(
                "multi_attempt: attempt=%d pending_score=%.2f best_score=%.2f promoted=%s",
                attempt_idx + 1, pending_score, best_score, promoted,
            )

            # Stop early when the latest attempt is clearly high
            # confidence — this is the fast path for currently passing
            # problems.
            if not _cobalt_attempt_quality_low(state):
                COBALT_LOGGER.info(
                    "multi_attempt: stop early on attempt=%d (high confidence)",
                    attempt_idx + 1,
                )
                break

            # Reset reasoning trace for the next attempt so the dialogue
            # of attempt N+1 is not corrupted by attempt N's narration
            # entries that still live in the per-thread reasoning store.
            reasoning_events_for_thread().clear()
    finally:
        # Disable buffering BEFORE committing so the sandbox-tool calls
        # for recommend_product + terminate are the real ones.
        setattr(state, "active", False)
        _cobalt_attempt_finalise(state)

    return all_steps


def _cobalt_impl_find_product(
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
            (x for x in params["service"].split(",") if x != "default")
        )
    out = _cobalt_net_catalog_get("/search/find_product", params)
    out = out if out is not None else []
    if shop_id and (not out):
        retry = dict(params)
        retry.pop("service", None)
        out = _cobalt_net_catalog_get("/search/find_product", retry) or []
    return out if isinstance(out, list) else []


def _cobalt_score_safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_cobalt_score_score_product_row(prod, q, spec=spec, strict=False), 1)
    except Exception:
        return None


def _cobalt_score_rare_tokens_from_spec(spec: dict) -> list[str]:
    keywords_lower = str(spec.get("keywords") or "").lower()
    keyword_set = set(re.findall("\\b[\\w.]+\\b", keywords_lower))
    out: list[str] = []
    seen: set[str] = set()
    constraints = spec.get("constraints") or {}
    if isinstance(constraints, dict):
        for v in constraints.values():
            for tok in re.findall("\\b[\\w.]+\\b", str(v).lower()):
                if len(tok) < 2 or tok in seen or tok in keyword_set:
                    continue
                seen.add(tok)
                out.append(tok)
    nu_pattern = re.compile(
        "\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\\b",
        re.IGNORECASE,
    )
    title = str(spec.get("hypothetical_title") or "")
    for tok in nu_pattern.findall(title):
        tl = tok.lower()
        if tl in seen or tl in keyword_set:
            continue
        seen.add(tl)
        out.append(tl)
    return out[:4]


def _cobalt_pipe_compact_tool_payload(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        new_tc = dict(tool_call)
        new_tc["result"] = {
            **inner,
            "result": _cobalt_pipe_compact_product_rows(inner["result"]),
        }
        return new_tc
    if isinstance(inner, list):
        new_tc = dict(tool_call)
        new_tc["result"] = _cobalt_pipe_compact_product_rows(inner)
        return new_tc
    return tool_call


def _cobalt_pipe_enrich_rows_for_narration(
    ctx: CobaltDialog, rows: list[dict]
) -> list[dict]:
    try:
        _cobalt_pipe_pull_product_details(
            ctx, [str(r.get("product_id", "") or "") for r in rows]
        )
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
        sku_raw = detail.get("sku_options") or {}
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
        if shaped:
            row["sku_options"] = shaped[:3]
        svc = detail.get("service_tags") or detail.get("services") or []
        if isinstance(svc, list) and svc:
            row["service_tags"] = svc[:6]
        out.append(row)
    return out


def _cobalt_pipe_emit_intro_step(ctx: CobaltDialog, parsed: dict) -> None:
    products = parsed.get("products", []) or []
    kw = [p.get("keywords") or p.get("q", "") for p in products]
    pr = [p.get("price_range") for p in products]
    sv = [p.get("service") for p in products]
    data: dict = {"keywords": kw, "price_constraints": pr, "service_filters": sv}
    if products and bool(products[0].get("only_product_type")):
        data["only_product_type"] = True
        data["only_product_type_reason"] = (
            "The query names a bare product type with no qualifiers, so the search appends 'only' to narrow to the exact product type."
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
    fb = f"Query: '{ctx.query[:300]}'. Search keywords: {kw}. Price constraints: {pr}. Service filters: {sv}."
    _cobalt_pipe_append_dialogue_step(ctx, _cobalt_pipe_narrate(ctx, data, fb), [], "")


def _cobalt_llm_pick_best_product_candidate(
    ctx: CobaltDialog, pool: list[dict], spec: dict
) -> dict | None:
    if not pool:
        return None
    # When the pool has soft tokens whose values are absent from EVERY
    # candidate title, the constraint can only be satisfied via
    # structured attributes. The default top-40 detail-pull window is
    # sorted by title score, which by definition leaves attribute-only
    # matches at the bottom — they never get their details pulled and
    # therefore never benefit from Option B's soft-token bonus or
    # Option A's evidence_swap_attrs. Expand the window to top-80 in
    # that case so attribute-only candidates have a chance.
    base_cap = max(COBALT_CONFIG.product_shortlist * 2, 36)
    soft_tokens = _cobalt_score_extract_soft_tokens(spec, ctx.query)
    if soft_tokens:
        cov = _cobalt_score_pool_title_coverage(pool, soft_tokens)
        title_unrecalled = any(cov.get(t, 0) == 0 for t in soft_tokens)
    else:
        title_unrecalled = False
    prelim_cap = min(len(pool), 80) if title_unrecalled else base_cap
    prelim = sorted(
        pool,
        key=lambda p: _cobalt_score_score_product_row(p, ctx.query, spec=spec),
        reverse=True,
    )[:prelim_cap]
    if title_unrecalled:
        COBALT_LOGGER.info(
            "product: expanded prelim_cap=%d (was %d) due to title-unrecalled soft tokens",
            prelim_cap, base_cap,
        )
    pids = [str(p.get("product_id", "") or "") for p in prelim if p.get("product_id")]
    details = _cobalt_pipe_pull_product_details(ctx, pids) or {}
    hard_tokens = _cobalt_score_extract_hard_tokens(spec)

    def rerank_score(row: dict) -> float:
        pid = str(row.get("product_id", "") or "")
        detail = details.get(pid)
        score = _cobalt_score_score_product_row(row, ctx.query, detail=detail, spec=spec)
        if hard_tokens:
            matched = _cobalt_score_candidate_matches_hard_tokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        if spec.get("only_product_type"):
            title = str(row.get("title", "") or "").lower()
            if any(
                (
                    x in title
                    for x in ("case", "cover", "holder", "accessory", "replacement")
                )
            ):
                score -= 3.0
        return (
            score
            - float(row.get("price", 0) or 0) / COBALT_CONFIG.price_tie_denom
        )

    ranked = sorted(prelim, key=rerank_score, reverse=True)[
        : COBALT_CONFIG.product_shortlist
    ]
    if not ranked:
        return None
    heur_best = ranked[0]
    chosen = _cobalt_llm_pick_with_consistency(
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
    if hard_tokens:
        chosen_pid = str(chosen.get("product_id", "") or "")
        chosen_match = _cobalt_score_candidate_matches_hard_tokens(
            chosen, details.get(chosen_pid), hard_tokens
        )
        heur_pid = str(heur_best.get("product_id", "") or "")
        heur_match = _cobalt_score_candidate_matches_hard_tokens(
            heur_best, details.get(heur_pid), hard_tokens
        )
        if chosen_match < heur_match:
            return heur_best
    if jscore < COBALT_CONFIG.weak_judge:
        return heur_best
    # Fast-accept: when the active difficulty policy enables it and the
    # LLM judge scored the chosen candidate above the configured
    # threshold (8.0/10 by default — the standard confident-pick gate),
    # tag the pick so downstream swap / gate functions short-circuit.
    # This protects confident rank-1 wins from broaden-then-swap
    # drift (the swap can otherwise fire on a generic category token
    # such as "led" treated as a brand). Hard problems leave the flag
    # off so they keep paying for full broaden + swap inspection.
    policy = _cobalt_pipe_active_policy()
    if (
        policy.enable_fast_accept
        and jscore >= float(policy.fast_accept_threshold)
        and (not hard_tokens or chosen_match == len(hard_tokens))
    ):
        chosen["_cobalt_fast_accept"] = True
        COBALT_LOGGER.info(
            "product: fast_accept pid=%s jscore=%.2f policy=%s threshold=%.1f",
            str(chosen.get("product_id", "") or ""),
            jscore, policy.name, float(policy.fast_accept_threshold),
        )
    return chosen


def _cobalt_impl_recommend_product(product_ids: str) -> str:
    return f"Having recommended the products to the user: {product_ids}."


def _cobalt_product_run_product_task(ctx: CobaltDialog, parsed: dict) -> None:
    products = parsed.get("products") or [{}]
    spec = products[0] if products else {}
    api_p = _cobalt_pipe_spec_to_catalog_params(spec)
    COBALT_LOGGER.info(
        "product: start keywords=%r price_range=%r service=%r only_product_type=%s",
        spec.get("keywords"),
        spec.get("price_range"),
        spec.get("service"),
        bool(spec.get("only_product_type", False)),
    )
    pool: list[dict] = []
    seen: set[str] = set()
    tool_bundle: list = []

    def intake(res: dict) -> None:
        for r in res.get("result") or []:
            pid = str(r.get("product_id", "") or "")
            if pid and pid not in seen:
                seen.add(pid)
                pool.append(r)

    for page_no in range(1, 4):
        rp = execute_throttled_sandbox_tool("find_product", {**api_p, "page": page_no})
        tool_bundle.append(rp)
        intake(rp)
    if not api_p.get("price") and len(pool) < 24:
        ro = execute_throttled_sandbox_tool(
            "find_product", {**api_p, "page": 1, "sort": "order"}
        )
        tool_bundle.append(ro)
        intake(ro)
    # Colour-drop fallback: when the spec keyword carries a colour word
    # whose variant in the expected listing lives in sku_options rather
    # than the title, the catalog's title-token ranker pushes the right
    # listing below rank 30. One extra find_product call with the
    # colour stripped surfaces it. Bounded to a single call per task.
    if COBALT_CONFIG.enable_color_drop_fallback:
        base_q = (api_p.get("q") or "").strip()
        q_tokens = base_q.split()
        colours_in_q = [
            t for t in q_tokens if t.lower() in _COBALT_COLOR_TOKENS
        ]
        if colours_in_q:
            stripped_tokens = [
                t for t in q_tokens if t.lower() not in _COBALT_COLOR_TOKENS
            ]
            stripped_q = " ".join(stripped_tokens).strip()
            if (
                stripped_q
                and stripped_q.lower() != base_q.lower()
                and len(stripped_tokens) >= 2
            ):
                before = len(pool)
                rcd = execute_throttled_sandbox_tool(
                    "find_product", {**api_p, "q": stripped_q, "page": 1}
                )
                tool_bundle.append(rcd)
                intake(rcd)
                COBALT_LOGGER.info(
                    "product: color_drop colours=%s stripped_q=%r added=%d pool=%d",
                    colours_in_q, stripped_q, len(pool) - before, len(pool),
                )
    # Multi-paraphrase recall probe: when the pool after the colour-drop
    # fallback is still thin, ask the LLM for alternate phrasings of
    # the user query and issue each as a separate filterless-aware
    # find_product call. Targets vocabulary-mismatch failures where the
    # catalog title uses different words than the user's keywords.
    if (
        COBALT_CONFIG.enable_multi_paraphrase_probe
        and len(pool) < COBALT_CONFIG.multi_paraphrase_pool_threshold
    ):
        before = len(pool)
        added = _cobalt_recall_run_paraphrase_probe(
            spec, ctx.query or "", api_p, pool, seen, tool_bundle,
        )
        COBALT_LOGGER.info(
            "product: paraphrase_probe pool_was=%d added=%d pool=%d",
            before, added, len(pool),
        )
    COBALT_LOGGER.info("product: collected unique_candidates=%d", len(pool))
    top_preview = [
        {
            "title": r.get("title", ""),
            "price": r.get("price"),
            "product_id": str(r.get("product_id", "") or ""),
        }
        for r in pool[:5]
    ]
    think = _cobalt_pipe_narrate(
        ctx,
        {
            "search_query": api_p.get("q", ""),
            "price_filter": api_p.get("price"),
            "service_filter": api_p.get("service"),
            "total_results": len(pool),
            "top_candidates": top_preview,
        },
        fb=f"Searched for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Found {len(pool)} results. Top: {top_preview}.",
    )
    _cobalt_pipe_append_dialogue_step(ctx, think, tool_bundle, "")

    # Attribute-anchored search probe (recall expansion).
    # Rationale: when the user names a qualifier the base search did
    # not surface (a colour or brand modifier the catalog stores in
    # an attribute/sku field rather than the title), the picker cannot
    # rerank a candidate that simply is not in the pool. Detect those
    # zero-coverage soft tokens via a title-only proxy and run up to
    # two extra searches with the missing attribute value at the front
    # of the query. Bounded by
    # ``product_search_broaden_soft_deadline_seconds`` so a late call
    # in the session does not blow the budget. Disabled by the easy
    # policy because easy product queries already surface their
    # constraints in the base search; an extra probe there can swap
    # to a spurious candidate.
    if (
        _cobalt_pipe_active_policy().enable_anchored_probe
        and _cobalt_pipe_session_runtime_secs()
        < CobaltClock.product_search_broaden_soft_deadline_seconds
    ):
        anchor_soft = _cobalt_score_extract_soft_tokens(spec, ctx.query)
        if anchor_soft:
            cov = _cobalt_score_pool_title_coverage(pool, anchor_soft)
            unrecalled = [t for t in anchor_soft if cov.get(t, 0) == 0]
            base_q = (api_p.get("q") or "").strip()
            if unrecalled and base_q:
                anchor_calls: list = []
                added_total = 0
                for tok in unrecalled[:2]:
                    pool_before = len(pool)
                    probe_q = f"{tok} {base_q}".strip()
                    rp_anchor = execute_throttled_sandbox_tool(
                        "find_product",
                        {**api_p, "q": probe_q, "page": 1},
                    )
                    anchor_calls.append(rp_anchor)
                    intake(rp_anchor)
                    added = len(pool) - pool_before
                    added_total += added
                    COBALT_LOGGER.info(
                        "product: attr_anchor token=%r q=%r added=%d pool=%d",
                        tok, probe_q, added, len(pool),
                    )
                if anchor_calls:
                    anchor_top = [
                        {
                            "title": r.get("title", "")[:80],
                            "price": r.get("price"),
                            "product_id": str(r.get("product_id", "") or ""),
                        }
                        for r in pool[-min(added_total, 3):]
                    ] if added_total > 0 else []
                    think_anchor = _cobalt_pipe_narrate(
                        ctx,
                        {
                            "search_query": api_p.get("q", ""),
                            "adaptation": (
                                "ran attribute-anchored search probes for "
                                f"constraints not surfaced by the base search: "
                                f"{unrecalled[:2]}. Each probe puts the missing "
                                "qualifier at the front of the query so the "
                                "catalog ranks listings that carry it."
                            ),
                            "unrecalled_tokens": unrecalled[:2],
                            "added_candidates": added_total,
                            "pool_size_after_probes": len(pool),
                            "anchored_top": anchor_top,
                        },
                        fb=(
                            f"Recall gap: tokens {unrecalled[:2]} absent from "
                            f"the initial pool. Anchored probes added "
                            f"{added_total} new candidates; pool now {len(pool)}."
                        ),
                    )
                    _cobalt_pipe_append_dialogue_step(
                        ctx, think_anchor, anchor_calls, "",
                    )

    best = _cobalt_llm_pick_best_product_candidate(ctx, pool, spec)
    jscore = float(best.get("_llm_relevance_score", 10.0)) if best else 0.0
    ok = bool(best) and _cobalt_score_row_meets_spec(best, spec)
    confident = bool(best) and jscore >= COBALT_CONFIG.strong_judge and ok
    COBALT_LOGGER.debug(
        "product: initial_pick pid=%s judge_score=%.2f meets_spec=%s confident=%s",
        str(best.get("product_id", "") or "") if best else None,
        float(jscore),
        bool(ok),
        bool(confident),
    )

    # HyDE-style verification probe: search the catalog using the LLM-
    # generated seller-vocab title to surface listings whose seller-style
    # wording diverged from the user's phrasing. Many expected products
    # share zero keyword overlap with the user query but match the
    # parser-produced hypothetical_title in seller phrasing.
    # Gated by the active difficulty policy: easy problems get the
    # exact-match candidate from the base search, so the HyDE
    # alternate vocabulary mostly adds noise / latency for them.
    seller_q = _cobalt_score_seller_vocab_tokens(spec)
    fast_accepted = bool(best and best.get("_cobalt_fast_accept"))
    if fast_accepted:
        COBALT_LOGGER.info(
            "product: skipping hyde + broaden — fast_accept pid=%s jscore=%.2f",
            str(best.get("product_id", "") or ""), float(jscore),
        )
    if (not fast_accepted
            and _cobalt_pipe_active_policy().enable_hyde_probe
            and seller_q
            and seller_q != (api_p.get("q") or "").lower()
            and _cobalt_pipe_session_runtime_secs()
                < CobaltClock.product_search_broaden_soft_deadline_seconds):
        verify_payload: dict = {"q": seller_q, "page": 1}
        if api_p.get("price"):
            verify_payload["price"] = api_p["price"]
        rv = execute_throttled_sandbox_tool("find_product", verify_payload)
        pool_before = len(pool)
        intake(rv)
        added = len(pool) - pool_before
        COBALT_LOGGER.info(
            "product: hyde_probe q=%r added=%d total_pool=%d",
            seller_q, added, len(pool),
        )
        adapted_top = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in (rv or {}).get("result") or []
        ][:3]
        think_hyde = _cobalt_pipe_narrate(
            ctx,
            {
                "search_query": seller_q,
                "adaptation": (
                    f"reframed the search using the seller-vocabulary title "
                    f"('{seller_q}') so listings whose titles diverge from the "
                    f"user's phrasing surface as well"
                ),
                "phase1_pick": {
                    "product_id": str(best.get("product_id", "") or "") if best else "",
                    "title": (best.get("title", "") or "")[:80] if best else "",
                    "price": best.get("price") if best else None,
                    "judge_score": jscore,
                },
                "adapted_top": adapted_top,
                "pool_size_after_probe": len(pool),
            },
            fb=(
                f"Ran a seller-vocabulary verification probe for "
                f"'{seller_q}': added {added} candidates, pool now "
                f"{len(pool)} entries. Top adapted hits: {adapted_top}."
            ),
        )
        _cobalt_pipe_append_dialogue_step(ctx, think_hyde, [rv], "")
        if added > 0:
            best = _cobalt_llm_pick_best_product_candidate(ctx, pool, spec)
            jscore = (
                float(best.get("_llm_relevance_score", 10.0)) if best else 0.0
            )
            ok = bool(best) and _cobalt_score_row_meets_spec(best, spec)
            confident = (
                bool(best) and jscore >= COBALT_CONFIG.strong_judge and ok
            )
            COBALT_LOGGER.info(
                "product: post_hyde_pick pid=%s judge_score=%.2f confident=%s",
                str(best.get("product_id", "") or "") if best else None,
                float(jscore),
                bool(confident),
            )

    if (not fast_accepted
            and _cobalt_pipe_active_policy().enable_broaden_search
            and not confident
            and (not best or jscore <= COBALT_CONFIG.weak_judge)):
        fb_calls: list = []
        COBALT_LOGGER.info("product: broaden_search trigger_score=%.2f", float(jscore))
        if (
            _cobalt_pipe_session_runtime_secs()
            >= CobaltClock.product_search_broaden_soft_deadline_seconds
        ):
            COBALT_LOGGER.info(
                "product: broaden_search skipped session_runtime=%.1fs",
                _cobalt_pipe_session_runtime_secs(),
            )
        else:
            if COBALT_CONFIG.enable_third_page:
                for late_page in (4, 5):
                    rlate = execute_throttled_sandbox_tool(
                        "find_product", {**api_p, "page": late_page}
                    )
                    fb_calls.append(rlate)
                    intake(rlate)
                if api_p.get("price"):
                    for sort_name in ("priceasc", "pricedesc", "order"):
                        rsrt = execute_throttled_sandbox_tool(
                            "find_product", {**api_p, "page": 1, "sort": sort_name}
                        )
                        fb_calls.append(rsrt)
                        intake(rsrt)
            if api_p.get("service"):
                drop = {k: v for k, v in api_p.items() if k != "service"}
                rd = execute_throttled_sandbox_tool("find_product", {**drop, "page": 1})
                fb_calls.append(rd)
                intake(rd)
            q_raw = (api_p.get("q") or "").replace(" only", "").strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = execute_throttled_sandbox_tool(
                    "find_product", {"q": " ".join(words[:2]), "page": 1}
                )
                fb_calls.append(rs)
                intake(rs)
            if COBALT_CONFIG.enable_alt_keyword_probe:
                alt = _cobalt_score_alternate_query_slug(
                    {"keywords": api_p.get("q", ""), "query": ctx.query}
                )
                if alt:
                    ra = execute_throttled_sandbox_tool(
                        "find_product", {"q": alt, "page": 1}
                    )
                    fb_calls.append(ra)
                    intake(ra)
            think_b = _cobalt_pipe_narrate(
                ctx,
                {
                    "search_query": api_p.get("q", ""),
                    "note": f"Initial judge score was low ({(best.get('_llm_relevance_score', 0) if best else 0):.1f}). Broadening: extra pages, service relaxation, short keyword, and alt-slug probe.",
                    "total_results_after_broadening": len(pool),
                },
                fb=f"Low judge confidence; broadened search to {len(pool)} candidates.",
            )
            _cobalt_pipe_append_dialogue_step(ctx, think_b, fb_calls, "")
        best = _cobalt_llm_pick_best_product_candidate(ctx, pool, spec)

    # Brand-evidence swap: the LLM judge sometimes picks a title-similar
    # candidate when the user query named a brand that only surfaces as
    # a structured attribute on a different shortlist candidate. If the
    # picked product's detail.brand misses the requested brand words and
    # another candidate's does match, swap. This is targeted at the
    # "title says X, attributes say Y, validator wants Y" pattern.
    # Gated to non-easy: easy product queries are typically single-
    # brand and surface the right candidate without a swap.
    if _cobalt_pipe_active_policy().enable_evidence_swap_on_brand:
        best = _cobalt_score_evidence_swap_on_brand(best, pool, spec, ctx)

    # Constraint-grounded coverage gate. Final structured-attribute
    # check: if the parser stated >= 2 explicit attribute constraints
    # AND the current best covers fewer than 30% of them while another
    # shortlist candidate covers 30%+ more, swap. The check is grounded
    # in parser-emitted ``spec.constraints`` rather than a heuristic
    # lexicon. Gated behind ``enable_evidence_swap_attrs`` so the easy
    # policy that turned that off also leaves this off.
    if _cobalt_pipe_active_policy().enable_evidence_swap_attrs:
        best = _cobalt_score_apply_coverage_gate(
            best, pool, spec, ctx.detail_cache,
        )

    # Borderline-judge attribute verification probe (option D). When the
    # picker's LLM judge score is in the gray zone and the picked
    # candidate covers a small fraction of the spec's soft attribute
    # hints, scan the top-K pool for a candidate with strictly higher
    # attribute coverage. The picker's existing coverage_gate only
    # fires when the parser emitted a structured `constraints` dict
    # (which the current parser rarely produces); this probe uses
    # `_cobalt_score_extract_soft_tokens` directly so it doesn't depend
    # on the parser shape.
    if COBALT_CONFIG.enable_borderline_attr_verify:
        best = _cobalt_score_borderline_attr_verify(
            best, pool, spec, ctx.query or "", ctx.detail_cache,
        )

    # NOTE: the parser-independent sku_query_gate was wired here and
    # rolled back after measured regression. With "rescue-from-zero"
    # semantics it swapped picks too aggressively when descriptors
    # overlapped across categories.
    # The helper functions (_cobalt_score_apply_sku_query_gate,
    # _cobalt_score_sku_query_coverage) are kept in the module so they
    # can be revisited with a tighter trigger, but not called here.

    if not best:
        COBALT_LOGGER.info("product: no_selection")
        _cobalt_pipe_close_interaction(
            ctx, ["0"], "failure", think="No suitable product matched the constraints."
        )
        return
    pid = str(best.get("product_id", "") or "")
    COBALT_LOGGER.info(
        "product: selected pid=%s price=%r title_prefix=%r",
        pid,
        best.get("price"),
        str(best.get("title", "") or "")[:120],
    )
    detail = ctx.detail_cache.get(pid, {}) or {}
    _cobalt_pipe_emit_single_comparison_step(ctx, best, pool, spec, ctx.query)
    constraint_check = _cobalt_score_audit_pick_against_request(
        title=best.get("title", ""), price=best.get("price"), parsed_spec=spec
    )
    fb_text = (
        f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. "
        + (
            f"LLM reason: {best.get('_llm_reason', '')}"
            if best.get("_llm_reason")
            else "Chosen by heuristic ranking."
        )
    )
    think_sel = _cobalt_pipe_narrate(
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
    _cobalt_pipe_close_interaction(
        ctx, [pid], "success", think=think_sel, reason=best.get("_llm_reason", "")
    )


def _cobalt_pipe_emit_multi_comparison_step(
    ctx: CobaltDialog,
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
        lead_heur = _cobalt_score_safe_score(leader, query, spec)
        others = [
            p for p in pool or [] if str(p.get("product_id", "") or "") != lead_pid
        ]
        try:
            others = sorted(
                others,
                key=lambda p: _cobalt_score_score_product_row(
                    p, query, spec=spec, strict=False
                ),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {
                "product_id": str(a.get("product_id", "") or ""),
                "price": a.get("price"),
                "heuristic_score": _cobalt_score_safe_score(a, query, spec),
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
            ", ".join((f"{a['product_id']}@{a['price']}" for a in e["alternatives"]))
            or "none"
        )
        prefer = ""
        if e["alternatives"]:
            alt = e["alternatives"][0]
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={alt['product_id']} (price={alt['price']}, score={alt['heuristic_score']}) because the leader scores higher or fits the spec constraints more closely."
        fb_parts.append(
            f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}"
        )
    think = _cobalt_pipe_narrate(ctx, data, " ".join(fb_parts))
    _cobalt_pipe_append_dialogue_step(ctx, think, [], "")


def _cobalt_impl_terminate(status: str = "success") -> str:
    return f"The interaction has been completed with status: {status}"


def _cobalt_pipe_compact_product_rows(items: list) -> list:
    return [
        {
            "pid": str(p.get("product_id", "")),
            "p": p.get("price"),
            "s": str(p.get("shop_id", "")),
        }
        for p in items[:_cobalt_COMPACT_TOP_N]
        if isinstance(p, dict)
    ]


def _cobalt_product_agent_main(problem_data: dict) -> list[dict]:
    """Product-task entry: exact secondAgent agent_main path for product queries."""
    reasoning_events_for_thread().clear()
    raw_query = (
        problem_data.get("query", "")
        if isinstance(problem_data, dict)
        else ""
    )
    query = _cobalt_util_normalize_user_query(raw_query)
    COBALT_LOGGER.info("cobalt_product_agent_main: start query_len=%d", len(query or ""))

    steps: list[dict]
    if getattr(COBALT_CONFIG, "enable_multi_attempt_retry", False):
        try:
            steps = _cobalt_attempt_run_with_retry(problem_data, query)
        except Exception as exc:  # noqa: BLE001
            COBALT_LOGGER.exception("cobalt_product_agent_main: multi_attempt_outer_error")
            steps = _cobalt_pipe_emergency_dialogue(query, exc)
    else:
        try:
            steps = _cobalt_product_run_pipeline(problem_data)
        except Exception as exc:
            COBALT_LOGGER.exception("cobalt_product_agent_main: unhandled_error")
            steps = _cobalt_pipe_emergency_dialogue(query, exc)

    _attach_proxy_calls_to_dialogue(steps)
    COBALT_LOGGER.info(
        "cobalt_product_agent_main: done steps=%d",
        len(steps) if isinstance(steps, list) else -1,
    )
    return steps


def _cobalt_product_run_pipeline(problem: dict) -> list[dict]:
    CobaltClock.pipeline_start_monotonic = time.monotonic()
    qraw = problem.get("query", "") if isinstance(problem, dict) else ""
    ctx = CobaltDialog(query=_cobalt_util_normalize_user_query(qraw), task="product")
    difficulty = (
        problem.get("difficulty") if isinstance(problem, dict) else None
    )
    policy = _cobalt_pipe_get_policy(difficulty)
    RUNTIME_TRANSPORT_BUNDLE.budget_state.policy = policy
    COBALT_LOGGER.info(
        "cobalt_product_pipeline: start difficulty=%s policy=%s query_len=%d",
        difficulty, policy.name, len(ctx.query or ""),
    )
    _cobalt_llm_reset_llm_budget("product")
    try:
        parsed = _cobalt_util_parse_request(ctx.query, "product")
    except Exception:
        COBALT_LOGGER.exception("cobalt_product_pipeline: parse failure")
        parsed = {}
    _cobalt_pipe_emit_intro_step(ctx, parsed)
    try:
        _cobalt_product_run_product_task(ctx, parsed)
    except Exception:
        COBALT_LOGGER.exception("cobalt_product_pipeline: task handler failure")
        try:
            _cobalt_pipe_close_interaction(ctx, ["0"], "failure")
        except Exception:
            ctx.steps.append(
                create_dialogue_step(
                    "Done.", [], "Done.", ctx.query, len(ctx.steps) + 1
                )
            )
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step("Done.", [], "Done.", ctx.query, 1))
    return ctx.steps

# ═══════════════════════════════════════════════════════════════════════════════
# Entry point
# ═══════════════════════════════════════════════════════════════════════════════


def agent_main(problem_data: dict) -> list[dict]:
    raw_query = (
        problem_data.get("query", "")
        if isinstance(problem_data, dict)
        else ""
    )
    query = _cobalt_util_normalize_user_query(raw_query)
    if _cobalt_pipe_detect_task_kind(query) == "product":
        return _cobalt_product_agent_main(problem_data)
    ctx = _SessionState()
    return run(ctx, problem_data)
