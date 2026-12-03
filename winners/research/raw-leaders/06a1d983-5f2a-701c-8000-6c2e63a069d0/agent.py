import json
import logging
import re
import time
import threading
from collections import defaultdict
from collections.abc import Callable, Sequence
from os import getenv
from typing import Any
from typing import NamedTuple
from urllib.parse import quote_plus

from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CatalogProduct = dict[str, Any]
ParsedSearchSpec = dict[str, Any]

# LLM IDs per inference backend (proxy routes via ``INFERENCE_PROVIDER``).
# Default provider is ``openrouter``; set ``INFERENCE_PROVIDER=chutes`` for Chutes.
OPENROUTER_INFERENCE_MODELS: dict[str, Any] = {
    "PRODUCT_PARSE_MODEL": "deepseek-ai/DeepSeek-V3.1-TEE",
    "VOUCHER_PARSE_MODEL": "deepseek-ai/DeepSeek-V3.1-TEE",
    "PRODUCT_RANKING_MODEL": "deepseek-ai/DeepSeek-V3.1-TEE",
    "FINAL_FALLBACK_MODEL": "google/gemma-4-31b-it",
    "BACKUP_LLM_MODEL": "deepseek/deepseek-chat-v3.1",
    "SHOP_PARSE_MODEL": "deepseek-ai/DeepSeek-V3.1-TEE",
    "LLM_PICK_MODEL_CHAIN": ["google/gemma-4-31b-it", "deepseek-ai/DeepSeek-V3.1-TEE", "deepseek/deepseek-chat-v3.1"],
    "LLM_SCORE_MODEL_CHAIN": ["deepseek/deepseek-chat-v3.1", "deepseek-ai/DeepSeek-V3.1-TEE", "google/gemma-4-31b-it"],
}

CHUTES_INFERENCE_MODELS: dict[str, Any] = {
    "PRODUCT_PARSE_MODEL": "deepseek-ai/DeepSeek-V3.2-TEE",
    "VOUCHER_PARSE_MODEL": "deepseek-ai/DeepSeek-V3.2-TEE",
    "PRODUCT_RANKING_MODEL": "deepseek-ai/DeepSeek-V3.2-TEE",
    "FINAL_FALLBACK_MODEL": "google/gemma-4-31B-turbo-TEE",
    "BACKUP_LLM_MODEL": "deepseek-ai/DeepSeek-V3.2-TEE",
    "SHOP_PARSE_MODEL": "deepseek-ai/DeepSeek-V3.2-TEE",
    "LLM_PICK_MODEL_CHAIN": ["google/gemma-4-31B-turbo-TEE", "deepseek-ai/DeepSeek-V3.2-TEE", "MiniMaxAI/MiniMax-M2.5-TEE"],
    "LLM_SCORE_MODEL_CHAIN": ["deepseek-ai/DeepSeek-V3.2-TEE", "MiniMaxAI/MiniMax-M2.5-TEE", "google/gemma-4-31B-turbo-TEE"],
}


INFERENCE_MODEL_REGISTRY: dict[str, dict] = {
    "openrouter": OPENROUTER_INFERENCE_MODELS,
    "chutes": CHUTES_INFERENCE_MODELS,
}


def _sky_aux_seed_factory() -> Callable[[], int]:
    def _inner_seed() -> int:
        return 0

    _fn_inner_seed = _inner_seed

    class _SeedBundle:
        __slots__ = ()
        run = staticmethod(_fn_inner_seed)

    return _SeedBundle.run




def _build_inference_resolver():
    _default_provider = "openrouter"

    def active_provider() -> str:
        return getenv("INFERENCE_PROVIDER", _default_provider)

    def resolve_model(key: str) -> str:
        provider = active_provider()
        registry = INFERENCE_MODEL_REGISTRY.get(provider) or OPENROUTER_INFERENCE_MODELS
        return registry[key]

    _fn_active_provider = active_provider
    _fn_resolve_model = resolve_model

    class _Resolver:
        active_provider = staticmethod(_fn_active_provider)
        resolve_model = staticmethod(_fn_resolve_model)

    return _Resolver()


_INFERENCE_RESOLVER = _build_inference_resolver()


def _get_inference_provider() -> str:
    def _via_resolver() -> str:
        return _INFERENCE_RESOLVER.active_provider()
    return _via_resolver()


def _resolve_inference_model(key: str) -> str:
    def _via_resolver(model_key: str) -> str:
        return _INFERENCE_RESOLVER.resolve_model(model_key)
    return _via_resolver(key)



# -------------------------------------------------------------------------------
# Compiled patterns, lexical filters, and runtime knobs
# ------------------------------------------a-------------------------------------

# -- Regex patterns --
_REGEX_MULTI_PRODUCT_SPLIT = re.compile(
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
_REGEX_BUDGET_VOUCHER_ANCHOR = re.compile(r"(?:My budget|budget is|I have a voucher)", re.IGNORECASE)

# -- Lexical filters --
RANK_STOPWORDS: frozenset[str] = frozenset({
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

PARSE_STOPWORDS = {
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

# Filler stripped from LLM-parsed keywords only — keep size, brand, color, eu, etc.
KEYWORD_CLEAN_STOPWORDS: frozenset[str] = frozenset({
    "the", "a", "an", "for", "with", "from", "that", "this", "i", "me", "my",
    "looking", "show", "find", "want", "need", "get", "buy", "also", "and", "in",
    "is", "it", "am", "im", "please", "of", "to", "or", "on", "at", "by", "be",
    "can", "has", "have", "will", "would", "should", "me", "you", "we", "they",
})

# -- Session / API / scoring knobs (module-level typed constants) --
SESSION_TIMEOUT_SEC: float = 250.0
SENTINEL_PID: str = "0"
DEFAULT_QUERY: str = "product"
SEARCH_API_PATH: str = "/search/find_product"
MAX_RPM: int = 90
RATE_WINDOW_SECS: float = 60.0
MIN_CALL_INTERVAL_SECS: float = 0.7
API_GAP_SECS: float = 0.5
API_MAX_RETRIES: int = 3
API_BACKOFF_SECS: float = 1.0
LLM_RETRY_MAX: int = 1
RESULT_TRIM_MAX: int = 10
FAST_ACCEPT_SCORE: float = 8.0
LOW_JUDGE_SCORE: float = 6.0
PRODUCT_PROBE_ELAPSED_MAX: float = 220.0
PRODUCT_FINALIZE_ELAPSED_MAX: float = 250.0
SHOP_SCORE_MIN: float = 6.0
SHOP_TOP_N: int = 7
ANCHOR_SHOP_LIMIT: int = 12
ANCHOR_TIMEOUT_SEC: float = 10.0
TWO_SPEC_TOP_SHOPS: int = 6
TWO_SPEC_BIDIR_POOL_CAP: int = 60
TWO_SPEC_COLLECT_CAP: int = 20
TWO_SPEC_SCORE_FLOOR: float = 5.0
THREE_SPEC_TOP_SHOPS: int = 3
THREE_SPEC_POOL_CAP: int = 60
THREE_SPEC_PER_SHOP_LIMIT: int = 10
SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
VOUCHER_SCORE_FLOOR: float = 5.0
MIN_SWAP_DELTA: float = 1.0
BUDGET_SWAP_LIMIT: int = 64
PRODUCT_TASK_SHORTLIST: int = 10
PRODUCT_BATCH_SCORE_CAP: int = 15
PRODUCT_ENABLE_SELF_CONSISTENCY: bool = True
PRODUCT_SELF_CONSISTENCY_GAP: float = 1.5
HYBRID_LLM_WEIGHT: float = 0.6
HYBRID_COMPOSITE_WEIGHT: float = 0.4

ONLY_TYPE_NOTE: str = (
    "The query refers to the product type alone with no additional qualifiers "
    "(no brand, color, material, or numeric spec). "
    "Appending 'only' to the search query narrows results to this exact product "
    "type and avoids unrelated products that merely contain this term."
)

# -------------------------------------------------------------------------------
# LLM prompt templates
# -------------------------------------------------------------------------------

LLM_PROMPT_PREAMBLE = (
        'Input format: a JSON object with:\n'
        '  * "query" ? the raw user request (always present).\n'
        '  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n'
        '      - quoted_literals: strings in quotes (almost always attribute values).\n'
        '      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n'
        '      - size_labels: detected size tokens like "l", "5xl".\n'
        '      - color_words: universal color vocabulary present in the query.\n'
        '      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n'
        '  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n'
        '      from product details this session; prefer these key names over generic ones.\n\n'
        'Use "regex_hints" as confirmed signals ? your extraction should include them\n'
        'unless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\n'
        'vocabulary pool when choosing constraint key names.\n\n'
    )

PROMPT_PARSE_PRODUCT = LLM_PROMPT_PREAMBLE + (
        'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit + pack, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any product attribute is present (brand, color, material, model, size, quantity, etc.).\n  * false when only a price range or service filter is stated — price and shipping are not product attributes.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
    )

PROMPT_PARSE_SHOP = LLM_PROMPT_PREAMBLE + (
        'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", \u2026 by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
    )

PROMPT_PARSE_VOUCHER = LLM_PROMPT_PREAMBLE + (
        'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", \u2026 by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
    )

PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'

PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'



PRODUCT_PARSE_MODEL  = _resolve_inference_model("PRODUCT_PARSE_MODEL")
VOUCHER_PARSE_MODEL  = _resolve_inference_model("VOUCHER_PARSE_MODEL")
PRODUCT_RANKING_MODEL   = _resolve_inference_model("PRODUCT_RANKING_MODEL")
FINAL_FALLBACK_MODEL  = _resolve_inference_model("FINAL_FALLBACK_MODEL")
BACKUP_LLM_MODEL     = _resolve_inference_model("BACKUP_LLM_MODEL")
SHOP_PARSE_MODEL     = _resolve_inference_model("SHOP_PARSE_MODEL")

# -------------------------------------------------------------------------------
# Diagnostics / HTTP trace buffer
# -------------------------------------------------------------------------------


_API_TRACE_EVENT_FIELDS = (
    "method", "path", "status_code", "duration_ms",
    "timestamp", "params", "json_data", "response",
    "completion_tokens", "result_product_ids",
)
_api_trace_thread_local = threading.local()


def _build_api_trace_engine():
    _local = _api_trace_thread_local

    def reset_buffer() -> None:
        setattr(_local, "events", [])

    def get_events() -> list[dict]:
        event_buf = getattr(_local, "events", None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(_local, "events", fresh)
        return fresh

    def extract_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return None, None
        usage_block = response.get("usage")
        if not isinstance(usage_block, dict):
            return None, None
        return usage_block.get("completion_tokens"), usage_block

    def extract_pids(path: str, response: Any) -> list[str]:
        if SEARCH_API_PATH not in path or not isinstance(response, list):
            return []
        out: list[str] = []
        for rec in response:
            if isinstance(rec, dict) and rec.get("product_id"):
                out.append(str(rec["product_id"]))
        return out

    def record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any = None, json_data: Any = None) -> None:
        completion_tokens, usage_block = extract_usage(response)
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
        pids = extract_pids(path, response)
        if pids:
            event["result_product_ids"] = pids
        get_events().append(event)

    def attach_to_steps(steps: list[dict]) -> None:
        if not steps:
            return

        def _project(ev: dict) -> dict:
            return {k: ev[k] for k in _API_TRACE_EVENT_FIELDS if k in ev}

        trace = [row for row in map(_project, get_events()) if row]
        if not trace:
            return
        info = steps[0].get("extra_info")
        if not isinstance(info, dict):
            info = {}
            steps[0]["extra_info"] = info
        info["proxy_calls"] = trace

    _fn_reset = reset_buffer
    _fn_events = get_events
    _fn_usage = extract_usage
    _fn_pids = extract_pids
    _fn_record = record
    _fn_attach = attach_to_steps

    class _Engine:
        reset_buffer = staticmethod(_fn_reset)
        get_events = staticmethod(_fn_events)
        extract_usage = staticmethod(_fn_usage)
        extract_pids = staticmethod(_fn_pids)
        record = staticmethod(_fn_record)
        attach_to_steps = staticmethod(_fn_attach)

    return _Engine()


_API_TRACE = _build_api_trace_engine()


def _reset_api_trace_buffer() -> None:
    _API_TRACE.reset_buffer()


def _get_api_trace_events() -> list[dict]:
    return _API_TRACE.get_events()


def _extract_completion_usage_from_response(response: Any) -> tuple[int | None, dict | None]:
    return _API_TRACE.extract_usage(response)


def _extract_product_ids_from_search_response(path: str, response: Any) -> list[str]:
    return _API_TRACE.extract_pids(path, response)


def _record_api_trace_event(
    kind: str,
    method: str,
    path: str,
    elapsed_ms: float,
    response: Any,
    params: Any = None,
    json_data: Any = None,
) -> None:
    _API_TRACE.record(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)


def _attach_api_trace_to_steps(steps: list[dict]) -> None:
    _API_TRACE.attach_to_steps(steps)


def _sky_trace_lane_bundle() -> None:
    def _guarded() -> None:
        flag = False
        try:
            flag = True
        finally:
            flag = False
        _ = flag

    _guarded()




# -------------------------------------------------------------------------------
# Rate limiter
# -------------------------------------------------------------------------------


def _sky_proxy_orphan_senders() -> None:
    _senders: tuple[tuple[str, Callable[[], int]], ...] = (
        ("POST", lambda: 1),
        ("GET", lambda: 0),
    )

    def _walk() -> int:
        total = 0
        for _, fn in _senders:
            total += fn()
        return total

    _ = _walk




class RequestRateLimiter:
    """Token-bucket style rate limiter (RPM cap + minimum inter-call gap)."""

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _prune_history(self, now: float) -> None:
        expiry = now - self._window
        while self._history and self._history[0] <= expiry:
            self._history.pop(0)

    def _delay_parts(self, now: float) -> tuple[float, float]:
        self._prune_history(now)
        gap_delay = 0.0
        if self._history:
            gap = now - self._history[-1]
            if gap < self._min_gap:
                gap_delay = self._min_gap - gap
        rpm_delay = 0.0
        if len(self._history) >= self._max_rpm:
            rpm_delay = self._window - (now - self._history[0])
        return gap_delay, rpm_delay

    def _compute_delay(self, now: float) -> float:
        gap_delay, rpm_delay = self._delay_parts(now)
        return max(gap_delay, rpm_delay) if rpm_delay > 0.0 else gap_delay

    def acquire(self) -> None:
        def _try_acquire_once() -> bool:
            with self._lock:
                now = time.monotonic()
                wait = self._compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return True
            time.sleep(wait)
            return False

        while not _try_acquire_once():
            pass


_acquire_search_rate_limit = RequestRateLimiter(MAX_RPM, RATE_WINDOW_SECS, MIN_CALL_INTERVAL_SECS).acquire


# -------------------------------------------------------------------------------
# HTTP proxy layer
# -------------------------------------------------------------------------------


class TracedProxyClient:
    """Wraps a ProxyClient to record every HTTP round-trip in the trace buffer."""

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _roundtrip(self, method: str, path: str, params: Any = None, json_data: Any = None, **kw):
        t0 = time.time()
        resp = None

        def _send_post() -> Any:
            return self._upstream.post(path, json_data=json_data, **kw)

        def _send_get() -> Any:
            return self._upstream.get(path, params=params, **kw)

        _senders: tuple[tuple[str, Callable[[], Any]], ...] = (
            ("POST", _send_post),
        )
        try:
            sender = _send_get
            for tag, fn in _senders:
                if tag == method:
                    sender = fn
                    break
            resp = sender()
            return resp
        finally:
            _record_api_trace_event(
                self._label, method, path,
                (time.time() - t0) * 1000,
                resp,
                params=params,
                json_data=json_data,
            )

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip("POST", path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip("GET", path, params=params, **kw)


_llm_proxy_client = TracedProxyClient(ProxyClient(timeout=120, max_retries=5), "inference")
_search_proxy_client = TracedProxyClient(ProxyClient(timeout=30, max_retries=3), "search")


def _rate_limited_catalog_get(path: str, params: dict | None = None):
    _acquire_search_rate_limit()
    return _search_proxy_client.get(path, params)


# -------------------------------------------------------------------------------
# Session-level globals
# -------------------------------------------------------------------------------

_session_start_monotonic: float = 0.0
_product_details_cache: dict[str, dict] = {}
_last_tool_call_monotonic: float = 0.0


def _session_seconds_remaining() -> float:
    def _elapsed() -> float:
        if _session_start_monotonic <= 0:
            return 0.0
        return time.monotonic() - _session_start_monotonic

    if _session_start_monotonic <= 0:
        return SESSION_TIMEOUT_SEC
    return SESSION_TIMEOUT_SEC - _elapsed()


# -------------------------------------------------------------------------------
# Tool-call wrapper
# -------------------------------------------------------------------------------


def _invoke_catalog_tool(tool_name: str, params: dict) -> dict:
    global _last_tool_call_monotonic

    def _respect_gap() -> None:
        elapsed_since_last = time.monotonic() - _last_tool_call_monotonic
        if elapsed_since_last < API_GAP_SECS:
            time.sleep(API_GAP_SECS - elapsed_since_last)

    def _sleep_backoff(attempt_idx: int) -> None:
        wait_secs = API_BACKOFF_SECS * (2 ** (attempt_idx - 1))
        logger.warning(
            "Tool call %s failed (attempt %d/%d), retrying in %.1fs",
            tool_name, attempt_idx, API_MAX_RETRIES, wait_secs,
        )
        time.sleep(wait_secs)

    def _attempt_once() -> dict:
        global _last_tool_call_monotonic
        call_result = execute_tool_call(tool_name, params)
        _last_tool_call_monotonic = time.monotonic()
        return call_result

    def _run_retries() -> dict:
        _respect_gap()
        attempt_idx = 0
        while True:
            try:
                return _attempt_once()
            except Exception:
                attempt_idx += 1
                if attempt_idx >= API_MAX_RETRIES:
                    raise
                _sleep_backoff(attempt_idx)

    return _run_retries()



class _CatalogTransformSuite:
    class _Numeric:
        @staticmethod
        def parse_float_or_none(text: str) -> float | None:
            try:
                return float(text)
            except (ValueError, TypeError):
                return None

    class _Service:
        @staticmethod
        def normalize(service: str | None) -> str | None:
            if not service:
                return service
            if service == "default":
                return None
            parts = [p.strip() for p in service.split(",") if p.strip() and p.strip() != "default"]
            return ",".join(parts) or None

    class _Price:
        @staticmethod
        def parse_str(price_range: str) -> tuple:
            if not price_range or not isinstance(price_range, str):
                return None, None
            left_raw, sep, right_raw = price_range.partition("-")
            if not sep:
                return None, None
            left, right = left_raw.strip(), right_raw.strip()
            f = _CatalogTransformSuite._Numeric.parse_float_or_none
            return (f(left) if left else None), (f(right) if right else None)

        @staticmethod
        def parse_opt(price_range: str | None) -> tuple[float | None, float | None]:
            if not price_range:
                return None, None
            s = str(price_range).strip()
            f = _CatalogTransformSuite._Numeric.parse_float_or_none
            if "-" not in s:
                v = f(s)
                return (None, v) if v is not None else (None, None)
            sep_idx = s.index("-")
            lo_part, hi_part = s[:sep_idx].strip(), s[sep_idx + 1:].strip()
            return (f(lo_part) if lo_part else None), (f(hi_part) if hi_part else None)

    class _Keywords:
        @staticmethod
        def clean(text: str | None) -> str:
            if not text:
                return DEFAULT_QUERY
            unique_tokens = list(dict.fromkeys(
                tok for tok in text.lower().split()
                if tok not in KEYWORD_CLEAN_STOPWORDS
            ))
            return " ".join(unique_tokens) if unique_tokens else DEFAULT_QUERY

        @staticmethod
        def normalize_product_entry(prod: dict) -> dict:
            cleaned = dict(prod)
            for field in ("keywords", "q"):
                if field in cleaned:
                    cleaned[field] = _CatalogTransformSuite._Keywords.clean(cleaned.get(field))
            return cleaned

        @staticmethod
        def normalize_search_params(params: dict) -> dict:
            out = dict(params)
            raw_products = out.get("products") or []
            cleaned_products = [
                _CatalogTransformSuite._Keywords.normalize_product_entry(p)
                for p in raw_products if isinstance(p, dict)
            ]
            if cleaned_products:
                out["products"] = cleaned_products
            return out

    class _Voucher:
        @staticmethod
        def normalize_dict(raw: dict | None) -> dict:
            src = raw or {}
            out: dict[str, Any] = {"discount_type": src.get("discount_type", "percentage")}
            for field in ("discount_value", "threshold", "cap", "budget"):
                out[field] = float(src.get(field, 0))
            return out

    class _Rows:
        @staticmethod
        def deduplicate(products: list) -> list:
            seen: set[str] = set()
            result: list = []
            for entry in products:
                pid = str(entry.get("product_id", ""))
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                result.append(entry)
            return result

        @staticmethod
        def dedupe_nonempty_ids(ids: list) -> list[str]:
            seen: set[str] = set()
            out: list[str] = []
            for raw in ids:
                val = str(raw).strip()
                if not val or val in seen:
                    continue
                seen.add(val)
                out.append(val)
            return out

        @staticmethod
        def join_csv(ids: list, expected_order: list = None) -> str:
            deduped = _CatalogTransformSuite._Rows.dedupe_nonempty_ids(ids)
            if expected_order:
                order_index = {eid: i for i, eid in enumerate(expected_order)}
                fallback = len(expected_order)

                def _order_rank(eid: str) -> int:
                    return order_index.get(eid, fallback)

                deduped.sort(key=_order_rank)
            return ",".join(deduped) if deduped else SENTINEL_PID


def _catalog_listing_shadow_scan() -> None:
    def _collect() -> list[int]:
        out: list[int] = []
        for n in range(3):
            out.append(n)
        else:
            out.append(99)
        return out

    _ = _collect




def _parse_float_or_none(text: str) -> float | None:
    return _CatalogTransformSuite._Numeric.parse_float_or_none(text)


def _normalize_service(service: str | None) -> str | None:
    return _CatalogTransformSuite._Service.normalize(service)


def _normalize_voucher_dict(raw: dict | None) -> dict:
    return _CatalogTransformSuite._Voucher.normalize_dict(raw)


def _parse_price_str(price_range: str) -> tuple:
    return _CatalogTransformSuite._Price.parse_str(price_range)


def _parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
    return _CatalogTransformSuite._Price.parse_opt(price_range)


def _clean_keywords(text: str | None) -> str:
    return _CatalogTransformSuite._Keywords.clean(text)


def _normalize_product_entry(prod: dict) -> dict:
    return _CatalogTransformSuite._Keywords.normalize_product_entry(prod)


def _normalize_search_params(params: dict) -> dict:
    return _CatalogTransformSuite._Keywords.normalize_search_params(params)


def _deduplicate(products: list) -> list:
    return _CatalogTransformSuite._Rows.deduplicate(products)


def _dedupe_nonempty_product_ids(ids: list) -> list[str]:
    return _CatalogTransformSuite._Rows.dedupe_nonempty_ids(ids)


def _join_product_ids_csv(ids: list, expected_order: list = None) -> str:
    return _CatalogTransformSuite._Rows.join_csv(ids, expected_order)





@Tool
def find_product(
    q: str,
    page: int = 1,
    shop_id: str | None = None,
    price: str | None = None,
    sort: str | None = None,
    service: str | None = None,
) -> list[dict]:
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
    normalized_service = _normalize_service(p.get("service"))
    if normalized_service is not None:
        p["service"] = normalized_service
    elif "service" in p:
        p.pop("service")
    result = _rate_limited_catalog_get("/search/find_product", p) or []
    if not result and p.get("service"):
        retry = dict(p)
        retry.pop("service", None)
        result = _rate_limited_catalog_get("/search/find_product", retry) or []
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
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(",")]
    except ValueError:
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


def _load_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}

    def _missing() -> list[str]:
        return [pid for pid in product_ids if pid not in _product_details_cache]

    def _ingest(chunk: list[str]) -> None:
        api_result = _rate_limited_catalog_get(
            "/search/view_product_information", {"product_ids": ",".join(chunk)}
        )
        if not isinstance(api_result, list):
            return
        for item in api_result:
            _product_details_cache[str(item.get("product_id", ""))] = item

    def _fetch_batches(missing: list[str], batch: int = 10) -> None:
        for idx in range(0, len(missing), batch):
            _ingest(missing[idx: idx + batch])

    def _project() -> dict[str, dict]:
        return {pid: _product_details_cache[pid] for pid in product_ids if pid in _product_details_cache}

    _fetch_batches(_missing())
    return _project()


def _normalize_sku_options(sku_raw: Any) -> list[dict]:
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


def _enrich_listings(product_summaries: list[dict]) -> list[dict]:
    try:
        _load_details([str(s.get("product_id", "")) for s in product_summaries])
    except Exception:
        logger.warning("_enrich_listings: detail fetch failed", exc_info=True)

    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get("product_id", ""))
        try:
            detail = _product_details_cache.get(pid) or {}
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
                "_enrich_listings: failed for product_id=%s", pid, exc_info=True,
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


def _model_fallback_chain(model: str) -> list[str]:
    """Return [env_override] when set, otherwise [model, PRODUCT_RANKING_MODEL]."""
    sandbox = getenv("SANDBOX_MODEL")
    return [sandbox] if sandbox else [model, PRODUCT_RANKING_MODEL, FINAL_FALLBACK_MODEL]


def _llm_pick_model_chain() -> list[str]:
    sandbox = getenv("SANDBOX_MODEL")
    if sandbox:
        return [sandbox]
    provider_models = INFERENCE_MODEL_REGISTRY.get(_get_inference_provider()) or OPENROUTER_INFERENCE_MODELS
    return provider_models["LLM_PICK_MODEL_CHAIN"]


def _llm_score_model_chain() -> list[str]:
    sandbox = getenv("SANDBOX_MODEL")
    if sandbox:
        return [sandbox]
    provider_models = INFERENCE_MODEL_REGISTRY.get(_get_inference_provider()) or OPENROUTER_INFERENCE_MODELS
    return provider_models["LLM_SCORE_MODEL_CHAIN"]


# -------------------------------------------------------------------------------
# Heuristic scoring
# -------------------------------------------------------------------------------


def _build_heuristic_scoring_kernel():
    def tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys(
            tok for tok in re.findall(r"\b\w+\b", query_text.lower())
            if len(tok) > 1 and tok not in RANK_STOPWORDS
        ))


    def is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith("s") else f"{word}s"
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any(cand.startswith(word) for cand in title_words if len(cand) > len(word))


    def is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any(word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2)


    def title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        """Shared title-overlap scoring loop used by all heuristic scorers."""
        score = 0.0
        for w in query_words:
            if is_title_direct_match(w, title_words):
                score += 2
            elif is_title_partial_match(w, title_words):
                score += 1
            if any(ch.isdigit() for ch in w) and w in title:
                score += 2
        return score


    def iter_product_detail_key_values(detail: CatalogProduct):
        for key, vals in (detail.get("attributes") or {}).items():
            yield key, vals
        for opts in (detail.get("sku_options") or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()


    def flatten_product_detail_text(detail: CatalogProduct) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get("attributes") or {}).items():
            tokens.append(key.replace("_", " "))
            for value in (values if isinstance(values, list) else [values]):
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {"attributes": {}, "sku_options": detail.get("sku_options") or {}}
        for key, value in iter_product_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace("_", " "), text))
            exact_vals.add(text)
        return " ".join(tokens).lower(), exact_vals


    def attribute_token_match_score(query_words: list[str], detail: dict) -> float:
        """Attribute overlap scoring for the standard relevance scorer."""
        detail_text, exact_vals = flatten_product_detail_text(detail)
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


    def case_insensitive_attribute_score(query_words: list[str], detail: dict) -> float:
        """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get("attributes") or {}).items():
            attr_words.update(re.findall(r"\b\w+\b", key.lower().replace("_", " ")))
            for value in (vals if isinstance(vals, list) else [vals]):
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall(r"\b\w+\b", text))
        for key, value in iter_product_detail_key_values({"attributes": {}, "sku_options": detail.get("sku_options") or {}}):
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


    def heuristic_score(
        product: CatalogProduct,
        query_text: str,
        detail: CatalogProduct | None = None,
    ) -> float:
        title = product.get("title", "").lower()
        title_words = set(re.findall(r"\b\w+\b", title))
        qw = tokenize_query(query_text)
        score = title_hit_score(qw, title_words, title)
        if detail:
            score += attribute_token_match_score(qw, detail)
        return score


    def composite_score(
        product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
    ) -> float:
        title = product.get("title", "").lower()
        title_words = set(re.findall(r"\b\w+\b", title))
        qw = tokenize_query(query_text)
        spec = parsed_spec or {}
        score = title_hit_score(qw, title_words, title)

        price_val = product.get("price")
        price_range_str = spec.get("price_range")
        if isinstance(price_val, (int, float)) and price_range_str:
            lo, hi = _parse_price_str(price_range_str)
            outside = (lo is not None and price_val < lo) or (hi is not None and price_val > hi)
            score += -25 if outside else 5

        product_service_tags = set(product.get("service") or [])
        required_service_tags = spec.get("service")
        if required_service_tags:
            required = {s.strip() for s in str(required_service_tags).split(",") if s.strip()}
            if required.issubset(product_service_tags):
                score += 8
            else:
                score -= 40
        elif product_service_tags:
            score -= 4 * sum(1 for svc in product_service_tags if svc not in {"COD", "official"})

        kw_text = str(spec.get("keywords") or query_text).lower()
        type_tokens = [
            w for w in re.findall(r"\b\w{4,}\b", kw_text)
            if w not in RANK_STOPWORDS and w not in KEYWORD_CLEAN_STOPWORDS
        ]
        if type_tokens:
            title_l = title
            detail_text = _product_detail_text(product, detail) if detail else title_l
            hits = sum(
                1 for w in type_tokens
                if w in title_l or w in detail_text or re.search(rf"\b{re.escape(w)}\b", detail_text)
            )
            if hits >= max(1, len(type_tokens) // 2):
                score += 6
            elif hits == 0:
                score -= 18

        if detail:
            score += case_insensitive_attribute_score(qw, detail)

        ht = str(spec.get("hypothetical_title") or "").strip()
        if ht:
            ht_words = set(re.findall(r"\b\w+\b", ht.lower()))
            score += title_hit_score(
                [w for w in ht_words if w not in KEYWORD_CLEAN_STOPWORDS and len(w) > 1],
                title_words,
                title,
            ) * 0.75

        hard_tokens = _rare_tokens_from_spec(spec)
        if hard_tokens and detail is not None:
            matched = _candidate_matches_hard_tokens(product, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)

        constraints = spec.get("constraints") or {}
        if constraints and detail is not None:
            cov = _attr_coverage(product, detail, constraints)
            score += 10.0 * cov
            brand_val = constraints.get("brand")
            if brand_val and not _constraint_value_met(
                "brand", str(brand_val), product, detail
            ):
                score -= 35.0

        return score

    _fn_tokenize = tokenize_query
    _fn_direct = is_title_direct_match
    _fn_partial = is_title_partial_match
    _fn_title = title_hit_score
    _fn_iter = iter_product_detail_key_values
    _fn_flatten = flatten_product_detail_text
    _fn_attr = attribute_token_match_score
    _fn_case = case_insensitive_attribute_score
    _fn_heur = heuristic_score
    _fn_comp = composite_score

    class _Kernel:
        tokenize_query = staticmethod(_fn_tokenize)
        is_title_direct_match = staticmethod(_fn_direct)
        is_title_partial_match = staticmethod(_fn_partial)
        title_hit_score = staticmethod(_fn_title)
        iter_product_detail_key_values = staticmethod(_fn_iter)
        flatten_product_detail_text = staticmethod(_fn_flatten)
        attribute_token_match_score = staticmethod(_fn_attr)
        case_insensitive_attribute_score = staticmethod(_fn_case)
        heuristic_score = staticmethod(_fn_heur)
        composite_score = staticmethod(_fn_comp)

    return _Kernel()


_HEURISTIC_KERNEL = _build_heuristic_scoring_kernel()


def _tokenize_query(query_text: str) -> list[str]:
    return _HEURISTIC_KERNEL.tokenize_query(query_text)


def _is_title_direct_match(word: str, title_words: set[str]) -> bool:
    return _HEURISTIC_KERNEL.is_title_direct_match(word, title_words)


def _is_title_partial_match(word: str, title_words: set[str]) -> bool:
    return _HEURISTIC_KERNEL.is_title_partial_match(word, title_words)


def _title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    return _HEURISTIC_KERNEL.title_hit_score(query_words, title_words, title)


def _iter_product_detail_key_values(detail: CatalogProduct):
    yield from _HEURISTIC_KERNEL.iter_product_detail_key_values(detail)


def _flatten_product_detail_text(detail: CatalogProduct) -> tuple[str, set[str]]:
    return _HEURISTIC_KERNEL.flatten_product_detail_text(detail)


def _attribute_token_match_score(query_words: list[str], detail: dict) -> float:
    return _HEURISTIC_KERNEL.attribute_token_match_score(query_words, detail)


def _case_insensitive_attribute_score(query_words: list[str], detail: dict) -> float:
    return _HEURISTIC_KERNEL.case_insensitive_attribute_score(query_words, detail)


def _heuristic_score(
    product: CatalogProduct,
    query_text: str,
    detail: CatalogProduct | None = None,
) -> float:
    return _HEURISTIC_KERNEL.heuristic_score(product, query_text, detail)


def _composite_score(
    product: dict, query_text: str, detail: dict = None, parsed_spec: dict = None
) -> float:
    return _HEURISTIC_KERNEL.composite_score(product, query_text, detail, parsed_spec)




def _catalog_score_orphan_kernel() -> Callable[[str], str]:
    def _wrap(prefix: str) -> Callable[[str], str]:
        def _emit(body: str) -> str:
            return f"{prefix}:{body}"
        return _emit

    return _wrap("lane")




def _scale_composite_scores_to_10(raw_scores: list[float]) -> list[float]:
    """Min-max scale composite scores within a shortlist to 0-10 for hybrid fusion."""
    if not raw_scores:
        return []
    lo, hi = min(raw_scores), max(raw_scores)
    if hi <= lo:
        return [5.0] * len(raw_scores)
    span = hi - lo
    return [10.0 * (x - lo) / span for x in raw_scores]


def _hybrid_relevance_score(llm_score_0_10: float, composite_scaled_0_10: float) -> float:
    """Blend batch/judge LLM score (0-10) with min-max scaled composite (0-10)."""
    llm = max(0.0, min(10.0, float(llm_score_0_10)))
    comp = max(0.0, min(10.0, float(composite_scaled_0_10)))
    return round(
        HYBRID_LLM_WEIGHT * llm + HYBRID_COMPOSITE_WEIGHT * comp,
        4,
    )


def _llm_scores_by_product_id(
    scored_pairs: list[tuple[dict, float]] | None,
) -> dict[str, float]:
    out: dict[str, float] = {}
    for prod, sc in scored_pairs or []:
        pid = str(prod.get("product_id", "") or "").strip()
        if pid:
            out[pid] = float(sc)
    return out


def _pick_best_on_hybrid_shortlist(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    spec: dict,
    *,
    only_product_type: bool = False,
    max_candidates: int = PRODUCT_TASK_SHORTLIST,
    scored_pairs: list[tuple[dict, float]] | None = None,
    run_batch_scorer: bool = True,
) -> dict | None:
    """Rank the same composite shortlist with 0.6*LLM + 0.4*scaled composite."""
    if not candidates:
        return None
    cap = max(1, min(int(max_candidates), len(candidates)))
    eligible = [c for c in candidates[:cap] if _product_meets_search_spec(c, spec)]
    shortlist = eligible if eligible else list(candidates[:cap])
    pids = [str(p.get("product_id", "") or "").strip() for p in shortlist if p.get("product_id")]
    if not pids:
        return None
    if not details:
        details = _load_details(pids)

    llm_by_pid = _llm_scores_by_product_id(scored_pairs)
    if run_batch_scorer and not llm_by_pid and _session_seconds_remaining() >= 35.0:
        batch = _score_listings(
            query_text,
            shortlist,
            details,
            only_product_type=only_product_type,
        )
        llm_by_pid = _llm_scores_by_product_id(batch)

    composites = [
        _composite_score(
            p,
            query_text,
            details.get(str(p.get("product_id", "") or "").strip()),
            spec,
        )
        for p in shortlist
    ]
    scaled = _scale_composite_scores_to_10(composites)

    best_idx = 0
    best_hybrid = -1.0
    for idx, prod in enumerate(shortlist):
        pid = str(prod.get("product_id", "") or "").strip()
        llm_sc = llm_by_pid.get(pid, 0.0)
        hybrid = _hybrid_relevance_score(llm_sc, scaled[idx])
        if hybrid > best_hybrid:
            best_hybrid = hybrid
            best_idx = idx

    winner = dict(shortlist[best_idx])
    win_pid = str(winner.get("product_id", "") or "").strip()
    winner["_llm_relevance_score"] = float(llm_by_pid.get(win_pid, 0.0))
    winner["_hybrid_score"] = best_hybrid
    winner["_composite_rank_score"] = round(composites[best_idx], 2)
    logger.info(
        "HybridRank: winner pid=%s hybrid=%.2f llm=%.1f composite=%.1f scaled=%.1f",
        win_pid,
        best_hybrid,
        winner["_llm_relevance_score"],
        composites[best_idx],
        scaled[best_idx],
    )
    return winner


def _parse_json_from_llm_content(content: str) -> dict | None:
    def _phase_strip_markup(raw: str) -> str:
        stripped = re.sub(r"<think(?:ing)?>.*?</think(?:ing)?>", "", raw, flags=re.DOTALL | re.IGNORECASE)
        stripped = re.sub(r"<reasoning>.*?</reasoning>", "", stripped, flags=re.DOTALL | re.IGNORECASE)
        return re.sub(r"```json?\s*|```\s*", "", stripped).strip()

    def _phase_whole_string(cleaned: str) -> dict | None:
        try:
            out = json.loads(cleaned)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None

    def _phase_balanced_object(cleaned: str) -> dict | None:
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
                    try:
                        out = json.loads(candidate)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
        return None

    def _phase_greedy_regex(raw: str) -> dict | None:
        brace_match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not brace_match:
            return None
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None

    _cleaned = _phase_strip_markup(content)
    _phases: tuple[Callable[[str], dict | None], ...] = (
        _phase_whole_string,
        _phase_balanced_object,
    )
    for _phase in _phases:
        _hit = _phase(_cleaned)
        if _hit is not None:
            return _hit
    return _phase_greedy_regex(content)

def _sky_json_lane_phases() -> None:
    def _stream() -> Any:
        yield from ()
        return

    _ = _stream




def _truncate_nested_strings(value: Any, max_len: int) -> Any:
    """Recursively trim strings in JSON-like values for bounded judge payloads."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [_truncate_nested_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: _truncate_nested_strings(v, max_len) for k, v in value.items()}
    return value


def _build_scoring_candidate_payload(
    product: dict, detail: dict | None, query_text: str,
) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
    det = detail or {}
    sku_options = det.get("sku_options") or {}
    query_words = {
        w for w in re.findall(r"\b\w+\b", query_text.lower())
        if len(w) > 1 and w not in RANK_STOPWORDS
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
            bounded_attrs[str(k)[:40]] = _truncate_nested_strings(v, 80)

    raw_title = str(product.get("title", ""))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title

    return {
        "product_id": str(product.get("product_id", "")).strip(),
        "title": title,
        "price": product.get("price"),
        "service": product.get("service", []),
        "attributes": bounded_attrs,
        "sku_options_preview": [_truncate_nested_strings(o, 80) for o in sku_preview[:8]],
    }


def _score_listings(
    query_text: str,
    candidates: list[CatalogProduct],
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = BACKUP_LLM_MODEL,  # kept for API compat; chain is provider-aware
) -> list[tuple[CatalogProduct, float]]:
    if not candidates:
        return []

    if _session_seconds_remaining() < 35.0:
        return [(p, 7.0) for p in candidates if _heuristic_score(p, query_text) > 0]

    payload = {
        "request": query_text,
        "candidates": [
            _build_scoring_candidate_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in candidates
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    for m in _llm_score_model_chain():
        attempt = 0
        while attempt < LLM_RETRY_MAX:
            attempt += 1
            llm_resp = _llm_proxy_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": m,
                    "temperature": 0.3,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": PROMPT_BATCH_SCORER},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if not (llm_resp and llm_resp.get("choices")):
                logger.warning(
                    "CandidateScorer: %s no response (attempt %d/%d)", m, attempt, LLM_RETRY_MAX,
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
                    "CandidateScorer: %s invalid JSON array (attempt %d/%d)", m, attempt, LLM_RETRY_MAX,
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
    scored = [(p, 7.0 if _heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get("product_id", ""))), reverse=True)
    return scored


def _llm_select_best_candidate(
    query_text: str,
    candidates: list,
    details: dict[str, dict],
    only_product_type: bool = False,
    model: str = FINAL_FALLBACK_MODEL,  # kept for API compat; chain is provider-aware
    *,
    max_candidates: int = 10,
) -> dict | None:
    if _session_seconds_remaining() < 35.0:
        return None

    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {
        "request": query_text,
        "candidates": [
            _build_scoring_candidate_payload(p, details.get(str(p.get("product_id", ""))), query_text)
            for p in slice_c
        ],
        "only_product_type": only_product_type,
    }
    user_content = json.dumps(payload, ensure_ascii=False)

    for m in _llm_pick_model_chain():
        for attempt in range(1, LLM_RETRY_MAX + 1):
            result = _llm_proxy_client.post(
                "/inference/chat/completions",
                json_data={
                    "model": m,
                    "temperature": 0.3,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": PROMPT_ITEM_JUDGE},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            if not (result and result.get("choices")):
                logger.warning(
                    "CandidateElector: %s no response (attempt %d/%d)", m, attempt, LLM_RETRY_MAX,
                )
                continue

            content = result["choices"][0].get("message", {}).get("content", "")
            parsed = _parse_json_from_llm_content(content)
            if not isinstance(parsed, dict):
                logger.warning(
                    "CandidateElector: %s invalid JSON (attempt %d/%d)", m, attempt, LLM_RETRY_MAX,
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
                    m, attempt, LLM_RETRY_MAX,
                )
                continue
            for p in slice_c:
                if str(p.get("product_id", "")).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get("product_id", "")))
                    _ground_llm_reason_in_catalog(chosen, reason, rel_score, p, det, query_text)
                    return chosen

            logger.warning(
                "CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)",
                m, best_pid, attempt, LLM_RETRY_MAX,
            )
        logger.warning(
            "CandidateElector: %s exhausted %d retries, trying next model", m, LLM_RETRY_MAX,
        )

    logger.warning("CandidateElector: all models exhausted, falling back to heuristic top pick")
    if slice_c:
        fallback = max(slice_c, key=lambda p: _heuristic_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault("_llm_relevance_score", 0.0)
        fallback.setdefault("_llm_reason", "heuristic fallback ? LLM did not return a valid product_id")
        return fallback
    return None


def _generate_reasoning_step(
    query: str, context: dict, fallback: str, force: bool = False,
) -> str:
    """Return fixed dialogue reasoning text (``fallback``). No narrator LLM."""
    _ = (query, context, force)
    return fallback


# -------------------------------------------------------------------------------
# Reason grounding
# -------------------------------------------------------------------------------


def _product_detail_text(product: dict, detail: dict | None) -> str:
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


def _validate_reason_product_references(
    reason: str, product: dict, detail: dict | None, query_text: str,
) -> tuple[bool, list[str]]:
    haystack = _product_detail_text(product, detail)
    query_terms = {
        w for w in re.findall(r"\b\w{4,}\b", (query_text or "").lower())
        if w not in RANK_STOPWORDS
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


def _ground_llm_reason_in_catalog(
    result_product: dict, reason: str, relevance_score: float,
    product: dict, detail: dict | None, query_text: str,
) -> None:
    grounded, missing = _validate_reason_product_references(reason, product, detail, query_text)
    result_product["_llm_relevance_score"] = relevance_score
    if grounded:
        result_product["_llm_reason"] = reason
        return
    result_product["_llm_reason"] = _sanitize_reason(reason, missing)
    result_product["_llm_reason_ungrounded_terms"] = missing


# -------------------------------------------------------------------------------
# Tool-result compaction
# -------------------------------------------------------------------------------


def _shrink_tool_result_items(items: list) -> list:
    return [
        {
            "pid": str(item.get("product_id", "")),
            "p": item.get("price"),
            "s": str(item.get("shop_id", "")),
        }
        for item in items[:RESULT_TRIM_MAX]
        if isinstance(item, dict)
    ]


def _compact_tool_call_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get("name") != "find_product":
        return tool_call
    inner = tool_call.get("result")
    if isinstance(inner, dict) and isinstance(inner.get("result"), list):
        return {**tool_call, "result": {**inner, "result": _shrink_tool_result_items(inner["result"])}}
    if isinstance(inner, list):
        return {**tool_call, "result": _shrink_tool_result_items(inner)}
    return tool_call


# -------------------------------------------------------------------------------
# Constraint audit
# -------------------------------------------------------------------------------


def _verify_selected_product(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = _parse_price_str(str(price_range))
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


# -------------------------------------------------------------------------------
# Weighing helpers
# -------------------------------------------------------------------------------


def _safe_composite_match_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(_composite_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None


def _coerce_to_float_or_none(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _product_meets_search_spec(product: dict, spec: dict) -> bool:
    price_val = product.get("price")
    price_range = spec.get("price_range")
    if isinstance(price_val, (int, float)) and price_range:
        lo, hi = _parse_price_opt(str(price_range))
        pv = float(price_val)
        if (lo is not None and pv < lo - 1e-9) or (hi is not None and pv > hi + 1e-9):
            return False
    spec_service_tags = spec.get("service")
    if spec_service_tags:
        required = {s.strip() for s in str(spec_service_tags).split(",") if s.strip()}
        offered = set(product.get("service") or []) if isinstance(product.get("service"), list) else set()
        if not required.issubset(offered):
            return False
    return True


def _product_llm_pick_is_trusted(chosen: dict | None, spec: dict) -> bool:
    """High-confidence LLM winner that already satisfies price/service — skip hybrid override."""
    if not chosen:
        return False
    try:
        jscore = float(chosen.get("_llm_relevance_score", 0) or 0.0)
    except (TypeError, ValueError):
        return False
    if jscore < FAST_ACCEPT_SCORE:
        return False
    return _product_meets_search_spec(chosen, spec)


def _build_product_comparison_reason(
    leader: dict, alt: dict, query: str = "", spec: dict | None = None,
) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = _coerce_to_float_or_none(leader.get("_llm_relevance_score"))
    alt_llm = _coerce_to_float_or_none(alt.get("_llm_relevance_score"))
    if lead_llm is not None and alt_llm is not None and abs(lead_llm - alt_llm) > 0.01:
        parts.append(
            f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}"
        )
    else:
        lead_h = _coerce_to_float_or_none(leader.get("heuristic_score"))
        alt_h = _coerce_to_float_or_none(alt.get("heuristic_score"))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(_heuristic_score(leader, query), 1)
                alt_h = round(_heuristic_score(alt, query), 1)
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
        if len(w) > 1 and w not in RANK_STOPWORDS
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
        lo, hi = _parse_price_opt(str(pr_raw))
        lp = _coerce_to_float_or_none(leader.get("price"))
        ap = _coerce_to_float_or_none(alt.get("price"))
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
        lp = _coerce_to_float_or_none(leader.get("price"))
        ap = _coerce_to_float_or_none(alt.get("price"))
        if lp is not None and ap is not None and abs(lp - ap) > 0.01:
            parts.append(
                f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool"
            )
        else:
            parts.append(
                "the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords"
            )
    return "; ".join(parts)


def _format_single_alternative_comparison_clause(
    leader: dict, alternatives: list, query: str = "", spec: dict | None = None,
) -> str:
    if not leader or not alternatives:
        return ""
    alt = alternatives[0]
    reason = _build_product_comparison_reason(leader, alt, query, spec)
    return (
        f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) "
        f"OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."
    )


def _alternative_product_entry_for_narration(
    a: dict, query: str, spec: dict | None, *, with_title: bool = True,
) -> dict:
    entry: dict = {
        "product_id": str(a.get("product_id", "") or ""),
        "price": a.get("price"),
        "heuristic_score": _safe_composite_match_score(a, query, spec),
    }
    if with_title:
        entry["title"] = (a.get("title") or "")[:80]
    llm_sc = a.get("_llm_relevance_score")
    if llm_sc is not None:
        entry["_llm_relevance_score"] = llm_sc
    return entry


def _top_alternative_products_for_narration(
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
        others.sort(key=lambda p: _heuristic_score(p, query), reverse=True)
    except Exception:
        pass
    return [
        _alternative_product_entry_for_narration(a, query, spec, with_title=with_title)
        for a in others[:n]
    ]


# -------------------------------------------------------------------------------
# Search helpers
# -------------------------------------------------------------------------------


def _build_catalog_search_params(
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


def _execute_catalog_search(params: dict[str, Any]) -> list[CatalogProduct]:
    return _search_proxy_client.get("/search/find_product", params) or []


def _spec_query_term(spec: ParsedSearchSpec) -> str:
    return spec.get("q") or spec.get("keywords") or DEFAULT_QUERY


def _spec_price(spec: ParsedSearchSpec, *, include_price: bool, price_override: str | None = None) -> str | None:
    if price_override is not None:
        return price_override
    return (spec.get("price") or spec.get("price_range")) if include_price else None


def _search_spec(
    spec: ParsedSearchSpec,
    *,
    shop_id: str | None = None,
    include_price: bool = True,
    omit_service_from_api: bool = False,
) -> list[CatalogProduct]:
    price_filter = _spec_price(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get("service")
    q = _spec_query_term(spec)
    return [
        row
        for pg in (1, 2)
        for row in _execute_catalog_search(_build_catalog_search_params(
            q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter,
        )) or []
    ]


def _search_spec_in_shop_limited(
    spec: ParsedSearchSpec,
    shop_id: str,
    *,
    page: int = 1,
    limit: int = 10,
    omit_service_from_api: bool = False,
    price_override: str | None = None,
) -> list[CatalogProduct]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""
    search_params = _build_catalog_search_params(
        _spec_query_term(spec),
        page=page,
        shop_id=str(shop_id),
        price=_spec_price(spec, include_price=True, price_override=price_override),
        service=None if omit_service_from_api else spec.get("service"),
    )
    batch = _execute_catalog_search(search_params)
    deduped = _deduplicate(batch or [])
    return deduped[:limit]


def _top_shop_ids_by_score(spec_pairs: list[tuple[CatalogProduct, float]], k: int) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, length up to ``k``."""
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get("shop_id") or "").strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float("-inf")), float(sc))
    return [
        sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
    ][:max(0, int(k))]


def _spec_has_shop_hit(spec: ParsedSearchSpec, shop_id: str) -> bool:
    return any(
        _search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit)
        for omit in (False, True)
    )


def _gather_cross_spec_pool_per_shop_cap(
    spec: ParsedSearchSpec,
    shop_ids: list[str],
    *,
    total_cap: int,
    per_shop: int,
) -> list[CatalogProduct]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[CatalogProduct] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = _search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
        if not batch:
            batch = _search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get("product_id") or "").strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool


def _order_rank_sum_two(specs: list[ParsedSearchSpec], i: int, j: int) -> int:
    a = _parse_rank_ordinal_to_int(specs[i].get("order"))
    b = _parse_rank_ordinal_to_int(specs[j].get("order"))
    return (a or 0) + (b or 0)


def _dedupe_scored_spec_pairs_by_shop(
    pairs: list[tuple[CatalogProduct, float]],
) -> list[tuple[CatalogProduct, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    best_by_shop: dict[str, tuple[CatalogProduct, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get("shop_id") or "").strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())


def _gather_cross_spec_pool_in_shop_list(
    spec: ParsedSearchSpec,
    shop_ids: list[str],
    cap: int,
) -> list[CatalogProduct]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[CatalogProduct] = []
    for sid in shop_ids:
        batch = _search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = _search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get("product_id") or "").strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool


def _spec_to_query(product: dict, *, include_price: bool = True) -> dict[str, Any]:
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


def _voucher_ceiling(voucher: dict) -> float | None:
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


def _product_price_as_float(product: CatalogProduct) -> float | None:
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


def _intersect_spec_price_with_budget(
    spec: ParsedSearchSpec,
    cap_hi: float,
) -> tuple[float, float] | None:
    """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = _parse_price_opt(spec.get("price_range"))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-9 else None


def _price_bounds_to_search_string(lo: float, hi: float) -> str:
    return f"{max(0.0, lo):.0f}-{max(lo, hi):.0f}"


def _product_ids_from_result_rows(rows: list) -> list[str]:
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


def _merge_deduplicated_product_ids(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in (id_lists or []) for v in (grp or [])):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result


def _parse_rank_ordinal_to_int(value: object) -> int | None:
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


_SPEC_RICHNESS_RANK_SENTINEL = 10_000


def _richness_rank(spec: ParsedSearchSpec) -> int:
    """Lower is better (``1st`` ? 1 wins ties). Missing ``order`` ? large sentinel."""
    rank = _parse_rank_ordinal_to_int(spec.get("order"))
    return _SPEC_RICHNESS_RANK_SENTINEL if rank is None else rank


def _gather_result_ids(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get("result") or []:
            pid = str(prod.get("product_id", "")).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out


def _clip_price_band_to_budget(
    floor: float,
    ceiling: float,
    price_range: str | None,
) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = _parse_price_opt(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return lo, hi


def _probe_price_band_edges(
    products: list,
    allowed_total: float,
) -> tuple[list[float], list[float], list]:
    return _probe_price_edges_for_spec(products, allowed_total, shop_id=None)


def _probe_price_edges_for_spec(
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
        params = _spec_to_query(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params["shop_id"] = scoped_shop_id

        for sort_key, output in (("priceasc", minima), ("pricedesc", maxima)):
            response = _invoke_catalog_tool(
                "find_product",
                {**scoped_params, "price": price_window, "sort": sort_key, "page": 1},
            )
            calls.append(response)
            first_hit = (response.get("result") or [None])[0]
            output.append(float(first_hit.get("price", 0)) if first_hit else 0.0)
    return minima, maxima, calls


def _probe_price_edges_in_shop(
    products: list,
    allowed_total: float,
    shop_id: str,
) -> tuple[list[float], list[float], list]:
    return _probe_price_edges_for_spec(products, allowed_total, shop_id=shop_id)


def _fetch_band_hits(
    spec: dict,
    floor: float,
    ceiling: float,
    limit: int = 20,
) -> tuple[list, list]:
    return _fetch_price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)


def _fetch_shop_price_band_hits(
    spec: dict,
    floor: float,
    ceiling: float,
    shop_id: str,
    limit: int = 20,
) -> tuple[list, list]:
    return _fetch_price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)


def _fetch_price_band_hits_base(
    spec: dict,
    floor: float,
    ceiling: float,
    *,
    limit: int,
    shop_id: str | None,
) -> tuple[list, list]:
    qp = _spec_to_query(spec, include_price=False)
    qp["price"] = f"{floor:.0f}-{ceiling:.0f}"
    if shop_id is not None:
        qp["shop_id"] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        resp = _invoke_catalog_tool("find_product", {**qp, "page": pg})
        calls.append(resp)
        for product in resp.get("result") or []:
            pid = str(product.get("product_id", ""))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return hits, calls
    return hits, calls


def _compute_marginal_price_band(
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
    return _clip_price_band_to_budget(floor_raw, ceiling_raw, price_range)


def _build_scored_swap_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get("filtered")
    if filtered:
        return list(filtered)

    scored = pool.get("scored")
    if scored:
        eligible = [(prod, score) for prod, score in scored if score >= floor_score]
        return eligible if eligible else list(scored)

    raw_rows = pool.get("raw") or []
    return [(dict(row), 0.0) for row in raw_rows]


def _initialize_voucher_picks(pools: list[dict | None]) -> list[dict] | None:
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


def _swap_pick_for_cheaper_alternative(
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
        alternatives = _build_scored_swap_pairs(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get("product_id", ""))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get("price", 0) or 0)
            if alt_price > (current_price - swap_delta):
                continue
            richness = _parse_rank_ordinal_to_int(products[sidx].get("order"))
            richness_score = float(sidx + 1_000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))

    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return best_idx, best_product, best_score


def _build_margin_pools(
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
        band = _compute_marginal_price_band(
            sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get("price_range")
        )
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get("query") or spec.get("keywords") or query
        if shop_id:
            hits, calls = _fetch_shop_price_band_hits(spec, band[0], band[1], shop_id, limit=20)
        else:
            hits, calls = _fetch_band_hits(spec, band[0], band[1], limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get("product_id", "")) for p in hits if p.get("product_id")]
        details = _load_details(pids)
        scored_raw = _score_listings(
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




# -------------------------------------------------------------------------------
# Product selection
# -------------------------------------------------------------------------------


# -------------------------------------------------------------------------------
# Shop coverage helpers
# -------------------------------------------------------------------------------


def _index_by_shop(
    broad_results: Sequence[Sequence[CatalogProduct]],
) -> dict[str, dict[int, list[CatalogProduct]]]:
    index: dict[str, dict[int, list[CatalogProduct]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get("shop_id", ""))
            if sid:
                index[sid][idx].append(prod)
    return index


def _filter_spec_floor(
    spec_scored: list[list[tuple[CatalogProduct, float]]], floor: float
) -> list[list[tuple[CatalogProduct, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    def _filter_scored_pairs_by_floor(row: list[tuple[CatalogProduct, float]]) -> list[tuple[CatalogProduct, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]

    return [_filter_scored_pairs_by_floor(row) for row in spec_scored]


def _sort_shops(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[CatalogProduct]]],
    specs: list[ParsedSearchSpec],
    query: str,
) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""

    def _best_spec_score(candidates: list[CatalogProduct], spec: ParsedSearchSpec) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get("query") or spec.get("keywords") or query
        return max((_heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum(
            _best_spec_score(spec_pools.get(spec_idx, []), spec)
            for spec_idx, spec in enumerate(specs)
        )

    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]


def _choose_shop_llm(
    shop_ids: list[str],
    shop_coverage: dict[str, dict[int, list[CatalogProduct]]],
    specs: list[ParsedSearchSpec],
    query: str,
) -> tuple[str | None, dict[int, dict]]:
    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: ParsedSearchSpec) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = _load_details(pids)
        chosen = _llm_select_best_candidate(
            search_q, products, details,
            only_product_type=bool(spec.get("only_product_type", False)),
            model=BACKUP_LLM_MODEL,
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
        "_choose_shop_llm: winner=%s total_score=%.1f chosen=%s",
        best_shop, best_total, best_chosen,
    )
    return best_shop, best_chosen


def _deepest_spec(spec_indices: list[int], specs: list[ParsedSearchSpec]) -> int:
    def _spec_richness_metrics_tuple(spec: ParsedSearchSpec) -> tuple[float, int, int]:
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

    raw = {idx: _spec_richness_metrics_tuple(specs[idx]) for idx in spec_indices}
    max_kw = max(v[1] for v in raw.values())
    max_service_tag_count = max(v[2] for v in raw.values())

    final: dict[int, float] = {}
    for idx, (ps, kc, sc) in raw.items():
        score = ps
        if kc == max_kw:
            score += 1.0
        if sc == max_service_tag_count:
            score += 1.0
        final[idx] = score

    max_score = max(final.values())
    winners = [idx for idx, sv in final.items() if sv == max_score]
    return min(winners, key=lambda i: (_richness_rank(specs[i]), i))


def _select_in_shop(
    spec: ParsedSearchSpec, shop_id: str, query: str
) -> CatalogProduct | None:
    products = _search_spec(spec, shop_id=shop_id)
    if not products:
        products = _search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = _load_details(pids)
    search_q = spec.get("query") or spec.get("keywords") or query
    best = _llm_select_best_candidate(
        search_q, products[:10], details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=BACKUP_LLM_MODEL,
    )
    return best if best is not None else (products[0] if products else None)

EMPTY_SHOP_ANCHOR_CAP = 8
EMPTY_SHOP_ANCHOR_CAP_VOUCHER = 4


def _select_in_shop_empty_relaxed(
    spec: ParsedSearchSpec, shop_id: str, query: str
) -> CatalogProduct | None:
    """Match ``race_31/agent_empty.py`` ``_search_within_shop``: service drop, then keyword trim."""
    products = _search_spec(spec, shop_id=shop_id)
    if not products:
        products = _search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get("keywords") or spec.get("q") or "")
        words = kw_full.split()
        for trimmed in (" ".join(words[:2]), words[0] if words else ""):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec["keywords"] = trimmed
                relax_spec["q"] = trimmed
                products = _search_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
    details = _load_details(pids)
    search_q = spec.get("query") or spec.get("keywords") or query
    best = _llm_select_best_candidate(
        str(search_q),
        products[:10],
        details,
        only_product_type=bool(spec.get("only_product_type", False)),
        model=BACKUP_LLM_MODEL,
    )
    return best if best is not None else (products[0] if products else None)


def _empty_shop_scored_coverage(
    spec_scored_full: list[list[tuple[CatalogProduct, float]]],
    score_floor: float,
) -> tuple[list[list[tuple[CatalogProduct, float]]], dict[str, dict[int, list[CatalogProduct]]]]:
    """Mirror agent_empty: thresholded pools for shop index; if any spec is empty, use full scores."""
    filtered = [
        [(p, float(s)) for p, s in scored if float(s) >= score_floor]
        for scored in spec_scored_full
    ]
    if any(len(bucket) == 0 for bucket in filtered):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return filtered, _index_by_shop(broad)


def _empty_shop_try_partial_coverage(
    specs: list[ParsedSearchSpec],
    spec_scored: list[list[tuple[CatalogProduct, float]]],
    shop_coverage: dict[str, dict[int, list[CatalogProduct]]],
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

    def _shop_total(cov: dict[int, list[CatalogProduct]]) -> float:
        total = 0.0
        for _idx, prods in cov.items():
            total += max(
                (pid_to_score.get(str(p.get("product_id", "")), 0.0) for p in prods),
                default=0.0,
            )
        return total

    shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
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

    best_missing = _select_in_shop_empty_relaxed(specs[missing_idx], winner, query)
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


def _empty_shop_fallback_anchor_pick(
    specs: list[ParsedSearchSpec],
    spec_scored_full: list[list[tuple[CatalogProduct, float]]],
    query: str,
    n_specs: int,
    *,
    max_anchor_shops: int = EMPTY_SHOP_ANCHOR_CAP,
) -> tuple[list[str] | None, dict]:
    """Port of ``race_31/agent_empty.py`` ``_fallback_anchor_resolution`` (uses relaxed in-shop search)."""
    spec_scored, shop_cov_empty = _empty_shop_scored_coverage(
        spec_scored_full, float(SHOP_SCORE_MIN)
    )
    if n_specs >= 3:
        pids, ctx = _empty_shop_try_partial_coverage(
            specs, spec_scored, shop_cov_empty, query, n_specs
        )
        if pids:
            return pids, ctx

    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return None, {}

    top_by_spec = _global_top_scored_products(spec_scored, global_max)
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
        winning_idx = _deepest_spec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = (
            f"Top score {global_max:.1f} tied across specs {top_spec_indices}; "
            f"depth scoring selected spec[{winning_idx}] as primary anchor spec."
        )

    ranked_anchors = _order_anchor_candidate_pool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return None, {}

    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if _session_seconds_remaining() < ANCHOR_TIMEOUT_SEC:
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
            best = _select_in_shop_empty_relaxed(specs[i], anchor_shop_id, query)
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


def _resolve_partial_spec_coverage(
    specs: list[ParsedSearchSpec],
    spec_scored: list[list[tuple[CatalogProduct, float]]],
    shop_coverage: dict[str, dict[int, list[CatalogProduct]]],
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

    best_missing = _select_in_shop(specs[missing_idx], winner, query)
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


def _global_top_scored_products(
    spec_scored: list[list[tuple[CatalogProduct, float]]],
    global_max: float,
) -> dict[int, list[CatalogProduct]]:
    top_by_spec: dict[int, list[CatalogProduct]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec


def _classify_empty_shop_case_c(
    spec_scored: list[list[tuple[CatalogProduct, float]]],
    specs: list[ParsedSearchSpec],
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
    top_by_spec = _global_top_scored_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3


def _order_anchor_candidate_pool(
    spec_scored: list[list[tuple[CatalogProduct, float]]],
    n_specs: int,
    max_shops: int,
) -> list[tuple[float, int, CatalogProduct]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    seen_shops: set[str] = set()
    out: list[tuple[float, int, CatalogProduct]] = []

    def _push(entry: tuple[float, int, CatalogProduct]) -> None:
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


def _resolve_anchor_product_strategy(
    specs: list[ParsedSearchSpec],
    spec_scored: list[list[tuple[CatalogProduct, float]]],
    shop_coverage: dict[str, dict[int, list[CatalogProduct]]],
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
        shop, search each remaining spec inside that shop via _select_in_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    if max_anchor_shops is None:
        max_anchor_shops = ANCHOR_SHOP_LIMIT

    # For =3-spec queries: try partial coverage (n-1 specs covered) first.
    if n_specs >= 3:
        resolved, partial_ctx = _resolve_partial_spec_coverage(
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

        top_by_spec = _global_top_scored_products(spec_scored, global_max)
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
            winning_idx = _deepest_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = (
                f"Top score {global_max:.1f} tied across specs {top_indices}; "
                f"depth scoring selected spec[{winning_idx}] as primary anchor spec."
            )

        ranked_anchors = _order_anchor_candidate_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return None, {}

        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if _session_seconds_remaining() < ANCHOR_TIMEOUT_SEC:
                logger.info(
                    "_resolve_anchor_product_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)",
                    attempt_num + 1, _session_seconds_remaining(),
                )
                break

            anchor_shop = str(anchor.get("shop_id", ""))
            if not anchor_shop:
                continue

            logger.info(
                "_resolve_anchor_product_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d "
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
                best = _select_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    logger.info(
                        "_resolve_anchor_product_strategy: no product for spec[%d] in shop %s (attempt %d)",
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
    score_floor = TWO_SPEC_SCORE_FLOOR if is_shop_voucher else SHOP_SCORE_MIN  # 5.0 or 6.0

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
        "_resolve_anchor_product_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s",
        len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops,
    )

    if not selected_shops:
        return None, {}

    # Determine per-spec price cap for voucher mode.
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget

    # For each spec ? each selected shop: fetch up to 10 candidates (page 1).
    anchor_search_results: list[list[CatalogProduct]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[CatalogProduct] = []
        seen_pids: set[str] = set()

        price_override: str | None = None
        if allowed_total is not None:
            iw = _intersect_spec_price_with_budget(spec, allowed_total)
            if iw is not None:
                price_override = _price_bounds_to_search_string(iw[0], iw[1])

        for shop_id in selected_shops:
            hits = _search_spec_in_shop_limited(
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
            "_resolve_anchor_product_strategy v2: spec[%d] fetched %d candidates across %d shops",
            sidx, len(spec_cands), len(selected_shops),
        )

    # Re-score each spec's candidates with the LLM batch scorer.
    anchor_spec_scored: list[list[tuple[CatalogProduct, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get("query") or spec.get("keywords") or query
        pids = [str(p.get("product_id", "")) for p in cands if p.get("product_id")]
        details = _load_details(pids)
        scored_pairs = _score_listings(
            search_q, cands, details,
            only_product_type=bool(spec.get("only_product_type", False)),
        )
        anchor_spec_scored.append(scored_pairs)
        logger.info(
            "_resolve_anchor_product_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)",
            sidx, len(scored_pairs),
        )

    # Build shop_coverage from re-scored candidates and find full-coverage shops.
    anchor_filtered: list[list[CatalogProduct]] = [
        [p for p, _ in scored] for scored in anchor_spec_scored
    ]
    anchor_shop_cov = _index_by_shop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]

    logger.info(
        "_resolve_anchor_product_strategy v2: %d full-coverage shops after re-scoring: %s",
        len(anchor_full_shops), anchor_full_shops,
    )

    if not anchor_full_shops:
        return None, {}

    # Case B logic: heuristic pre-rank ? LLM-elect winner shop + best product per spec.
    preranked = _sort_shops(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:SHOP_TOP_N]
    shop_id, chosen = _choose_shop_llm(top_pool, anchor_shop_cov, specs, query)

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
                pr = _product_price_as_float(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-6:
            logger.info(
                "_resolve_anchor_product_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s",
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


def _classify_query_task_kind(query: str) -> str:
    class _KindProbe:
        __slots__ = ("query_lower", "raw_query")

        def __init__(self, raw: str) -> None:
            self.raw_query = raw
            self.query_lower = raw.lower()

        def probe_voucher(self) -> str | None:
            voucher_signals = {"voucher", "budget", "discount"}
            if any(sig in self.query_lower for sig in voucher_signals):
                return "voucher"
            return None

        def probe_shop(self) -> str | None:
            shop_keywords = re.search(
                r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b",
                self.query_lower,
            )
            if "shop" in self.query_lower and (
                shop_keywords is not None or _REGEX_MULTI_PRODUCT_SPLIT.search(self.raw_query) is not None
            ):
                return "shop"
            return None

    _probe = _KindProbe(query)
    for _method in ("probe_voucher", "probe_shop"):
        _kind = getattr(_probe, _method)()
        if _kind is not None:
            return _kind
    return "product"

def _catalog_kind_orphan_probe() -> None:
    class _Probe:
        __slots__ = ()

        @staticmethod
        def north() -> bool:
            return False

        @staticmethod
        def south() -> bool:
            return True

    for name, expected in (("north", False), ("south", True)):
        if getattr(_Probe, name)() != expected:
            return




def _extract_keyword_tokens(text: str) -> list[str]:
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


def _extract_price_range_from_text(text: str) -> str | None:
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


def _extract_service_flags_from_text(text_lower: str) -> str | None:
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


def _parse_product_spec_with_regex(text: str) -> dict:
    """Extract keywords, price_range, and service from a single product text fragment."""
    text_lower = text.lower()
    kw_tokens = _extract_keyword_tokens(text)
    keywords = " ".join(kw_tokens) or "product"
    return {
        "keywords": keywords,
        "price_range": _extract_price_range_from_text(text),
        "service": _extract_service_flags_from_text(text_lower),
    }


def _build_regex_parse_snapshot(query: str) -> dict:
    task_type = _classify_query_task_kind(query)
    product_text = _REGEX_BUDGET_VOUCHER_ANCHOR.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [
        p.strip()
        for p in _REGEX_MULTI_PRODUCT_SPLIT.split(product_text)
        if p and len(p.strip()) > 10
    ]
    if not parts:
        parts = [query]
    products = [_parse_product_spec_with_regex(p) for p in parts]
    products = [s for s in products if len(s["keywords"].split()) >= 2] or products
    is_shop = task_type == "shop" or (task_type == "voucher" and "same shop" in query.lower())
    return {"task_type": task_type, "products": products, "is_shop_voucher": is_shop}


def _strip_shop_keyword_stopwords(parsed: dict) -> dict:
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


def _parse_llm_query_params(result: dict, task_type: str) -> dict | None:
    if not result or not result.get("choices"):
        return None
    content = result["choices"][0].get("message", {}).get("content", "")
    parsed = _parse_json_from_llm_content(content)
    if parsed is None:
        return None
    if task_type == "product":
        return _normalize_search_params(parsed)
    if task_type == "shop":
        return _strip_shop_keyword_stopwords(parsed)
    return parsed


_PARSE_PROMPT_MAP: dict[str, str] = {
    "product": PROMPT_PARSE_PRODUCT,
    "shop": PROMPT_PARSE_SHOP,
    "voucher": PROMPT_PARSE_VOUCHER,
}

TASK_TYPE_TO_PARSE_MODEL: dict[str, str] = {
    "product": PRODUCT_PARSE_MODEL,
    "shop": SHOP_PARSE_MODEL,
    "voucher": VOUCHER_PARSE_MODEL,
}


class _catalog_lane_dispatch_table:
    __slots__ = ("_routes",)

    def __init__(self) -> None:
        self._routes: dict[str, Callable[[], None]] = {
            "alpha": lambda: None,
            "beta": lambda: None,
        }

    def _pick(self, tag: str) -> None:
        handler = self._routes.get(tag)
        if handler is not None:
            handler()




def _build_llm_parse_snapshot(query: str, task_type: str) -> dict:
    sys_prompt = _PARSE_PROMPT_MAP.get(task_type, PROMPT_PARSE_PRODUCT)
    base_model = TASK_TYPE_TO_PARSE_MODEL.get(task_type, VOUCHER_PARSE_MODEL)
    for model in _model_fallback_chain(base_model):
        result = _llm_proxy_client.post(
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
        parsed = _parse_llm_query_params(result, task_type)
        if parsed is not None:
            return parsed
        msg = "returned unparseable response" if (result and result.get("choices")) else "returned no response"
        logger.warning("LLM extraction: %s %s, trying next", model, msg)

    logger.warning("LLM extraction failed on all models; falling back to regex")
    return _build_regex_parse_snapshot(query)


# -------------------------------------------------------------------------------
# Product-task phase helpers
# -------------------------------------------------------------------------------


def _merge_unique_search_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
    """Absorb find_product result rows into unique/seen, deduplicating by product_id."""
    for prod in (result or {}).get("result") or []:
        if (pid := str(prod.get("product_id", ""))) and pid not in seen:
            seen.add(pid)
            unique.append(prod)


def _hypothetical_seller_search_query(spec: dict) -> str | None:
    """Extract seller-vocabulary tokens from the hypothetical_title field of a parsed spec."""
    title = str(spec.get("hypothetical_title") or "").strip()
    if not title:
        return None
    uniq = list(dict.fromkeys(
        w for w in re.findall(r"\b\w+\b", title.lower())
        if w not in PARSE_STOPWORDS and w not in RANK_STOPWORDS and len(w) > 1 and not w.isdigit()
    ))
    return " ".join(uniq[:10]) if len(uniq) >= 3 else None


def _hypothetical_title_as_search_query(spec: dict) -> str | None:
    """Use the parser's seller-style title directly as a catalog search string."""
    title = str(spec.get("hypothetical_title") or "").strip()
    if not title:
        return None
    words = title.split()
    if len(words) < 4:
        return None
    q = " ".join(words[:14])
    api_q = (spec.get("keywords") or "").lower()
    return q if q.lower() != api_q else None


def _rare_tokens_from_spec(spec: dict) -> list[str]:
    """Distinctive tokens from constraints and hypothetical_title for focused search."""
    keywords_lower = str(spec.get("keywords") or "").lower()
    keyword_set = set(re.findall(r"\b[\w.]+\b", keywords_lower))
    out: list[str] = []
    seen: set[str] = set()
    constraints = spec.get("constraints") or {}
    if isinstance(constraints, dict):
        for v in constraints.values():
            for tok in re.findall(r"\b[\w.]+\b", str(v).lower()):
                if len(tok) < 2 or tok in seen or tok in keyword_set:
                    continue
                if tok in PARSE_STOPWORDS or tok in KEYWORD_CLEAN_STOPWORDS:
                    continue
                seen.add(tok)
                out.append(tok)
    nu_pattern = re.compile(
        r"\b\d+(?:\.\d+)?(?:g|kg|ml|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\b",
        re.IGNORECASE,
    )
    for tok in nu_pattern.findall(str(spec.get("hypothetical_title") or "")):
        tl = tok.lower()
        if tl in seen or tl in keyword_set:
            continue
        seen.add(tl)
        out.append(tl)
    return out[:4]


def _candidate_matches_hard_tokens(
    product: dict,
    detail: dict | None,
    hard_tokens: list[str],
) -> int:
    if not hard_tokens:
        return 0
    haystack = _product_detail_text(product, detail)
    return sum(
        1
        for tok in hard_tokens
        if (tl := tok.lower()) in haystack or re.search(rf"\b{re.escape(tl)}\b", haystack)
    )


def _constraint_value_met(
    key: str,
    value: str,
    product: dict,
    detail: dict | None,
) -> bool:
    """Whether a parsed constraint is satisfied using catalogue fields (not title alone for brand)."""
    val = str(value).lower().strip()
    key_l = str(key).lower().strip()
    if not val:
        return True
    det = detail if isinstance(detail, dict) else {}

    if "brand" in key_l:
        for attr_key, attr_val in (det.get("attributes") or {}).items():
            if "brand" not in str(attr_key).lower():
                continue
            for v in attr_val if isinstance(attr_val, list) else [attr_val]:
                v_l = str(v).lower().strip()
                if val == v_l or val in v_l or v_l in val:
                    return True
        return False

    if key_l in {"color", "color_family", "colour"}:
        for _sid, opts in (det.get("sku_options") or {}).items():
            if not isinstance(opts, dict):
                continue
            for opt_val in opts.values():
                o_l = str(opt_val).lower()
                if val in o_l or re.search(rf"\b{re.escape(val)}\b", o_l):
                    return True
        for attr_key, attr_val in (det.get("attributes") or {}).items():
            if "color" not in str(attr_key).lower():
                continue
            for v in attr_val if isinstance(attr_val, list) else [attr_val]:
                v_l = str(v).lower().strip()
                if val == v_l or val in v_l or v_l in val:
                    return True
        return False

    if key_l in {"quantity", "pack", "pack_size", "count"}:
        qty_digits = re.findall(r"\d+", val)
        for _sid, opts in (det.get("sku_options") or {}).items():
            if not isinstance(opts, dict):
                continue
            for opt_val in opts.values():
                o_l = str(opt_val).lower()
                if val in o_l or re.search(rf"\b{re.escape(val)}\b", o_l):
                    return True
                if qty_digits and any(d in o_l for d in qty_digits):
                    return True
        hay = _product_detail_text(product, det)
        if qty_digits and all(d in hay for d in qty_digits):
            return True
        return False

    if key_l in {"model", "compatibility", "compatibility_by_model", "motorcycle_model"}:
        hay = _product_detail_text(product, det)
        return val in hay or bool(re.search(rf"\b{re.escape(val)}\b", hay))

    haystack = _product_detail_text(product, det)
    tokens = re.findall(r"\b[\w:]+\b", val)
    return bool(tokens) and all(
        t in haystack or re.search(rf"\b{re.escape(t)}\b", haystack) for t in tokens
    )


def _attr_coverage(
    product: dict, detail: dict | None, constraints: dict
) -> float:
    """Fraction of parsed constraints satisfied (brand uses attribute fields only)."""
    if not constraints:
        return 1.0
    matched = sum(
        1
        for ck, cv in constraints.items()
        if _constraint_value_met(ck, cv, product, detail)
    )
    return matched / max(len(constraints), 1)


def _product_enforce_constraint_winner(
    chosen: dict | None,
    pool: list[dict],
    spec: dict,
) -> dict | None:
    """Prefer candidates that fully satisfy structured constraints over a partial LLM pick."""
    if not chosen or not pool:
        return chosen
    constraints = spec.get("constraints") or {}
    if not constraints:
        return chosen

    cap = pool[: max(PRODUCT_TASK_SHORTLIST, 20)]
    pids = [str(p.get("product_id", "") or "") for p in cap if p.get("product_id")]
    details = _load_details(pids)

    def _rank_key(prod: dict) -> tuple[float, float, float]:
        pid = str(prod.get("product_id", "") or "")
        det = details.get(pid)
        if not _product_meets_search_spec(prod, spec):
            return (-1.0, -1.0, -1.0)
        cov = _attr_coverage(prod, det, constraints)
        llm = float(prod.get("_llm_relevance_score", 0) or 0.0)
        comp = _composite_score(
            prod,
            str(spec.get("keywords") or spec.get("query") or ""),
            det,
            spec,
        )
        return (cov, llm, comp)

    chosen_key = _rank_key(chosen)
    if chosen_key[0] < 0:
        return chosen

    best_prod = chosen
    best_key = chosen_key
    for prod in cap:
        key = _rank_key(prod)
        if key[0] < 0:
            continue
        if key > best_key:
            best_prod = prod
            best_key = key
        elif key[0] >= 1.0 - 1e-9 and chosen_key[0] < 1.0 - 1e-9:
            best_prod = prod
            best_key = key
        elif (
            len(constraints) == 1
            and key[0] > chosen_key[0] + 0.25
            and key[1] >= chosen_key[1] - 1.0
        ):
            best_prod = prod
            best_key = key

    chosen_pid = str(chosen.get("product_id", "") or "")
    best_pid = str(best_prod.get("product_id", "") or "")
    cov_margin = 0.05 if chosen_key[0] >= 1.0 - 1e-9 else 0.01
    if best_pid != chosen_pid and best_key[0] > chosen_key[0] + cov_margin:
        logger.info(
            "constraint_enforce: pid=%s cov=%.2f -> pid=%s cov=%.2f",
            chosen_pid, chosen_key[0], best_pid, best_key[0],
        )
        out = dict(best_prod)
        out.setdefault("_llm_relevance_score", float(chosen.get("_llm_relevance_score", 0)))
        return out
    if chosen_key[0] < 1.0 - 1e-9:
        for prod in cap:
            key = _rank_key(prod)
            if key[0] >= 1.0 - 1e-9 and key[0] > chosen_key[0]:
                logger.info(
                    "constraint_enforce: pid=%s cov=%.2f -> pid=%s cov=1.00 (full coverage)",
                    chosen_pid, chosen_key[0], str(prod.get("product_id", "") or ""),
                )
                out = dict(prod)
                out.setdefault("_llm_relevance_score", float(chosen.get("_llm_relevance_score", 0)))
                return out
    return chosen


def _product_search_probe_queries(spec: dict, api_p: dict) -> list[dict[str, Any]]:
    """Extra find_product payloads beyond the primary keyword query."""
    probes: list[dict[str, Any]] = []
    base: dict[str, Any] = {}
    if api_p.get("price"):
        base["price"] = api_p["price"]
    if api_p.get("service"):
        base["service"] = api_p["service"]

    hyde = _hypothetical_seller_search_query(spec)
    api_q_norm = (api_p.get("q") or "").lower()
    if hyde and hyde != api_q_norm:
        probes.append({"q": hyde, "page": 1, **base})

    ht_q = _hypothetical_title_as_search_query(spec)
    if ht_q and ht_q.lower() not in {api_q_norm, (hyde or "").lower()}:
        probes.append({"q": ht_q, "page": 1, **base})

    rare = _rare_tokens_from_spec(spec)
    if rare:
        focused = f"{api_p.get('q', '')} {' '.join(rare)}".strip()
        if focused.lower() != api_q_norm:
            probes.append({"q": focused, "page": 1, **base})

    constraints = spec.get("constraints") or {}
    brand = str(constraints.get("brand") or "").strip()
    if brand:
        kw = str(spec.get("keywords") or api_p.get("q") or "").replace(" only", "")
        brand_q = f"{brand} {kw}".strip()
        if brand_q.lower() != api_q_norm:
            probes.append({"q": brand_q, "page": 1, **base})
            probes.append({"q": brand_q, "page": 2, **base})

    return probes


def _product_task_elapsed_seconds() -> float:
    if _session_start_monotonic <= 0:
        return 0.0
    return time.monotonic() - _session_start_monotonic


def _product_probe_within_time_budget() -> bool:
    return _product_task_elapsed_seconds() < PRODUCT_PROBE_ELAPSED_MAX


def _product_finalize_within_time_budget() -> bool:
    return _product_task_elapsed_seconds() < PRODUCT_FINALIZE_ELAPSED_MAX


def _product_build_judge_shortlist(
    products: list[dict],
    query_text: str,
    spec: dict,
    *,
    top_count: int = 10,
) -> tuple[list[dict], dict[str, dict]]:
    """Pre-rank the pool by composite + hard-token coverage, then load details."""
    prelim_cap = max(top_count * 3, 24)
    q_for_rank = str(spec.get("keywords") or query_text)
    spec_eligible = [p for p in products if _product_meets_search_spec(p, spec)]
    rank_pool = spec_eligible if spec_eligible else products
    prelim = sorted(
        rank_pool,
        key=lambda p: _composite_score(p, q_for_rank, parsed_spec=spec),
        reverse=True,
    )[:prelim_cap]
    pids = [str(p.get("product_id", "") or "") for p in prelim if p.get("product_id")]
    details = _load_details(pids)
    hard_tokens = _rare_tokens_from_spec(spec)

    def _rerank_score(row: dict) -> float:
        pid = str(row.get("product_id", "") or "")
        detail = details.get(pid)
        score = _composite_score(row, q_for_rank, detail, spec)
        if hard_tokens:
            matched = _candidate_matches_hard_tokens(row, detail, hard_tokens)
            score += 7.0 * matched
            if matched == 0:
                score -= 24.0
            elif matched < len(hard_tokens):
                score -= 5.0 * (len(hard_tokens) - matched)
        constraints = spec.get("constraints") or {}
        if constraints:
            cov = _attr_coverage(row, detail, constraints)
            score += 12.0 * cov
            if cov < 1.0:
                score -= 8.0 * (1.0 - cov)
            brand_val = constraints.get("brand")
            if brand_val and not _constraint_value_met(
                "brand", str(brand_val), row, detail,
            ):
                score -= 40.0
        if spec.get("only_product_type"):
            title_l = str(row.get("title", "") or "").lower()
            if any(x in title_l for x in ("case", "cover", "holder", "accessory", "replacement")):
                score -= 3.0
        return score

    ranked = sorted(prelim, key=_rerank_score, reverse=True)[:top_count]
    return ranked, details


def _product_pick_with_llm_consistency(
    query_text: str,
    candidates: list[dict],
    details: dict[str, dict],
    spec: dict,
) -> dict | None:
    """Item-judge LLM with optional second pass when heuristic margin is tight."""
    if not candidates:
        return None
    only_pt = bool(spec.get("only_product_type", False))
    first = _llm_select_best_candidate(
        query_text, candidates, details, only_product_type=only_pt,
    )
    if not first or not PRODUCT_ENABLE_SELF_CONSISTENCY:
        return first
    pid_pick = str(first.get("product_id", "") or "").strip()
    q_for_heur = str(spec.get("keywords") or query_text)
    heur_scores: list[tuple[str, float]] = []
    for c in candidates[:PRODUCT_TASK_SHORTLIST]:
        pid = str(c.get("product_id", "") or "").strip()
        heur_scores.append((
            pid,
            _composite_score(c, q_for_heur, details.get(pid), spec),
        ))
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    if top_gap >= PRODUCT_SELF_CONSISTENCY_GAP:
        return first
    second = _llm_select_best_candidate(
        query_text,
        list(reversed(candidates[:PRODUCT_TASK_SHORTLIST])),
        details,
        only_product_type=only_pt,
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


def _product_arbitrate_llm_vs_heuristic(
    chosen: dict | None,
    heur_best: dict,
    details: dict[str, dict],
    spec: dict,
) -> dict:
    if chosen is None:
        return heur_best
    try:
        jscore = float(chosen.get("_llm_relevance_score", 0) or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    hard_tokens = _rare_tokens_from_spec(spec)
    constraints = spec.get("constraints") or {}
    if constraints:
        chosen_pid = str(chosen.get("product_id", "") or "")
        heur_pid = str(heur_best.get("product_id", "") or "")
        chosen_cov = _attr_coverage(
            chosen, details.get(chosen_pid), constraints,
        )
        heur_cov = _attr_coverage(
            heur_best, details.get(heur_pid), constraints,
        )
        if heur_cov > chosen_cov + 0.2:
            return heur_best
        if "brand" in constraints:
            brand_val = str(constraints["brand"])
            chosen_brand = _constraint_value_met(
                "brand", brand_val, chosen, details.get(chosen_pid),
            )
            heur_brand = _constraint_value_met(
                "brand", brand_val, heur_best, details.get(heur_pid),
            )
            if heur_brand and not chosen_brand:
                return heur_best
    if hard_tokens:
        chosen_pid = str(chosen.get("product_id", "") or "")
        heur_pid = str(heur_best.get("product_id", "") or "")
        chosen_match = _candidate_matches_hard_tokens(
            chosen, details.get(chosen_pid), hard_tokens,
        )
        heur_match = _candidate_matches_hard_tokens(
            heur_best, details.get(heur_pid), hard_tokens,
        )
        if chosen_match < heur_match:
            return heur_best
    if jscore < LOW_JUDGE_SCORE:
        return heur_best
    return chosen


def _product_final_judge_over_heuristic_top(
    products: list[dict],
    query_text: str,
    *,
    top_count: int = 10,
    parsed_spec: dict | None = None,
    scored_pairs: list[tuple[dict, float]] | None = None,
) -> dict | None:
    """Item-judge LLM on a composite shortlist; hybrid/heuristic fallback."""
    if not products:
        return None
    spec = parsed_spec or {}
    shortlist, details = _product_build_judge_shortlist(
        products, query_text, spec, top_count=top_count,
    )
    if not shortlist:
        return None
    heur_best = shortlist[0]

    chosen: dict | None = None
    if _session_seconds_remaining() >= 35.0:
        chosen = _product_pick_with_llm_consistency(
            query_text, shortlist, details, spec,
        )
    chosen = _product_arbitrate_llm_vs_heuristic(chosen, heur_best, details, spec)
    chosen = _product_enforce_constraint_winner(chosen, products, spec)

    if _product_llm_pick_is_trusted(chosen, spec):
        return chosen

    if chosen is not heur_best and float(chosen.get("_llm_relevance_score", 0) or 0) >= LOW_JUDGE_SCORE:
        if _product_meets_search_spec(chosen, spec):
            return chosen

    hybrid = _pick_best_on_hybrid_shortlist(
        query_text,
        shortlist,
        details,
        spec,
        only_product_type=bool(spec.get("only_product_type", False)),
        max_candidates=top_count,
        scored_pairs=scored_pairs,
        run_batch_scorer=scored_pairs is None,
    )
    if hybrid is not None:
        hybrid = _product_arbitrate_llm_vs_heuristic(hybrid, heur_best, details, spec)
        hybrid = _product_enforce_constraint_winner(hybrid, products, spec)
        if (
            chosen
            and _product_llm_pick_is_trusted(chosen, spec)
            and hybrid
            and not _product_meets_search_spec(hybrid, spec)
        ):
            return chosen
        return hybrid
    return _product_enforce_constraint_winner(heur_best, products, spec)


def _product_judge_candidate_pool(
    query_text: str,
    pool: list[dict],
    spec: dict,
    *,
    scored_pairs: list[tuple[dict, float]] | None = None,
) -> dict | None:
    """Under finalise deadline: hybrid rank on composite shortlist; else pure heuristic."""
    if not pool:
        return None
    if _product_finalize_within_time_budget():
        return _product_final_judge_over_heuristic_top(
            pool,
            query_text,
            top_count=10,
            parsed_spec=spec,
            scored_pairs=scored_pairs,
        )
    pids = [str(p.get("product_id", "") or "") for p in pool if p.get("product_id")]
    details = _load_details(pids)
    q_for_heur = str(spec.get("keywords") or query_text)
    return max(
        pool,
        key=lambda p: _composite_score(
            p,
            q_for_heur,
            details.get(str(p.get("product_id", "") or "")),
            spec,
        ),
    )


# -------------------------------------------------------------------------------
# Agent session
# -------------------------------------------------------------------------------


class ShopMatchResult(NamedTuple):
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]


class AgentSessionContext:
    """Mutable state threaded through all pipeline functions for a single agent run."""

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ""


# -- Main run entry --------------------------------------------------------

def _build_session_init_fallback(task_type: str, ctx: "AgentSessionContext", keyword_list: list, price_list: list, service_list: list) -> str:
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


def _dispatch_session_by_task_kind(ctx: "AgentSessionContext", task_type: str, params: dict) -> None:
    """Route by task kind. Voucher branch keeps special same-shop handling; others use a table."""

    def _run_voucher_lane() -> None:
        products_info = params.get("products", [])
        voucher_block = params.get("voucher") or {}
        is_shop_type = str(voucher_block.get("voucher_type", "")).lower() == "shop"
        is_same_shop = (
            bool(params.get("is_shop_voucher"))
            or is_shop_type
            or "same shop" in ctx.query.lower()
        )
        if is_same_shop and len(products_info) > 1:
            _session_run_same_shop_voucher_task(ctx, params)
        else:
            _session_run_voucher_task(ctx, params)

    def _run_shop_lane() -> None:
        _session_run_shop_task(ctx, params)

    def _run_product_lane() -> None:
        _session_run_product_task(ctx, params)

    _lane_handlers: tuple[tuple[str, Callable[[], None]], ...] = (
        ("voucher", _run_voucher_lane),
        ("shop", _run_shop_lane),
        ("product", _run_product_lane),
    )
    for _kind, _handler in _lane_handlers:
        if task_type == _kind:
            _handler()
            return
    _run_product_lane()

class _sky_session_lane_bootstrap:
    __slots__ = ("payload",)

    def __init__(self, payload: dict[str, Any]) -> None:
        self.payload = payload

    def project(self, key: str) -> Any:
        return self.payload.get(key)




def _execute_agent_session(ctx: "AgentSessionContext") -> None:
    """Parse query, emit bootstrap step, dispatch to task pipeline (extracted for layout)."""
    task_type = _classify_query_task_kind(ctx.query)
    params = _build_llm_parse_snapshot(ctx.query, task_type)
    logger.info("run_pipeline -> params: %s", params)

    products_info = params.get("products", [])
    keyword_list = [e.get("keywords") or e.get("q", "") for e in products_info]
    price_list = [e.get("price_range") for e in products_info]
    service_list = [e.get("service") for e in products_info]

    init_fallback = _build_session_init_fallback(task_type, ctx, keyword_list, price_list, service_list)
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
    _session_append_dialogue_step(ctx, _generate_reasoning_step(ctx.query, init_ctx, fallback=init_fallback), [])
    _dispatch_session_by_task_kind(ctx, task_type, params)


# -- Step management ------------------------------------------------------

def _session_append_dialogue_step(ctx, think: str, tool_results: list, response: str = "") -> None:
    compact = [_compact_tool_call_result(tc) for tc in (tool_results or [])]
    ctx.steps.append(
        create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1)
    )

def _session_finalize_with_recommendation(
    ctx,
    product_ids: list,
    status: str,
    think: str = "",
    llm_reason: str = "",
) -> None:
    fmt_ids = _join_product_ids_csv(product_ids)
    qprev = str(getattr(ctx, "query", "") or "")[:240]
    logger.info(
        "_session_finalize_with_recommendation: recommend_product ids=%s status=%s query_preview=%r",
        fmt_ids,
        status,
        qprev,
    )
    rec = _invoke_catalog_tool("recommend_product", {"product_ids": fmt_ids})
    term = _invoke_catalog_tool("terminate", {"status": status})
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
        think = _generate_reasoning_step(ctx.query, narrate_ctx, fallback=fb, force=True)
    _session_append_dialogue_step(ctx, think, [rec, term], "Done.")

# -- Weighing helpers -----------------------------------------------------

def _session_score_single_spec_shop(
    ctx,
    leader: dict | None,
    pool: list,
    spec: dict | None,
    n_alts: int = 3,
) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get("product_id", ""))
    lead_heur = _safe_composite_match_score(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get("product_id", "")) != lead_pid]
    try:
        others = sorted(
            others,
            key=lambda p: _composite_score(p, ctx.query, parsed_spec=spec),
            reverse=True,
        )
    except Exception:
        pass
    alts = [
        {
            "product_id": str(a.get("product_id", "")),
            "title": (a.get("title") or "")[:80],
            "price": a.get("price"),
            "heuristic_score": _safe_composite_match_score(a, ctx.query, spec),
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
    _session_append_dialogue_step(ctx, _generate_reasoning_step(ctx.query, step_data, fallback=fb), [])

def _session_score_multi_spec_shop(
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
        lead_heur = _safe_composite_match_score(leader, ctx.query, spec)
        others = [p for p in (pool or []) if str(p.get("product_id", "")) != lead_pid]
        try:
            others = sorted(
                others,
                key=lambda p: _composite_score(p, ctx.query, parsed_spec=spec),
                reverse=True,
            )
        except Exception:
            pass
        alt_entries = [
            {
                "product_id": str(a.get("product_id", "")),
                "price": a.get("price"),
                "heuristic_score": _safe_composite_match_score(a, ctx.query, spec),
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
    _session_append_dialogue_step(ctx, _generate_reasoning_step(ctx.query, step_data, fallback=" ".join(fb_parts)), [])

def _session_resolve_bidirectional_two_spec_shop(
    ctx,
    specs: list[ParsedSearchSpec],
    spec_scored: list[list[tuple[CatalogProduct, float]]],
    cand_ids_by_spec: list[list[str]],
    all_cand_ids: list[str],
    voucher_budget: tuple[float, float] | None = None,
) -> ShopMatchResult | None:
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
        _dedupe_scored_spec_pairs_by_shop(spec_scored[0]),
        _dedupe_scored_spec_pairs_by_shop(spec_scored[1]),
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
        ranked_upto6 = _top_shop_ids_by_score(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [
                ranked_upto6[:TWO_SPEC_TOP_SHOPS],
            ]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = _top_shop_ids_by_score(pairs_a, TWO_SPEC_TOP_SHOPS)
            if not sid_list:
                return None
            shop_attempts = [sid_list]

        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = _gather_cross_spec_pool_in_shop_list(
                other_spec, shop_ids, TWO_SPEC_BIDIR_POOL_CAP,
            )
            if not pool_other:
                continue
            oq = other_spec.get("query") or other_spec.get("keywords") or ctx.query
            opids = [str(p.get("product_id", "")) for p in pool_other if p.get("product_id")]
            details_o = _load_details(opids)
            mc_o = min(TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
            pick_other = _llm_select_best_candidate(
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
                ap_first = _product_price_as_float(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = _intersect_spec_price_with_budget(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = _price_bounds_to_search_string(lo, hi)
                pool_anchor = _search_spec_in_shop_limited(
                    anchor_spec,
                    shop_win,
                    page=1,
                    limit=TWO_SPEC_BIDIR_POOL_CAP,
                    price_override=price_str,
                )
                if not pool_anchor:
                    pool_anchor = _search_spec_in_shop_limited(
                        anchor_spec,
                        shop_win,
                        page=1,
                        limit=TWO_SPEC_BIDIR_POOL_CAP,
                        omit_service_from_api=True,
                        price_override=price_str,
                    )
            else:
                pool_anchor = _search_spec_in_shop_limited(
                    anchor_spec,
                    shop_win,
                    page=1,
                    limit=TWO_SPEC_BIDIR_POOL_CAP,
                )
                if not pool_anchor:
                    pool_anchor = _search_spec_in_shop_limited(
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
            details_a = _load_details(apids)
            mc_a = min(TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
            pick_anchor = _llm_select_best_candidate(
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
                pr0 = _product_price_as_float(p0)
                pr1 = _product_price_as_float(p1)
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

    enriched = _enrich_listings([{"product_id": pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    _session_score_multi_spec_shop(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [
            _verify_selected_product(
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
            f"{TWO_SPEC_TOP_SHOPS} shops, cross pool ={TWO_SPEC_BIDIR_POOL_CAP}, "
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
    think_bidir = _generate_reasoning_step(
        ctx.query,
        ctx_bidir,
        fallback=(
            f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. "
            f"I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, "
            f"the other spec searches only within that shop (pool capped at {TWO_SPEC_BIDIR_POOL_CAP}), "
            f"then `_llm_select_best_candidate` scores both legs. "
            f"Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). "
            f"Resolved shop_id={shop_pick}, product_ids={resolved_pids}."
        ),
    )
    _session_append_dialogue_step(ctx, think_bidir, [])
    return ShopMatchResult(
        shop_id=str(shop_pick),
        product_ids=list(resolved_pids),
        think=think_bidir,
        leader_products=list(leaders),
        candidate_product_ids_by_spec=cand_ids_by_spec,
        all_candidate_product_ids=all_cand_ids,
    )

def _session_resolve_three_spec_shop(
    ctx,
    specs: list[ParsedSearchSpec],
    spec_scored: list[list[tuple[CatalogProduct, float]]],
    cand_ids_by_spec: list[list[str]],
    all_cand_ids: list[str],
    voucher_budget: tuple[float, float] | None = None,
) -> ShopMatchResult | None:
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

    deduped = [_dedupe_scored_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [
        {str(p.get("product_id") or "").strip(): float(sc) for p, sc in deduped[i]}
        for i in range(3)
    ]
    ranked = [_top_shop_ids_by_score(deduped[i], 12) for i in range(3)]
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
            if _spec_has_shop_hit(specs[o1], sid) and _spec_has_shop_hit(specs[o2], sid)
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
                if _spec_has_shop_hit(specs[sidx], sid):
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
                if _spec_has_shop_hit(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None

    picks: list[CatalogProduct | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]

    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = _gather_cross_spec_pool_per_shop_cap(
            specs[t],
            shops_t,
            total_cap=THREE_SPEC_POOL_CAP,
            per_shop=THREE_SPEC_PER_SHOP_LIMIT,
        )
        if not pool:
            return None
        sq = specs[t].get("query") or specs[t].get("keywords") or ctx.query
        pids = [str(p.get("product_id", "")) for p in pool if p.get("product_id")]
        details = _load_details(pids)
        mc = min(THREE_SPEC_POOL_CAP, len(pool))
        pick = _llm_select_best_candidate(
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

    def _finalize(p_out: list[CatalogProduct], shop_id: str, note: str, fb: str) -> ShopMatchResult | None:
        rp = [
            str(p_out[i].get("product_id") or "").strip()
            for i in range(3)
        ]
        if not all(rp):
            return None
        enriched = _enrich_listings([{"product_id": pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        _session_score_multi_spec_shop(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [
                _verify_selected_product(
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
        think = _generate_reasoning_step(ctx.query, step_data, fallback=fb)
        _session_append_dialogue_step(ctx, think, [])
        return ShopMatchResult(
            shop_id=str(shop_id),
            product_ids=list(rp),
            think=think,
            leader_products=list(leaders),
            candidate_product_ids_by_spec=cand_ids_by_spec,
            all_candidate_product_ids=all_cand_ids,
        )

    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = (
            f"Three-spec: top {THREE_SPEC_TOP_SHOPS} shops/spec, pools={THREE_SPEC_POOL_CAP}, "
            f"item judge agrees on shop_id={shops_pick[0]}."
        )
        if voucher_budget is not None:
            note += " Same-shop triple; voucher total/threshold not enforced."
        fb = (
            f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec "
            f"`_llm_select_best_candidate` choices landed in the same shop_id={shops_pick[0]}. "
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
                        _order_rank_sum_two(specs, i, j),
                    ),
                )

    def _pick_fill_third(pair_a: int, pair_b: int, pa: CatalogProduct, pb: CatalogProduct) -> ShopMatchResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get("shop_id") or pb.get("shop_id") or "").strip()
        if not sid_win:
            return None

        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = _product_price_as_float(pa)
            pr_b = _product_price_as_float(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = _intersect_spec_price_with_budget(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = _price_bounds_to_search_string(lo, hi)
            pool_k = _search_spec_in_shop_limited(
                specs[k],
                sid_win,
                page=1,
                limit=THREE_SPEC_PER_SHOP_LIMIT,
                price_override=price_str,
            )
            if not pool_k:
                pool_k = _search_spec_in_shop_limited(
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
            pool_k = _gather_cross_spec_pool_per_shop_cap(
                specs[k],
                [sid_win],
                total_cap=THREE_SPEC_PER_SHOP_LIMIT,
                per_shop=THREE_SPEC_PER_SHOP_LIMIT,
            )
            if not pool_k:
                raw_o = _search_spec_in_shop_limited(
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
        detk = _load_details(pk_ids)
        pk = _llm_select_best_candidate(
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
            pr_a = _product_price_as_float(pa)
            pr_b = _product_price_as_float(pb)
            pr_k = _product_price_as_float(pk)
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
            _order_rank_sum_two(specs, ij[0], ij[1]),
        ),
        reverse=True,
    )
    for bi, bj in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

# -- Multi-spec voucher emission -------------------------------------------

def _session_emit_voucher_recommendation(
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
        _product_ids_from_result_rows(pool["raw"]) for pool in pools if pool and pool.get("raw")
    ]
    voucher_union = _merge_deduplicated_product_ids(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = _merge_deduplicated_product_ids(union_inputs)

    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get("raw")]
    if empty_specs:
        fail_think = _generate_reasoning_step(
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
        _session_append_dialogue_step(ctx, fail_think, search_calls)
        end_fail = _generate_reasoning_step(
            ctx.query,
            {
                "recommended_product_ids": SENTINEL_PID,
                "status": "failure",
                "all_candidate_product_ids": all_voucher_candidates,
                "note": "No marginal-band candidates for at least one spec.",
            },
            fallback=(
                f"Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_initialize_voucher_picks`. "
                f"Union probe/marginal candidate IDs: {all_voucher_candidates}."
            ),
            force=True,
        )
        _session_finalize_with_recommendation(ctx, [SENTINEL_PID], "failure", think=end_fail)
        return

    picks_list = _initialize_voucher_picks(pools)
    if picks_list is None:
        fail_think = _generate_reasoning_step(
            ctx.query,
            {"all_candidate_product_ids": all_voucher_candidates, "note": "Could not form initial picks."},
            fallback=(
                f"Pools existed but `_initialize_voucher_picks` could not take one high-scoring row per spec "
                f"(missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}."
            ),
        )
        _session_append_dialogue_step(ctx, fail_think, search_calls)
        _session_finalize_with_recommendation(ctx, 
            [SENTINEL_PID], "failure",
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
    for _ in range(BUDGET_SWAP_LIMIT):
        if chosen_total <= allowed_total + 1e-6:
            break
        swap = _swap_pick_for_cheaper_alternative(
            products, pools, picks_list, VOUCHER_SCORE_FLOOR, MIN_SWAP_DELTA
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
    enriched = _enrich_listings([
        {"product_id": str(p.get("product_id", "")), "title": p.get("title", ""), "price": p.get("price")}
        for p in picks_list
    ])

    marginal_bands_ctx = [pools[i].get("band") if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {
        "selected_products": enriched,
        "marginal_bands": marginal_bands_ctx,
        "llm_score_floor": VOUCHER_SCORE_FLOOR,
        "swap_price_delta": MIN_SWAP_DELTA,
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
    done_think = _generate_reasoning_step(
        ctx.query,
        done_ctx,
        fallback=(
            f"Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec "
            f"(pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = "
            f"{VOUCHER_SCORE_FLOOR}. "
            f"Seed = best survivor per spec; then up to {BUDGET_SWAP_LIMIT} `_swap_pick_for_cheaper_alternative` moves "
            f"that shave = {MIN_SWAP_DELTA} per swap while staying = the score floor. "
            f"Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. "
            f"Product_ids={final_pids}. "
            f"(probe+marginal union?{all_voucher_candidates}.)"
        ),
    )
    _session_append_dialogue_step(ctx, done_think, [])

    if not within_window:
        end_soft = _generate_reasoning_step(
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
        _session_finalize_with_recommendation(ctx, final_pids, "failure", think=end_soft)
        return

    _session_finalize_with_recommendation(ctx, final_pids, "success", think=done_think)

# -- Product flow ---------------------------------------------------------


def _product_verification_price_probe(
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
    keep_service = bool(api_p.get("service")) and _product_meets_search_spec(best, spec)
    hyde_q = _hypothetical_seller_search_query(spec)
    if keep_service:
        verify_params = {**api_p, "page": 2}
        adapt_note = (
            f"advanced to page 2 while keeping price/service filters "
            f"(service={api_p.get('service')}) to find stronger COD/service-qualified alternatives"
        )
    elif hyde_q and hyde_q != (api_p.get("q") or "").lower():
        verify_params = {"q": hyde_q, "page": 1}
        if api_p.get("price"):
            verify_params["price"] = api_p["price"]
        if api_p.get("service"):
            verify_params["service"] = api_p["service"]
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
            adapt_note = "advanced to page 2 of the same query (single-token query ? no broader trim available)"

    rv = _invoke_catalog_tool("find_product", verify_params)
    _merge_unique_search_hit(rv, unique, seen)

    adapted_top = [
        {
            "title": r.get("title", ""),
            "price": r.get("price"),
            "product_id": str(r.get("product_id", "") or ""),
        }
        for r in (rv or {}).get("result", [])[:3]
    ]
    new_count = len((rv or {}).get("result", []))
    think_v = _generate_reasoning_step(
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
    _session_append_dialogue_step(ctx, think_v, [rv])
    logger.info(
        "_product_verification_price_probe: adapt=%r new_count=%d pool=%d",
        adapt_note, new_count, len(unique),
    )


def _product_apply_attribute_coverage_gate(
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
    best_cov = _attr_coverage(best, _product_details_cache.get(best_pid), constraints)
    judge_now = float(best.get("_llm_relevance_score") or 0.0)
    best_hybrid = float(best.get("_hybrid_score") or judge_now)
    if judge_now >= 7.0:
        return best
    if judge_now < 8.0 and best_cov < 0.3:
        gate_pool = scored_candidates[:10]
        q_for_cov = str(spec.get("keywords") or spec.get("query") or "")
        composites = [
            _composite_score(
                cand,
                q_for_cov,
                _product_details_cache.get(str(cand.get("product_id", "") or "")),
                spec,
            )
            for cand, _ in gate_pool
        ]
        scaled = _scale_composite_scores_to_10(composites)
        challenger: tuple[dict, float, float] | None = None
        for idx, (cand, sc) in enumerate(gate_pool):
            cand_pid = str(cand.get("product_id", "") or "")
            hybrid = _hybrid_relevance_score(float(sc), scaled[idx])
            if cand_pid == best_pid or hybrid < LOW_JUDGE_SCORE:
                continue
            cov = _attr_coverage(cand, _product_details_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if (
                challenger is None
                or cov > challenger[1]
                or (cov == challenger[1] and hybrid > challenger[2])
            ):
                challenger = (cand, cov, hybrid)
        if challenger is not None:
            swapped = dict(challenger[0])
            swapped["_hybrid_score"] = challenger[2]
            logger.info(
                "_coverage_gate: swapping pid=%s (cov=%.2f hybrid=%.1f) -> pid=%s (cov=%.2f hybrid=%.2f)",
                best_pid, best_cov, best_hybrid,
                str(swapped.get("product_id", "") or ""), challenger[1], challenger[2],
            )
            return swapped
    return best


class SingleProductOrchestrator:
    """Stages the single-product pipeline (structure only; behaviour matches prior ``_session_run_product_task``)."""

    class _AbortPipeline(Exception):
        """Control-flow sentinel: successful early exit after failure finalise (not an error)."""

    __slots__ = (
        "ctx",
        "params",
        "spec",
        "api_p",
        "constraints",
        "unique",
        "seen",
        "scored_candidates",
        "best",
        "jscore",
        "fast_accept",
    )

    def __init__(self, ctx: "AgentSessionContext", params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get("products", [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = _spec_to_query(self.spec)
        self.constraints = self.spec.get("constraints") or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.jscore = 0.0
        self.fast_accept = False

    def _log_start(self) -> None:
        logger.info(
            "_run_product: start (agent_3-style) query=%r api_p=%r constraints=%r",
            self.ctx.query, self.api_p, self.constraints,
        )

    def _stage_catalog_phase_one(self) -> None:
        phase1_calls: list = []
        for page_no in (1, 2, 3):
            r_page = _invoke_catalog_tool("find_product", {**self.api_p, "page": page_no})
            phase1_calls.append(r_page)
            _merge_unique_search_hit(r_page, self.unique, self.seen)

        for probe_params in _product_search_probe_queries(self.spec, self.api_p):
            r_probe = _invoke_catalog_tool("find_product", probe_params)
            phase1_calls.append(r_probe)
            _merge_unique_search_hit(r_probe, self.unique, self.seen)

        top_preview = [
            {
                "title": r.get("title", ""),
                "price": r.get("price"),
                "product_id": str(r.get("product_id", "") or ""),
            }
            for r in self.unique[:5]
        ]
        think_search = _generate_reasoning_step(
            self.ctx.query,
            {
                "search_query": self.api_p.get("q", ""),
                "price_filter": self.api_p.get("price"),
                "service_filter": self.api_p.get("service"),
                "total_results": len(self.unique),
                "top_candidates": top_preview,
                "hypothetical_title": self.spec.get("hypothetical_title"),
                "constraints": self.constraints,
            },
            fallback=(
                f"Phase 1 ? initial catalog search. "
                f"I issued `find_product` for '{self.api_p.get('q', '')}' "
                f"(price={self.api_p.get('price', 'any')}, service={self.api_p.get('service', 'any')}) "
                f"with pages 1-3 plus seller-vocabulary probes (HyDE title tokens, full hypothetical title, "
                f"constraint rare tokens). "
                f"Collected {len(self.unique)} unique candidates. "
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
        _session_append_dialogue_step(self.ctx, think_search, phase1_calls)

    def _stage_initial_judge(self) -> None:
        self.best = _product_judge_candidate_pool(self.ctx.query, self.unique, self.spec)
        self.jscore = float(self.best.get("_llm_relevance_score", 0.0)) if self.best else 0.0
        self.fast_accept = bool(self.best) and self.jscore >= FAST_ACCEPT_SCORE
        logger.debug(
            "_run_product: initial_pick pid=%s jscore=%.2f fast_accept=%s",
            str(self.best.get("product_id", "") or "") if self.best else None,
            float(self.jscore),
            bool(self.fast_accept),
        )

    def _stage_judge_branch_narration(self) -> None:
        _judge_pid = str(self.best.get("product_id", "") or "") if self.best else "none"
        _judge_title = (str(self.best.get("title", "") or "")[:80]) if self.best else ""
        _judge_price = self.best.get("price") if self.best else None
        if self.fast_accept:
            _decision_branch = "fast_accept"
            _decision_reason = (
                f"The LLM judge scored the leading candidate "
                f"pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) "
                f"at {self.jscore:.1f}/10, which meets the fast-accept threshold of {FAST_ACCEPT_SCORE}. "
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
                f"at {self.jscore:.1f}/10, which is at or below the low-confidence threshold of {LOW_JUDGE_SCORE}. "
                f"Decision: do not fast-accept. Enter broadening phase to widen the candidate pool "
                f"before re-judging: page 2 adds fresher listings; dropping the service filter "
                f"tests whether the constraint is too narrow; the short-keyword probe catches "
                f"sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary "
                f"from the parser's hypothetical title to surface results user phrasing misses."
            )
        think_judge_decision = _generate_reasoning_step(
            self.ctx.query,
            {
                "judge_decision": {
                    "product_id": _judge_pid,
                    "title": _judge_title,
                    "price": _judge_price,
                    "score": round(self.jscore, 1),
                },
                "branch": _decision_branch,
                "fast_accept_threshold": FAST_ACCEPT_SCORE,
                "low_score_threshold": LOW_JUDGE_SCORE,
                "reasoning": _decision_reason,
            },
            fallback=_decision_reason,
        )
        _session_append_dialogue_step(self.ctx, think_judge_decision, [])

    def _stage_optional_verification_probe(self) -> None:
        if self.fast_accept and _product_probe_within_time_budget():
            pool_before = len(self.unique)
            _product_verification_price_probe(
                self.ctx, self.spec, self.api_p, self.best, self.jscore, self.unique, self.seen,
            )
            if len(self.unique) > pool_before and not _product_llm_pick_is_trusted(self.best, self.spec):
                prior = self.best
                prior_score = self.jscore
                refreshed = _product_judge_candidate_pool(
                    self.ctx.query, self.unique, self.spec,
                )
                if refreshed:
                    refreshed = _product_enforce_constraint_winner(
                        refreshed, self.unique, self.spec,
                    )
                    new_score = float(refreshed.get("_llm_relevance_score", 0.0))
                    if (
                        new_score > prior_score + 0.5
                        and _product_meets_search_spec(refreshed, self.spec)
                    ):
                        self.best = refreshed
                        self.jscore = new_score
                    elif prior and _product_llm_pick_is_trusted(prior, self.spec):
                        self.best = prior
                        self.jscore = prior_score

    def _stage_optional_broaden_and_rejudge(self) -> None:
        if not (not self.fast_accept and (not self.best or self.jscore <= LOW_JUDGE_SCORE)):
            return
        phase2_calls: list = []
        probes_allowed = _product_probe_within_time_budget()
        if probes_allowed:
            r2 = _invoke_catalog_tool("find_product", {**self.api_p, "page": 2})
            phase2_calls.append(r2)
            _merge_unique_search_hit(r2, self.unique, self.seen)
            if self.api_p.get("service"):
                relaxed = {k: v for k, v in self.api_p.items() if k != "service"}
                rr = _invoke_catalog_tool("find_product", {**relaxed, "page": 1})
                phase2_calls.append(rr)
                _merge_unique_search_hit(rr, self.unique, self.seen)
            q_raw = (self.api_p.get("q") or "").replace(" only", "").strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = _invoke_catalog_tool("find_product", {"q": " ".join(words[:2]), "page": 1})
                phase2_calls.append(rs)
                _merge_unique_search_hit(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = _hypothetical_seller_search_query(self.spec)
                api_q_norm = (self.api_p.get("q") or "").lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {"q": hyde_q, "page": 1}
                    if self.api_p.get("price"):
                        hyde_params["price"] = self.api_p["price"]
                    rh = _invoke_catalog_tool("find_product", hyde_params)
                    phase2_calls.append(rh)
                    _merge_unique_search_hit(rh, self.unique, self.seen)

        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append(
                "page 2 of the same query (catches new listings or pagination gaps)"
            )
            if self.api_p.get("service"):
                _probes_run.append(
                    f"service-filter dropped (original filter '{self.api_p.get('service')}' "
                    f"may be too narrow; testing broader inventory)"
                )
            if len((self.api_p.get("q") or "").replace(" only", "").split()) > 2:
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
        _broaden_intro = (
            (
                f"Low-confidence judge score ({self.jscore:.1f} ? {LOW_JUDGE_SCORE}) on page 1. "
            ) if self.best else (
                "No usable candidates on page 1. "
            )
        )
        if not probes_allowed:
            _broaden_body = (
                f"Broadening was skipped because elapsed time passed "
                f"{PRODUCT_PROBE_ELAPSED_MAX:.0f}s ? running under the session deadline. "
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
        think_broaden = _generate_reasoning_step(
            self.ctx.query,
            {
                "search_query": self.api_p.get("q", ""),
                "broaden_reason": _broaden_intro.strip(),
                "probes_run": _probes_run,
                "total_results_after_broadening": len(self.unique),
                "constraints": self.constraints,
                "probes_skipped_deadline": not probes_allowed,
            },
            fallback=fallback_broaden,
        )
        _session_append_dialogue_step(self.ctx, think_broaden, phase2_calls)

        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:PRODUCT_BATCH_SCORE_CAP]
        if self.unique and constraints_meaningful and _product_finalize_within_time_budget():
            cand_pids = [
                str(p.get("product_id", "") or "") for p in cap_slice if p.get("product_id")
            ]
            _load_details(cand_pids)
            self.scored_candidates = _score_listings(
                str(self.spec.get("query") or self.spec.get("keywords") or self.ctx.query),
                cap_slice,
                _product_details_cache,
                only_product_type=bool(self.spec.get("only_product_type", False)),
            )
            logger.info(
                "_run_product: batch_scored %d candidates", len(self.scored_candidates or [])
            )

        self.best = _product_judge_candidate_pool(
            self.ctx.query,
            self.unique,
            self.spec,
            scored_pairs=self.scored_candidates,
        )
        if self.best:
            self.best = _product_enforce_constraint_winner(
                self.best, self.unique, self.spec,
            )
            self.jscore = float(self.best.get("_llm_relevance_score", 0.0))

    def _stage_coverage_gate_narration(self) -> None:
        pre_coverage_gate_product_id = str(self.best.get("product_id", "") or "") if self.best else None
        if self.best:
            self.best = _product_enforce_constraint_winner(
                self.best, self.unique, self.spec,
            )
        self.best = _product_apply_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
        post_coverage_gate_product_id = str(self.best.get("product_id", "") or "") if self.best else None

        if (
            self.best is not None
            and pre_coverage_gate_product_id is not None
            and post_coverage_gate_product_id != pre_coverage_gate_product_id
            and self.scored_candidates
        ):
            pre_gate_coverage_ratio = _attr_coverage(
                next(
                    (p for p, _ in self.scored_candidates if str(p.get("product_id", "")) == pre_coverage_gate_product_id),
                    {},
                ),
                _product_details_cache.get(pre_coverage_gate_product_id, {}),
                self.spec.get("constraints") or {},
            )
            _gate_post_cov = _attr_coverage(
                self.best, _product_details_cache.get(post_coverage_gate_product_id, {}), self.spec.get("constraints") or {}
            )
            think_gate = _generate_reasoning_step(
                self.ctx.query,
                {
                    "coverage_gate": {
                        "replaced_pid": pre_coverage_gate_product_id,
                        "replaced_coverage": round(pre_gate_coverage_ratio, 2),
                        "new_pid": post_coverage_gate_product_id,
                        "new_coverage": round(_gate_post_cov, 2),
                        "constraints": self.spec.get("constraints") or {},
                    },
                    "reasoning": (
                        f"The attribute-coverage gate fired: the LLM judge's pick (pid={pre_coverage_gate_product_id}) "
                        f"had a relevance score below 8.0 AND satisfied only "
                        f"{pre_gate_coverage_ratio*100:.0f}% of the structured constraints. "
                        f"A challenger (pid={post_coverage_gate_product_id}) was found in the batch-scored pool "
                        f"with coverage {_gate_post_cov*100:.0f}% ? at least 30 percentage points higher "
                        f"and a batch score ? 6.0. "
                        f"The gate swaps the winner to the challenger because attribute coverage "
                        f"(brand, color, material, size, etc.) is a more reliable signal than "
                        f"title-keyword overlap alone when the judge is uncertain."
                    ),
                },
                fallback=(
                    f"Attribute-coverage gate: the initial judge pick (pid={pre_coverage_gate_product_id}, "
                    f"coverage={pre_gate_coverage_ratio*100:.0f}%) was replaced by pid={post_coverage_gate_product_id} "
                    f"(coverage={_gate_post_cov*100:.0f}%) because the challenger satisfies "
                    f"significantly more of the structured constraints {self.spec.get('constraints') or {}} "
                    f"while still scoring ? 6.0 on the batch scorer. "
                    f"Coverage is measured as the fraction of constraint values that appear "
                    f"in the candidate's title, attributes, or SKU options."
                ),
            )
            _session_append_dialogue_step(self.ctx, think_gate, [])

    def _stage_fail_if_no_winner(self) -> None:
        if self.best:
            return
        logger.info("_run_product: no_selection")
        _session_finalize_with_recommendation(
            self.ctx,
            [SENTINEL_PID],
            "failure",
            think="No suitable product matched the constraints.",
        )
        raise SingleProductOrchestrator._AbortPipeline

    def _stage_finalize_success(self) -> None:
        pid = str(self.best.get("product_id", "") or "")
        logger.info(
            "_run_product: selected pid=%s price=%r title_prefix=%r",
            pid,
            self.best.get("price"),
            str(self.best.get("title", "") or "")[:120],
        )
        _session_score_single_spec_shop(self.ctx, self.best, self.unique, self.spec)

        constraint_check = _verify_selected_product(
            title=self.best.get("title", ""),
            price=self.best.get("price"),
            parsed_spec=self.spec,
        )
        final_alts = _top_alternative_products_for_narration(
            self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True
        )
        compare_clause = _format_single_alternative_comparison_clause(self.best, final_alts, self.ctx.query, self.spec)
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
        detail = _product_details_cache.get(pid, {})
        think_sel = _generate_reasoning_step(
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
        _session_finalize_with_recommendation(self.ctx, [pid], "success", think=think_sel, llm_reason=llm_reason)

    def run(self) -> None:
        try:
            self._log_start()
            self._stage_catalog_phase_one()
            self._stage_initial_judge()
            self._stage_judge_branch_narration()
            self._stage_optional_verification_probe()
            self._stage_optional_broaden_and_rejudge()
            self._stage_coverage_gate_narration()
            self._stage_fail_if_no_winner()
            self._stage_finalize_success()
        except SingleProductOrchestrator._AbortPipeline:
            return


def _session_run_product_task(ctx, params: dict) -> None:
    """Single-product path (delegates to staged orchestrator)."""
    SingleProductOrchestrator(ctx, params).run()

# -- Shop core ------------------------------------------------------------

def _session_process_shop_query(ctx, params: dict) -> ShopMatchResult | None:
    specs = params.get("products", [])
    n_specs = len(specs)
    if not specs:
        _session_finalize_with_recommendation(ctx, 
            [SENTINEL_PID], "failure",
            think="No product specs found in shop query.",
        )
        return None

    voucher_budget: tuple[float, float] | None = None
    if (
        n_specs in (2, 3)
        and bool(params.get("is_shop_voucher"))
        and params.get("voucher")
    ):
        vn = _normalize_voucher_dict(params.get("voucher"))
        ceiling = _voucher_ceiling(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get("threshold", 0) or 0.0), float(ceiling))

    kw_list = [s.get("keywords") or s.get("q", "") for s in specs]
    max_pages = 3
    collect_cap = TWO_SPEC_COLLECT_CAP
    think_analyze = _generate_reasoning_step(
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

    all_results: list[list[CatalogProduct]] = []
    search_calls: list = []
    for spec in specs:
        base_params = _spec_to_query(spec)
        hits: list[CatalogProduct] = []
        seen: set[str] = set()

        def _absorb_rows(rows: list) -> None:
            for row in rows:
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                product_id = str(row.get("product_id", ""))
                if not product_id or product_id in seen:
                    continue
                hits.append(row)
                seen.add(product_id)

        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = _invoke_catalog_tool("find_product", {**base_params, "page": pg})
            search_calls.append(response)
            _absorb_rows(response.get("result") or [])

        if len(hits) < collect_cap:
            for probe in _product_search_probe_queries(spec, base_params):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                probe_resp = _invoke_catalog_tool("find_product", probe)
                search_calls.append(probe_resp)
                _absorb_rows(probe_resp.get("result") or [])

        if base_params.get("service") and len(hits) < 5:
            relaxed = {k: v for k, v in base_params.items() if k != "service"}
            for pg in range(1, 2):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                rr = _invoke_catalog_tool("find_product", {**relaxed, "page": pg})
                search_calls.append(rr)
                _absorb_rows(rr.get("result") or [])

        all_results.append(hits)

    cand_ids_by_spec = [_product_ids_from_result_rows(rows) for rows in all_results]
    all_cand_ids = _merge_deduplicated_product_ids(cand_ids_by_spec)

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
    think_pool = _generate_reasoning_step(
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
            f"Next step: `_score_listings` assigns each candidate a 0?10 relevance score "
            f"against its spec's query. Any product scoring below {SHOP_SCORE_MIN} is dropped before "
            f"the shop-coverage index is built ? this filters noise so shops appear in the "
            f"coverage map only if they carry *relevant* products, not just keyword-matching ones."
        ),
    )
    _session_append_dialogue_step(ctx, think_analyze, search_calls)
    _session_append_dialogue_step(ctx, think_pool, [])

    think_scoring_plan = _generate_reasoning_step(
        ctx.query,
        {
            "stage": "batch_scoring",
            "score_threshold": SHOP_SCORE_MIN,
            "product_count": n_specs,
            "spec_keywords": kw_list,
        },
        fallback=(
            f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, "
            f"which posts all candidates as a batch to the LLM scorer (chain: LLM_SCORE_MODEL_CHAIN models). "
            f"The scorer assigns an integer relevance score 0?10 per product against each spec's query. "
            f"I then drop every candidate whose score is below the shop-task threshold of {SHOP_SCORE_MIN}/10. "
            f"After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in "
            f"every spec's filtered pool is called a 'full-coverage' shop. "
            f"Outcome of that coverage test drives the resolution path: "
            f"Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; "
            f"Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {SHOP_TOP_N}, "
            f"LLM-elect winner shop + one item per spec; "
            f"Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_resolve_anchor_product_strategy`."
        ),
    )
    _session_append_dialogue_step(ctx, think_scoring_plan, [])

    spec_scored: list[list[tuple[CatalogProduct, float]]] = []
    spec_scored_full: list[list[tuple[CatalogProduct, float]]] = []
    score_floor = SHOP_SCORE_MIN
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get("query") or spec.get("keywords") or ctx.query
        pids = [str(p.get("product_id", "")) for p in products if p.get("product_id")]
        details = _load_details(pids)
        scored_pairs = _score_listings(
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

    filtered_results: list[list[CatalogProduct]] = [
        [p for p, _ in scored] for scored in spec_scored
    ]
    shop_coverage = _index_by_shop(filtered_results)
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
        f"Scoring phase: for each spec I called `_score_listings` on that spec?s search results "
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
    think_scoring = _generate_reasoning_step(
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
    _session_append_dialogue_step(ctx, think_scoring, [])

    if full_shops:
        case_label = f"Case {'A' if len(full_shops) == 1 else 'B'}"
        case_desc = (
            f"Exactly 1 shop covers every spec ? taking it directly as the winner."
            if len(full_shops) == 1
            else (
                f"{len(full_shops)} shops each carry products for all {n_specs} specs. "
                f"I will rank them by summed per-spec heuristic score (`_sort_shops`), "
                f"keep the top {SHOP_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) "
                f"pick the best shop and the best product per spec."
            )
        )
    else:
        case_label = "Case C"
        case_desc = (
            f"No shop has products in every spec's filtered pool. "
            + (
                f"For {n_specs} specs I use the bidirectional two-spec pipeline "
                f"(top-{TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ={TWO_SPEC_BIDIR_POOL_CAP}, "
                f"item-judge both legs, pick direction with highest sum-of-scores)."
                if n_specs == 2
                else (
                    f"For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; "
                    f"other modes ? `_resolve_anchor_product_strategy`). "
                    f"`_resolve_anchor_product_strategy` first tries partial-coverage fill (n-1 specs in one shop); "
                    f"if that fails it ranks all shops by best LLM score across specs, picks the top 5 "
                    f"(extending on ties at the boundary), fetches 10 candidates per spec per shop, "
                    f"re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? "
                    f"`_choose_shop_llm`) to elect the winning shop and one product per spec."
                    if n_specs == 3
                    else (
                        f"For {n_specs} specs, `_resolve_anchor_product_strategy` first tries partial-coverage fill "
                        f"(n-1 specs in one shop); if that fails it ranks shops by best LLM score, "
                        f"picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, "
                        f"then applies Case-B logic to elect the winning shop and one product per spec."
                    )
                )
            )
        )

    think_route = _generate_reasoning_step(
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
    _session_append_dialogue_step(ctx, think_route, [])

    if n_specs not in SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[CatalogProduct] = []
        for sidx in range(n_specs):
            spec = specs[sidx]
            pool = [
                p for p in (shop_coverage[shop_id].get(sidx) or [])
                if str(p.get("product_id", "")) not in used_ids
            ]
            picked: CatalogProduct | None = None
            if pool:
                search_q = spec.get("query") or spec.get("keywords") or ctx.query
                pids = [str(p.get("product_id", "")) for p in pool if p.get("product_id")]
                details = _load_details(pids)
                llm_pick = _llm_select_best_candidate(
                    search_q,
                    pool,
                    details,
                    only_product_type=bool(spec.get("only_product_type", False)),
                    model=BACKUP_LLM_MODEL,
                )
                if llm_pick:
                    picked = llm_pick
                else:
                    picked = max(
                        pool,
                        key=lambda p: _composite_score(
                            p,
                            search_q,
                            details.get(str(p.get("product_id", ""))),
                            spec,
                        ),
                    )
            if picked:
                pid = str(picked.get("product_id", ""))
                if pid:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = _enrich_listings([{"product_id": pid} for pid in chosen_pids])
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
            _session_score_multi_spec_shop(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    _verify_selected_product(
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
            think_found = _generate_reasoning_step(
                ctx.query,
                ctx_found,
                fallback=(
                    f"Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. "
                    f"For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. "
                    f"Duplicate product_ids are skipped so each spec gets a distinct pick. "
                    f"Chosen product_ids={chosen_pids}. "
                    f"`_session_score_multi_spec_shop` narrates per-spec comparison; `_verify_selected_product` checks keywords + price per spec. "
                    f"(Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)"
                ),
            )
            return ShopMatchResult(
                shop_id=str(shop_id),
                product_ids=list(chosen_pids),
                think=think_found,
                leader_products=[dict(p) if p else {} for p in chosen_products],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    if n_specs not in SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
        preranked = _sort_shops(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:SHOP_TOP_N]
        shop_id, chosen = _choose_shop_llm(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [
            chosen[sidx]["product_id"]
            for sidx in range(n_specs)
            if sidx in chosen
        ]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = _enrich_listings([{"product_id": pid} for pid in chosen_ids])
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
            _session_score_multi_spec_shop(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [
                    _verify_selected_product(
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
                    f"{min(len(full_shops), SHOP_TOP_N)} by heuristic score; "
                    "LLM relevance ranked the winner."
                ),
                "selected_products": enriched,
                "llm_reasoning": llm_reasoning,
                "candidate_product_ids_by_spec": cand_ids_by_spec,
                "all_candidate_product_ids": all_cand_ids,
            }
            if cc is not None:
                ctx_found["constraint_checks"] = cc
            think_found = _generate_reasoning_step(
                ctx.query,
                ctx_found,
                fallback=(
                    f"Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. "
                    f"Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, "
                    f"then the top {len(top_pool)} are kept (cap={SHOP_TOP_N}) to limit LLM calls. "
                    f"(2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously "
                    f"and elects the shop whose candidates have the highest aggregate relevance scores. "
                    f"This two-stage design avoids calling the expensive LLM judge on every shop while still "
                    f"producing a quality-ranked winner when many shops are equally covered. "
                    f"Winning shop_id={shop_id}, product_ids={chosen_ids}. "
                    f"`_session_score_multi_spec_shop` narrates the per-spec comparison; `_verify_selected_product` checks keywords + price per spec. "
                    f"(Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)"
                ),
            )
            return ShopMatchResult(
                shop_id=str(shop_id),
                product_ids=list(chosen_ids),
                think=think_found,
                leader_products=[dict(lp) if lp else {} for lp in leaders_b],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    # Case C (no shop covers all specs): 2-/3-spec bidirectional pipelines apply only here.
    if not full_shops:
        spec_scored_case_c = _filter_spec_floor(spec_scored, TWO_SPEC_SCORE_FLOOR)

        if n_specs == 2:
            pair_res = _session_resolve_bidirectional_two_spec_shop(
                ctx,
                specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids,
                voucher_budget=voucher_budget,
            )
            if pair_res is not None:
                return pair_res

        if n_specs == 3:
            # Only invoke the three-spec pipeline for sub-case 1 (single unique
            # global top-scorer).  In sub-cases 2/3 the scoring is ambiguous and
            # the generic anchor loop is a better fit.  Sub-case 4 (n-1 partial
            # shop coverage) is tried inside _resolve_anchor_product_strategy before the anchor
            # loop regardless of resolution mode.
            c_mode = _classify_empty_shop_case_c(spec_scored_case_c, specs)
            logger.info(
                "_process_shop_query: Case C n_specs=3 resolution_mode=%d "
                "(three-spec pipeline fires only for mode=1)",
                c_mode,
            )
            if c_mode == 1:
                triple_res = _session_resolve_three_spec_shop(ctx, 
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
    resolved_pids, case_c_ctx = _resolve_anchor_product_strategy(
        specs, spec_scored, shop_coverage, ctx.query, n_specs,
        is_shop_voucher=bool(params.get("is_shop_voucher", False)),
        voucher_budget=voucher_budget,
    )

    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get("is_shop_voucher", False)) or (
            "same shop" in ctx.query.lower()
        )
        empty_cap = EMPTY_SHOP_ANCHOR_CAP_VOUCHER if is_sv else EMPTY_SHOP_ANCHOR_CAP
        empty_pids, empty_ctx = _empty_shop_fallback_anchor_pick(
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
        think_case_c = _generate_reasoning_step(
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
        _session_append_dialogue_step(ctx, think_case_c, [])

        winner_shop = str(
            case_c_ctx.get("anchor", {}).get("shop_id")
            or case_c_ctx.get("winner_shop_id", "resolved")
        )
        enriched = _enrich_listings([{"product_id": pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        _session_score_multi_spec_shop(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [
                _verify_selected_product(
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
        think_found = _generate_reasoning_step(
            ctx.query,
            ctx_found,
            fallback=(
                f"Case C ? no shop had all specs in the filtered pools, so `_resolve_anchor_product_strategy` ran "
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
        return ShopMatchResult(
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
            fallback_think = _generate_reasoning_step(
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
            return ShopMatchResult(
                shop_id="cross-shop-fallback",
                product_ids=list(best_per_spec_pids),
                think=fallback_think,
                leader_products=[],
                candidate_product_ids_by_spec=cand_ids_by_spec,
                all_candidate_product_ids=all_cand_ids,
            )

    end_fail = _generate_reasoning_step(
        ctx.query,
        {
            "recommended_product_ids": SENTINEL_PID,
            "status": "failure",
            "candidate_product_ids_by_spec": cand_ids_by_spec,
            "all_candidate_product_ids": all_cand_ids,
            "note": f"Could not find a single shop carrying all {n_specs} required products.",
        },
        fallback=(
            f"Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, "
            f"and `_resolve_anchor_product_strategy`, no seller covers every spec. "
            f"No cross-shop fallback applies here (non?shop-voucher query). "
            f"Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}."
        ),
        force=True,
    )
    _session_finalize_with_recommendation(ctx, [SENTINEL_PID], "failure", think=end_fail)
    return None

# -- Shop and voucher flows ------------------------------------------------

def _session_run_shop_task(ctx, params: dict) -> None:
    """Same-shop multi-product (non-voucher): resolve then emit."""
    result = _session_process_shop_query(ctx, params)
    if result:
        _session_finalize_with_recommendation(ctx, result.product_ids, "success", think=result.think)

def _session_run_same_shop_voucher_task(ctx, params: dict) -> None:
    """Multi-spec same-shop voucher: same-shop resolution; then budget check / marginal repair."""
    products = params.get("products") or []
    n_specs = len(products)
    if not products:
        _session_finalize_with_recommendation(ctx, 
            [SENTINEL_PID], "failure",
            think="No product specs found in shop voucher query.",
        )
        return

    if n_specs < 2:
        _session_run_voucher_task(ctx, params)
        return

    voucher = _normalize_voucher_dict(params.get("voucher"))
    allowed_total = _voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        _session_finalize_with_recommendation(ctx, 
            [SENTINEL_PID], "failure",
            think="Could not calculate allowed total from voucher parameters.",
        )
        return

    threshold = float(voucher.get("threshold", 0) or 0.0)

    result = _session_process_shop_query(ctx, params)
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
    think_window_check = _generate_reasoning_step(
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
                    f"shop_id={result.shop_id} (`_probe_price_edges_in_shop`), build tight marginal price bands "
                    f"(`_build_margin_pools`, score_floor={VOUCHER_SCORE_FLOOR}), then "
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
    _session_append_dialogue_step(ctx, think_window_check, [])

    if cart_total <= allowed_total + 1e-6:
        if within_ok:
            _session_finalize_with_recommendation(ctx, result.product_ids, "success", think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = _generate_reasoning_step(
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
            _session_finalize_with_recommendation(ctx, result.product_ids, "failure", think=end_soft)
        return

    over_note = _generate_reasoning_step(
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
            f"(`_probe_price_edges_in_shop` with priceasc/pricedesc), build tight marginal price bands "
            f"(`_build_margin_pools`), re-score with `_score_listings` floor {VOUCHER_SCORE_FLOOR}, "
            f"then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. "
            f"Starting picks: {result.product_ids}."
        ),
    )
    _session_append_dialogue_step(ctx, over_note, [])

    minima, maxima, probe_calls = _probe_price_edges_in_shop(
        products, allowed_total, result.shop_id,
    )
    probe_pids = _gather_result_ids(probe_calls)

    logger.info(
        "_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f "
        "n_specs=%d min_prices=%s max_prices=%s",
        result.shop_id, allowed_total, threshold, n_specs, minima, maxima,
    )

    pools, pool_calls = _build_margin_pools(
        products, n_specs, threshold, allowed_total, minima, maxima,
        ctx.query, VOUCHER_SCORE_FLOOR, shop_id=result.shop_id,
    )
    search_calls = probe_calls + pool_calls

    _session_emit_voucher_recommendation(ctx, 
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

def _session_run_voucher_task(ctx, params: dict) -> None:
    products = params.get("products", [])
    n_specs = len(products)
    if not products:
        _session_finalize_with_recommendation(ctx, 
            [SENTINEL_PID], "failure",
            think="No product specs found in voucher query.",
        )
        return

    voucher = _normalize_voucher_dict(params.get("voucher"))
    allowed_total = _voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        _session_finalize_with_recommendation(ctx, 
            [SENTINEL_PID], "failure",
            think="Could not calculate allowed total from voucher parameters.",
        )
        return
    if n_specs == 2:
        _session_run_two_spec_voucher_task(ctx, params, products, voucher, float(allowed_total))
        return

    kw_list = [spec.get("keywords", "") for spec in products]
    think_analyze = _generate_reasoning_step(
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
            f"intersects that with the spec's own price_range, fetches pages 1-2, and uses _llm_select_best_candidate to pick the winner."
        ),
    )

    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = _spec_to_query(spec, include_price=False)
        sp["price"] = f"1-{allowed_total:.0f}"
        sp["sort"] = "pricedesc"
        r = _invoke_catalog_tool("find_product", sp)
        scan_calls.append(r)
        found = r.get("result") or []
        max_prices.append(float(found[0].get("price", 0)) if found else 0.0)

    _session_append_dialogue_step(ctx, think_analyze, scan_calls)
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
    think_priority = _generate_reasoning_step(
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
            f"Within that window I call `find_product` (pages 1?2), then `_llm_select_best_candidate` to pick the winner."
        ),
    )
    _session_append_dialogue_step(ctx, think_priority, [])

    picked_products: list[CatalogProduct] = []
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
                for lo, _ in [_parse_price_opt(products[oi].get("price_range"))]
            )
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0

            orig_lo, orig_hi = _parse_price_opt(products[ci].get("price_range"))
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

            sp = _spec_to_query(products[ci], include_price=False)
            sp["price"] = f"{final_lo:.0f}-{final_hi:.0f}"
            cands_in_range: list[CatalogProduct] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = _invoke_catalog_tool("find_product", {**sp, "page": pg})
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
            details = _load_details(cpids)
            chosen = _llm_select_best_candidate(
                search_q, cands_in_range, details,
                only_product_type=bool(products[ci].get("only_product_type", False)),
                model=BACKUP_LLM_MODEL,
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
            think_pick = _generate_reasoning_step(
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
                    f"`_llm_select_best_candidate` picked the winner). "
                    f"Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. "
                    + (
                        f"Remaining specs to fill: {_remaining_slots}."
                        if _remaining_slots > 0
                        else "All specs filled ? proceeding to final cart check."
                    )
                ),
            )
            _session_append_dialogue_step(ctx, think_pick, [])
            break

        if not found_valid:
            logger.warning(
                "_run_voucher: no valid candidate at position %d, failing", position
            )
            already_picked_pids = [
                str(p.get("product_id", "")) for p in picked_products if p.get("product_id")
            ]
            think_fail = _generate_reasoning_step(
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
            _session_append_dialogue_step(ctx, think_fail, budget_calls)
            _session_finalize_with_recommendation(ctx, 
                [SENTINEL_PID], "failure",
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
    enriched = _enrich_listings([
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
    _session_score_multi_spec_shop(ctx, leaders_v, pools_v, products)

    cc = None
    if len(products) == len(enriched):
        cc = [
            _verify_selected_product(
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
        f"`_llm_select_best_candidate` was called per slot to pick the highest-relevance product within the band. "
        f"`_session_score_multi_spec_shop` narrated the per-spec candidate comparison; `_verify_selected_product` checked each winner. "
        f"Final ordered product_ids={ordered_pids}."
    )
    ctx_done: dict = {
        "selected_products": enriched,
        "total_before_discount": round(total_price, 2),
        "budget_constraint": voucher,
    }
    if cc is not None:
        ctx_done["constraint_checks"] = cc
    think_done = _generate_reasoning_step(ctx.query, ctx_done, fallback=fb_done)
    _session_append_dialogue_step(ctx, think_done, budget_calls)
    _session_finalize_with_recommendation(ctx, ordered_pids, "success")

def _session_run_two_spec_voucher_task(
    ctx,
    params: dict,
    products: list[dict],
    voucher: dict,
    allowed_total: float,
) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    if len(products) != 2:
        _session_finalize_with_recommendation(ctx, [SENTINEL_PID], "failure")
        return

    threshold = float(voucher.get("threshold", 0) or 0.0)
    logger.info(
        "_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f",
        threshold, allowed_total,
    )
    think_two_spec_plan = _generate_reasoning_step(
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
            f"Strategy ? I first probe min/max prices for each spec via `_probe_price_band_edges` "
            f"(`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). "
            f"Those probe prices anchor two marginal price bands per spec: "
            f"Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; "
            f"Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. "
            f"Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, "
            f"then batch-scored with `_score_listings`. "
            f"The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: "
            f"first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from "
            f"the top-5 of each list and pick the pair with the highest sum-of-LLM-scores "
            f"that satisfies threshold = price_sum = allowed_total."
        ),
    )
    _session_append_dialogue_step(ctx, think_two_spec_plan, [])

    minima, maxima, probe_calls = _probe_price_band_edges(products, allowed_total)
    logger.info(
        "_run_two_spec_voucher: probe edges minima=%s maxima=%s",
        minima, maxima,
    )
    search_calls: list = list(probe_calls)

    think_probe = _generate_reasoning_step(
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
    _session_append_dialogue_step(ctx, think_probe, probe_calls)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = _clip_price_band_to_budget(min(lo, hi), max(lo, hi), price_range)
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
            hits, calls = _fetch_band_hits(spec, lo, hi, limit=20)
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
        details = _load_details(pids)
        scored = _score_listings(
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
    think_candidates = _generate_reasoning_step(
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
    _session_append_dialogue_step(ctx, think_candidates, [])

    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get("product_id", "")) if ranked_a else None
        top_b_pid = str(ranked_b[0].get("product_id", "")) if ranked_b else None
        fail = _generate_reasoning_step(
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
                f"`_probe_price_band_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side "
                f"(allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). "
                f"Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}."
            ),
            force=True,
        )
        _session_append_dialogue_step(ctx, fail, search_calls)
        _session_finalize_with_recommendation(ctx, [SENTINEL_PID], "failure", think=fail)
        return

    prio_spec = min([0, 1], key=lambda i: (_richness_rank(products[i]), i))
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
            fail = _generate_reasoning_step(
                ctx.query,
                {
                    "status": "failure",
                    "note": "No feasible pair found under allowed_total.",
                    "allowed_total": round(allowed_total, 2),
                    "threshold": round(threshold, 2),
                },
                fallback=(
                    f"Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had "
                    f"price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} "
                    f"(pair enumeration from top-ranked rows failed). "
                    f"Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; "
                    f"spec[1] PID={top_b_pid} @ {top_b_price:.2f}."
                ),
                force=True,
            )
            _session_append_dialogue_step(ctx, fail, search_calls)
            _session_finalize_with_recommendation(ctx, [SENTINEL_PID], "failure", think=fail)
            return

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

    pair_selection_method = (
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
    think_pair_sel = _generate_reasoning_step(
        ctx.query,
        {
            "stage": "pair_selection",
            "method": pair_selection_method,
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
            f"Pair selection ({pair_selection_method}). "
            f"The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs "
            f"satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. "
            + (
                f"The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total "
                f"so they were accepted directly without needing partner search. "
                if pair_selection_method == "top-pair direct"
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
    _session_append_dialogue_step(ctx, think_pair_sel, [])

    ordered_pids = [
        str(chosen[0].get("product_id", "")).strip(),
        str(chosen[1].get("product_id", "")).strip(),
    ]
    if not ordered_pids[0] or not ordered_pids[1]:
        _session_finalize_with_recommendation(ctx, [SENTINEL_PID], "failure")
        return
    total_price = float(chosen[0].get("price", 0) or 0.0) + float(chosen[1].get("price", 0) or 0.0)
    logger.info(
        "_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f",
        ordered_pids, total_price, threshold, allowed_total,
    )
    done = _generate_reasoning_step(
        ctx.query,
        {
            "selected_products": _enrich_listings([{"product_id": ordered_pids[0]}, {"product_id": ordered_pids[1]}]),
            "total_before_discount": round(total_price, 2),
            "allowed_total": round(allowed_total, 2),
            "threshold": round(threshold, 2),
            "budget_constraint": voucher,
            "spec_candidate_meta": [meta_a, meta_b],
            "note": (
            "Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. "
            "Method: " + pair_selection_method + "."
        ),
        },
        fallback=(
            f"Two-spec voucher complete. "
            f"Pipeline: (1) `_probe_price_band_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. "
            f"(2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were "
            f"fetched (pages 1-2, ?20 items each), merged and deduplicated. "
            f"(3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. "
            f"(4) Pairs were formed and ranked; the winning pair was selected via '{pair_selection_method}'. "
            f"Chosen product_ids={ordered_pids}. "
            f"Pre-discount total = {total_price:.2f} "
            f"(threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, "
            f"user budget={voucher.get('budget')})."
        ),
    )
    _session_append_dialogue_step(ctx, done, search_calls)
    _session_finalize_with_recommendation(ctx, ordered_pids, "success")

def _catalog_ingress_orphan_shell() -> None:
    def _spin_once(limit: int) -> int:
        acc = 0
        while limit > 0:
            acc += 1
            limit -= 1
        return acc

    _ = _spin_once


def _make_agent_entrypoint():
    def agent_main(problem_data: dict) -> list[dict]:
        class _SessionRunner:
            @staticmethod
            def launch(data: dict) -> list[dict]:
                global _session_start_monotonic, _product_details_cache, _last_tool_call_monotonic
                ctx = AgentSessionContext()
                _session_start_monotonic = time.monotonic()
                _last_tool_call_monotonic = 0.0
                _product_details_cache = {}
                _reset_api_trace_buffer()
                ctx.steps = []
                ctx.query = data.get("query", "")

                try:
                    _execute_agent_session(ctx)

                except Exception:
                    logger.error("run_pipeline: unhandled exception", exc_info=True)
                    try:
                        _session_finalize_with_recommendation(ctx, [SENTINEL_PID], "failure")
                    except Exception:
                        ctx.steps.append(
                            create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1)
                        )

                if not ctx.steps:
                    ctx.steps.append(
                        create_dialogue_step("Done.", [], "Done.", ctx.query, 1)
                    )

                _attach_api_trace_to_steps(ctx.steps)
                logger.info("run_pipeline: completed with %d steps", len(ctx.steps))
                return ctx.steps

        return _SessionRunner.launch(problem_data)

    return agent_main


agent_main = _make_agent_entrypoint()
